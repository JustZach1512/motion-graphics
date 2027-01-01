"""Things that ring: modal bodies, materials, contacts, bubbles and friction.

A struck object is a set of vibration modes (frequency, decay, strength). What makes it sound like wood,
steel or glass is how fast each mode dies, so materials are stored as physical damping constants:
decay rate = alpha + beta * w^2, which makes highs die first, as they do in the real world.
"""
import numpy as np
from scipy import signal as _sg

from .dsp import (SR, TAU, curve, fit, gain, hp, lp, mono_lows, n_of, noise, place, poisson, t_of, unit,
                  wander)

# alpha (1/s), beta (s), chance of a mode being a beating pair, spread of decay times
MATERIALS = {
    'steel':     (4.0, 3.0e-8, 0.45, 0.30),
    'iron':      (7.0, 1.0e-7, 0.35, 0.30),
    'brass':     (3.0, 5.0e-8, 0.45, 0.25),
    'aluminium': (9.0, 4.0e-8, 0.35, 0.30),
    'tin':       (22.0, 9.0e-8, 0.30, 0.40),
    'glass':     (5.0, 7.0e-8, 0.40, 0.25),
    'crystal':   (1.6, 2.5e-8, 0.55, 0.20),
    'ceramic':   (14.0, 1.2e-7, 0.25, 0.30),
    'stone':     (70.0, 4.0e-7, 0.05, 0.35),
    'concrete':  (110.0, 1.0e-6, 0.0, 0.35),
    'ice':       (40.0, 3.0e-7, 0.15, 0.35),
    'hardwood':  (38.0, 1.1e-6, 0.10, 0.35),
    'wood':      (60.0, 2.0e-6, 0.05, 0.40),
    'bone':      (80.0, 9.0e-7, 0.05, 0.35),
    'plastic':   (75.0, 1.0e-6, 0.05, 0.40),
    'cardboard': (170.0, 6.0e-6, 0.0, 0.40),
    'rubber':    (160.0, 1.2e-5, 0.0, 0.30),
    'skin':      (16.0, 6.0e-6, 0.10, 0.30),
}

STIFF = ('steel', 'iron', 'brass', 'aluminium', 'tin', 'glass', 'crystal', 'ceramic', 'stone', 'concrete', 'ice', 'bone')

# Frequency ratios of the modes of classic shapes (relative to the first one)
_RATIOS = {
    'bar': [1, 2.757, 5.404, 8.933, 13.34, 18.64, 24.81, 31.87],
    'tube': [1, 2.68, 5.06, 8.0, 11.5, 15.4, 19.8, 24.6],
    'marimba': [1, 3.94, 9.75, 15.8, 22.5],
    'vibraphone': [1, 4.0, 10.0, 17.3, 24.0],
    'tine': [1, 6.267, 17.55, 34.39],
    'membrane': [1, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.600, 3.652, 4.060, 4.154, 4.230, 4.601,
                 4.832, 4.903, 5.084, 5.131, 5.412, 5.540, 5.650, 5.977],
    'bell': [0.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.17, 5.43, 6.8, 8.21, 9.7, 11.3],
    'bowl': [1, 2.71, 5.00, 7.81, 11.1, 14.9, 19.1],
    'goblet': [1, 2.32, 4.25, 6.63, 9.38, 12.2, 15.6],
}


class Body:
    """A set of modes. f (Hz), t60 (s), a (linear amplitude)."""

    def __init__(self, f, t60, a):
        self.f, self.t60, self.a = (np.atleast_1d(np.asarray(v, float)) for v in (f, t60, a))

    def __add__(self, o):
        return Body(*(np.concatenate([getattr(self, k), getattr(o, k)]) for k in ('f', 't60', 'a')))

    def scaled(self, freq=1.0, decay=1.0, level=1.0):
        return Body(self.f * freq, self.t60 * decay, self.a * level)


def body(rng, material='steel', shape='plate', f0=400.0, modes=40, damping=1.0, bright=0.5, spread=0.0,
         top=17000.0):
    """Build an object.

    material: see MATERIALS. shape: bar, tube, marimba, vibraphone, tine (kalimba, music box), membrane (drum),
    bell, bowl, goblet, string, plate (default), sheet (big thin metal), block (solid lump), shell (can, box).
    f0: lowest mode in Hz (big objects are low: door 90, plank 250, mug 1400, coin 5000).
    damping: 1 free, 2-4 held in a hand or resting on something, 8+ muffled.
    bright: 0 dull .. 1 brilliant strike colour. spread: random mistuning of the modes (0.01-0.05 = handmade)."""
    al, be, twin, var = MATERIALS[material]
    if shape in _RATIOS:
        r = np.array(_RATIOS[shape], float)
        if modes > len(r) and shape in ('bell', 'membrane', 'bar', 'tube'):
            extra = r[-1] * (1 + np.cumsum(rng.uniform(0.02, 0.14, modes - len(r))))
            r = np.concatenate([r, extra])
        r = r[:modes]
    elif shape == 'string':
        k = np.arange(1, modes + 1)
        r = k * np.sqrt(1 + 3e-4 * k * k)
    elif shape == 'block':
        r = (1 + np.sort(rng.uniform(0, 1, modes)) * modes * 0.9) ** 0.62
        r = r / r[0]
    else:
        asp = {'plate': rng.uniform(1.25, 1.75), 'sheet': rng.uniform(1.4, 2.4), 'shell': rng.uniform(1.1, 2.0)}[shape]
        m, k = np.meshgrid(np.arange(1, 60), np.arange(1, 60))
        r = np.sort((m ** 2 + (k * asp) ** 2).ravel())
        r = r / r[0]
        if shape == 'shell':
            r = r ** 0.72
        if shape == 'sheet':
            r = r * np.exp(rng.normal(0, 0.02, len(r)))
        r = np.sort(r)[:modes]
    f = f0 * r * np.exp(rng.normal(0, 1, len(r)) * (spread + 0.004))
    keep = f < min(top, SR * 0.45)
    f = f[keep]
    w = TAU * f
    t60 = 13.8 / (damping * (al + be * w * w)) * np.exp(rng.normal(0, var, len(f)))
    tilt = (1.6 - 1.9 * bright)
    a = np.abs(rng.normal(0.75, 0.45, len(f))) * (f / f0) ** (-tilt)
    if shape in ('plate', 'sheet', 'block', 'shell') and material in STIFF:
        q = f / f0 / 3.2              # stiff little things barely radiate their lowest modes: without this they play
                                      # a note instead of making a noise. Big soft panels (wood, card) do radiate them.
        a = a * q / np.sqrt(1 + q * q)
    if twin > 0:                                    # slightly split modes beat against each other
        k = rng.uniform(0, 1, len(f)) < twin
        df = rng.uniform(0.15, 2.4, k.sum()) * (f[k] / 800.0) ** 0.35
        f = np.concatenate([f, f[k] + df])
        t60 = np.concatenate([t60, t60[k] * rng.uniform(0.7, 1.1, k.sum())])
        a = np.concatenate([a, a[k] * rng.uniform(0.3, 0.9, k.sum())])
    return Body(f, np.clip(t60, 0.002, 14.0), a)


def cymbal(rng, size=0.5, dur=2.5, modes=620):
    """Cymbal or gong: hundreds of unrelated modes, so it shimmers instead of singing a note. Use with strike()."""
    lo = 520 * 0.35 ** size
    f = np.sort(rng.uniform(lo, 15500, modes))
    t60 = dur * (900 / np.maximum(f, 500)) ** 0.38 * np.exp(rng.normal(0, 0.3, modes))
    a = np.abs(rng.normal(0.8, 0.4, modes)) * np.minimum(1, (f / 2600) ** 0.8) * np.minimum(1, (6500 / f) ** 0.9)
    return Body(f, t60, a)


def contact(rng, hardness=0.5, rough=0.35):
    """Force pulse of one collision. hardness 0 soft felt (12 ms), 0.5 knuckle/plastic (1 ms), 1 steel on steel."""
    tau = 0.012 * 0.008 ** hardness
    n = max(4, n_of(tau))
    p = np.sin(np.pi * (np.arange(n) + 0.5) / n) ** 1.5
    if rough and n > 12:
        g = noise(rng, n + 64, -3)[:n]
        p = np.maximum(p * (1 + rough * g), 0)
    return p / p.sum()


def ring(b, exc, n=None, width=0.45, rng=None):
    """Excite a body with any signal: an impact, scraping noise, a motor... Stereo when width > 0."""
    rng = rng or np.random.default_rng(0)
    n = n or len(exc) + n_of(min(6.0, b.t60.max() * 1.1))
    out = np.zeros((n, 2))
    exc = fit(exc, n) if len(exc) > n else exc
    for f, T, a in zip(b.f, b.t60, b.a):
        m = min(n, len(exc) + n_of(T * 1.5))
        r = np.exp(-6.908 / (T * SR))
        w = TAU * f / SR
        y = _sg.lfilter([0, a * np.sin(w)], [1, -2 * r * np.cos(w), r * r], fit(exc, m))
        p = rng.uniform(-1, 1) * width * min(1.0, (f / 500.0) ** 0.5)
        th = (p + 1) * np.pi / 4
        d = int(rng.integers(0, 1 + int(14 * width)))
        l, q = np.cos(th) * 1.414, np.sin(th) * 1.414
        if p > 0:
            out[d:m, 0] += y[:m - d] * l
            out[:m, 1] += y * q
        else:
            out[:m, 0] += y * l
            out[d:m, 1] += y[:m - d] * q
    # an object cannot radiate below its lowest mode: without this every hit carries a fake low thump
    out = _sg.sosfilt(_sg.butter(3, max(20.0, 0.72 * b.f.min()), 'high', fs=SR, output='sos'), out, axis=0)
    return out if width > 0 else out.mean(1)


def strike(rng, b, hardness=0.5, velocity=1.0, click=0.25, bounces=0, gap=0.045, width=0.45, dur=None):
    """Hit a body. Harder and faster hits are brighter. click: the sharp 'tick' of the contact itself.
    bounces: the object bounces or rattles that many extra times, `gap` seconds apart at first."""
    hits = [(0.0, 1.0)]
    t, g, d = 0.0, 1.0, gap
    for _ in range(bounces):
        t += d * rng.uniform(0.85, 1.15)
        g *= rng.uniform(0.45, 0.75)
        d *= rng.uniform(0.6, 0.8)
        hits.append((t, g))
    L = n_of(t + 0.02)
    exc, ck = np.zeros(L), np.zeros(L)
    for t, g in hits:
        h = np.clip(hardness * (0.85 + 0.15 * velocity * g) + rng.normal(0, 0.02), 0, 1)
        p = contact(rng, h)
        place(exc, p, n_of(t) - 1, g * velocity)
        q = np.diff(np.concatenate([[0], p, [0]]))
        place(ck, q / (np.abs(q).max() + 1e-12), n_of(t) - 1, g * velocity)
    n = n_of(dur) if dur else None
    y = ring(b, exc, n, width, rng)
    y = y / (np.abs(y).max() + 1e-12)
    if click:
        c = hp(fit(ck, len(y)), 500, 1)
        c = c / (np.abs(c).max() + 1e-12) * click
        y = y + (c if y.ndim == 1 else c[:, None])
    return y * velocity


def drumhead(rng, f0=70.0, t60=0.9, bend=0.25, hardness=0.35, modes=22, tone=0.5, dur=None, bend_time=0.045):
    """Membrane hit whose pitch falls as the skin relaxes: drums, body of punches, big impacts.
    bend: how far above f0 it starts. tone: 0 all thud, 1 clear drum tone."""
    r = np.array(_RATIOS['membrane'][:modes])
    n = n_of(dur or t60 * 1.3)
    t = t_of(n)
    out = np.zeros((n, 2))
    for i, q in enumerate(r):
        f = f0 * q * np.exp(rng.normal(0, 0.012))
        T = t60 / (1 + (1.3 - tone) * 1.1 * (q - 1)) * np.exp(rng.normal(0, 0.15))
        if f > 9000:
            break
        ph = TAU * f * (t + bend * bend_time * (1 - np.exp(-t / bend_time)))
        y = np.exp(-6.908 * t / T) * np.sin(ph + (0 if i == 0 else rng.uniform(0, TAU)))
        a = np.abs(rng.normal(0.8, 0.3)) * q ** (-1.5 + hardness)
        p = rng.uniform(-0.5, 0.5) * min(1, f / 400)
        out[:, 0] += y * a * (1 - p)
        out[:, 1] += y * a * (1 + p)
    c = contact(rng, hardness)
    return unit(np.stack([_sg.fftconvolve(out[:, k], c)[:n] for k in (0, 1)], 1))


def thud(rng, dur=0.25, lo=60.0, hi=1200.0, t_lo=0.20, t_hi=0.03, tilt=-4.0, width=0.3):
    """Dense dull body (ground, wall, cushion, door panel): noise whose highs die much faster than its lows."""
    n = n_of(dur)
    t = t_of(n)
    edges = np.geomspace(max(lo * 0.7, 25), min(hi * 1.6, 18000), 9)
    out = np.zeros((n, 2))
    for k in range(8):
        a, b = edges[k], edges[k + 1]
        fc = np.sqrt(a * b)
        q = np.clip(np.log(fc / lo) / np.log(hi / lo), 0, 1)
        T = t_lo * (t_hi / t_lo) ** q
        g = gain(tilt * np.log2(fc / lo) * 0.5) * (1.0 if fc < hi else 0.3)
        sos = _sg.butter(2, [a, b], 'band', fs=SR, output='sos')
        m, s = (_sg.sosfilt(sos, rng.standard_normal(n + 600))[600:] for _ in range(2))
        m, s = (v / (v.std() + 1e-12) for v in (m, s))
        e = np.exp(-6.908 * t / T) * g
        c = width * min(1, fc / 400)
        out[:, 0] += (m + c * s) * e
        out[:, 1] += (m - c * s) * e
    k = n_of(0.0015)
    out[:k] *= np.linspace(0, 1, k)[:, None] ** 0.5
    return unit(out)


def clack(rng, length=0.010, lo=900.0, hi=14000.0, hits=4, tilt=0.0, body_hz=None, body_t=0.010, colour=0.6, width=0.3):
    """Small parts colliding: switches, keys, latches, buttons. Recorded clicks are NOT notes: they are a few
    milliseconds of bright noise made of several micro-contacts, faintly coloured by the plastic or metal around.
    length: how long the chatter lasts. hits: micro-contacts. body_hz: size of the part (its lowest resonance)."""
    n = n_of(length * 4 + 0.012)
    env = np.zeros(n)
    at, a = 0.0, 1.0
    for k in range(max(1, int(hits))):
        d = length * rng.uniform(0.10, 0.32)
        t = t_of(n)
        place(env, a * np.exp(-t / d) * (1 - np.exp(-t / 0.00015)), n_of(at) - 1)
        at += rng.exponential(length * 0.34) + 0.0004
        a = rng.uniform(0.25, 0.95)
    k = 600
    m, s = (noise(rng, n + k, tilt, lo, hi)[k:] for _ in range(2))
    x = np.stack([m + width * s, m - width * s], 1) * env[:, None]
    if colour and body_hz:
        f = np.sort(body_hz * (hi / body_hz) ** rng.uniform(0, 1, 26))
        b = Body(f, body_t * rng.uniform(0.5, 1.6, 26) * (body_hz / f) ** 0.25, rng.uniform(0.3, 1, 26))
        y = ring(b, x.mean(1), n + n_of(body_t), width, rng)
        x = fit(x, len(y)) / (np.abs(x).max() + 1e-12) * (1 - colour) + y / (np.abs(y).max() + 1e-12) * colour
    return unit(x)


# ---------------------------------------------------------------- water

def bubble(rng, radius_mm=2.0, level=1.0, rise=0.1, attack=0.0006, damp=1.0):
    """One air bubble ringing under water (van den Doel's model). 1 mm rings near 3 kHz, 10 mm near 320 Hz.
    Its pitch rises as it nears the surface, which is what the ear reads as 'water'."""
    r = radius_mm / 1000.0
    f0 = 3.26 / r
    d = (0.13 / r + 0.0072 * r ** -1.5) * damp * (1 + (radius_mm / 6.0) ** 1.3)     # big ones break up fast
    n = n_of(min(0.35, 6.0 / d))
    t = t_of(n)
    s = rise * d
    y = np.exp(-d * t) * np.sin(TAU * (f0 * t + 0.5 * f0 * s * t * t))
    na = max(2, n_of(attack))
    y[:na] *= np.linspace(0, 1, na)
    return y * level


def bubbles(rng, dur, rate=60.0, r_lo=0.8, r_hi=6.0, power=2.2, rise=0.1, width=0.8, rise_var=0.8, level=None, even=1.6, slope=1.1):
    """A cloud of bubbles, radii in mm, small ones far more common. rate: per second (number or function of time).
    level: optional gain as a function of time. even: low = all similar loudness, high = a few stand out. slope: how much louder big bubbles are."""
    n = n_of(dur)
    out = np.zeros((n + n_of(0.4), 2))
    for at in poisson(rng, rate, dur):
        u = rng.uniform()
        r = (r_lo ** (1 - power) + u * (r_hi ** (1 - power) - r_lo ** (1 - power))) ** (1 / (1 - power))
        a = (r / r_hi) ** slope * rng.uniform(0.15, 1.0) ** even * (float(level(at)) if level else 1.0)
        s = rise * np.exp(rng.normal(0, rise_var)) if rng.uniform() < 0.75 else rise * 0.1
        y = bubble(rng, r, a, min(s, 0.6))
        th = (np.clip(rng.normal(0, 0.5), -1, 1) * width + 1) * np.pi / 4
        i = n_of(at)
        d = int(rng.integers(0, 12))
        place(out[:, 0], y, i, np.cos(th) * 1.414)
        place(out[:, 1], y, i + d, np.sin(th) * 1.414)
    return out


def cloud(rng, dur, rate, grains, power=2.0, width=0.9, near=0.0, tail=0.3, level=None):
    """Thousands of tiny events a second (drops, grit, leaves, sparks) without thousands of loops.

    rate: events per second, a number or a function of time. grains: list of short mono signals to draw from.
    power: heavy tail of the loudness distribution (1.3 wild, 3 even). near: 0..1 share of events that
    happen close to the microphone and stand out from the wash. level: optional gain as a function of time."""
    n = n_of(dur)
    L = n + n_of(tail)
    at = poisson(rng, rate, dur)
    who = rng.integers(0, len(grains), len(at))
    amp = np.minimum(rng.pareto(power, len(at)) * 0.25 + 0.06, 1.6)
    if near:
        amp = amp * np.where(rng.uniform(0, 1, len(at)) < near, rng.uniform(2.0, 5.0, len(at)), 1.0)
    if level:
        amp = amp * level(at)
    th = (np.clip(rng.normal(0, 0.55, len(at)), -1, 1) * width + 1) * np.pi / 4
    i = (at * SR).astype(int)
    out = np.zeros((L, 2))
    for k, g in enumerate(grains):
        s = who == k
        if not s.any():
            continue
        for c, pg in ((0, np.cos(th[s])), (1, np.sin(th[s]))):
            tr = np.bincount(np.clip(i[s] + (rng.integers(0, 16, s.sum()) if c else 0), 0, n - 1),
                             amp[s] * pg * 1.414 * rng.choice([-1, 1], s.sum()), minlength=n)
            y = _sg.fftconvolve(tr, g)[:L]
            out[:len(y), c] += y
    return out


def drop_grains(rng, count=40, lo=1500.0, hi=9000.0, short=0.0004, long=0.0025, ping=0.3):
    """Waveforms of small drops or grit landing: a tick of noise, sometimes with a tiny ring."""
    G = []
    for _ in range(count):
        fc = lo * (hi / lo) ** rng.beta(1.6, 1.4)
        d = short * (long / short) ** rng.uniform()
        m = n_of(d * 7 + 0.0008)
        e = np.exp(-np.arange(m) / (d * SR)) * (1 - np.exp(-np.arange(m) / (0.00006 * SR)))
        g = rng.standard_normal(m) * e
        w = TAU * fc / SR
        r = np.exp(-np.pi * fc / rng.uniform(0.8, 2.5) / SR)
        g = _sg.lfilter([1 - r, 0, -(1 - r)], [1, -2 * r * np.cos(w), r * r], g)
        if rng.uniform() < ping:
            g = g / (np.abs(g).max() + 1e-12) + 0.7 * np.sin(w * np.arange(m)) * e
        G.append(g / (np.abs(g).max() + 1e-12))
    return G


# ---------------------------------------------------------------- friction and crackle

def stick_slip(rng, dur, rate, jitter=0.18, sharp=0.5, irregular=0.35, dirt=0.0):
    """Friction pulses (creaks, squeaks, bowing, snow). rate: slips per second, a number or an array of
    length n_of(dur). Each slip that waits longer lets go harder, as real friction does.
    dirt: 0..1 makes every slip a small burst of noise; without it, dry friction sounds like a synthesizer."""
    n = n_of(dur)
    R = np.full(n, float(rate)) if np.ndim(rate) == 0 else np.asarray(rate, float)
    R = R * np.exp(irregular * wander(rng, n, 6.0))
    out = np.zeros(n + 2000)
    t = 0.0
    while t < n - 1:
        r = max(R[int(t)], 0.5)
        gap = SR / r * np.exp(rng.normal(0, jitter))
        a = (gap * r / SR) ** 1.3 * rng.uniform(0.6, 1.0)
        m = max(3, int(SR * 0.0035 * 0.06 ** sharp))
        p = np.diff(np.concatenate([[0], np.hanning(m), [0]]))
        p = p / np.abs(p).max()
        if dirt:
            q = int(m * rng.uniform(2, 5)) + 24
            b = rng.standard_normal(q) * np.exp(-np.arange(q) / (q * 0.25))
            p = np.concatenate([p, np.zeros(q)])[:q] * (1 - dirt) + b / np.abs(b).max() * dirt
        place(out, p, int(t), a)
        t += gap
    return out[:n]


def crackle(rng, dur, rate, lo=800.0, hi=7000.0, short=0.0006, long=0.006, power=1.7, width=0.7, burst=0.35):
    """Snaps with a heavy-tailed size distribution: many tiny, few loud. Fire, crumpled paper, breaking wood,
    gravel, electric arcs. rate: number or function of time. burst: chance that a snap triggers more."""
    n = n_of(dur)
    out = np.zeros((n + n_of(0.06), 2))
    ev = list(poisson(rng, rate, dur))
    extra = []
    for e in ev:
        while rng.uniform() < burst and len(extra) < 4 * len(ev) + 20:
            e = e + rng.exponential(0.006)
            extra.append(e)
    for at in ev + extra:
        if at >= dur:
            continue
        a = min(rng.pareto(power) * 0.12 + 0.03, 1.0)
        d = short * (long / short) ** rng.uniform()
        m = n_of(d * 5)
        fc = lo * (hi / lo) ** rng.uniform()
        g = rng.standard_normal(m) * np.exp(-np.arange(m) / (d * SR))
        g[0] += 2.5 * np.sign(rng.normal())
        w = TAU * fc / SR
        r = np.exp(-np.pi * fc / rng.uniform(1.2, 4.0) / SR)
        g = _sg.lfilter([1 - r, 0, -(1 - r)], [1, -2 * r * np.cos(w), r * r], g)
        g = g / (np.abs(g).max() + 1e-12) * a
        th = (rng.uniform(-1, 1) * width + 1) * np.pi / 4
        i = n_of(at)
        place(out[:, 0], g, i, np.cos(th) * 1.414)
        place(out[:, 1], g, i + int(rng.integers(0, 14)), np.sin(th) * 1.414)
    return out


# ---------------------------------------------------------------- pitched voices for musical material

def saw_choir(rng, f, n, voices=16, spread=0.012, drift=0.004, glide=0.0, harmonics=40, bright=0.6, vibrato=0.0):
    """Many slightly different players on the same note (strings, brass, synth walls). f is Hz, a number or an
    array of length n. Each voice has its own tuning, drift, vibrato and place in the stereo field.
    bright 0..1 or an array: how many harmonics come through."""
    F = np.full(n, float(f)) if np.ndim(f) == 0 else np.asarray(f, float)
    B = np.full(n, float(bright)) if np.ndim(bright) == 0 else np.asarray(bright, float)
    out = np.zeros((n, 2))
    t = t_of(n)
    for v in range(voices):
        det = np.exp(rng.normal(0, spread) + drift * wander(rng, n, 0.7, span=3))
        if vibrato:
            det = det * (1 + vibrato * np.sin(TAU * rng.uniform(4.6, 6.2) * t + rng.uniform(0, TAU))
                         * (0.7 + 0.3 * wander(rng, n, 1.0, span=2)))
        lag = np.zeros(n) if not glide else glide * rng.normal(0, 1) * np.linspace(0, 1, n) * (1 - np.linspace(0, 1, n)) * 4
        ph = np.cumsum(F * det * np.exp(lag)) / SR + rng.uniform()
        p = ph % 1.0
        dt = np.clip(F * det / SR, 1e-6, 0.45)
        y = 2 * p - 1                                 # polyBLEP band-limited sawtooth
        a = p < dt
        u = p[a] / dt[a]
        y[a] -= u + u - u * u - 1
        a = p > 1 - dt
        u = (p[a] - 1) / dt[a]
        y[a] -= u * u + u + u + 1
        pan = rng.uniform(-0.9, 0.9)
        th = (pan + 1) * np.pi / 4
        g = rng.uniform(0.6, 1.0) * (1 + 0.15 * wander(rng, n, 2.0, span=3))
        out[:, 0] += y * g * np.cos(th)
        out[:, 1] += y * g * np.sin(th)
    return mono_lows(out / voices, 160) if np.ndim(bright) == 0 and bright >= 1 else _colour(out / voices, F, B, harmonics)


def _colour(x, F, B, harmonics):
    """Time-varying low-pass that follows pitch and brightness (block by block, smooth state)."""
    n = len(x)
    out = np.empty_like(x)
    zi = np.zeros((2, 2, 2))
    step = 128
    for a in range(0, n, step):
        fc = float(np.clip(F[a] * (1.2 + harmonics * B[a] ** 2), 60, 19000))
        sos = _sg.butter(4, fc, 'low', fs=SR, output='sos')
        for c in (0, 1):
            out[a:a + step, c], zi[:, :, c] = _sg.sosfilt(sos, x[a:a + step, c], zi=zi[:, :, c])
    return out


def formant(x, peaks):
    """Resonant colouring: peaks = [(Hz, bandwidth Hz, dB), ...]. Vowels, pipes, cabinets, throats."""
    out = np.zeros_like(x)
    for f, bw, db in peaks:
        r = np.exp(-np.pi * bw / SR)
        w = TAU * f / SR
        b, a = [(1 - r) * np.sqrt(1 - 2 * r * np.cos(2 * w) + r * r)], [1, -2 * r * np.cos(w), r * r]
        out += _sg.lfilter(b, a, x, axis=0) * gain(db)
    return out
