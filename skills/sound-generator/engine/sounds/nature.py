"""Water, weather, fire, animals."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


@sound('splash', 'nature', 'Something hits water and the spray falls back.', want=('Splash, splatter', 'Slosh', 'Water', 'Liquid'),
       space='outdoor', distance=0.45,
       size='0 a pebble .. 0.5 an open hand or a ball .. 1 a person jumping in',
       depth='how much it plunges: 0 flat slap .. 1 deep gulp of air',
       spray='amount of drops thrown up', calm='seconds the water takes to settle')
def splash(rng, size=0.5, depth=0.45, spray=0.6, calm=1.2):
    dur = 0.6 + calm + size * 0.9
    n = n_of(dur)
    k = 2.0 ** (size * 2 - 1)                      # 0.5 .. 2, overall time scale
    pos = lambda t: np.maximum(t, 0)
    lumps = curve(400, [(0, 0), (1, 0)]) * 0
    tt = np.linspace(0, dur, 400)
    lumps = np.exp(0.45 * wander(rng, 400 * 120, 7.0 / k)[::120])
    irregular = lambda t: np.interp(t, tt, lumps)
    # the life of the splash: it swells for a moment, stays chaotic, then drains away
    rise, hold, fall = 0.030 * k, 0.17 * k, 0.15 * k
    life = lambda t: (1 - np.exp(-pos(t) / rise)) * np.exp(-pos(t - hold) / fall) * irregular(t)
    # 1. the surface is slapped
    fc = 2300 * 0.2 ** size
    slap = paint2(rng, n, lambda t, f: np.exp(-pos(t) / (0.010 * k)) * (t > -0.002) * ridge(f, fc, 7, 6), nfft=256,
                  shimmer=0.5, rate=60, coherence=0.8)
    whump = thud(rng, 0.25 * k, 70 * 2 ** (1.4 * (1 - size)), 500, 0.10 * k, 0.03)
    # 2. the body of the sound: a boiling mass of air bubbles, 350-2500 Hz, each one sliding up
    lo_r, hi_r = 0.75 + 0.35 * size, 4.2 + 6.0 * size
    mass = bubbles(rng, dur, lambda t: 1500 * (0.55 + 0.45 * depth) * np.minimum(life(t), 1.5) + 14 * np.exp(-t / calm), lo_r, hi_r, 1.9, 0.16, 0.85,
                   level=lambda t: 0.06 * np.exp(-t / calm) + 0.94 * min(1.3, life(t)), even=3.2, slope=0.5)
    # 3. sheets of water tearing into thousands of drops
    sheet = paint2(rng, n, lambda t, f: life(t) * (ridge(f, 980 * 0.55 ** (size - .5), 10, 4.0) + 0.55 * ridge(f, 6000, 5, 6)),
                   nfft=512, shimmer=0.95, rate=30, coherence=0.45)
    grains = drop_grains(rng, 44, 1300 * 0.6 ** size, 12500, 0.0003, 0.0026)
    crown = cloud(rng, dur, lambda t: 2600 * spray * np.minimum(life(t), 1.5), grains, 1.45, near=0.04, level=lambda t: np.minimum(1, life(t) * 1.5) ** .6)
    # 4. the hole closes: one or two big gulps
    t0 = (0.045 + 0.06 * size) * rng.uniform(0.85, 1.25)
    gulp = [(bubble(rng, (6 + 24 * size) * rng.uniform(0.75, 1.25), 1.0, rng.uniform(0.25, 0.5), 0.006),
             t0 * rng.uniform(0.9, 2.2), -4.0 * j, rng.uniform(-.25, .25)) for j in range(1 + int(3 * size))]
    # 5. the spray falls back: many small drops, each quieter than the last
    tb = 0.34 * k + 0.05
    back = lambda t: np.exp(-((np.log(np.maximum(t, 1e-3) / tb)) / 0.55) ** 2)
    quiet = lambda t: np.exp(-t / (calm * 0.55))
    rain = cloud(rng, dur, lambda t: 1500 * spray * back(t) + 40 * spray * quiet(t), grains, 2.4, near=0.03, level=lambda t: quiet(t) ** 1.7)
    plinks = bubbles(rng, dur, lambda t: 190 * spray * back(t) + 9 * quiet(t), 0.8, 3.6, 1.8, 0.22, level=lambda t: quiet(t) ** 1.4, even=1.5)
    # 6. what is left rocks back and forth
    slosh = paint2(rng, n, lambda t, f: irregular(t * 0.8) * np.exp(-pos(t) / (calm * 0.42)) * (1 - np.exp(-pos(t) / (0.15 * k)))
                   * ridge(f, 560 * 0.65 ** size, 8, 8), nfft=1024, shimmer=0.9, rate=9, coherence=0.5)
    return mix((_u(slap), 0, -7), (_u(whump), 0, -36 + 26 * size), (_u(mass), 0, -2), (_u(sheet), 0, -3), (_u(crown), 0, 1 + 5 * spray),
               *[(g, a, -33 + 16 * depth + 12 * size + d, p) for g, a, d, p in gulp],
               (_u(rain), 0, -8 + 6 * spray), (_u(plinks), 0, -17 + 4 * spray), (_u(slosh), 0, -23 + 5 * size))


def droplet(rng, r_mm=2.2, tick=0.35, gap=0.006):
    """One drop falling in water: a tiny tick, then the bubble it traps, chirping upwards."""
    b = bubble(rng, r_mm, 1.0, rng.uniform(0.12, 0.45), 0.0012)
    g = drop_grains(rng, 1, 2500, 8000, 0.0003, 0.0009, 0.0)[0]
    return mix((g, 0, 20 * np.log10(tick)), (b, gap * rng.uniform(0.5, 2.0), 0))


@sound('drip', 'nature', 'Drops falling into water, one by one.', want=('Drip', 'Raindrop', 'Water', 'Plop'), space='cave', distance=1.6,
       drops='how many', every='seconds between drops', size='0 tiny, high .. 1 fat, low', dur='length in seconds (0 = just the drops)')
def drip(rng, drops=5, every=0.75, size=0.45, dur=0.0):
    L, t = [], 0.0
    home = [rng.uniform(1.0, 1.5) * (1.3 + 3.2 * size) for _ in range(3)]
    for i in range(int(drops)):
        r = home[int(rng.integers(0, 3))] * rng.uniform(0.9, 1.12)
        L.append((droplet(rng, r, rng.uniform(.15, .4)), t, rng.uniform(-7, 0), rng.uniform(-.4, .4)))
        if rng.uniform() < 0.45:
            L.append((droplet(rng, r * rng.uniform(.4, .7), .3), t + rng.uniform(.05, .13), rng.uniform(-18, -9), rng.uniform(-.4, .4)))
        t += every * np.exp(rng.normal(0, 0.22))
    return mix(*L, n=n_of(dur) if dur else None)


SURFACES = ('ground', 'puddles', 'leaves', 'window', 'metal', 'umbrella')


@sound('rain', 'nature', 'Steady rain. Loops seamlessly.', want=('Rain', 'Rain on surface', 'Raindrop'), space='open', distance=0.5, mode='loop', lufs=-24,
       dur='loop length in seconds', intensity='0 drizzle .. 0.5 rain .. 1 downpour', surface='what it falls on: ' + ', '.join(SURFACES),
       close='0 heard from afar .. 1 drops right in front of you')
def rain(rng, dur=12.0, intensity=0.5, surface='ground', close=0.5):
    if surface not in SURFACES:
        raise ValueError(f'surface must be one of {SURFACES}')
    n = n_of(dur)
    drift = 1 + 0.10 * wander(rng, n, 0.25, span=3)
    far = paint2(rng, n, lambda t, f: ridge(f, 850 + 600 * intensity, 3.2, 6.0 - 1.4 * intensity) + 0.22 * ridge(f, 380, 6, 7), shimmer=0.20, rate=5,
                 coherence=0.25, mono_below=300)
    g1 = drop_grains(rng, 28, 1000, 8500, 0.0004, 0.0024, 0.25)
    mid = cloud(rng, dur, 800 * 4.5 ** (2 * intensity - 1), g1, 3.0)
    rate = 26 * 4.0 ** (2 * intensity - 1) * (0.4 + 1.2 * close)
    if surface == 'puddles':
        near = mix((bubbles(rng, dur, rate * 2.2, 0.7, 3.0, 1.7, 0.2, even=1.6), 0, 0), (cloud(rng, dur, rate * 3, g1, 1.8), 0, -4))
    elif surface == 'leaves':
        near = cloud(rng, dur, rate * 3.0, drop_grains(rng, 30, 380, 4200, 0.0008, 0.0035, 0.5), 1.7)
    elif surface == 'window':
        ex = cloud(rng, dur, rate * 0.9, drop_grains(rng, 20, 250, 2600, 0.0012, 0.0045, 0.2), 1.9, width=0.9)
        near = np.stack([ring(body(rng, 'glass', 'plate', 210, 26, 9, .5), ex[:, c], len(ex), 0) for c in (0, 1)], 1)
        near = near / (near.std() + 1e-9) + 0.8 * ex / (ex.std() + 1e-9)
    elif surface == 'metal':
        ex = cloud(rng, dur, rate * 2.0, drop_grains(rng, 20, 500, 4200, 0.0008, 0.0025, 0.1), 2.2, width=0.9)
        near = np.stack([ring(body(rng, 'tin', 'sheet', 260, 60, 3.5, .62), ex[:, c], len(ex), 0) for c in (0, 1)], 1)
        near = near / (near.std() + 1e-9) + 0.5 * ex / (ex.std() + 1e-9)
    elif surface == 'umbrella':
        near = cloud(rng, dur, rate * 2.4, [thud(rng, .05, 240, 2600, .03, .008, -3, 0)[:, 0] for _ in range(20)], 1.8)
    else:
        near = mix((cloud(rng, dur, rate * 2.2, drop_grains(rng, 30, 900, 8500, 0.0004, 0.0020, 0.2), 1.7), 0, 0),
                   (bubbles(rng, dur, rate * 0.35, 0.7, 2.6, 1.7, 0.2), 0, -8))
    R = lambda x: fit(x, n) / (rms(x) + 1e-9)
    soft = {'window': -14, 'umbrella': -12, 'metal': -6}.get(surface, 0)
    return (R(far) * gain(soft) + R(mid) * gain(-7 + 2 * intensity + soft) + R(near) * gain(-14 + 11 * close)) * drift[:, None]


@sound('thunder', 'nature', 'Lightning strikes: a tearing crack up close, a long rolling rumble from afar.', want=('Thunder', 'Thunderstorm'),
       space='forest', distance=1.0,
       km='distance to the lightning in kilometres (0.15 overhead .. 5 far)', dur='seconds of rolling', rumble='weight of the lows 0..1')
def thunder(rng, km=0.9, dur=7.0, rumble=0.6):
    # A lightning channel is kilometres of crooked hot air. Every stretch of it emits a shock wave (an N-wave),
    # and each arrives at its own time because each is at its own distance. That IS the rumble.
    H = 3800.0
    seg = 9.0
    def channel(p, m, step, lean):
        P = [np.array(p, float)]
        d = aim = np.array(lean, float)
        for _ in range(m):
            if rng.uniform() < 0.045:                # the channel jumps to a new general direction
                aim = np.array([rng.normal(0, 1.5), rng.normal(0, 1.5), lean[2]])
            d = 0.80 * d + 0.20 * (aim + rng.normal(0, .8, 3))
            P.append(P[-1] + step * d / np.linalg.norm(d))
        return np.array(P)
    x0 = km * 1000
    main = channel((x0, 0, 0), int(H / seg), seg, (rng.normal(0, .2), rng.normal(0, .2), 1))
    lines = [(main, 1.0)]
    for _ in range(int(rng.integers(3, 7))):
        k = int(rng.integers(len(main) // 6, len(main) - 20))
        lines.append((channel(main[k], int(rng.integers(40, 260)), seg, (rng.normal(0, 1), rng.normal(0, 1), rng.normal(.1, .5))), rng.uniform(.25, .6)))
    ear = np.array([0, 0, 1.7])
    N = n_of(dur + 2)
    near, farr = np.zeros((N, 2)), np.zeros((N, 2))
    r0 = min(np.linalg.norm(l - ear, axis=1).min() for l, _ in lines)
    for l, pw in lines:
        mid = (l[1:] + l[:-1]) / 2
        v = l[1:] - l[:-1]
        u = mid - ear
        r = np.linalg.norm(u, axis=1)
        side = np.abs(np.cross(u / r[:, None], v / np.linalg.norm(v, axis=1)[:, None])).sum(1)
        for ri, si, ui in zip(r, side, u):
            T = 0.004 * 9.0 ** rng.uniform() * (1 + rumble)
            m = n_of(T)
            a = pw * si ** 3 / (ri / r0) ** 1.35 * rng.uniform(.3, 1.0) * m ** 0.3
            w = np.linspace(1, -1, m)
            at = n_of((ri - r0) / 343 + 0.002)
            tgt = near if ri < r0 * 1.25 else farr
            p = np.clip(ui[1] / ri * 1.5 + rng.normal(0, .25), -.8, .8)
            place(tgt[:, 0], w, at, a * np.sqrt((1 - p) / 2) * 1.414)
            place(tgt[:, 1], w, at + int(rng.integers(0, 30)), a * np.sqrt((1 + p) / 2) * 1.414)
    f1, f2 = 2600 / (1 + 3.5 * km), 420 / (1 + 0.45 * km)
    x = lp(near, f1, 2) + lp(farr, f2, 2)
    # the shock fronts tear the air: dense crackle on top when it is close
    tear = paint2(rng, N, lambda t, f: np.exp(-np.maximum(t, 0) / (0.16 + .1 * km)) * (t > 0) * ridge(f, 1800 / (1 + km), 5, 6), nfft=512, shimmer=1.2, rate=40)
    e = envelope(x, 25)[:, None]
    roll = paint2(rng, N, lambda t, f: ridge(f, 80, 7, 11), nfft=4096, shimmer=0.7, rate=3, coherence=.5)
    x = x / (np.abs(x).max() + 1e-9)
    x = x + roll / roll.std() * (e / e.max()) ** 0.7 * 0.22 * (0.4 + rumble) + tear / (np.abs(tear).max() + 1e-9) * 0.9 * np.exp(-3.2 * km)
    x *= np.minimum(1, np.exp(-(t_of(N) - dur * 0.75) / (dur * 0.12)))[:, None]
    return squash(eq(x, [(30, 2 + 4 * rumble), (90, 3 * rumble), (400, 0), (3000, 0)]), -14, 2.5, 0.01, 0.4)


@sound('wind', 'nature', 'Wind, from a breeze to a howling gale. Loops.', want=('Wind', 'Howl', 'Wind noise (microphone)', 'Rustling leaves'), space='none', mode='loop', lufs=-25,
       dur='loop length in seconds', strength='0 breeze .. 1 storm', gusts='how irregular 0..1', howl='whistling through gaps 0..1',
       leaves='trees and dry leaves 0..1')
def wind(rng, dur=14.0, strength=0.5, gusts=0.5, howl=0.45, leaves=0.0):
    n = n_of(dur)
    m = 2000
    tt = np.linspace(0, dur, m)
    k = np.linspace(0, n - 1, m).astype(int)
    v = np.exp(0.40 * gusts * np.clip(wander(rng, n, 0.20, 0.5, 4), -1.8, 1.8))[k]     # wind speed, in gusts
    V = lambda t: np.interp(t, tt, v)
    c = 90 + 130 * strength
    air = paint2(rng, n, lambda t, f: V(t) ** 2.2 * ridge(f, c * V(t), 5.0, 12 - 2.5 * strength), nfft=2048, shimmer=0.15, rate=3.0, coherence=.35)
    push = paint2(rng, n, lambda t, f: V(t) ** 2.5 * ridge(f, 42, 8, 8), nfft=4096, shimmer=0.35, rate=1.5, coherence=.8)
    hiss = paint2(rng, n, lambda t, f: V(t) ** 3 * ridge(f, 1900, 7, 7), nfft=1024, shimmer=0.3, rate=4, coherence=.15)
    L = [(air / rms(air), 0, 0), (push / rms(push), 0, -18 + 12 * strength), (hiss / rms(hiss), 0, -44 + 16 * strength)]
    if howl:
        # air whistling past edges and gaps: a few soft tones that slide with the wind speed
        P = []
        for i in range(5):
            g = np.exp(0.55 * np.clip(wander(rng, n, .35, .6, 3), -2, 2))[k]
            P.append((330 * (.8 + .5 * strength) * 1.36 ** i * rng.uniform(.9, 1.1), rng.uniform(.06, .12), .7 ** i * rng.uniform(.6, 1), g))
        W = paint2(rng, n, lambda t, f: sum(g * np.interp(t, tt, q) ** 1.6 * V(t) ** 3 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / (fc * V(t) ** .7 * np.interp(t, tt, q) ** .22)) / w) ** 2)
                                                for fc, w, g, q in P), nfft=4096, shimmer=0.15, rate=2, coherence=.6)
        L.append((W / rms(W), 0, -22 + 20 * howl))
    if leaves:
        G = drop_grains(rng, 30, 1500, 9000, 0.0015, 0.007, 0.0)
        y = cloud(rng, dur, lambda t: 3800 * leaves * V(t) ** 2.5, G, 3.5)
        L.append((y / rms(y), 0, -24 + 20 * leaves))
    return mix(*L, n=n)


@sound('fire', 'nature', 'Burning wood: from a candle-size flicker to a roaring blaze. Loops.', want=('Fire', 'Crackle', 'Eruption'), space='open', distance=0.4, mode='loop', lufs=-24,
       dur='loop length in seconds', size='0 small campfire .. 1 blaze', crackles='amount of snapping 0..1')
def fire(rng, dur=12.0, size=0.4, crackles=0.6):
    n = n_of(dur)
    m = 3000
    tt = np.linspace(0, dur, m)
    k = np.linspace(0, n - 1, m).astype(int)
    fl = np.exp(0.5 * wander(rng, n, 2.6, 0.6, 4))[k]           # flames lick at 2-10 Hz
    F = lambda t: np.interp(t, tt, fl)
    roar = paint2(rng, n, lambda t, f: F(t) ** 0.7 * ridge(f, 46 + 16 * size, 7, 11.5), nfft=4096, shimmer=0.45, rate=7, coherence=.6)
    bed = paint2(rng, n, lambda t, f: F(t) ** 0.5 * ridge(f, 3600, 1.6, 5.0) * np.minimum(1, (f / 500) ** .8), nfft=1024, shimmer=0.5, rate=16, coherence=.25)
    busy = np.clip(np.exp(0.6 * wander(rng, n, 0.9, 0.4, 3))[k], 0, 5)
    r = (16 + 46 * crackles) * (0.7 + 0.8 * size)
    fine = crackle(rng, dur, lambda t: r * 2.2 * np.interp(t, tt, busy), 900, 11000, 0.00015, 0.0009, 1.25, burst=.45)
    snaps = crackle(rng, dur, lambda t: r * 0.22 * np.interp(t, tt, busy), 700, 7000, 0.0004, 0.0028, 1.1, burst=.35)
    pops = np.zeros((n, 2))
    for at in poisson(rng, 0.5 * crackles + 0.2 * size, dur * 0.97):
        b = body(rng, 'wood', 'block', rng.uniform(300, 900), 24, 2.4, .6)
        place(pops, strike(rng, b, rng.uniform(.65, .9), rng.uniform(.3, 1), click=1.2), n_of(at))
    R = lambda x: fit(x, n) / (rms(x) + 1e-9)
    P = lambda x: fit(x, n) / (np.abs(x).max() + 1e-9)
    return R(roar) * gain(-7 + 7 * size) + R(bed) * gain(-21 + 3 * size) \
        + (P(fine) * gain(6) + P(snaps) * gain(10) + P(pops) * gain(9)) * gain(-2 + 8 * crackles)


@sound('stream', 'nature', 'Running water: a trickle, a brook or a river. Loops.', want=('Stream', 'Water', 'Trickle, dribble'), space='open', distance=0.5, mode='loop', lufs=-24,
       dur='loop length in seconds', flow='0 trickle .. 0.5 brook .. 1 river rapids')
def stream(rng, dur=12.0, flow=0.4):
    n = n_of(dur)
    m = 2000
    tt = np.linspace(0, dur, m)
    k = np.linspace(0, n - 1, m).astype(int)
    spots = []
    for _ in range(4):                                            # several little falls, each with its own voice
        g = np.exp(0.5 * wander(rng, n, 1.3, 0.5, 4))[k]
        r = rng.uniform(1.0, 1.8) * (0.8 + flow)
        y = bubbles(rng, dur, lambda t, g=g: (60 + 330 * flow) * np.interp(t, tt, g), r * 0.5, r * 3.0, rng.uniform(1.5, 2.1), 0.15, 0.35, even=2.8, slope=.35)
        spots.append((y / rms(y), 0, rng.uniform(-5, 0), rng.uniform(-.7, .7)))
    wash = paint2(rng, n, lambda t, f: ridge(f, 1000 - 300 * flow, 12, 3.6) + .30 * ridge(f, 5200, 5, 7), nfft=1024, shimmer=.75, rate=14, coherence=.25)
    spray = cloud(rng, dur, 2200 * flow + 300, drop_grains(rng, 30, 1200, 11000, .0003, .0020), 1.7)
    return mix(*spots, (wash / rms(wash), 0, -9 + 13 * flow), (spray / rms(spray), 0, -5 + 6 * flow), n=n)


@sound('waves', 'nature', 'Sea waves rolling in, breaking and draining off the shore. Loops.', want=('Waves, surf', 'Ocean'), space='open', distance=0.4, mode='loop', lufs=-24,
       dur='loop length in seconds', size='0 lapping .. 1 heavy surf', every='seconds between waves', pebbles='stones rattling in the backwash 0..1')
def waves(rng, dur=24.0, size=0.5, every=7.5, pebbles=0.25):
    n = n_of(dur)
    out = np.zeros((n, 2))
    G = drop_grains(rng, 26, 1600, 9000, .0005, .003)
    # the wave in front of you, plus others breaking farther along the shore
    for per, lev, dull, pan0 in ((every, 0, 1.0, 0), (every * .74, -15, .5, -.5), (every * 1.27, -13, .55, .5)):
        t0 = -per * rng.uniform(.4, 1.1)
        while t0 < dur:
            g = np.exp(rng.normal(0, .25)) * gain(lev)
            up, fall = per * rng.uniform(.30, .42), per * rng.uniform(.55, .75)
            m = n_of(up + fall * 1.5)
            c = 760 * (1.3 - .75 * size) * dull ** .5
            e = lambda t: np.where(t < up, gain(-34 * np.maximum(1 - t / up, 0) ** 1.1), np.exp(-np.maximum(t - up, 0) / (fall * .30)))
            col = lambda t: c * np.where(t < up, .40 + .60 * np.clip(t / up, 0, 1) ** 2, 1 + .9 * np.clip((t - up) / fall, 0, 1.4))
            air = lambda t: .30 * dull * np.clip((t - up * .6) / (up * .4), 0, 1)
            y = paint2(rng, m, lambda t, f: e(t) * (ridge(f, col(t), 4, 4.4) + air(t) * ridge(f, 4000, 5, 5.5)), nfft=1024, shimmer=.20, rate=8, coherence=.3)
            y = y / (np.abs(y).max() + 1e-9)
            if lev == 0:
                boom = paint(rng, m, lambda t, f: np.exp(-((t - up) / (.16 * fall)) ** 2) * ridge(f, 62, 8, 8), nfft=4096, shimmer=.3, rate=5)
                y = y + (boom / (np.abs(boom).max() + 1e-9) * (.02 + .26 * size))[:, None]
                fz = cloud(rng, m / SR, lambda t: 1500 * (t > up * .9) * np.exp(-np.maximum(t - up, 0) / (fall * .5)), G, 2.6)
                y += fit(fz, m) / (np.abs(fz).max() + 1e-9) * .14
                if pebbles:
                    st = [strike(rng, body(rng, 'stone', 'block', rng.uniform(1300, 3200), 6, 1.5, .5), .8, width=0, dur=.03) for _ in range(16)]
                    rk = cloud(rng, m / SR, lambda t: 380 * pebbles * np.exp(-((t - up - fall * .5) / (fall * .3)) ** 2), st, 2.2)
                    y += fit(rk, m) / (np.abs(rk).max() + 1e-9) * .22 * pebbles
            y = fade(y, .05, .3)
            place(out, stereo(y, np.clip(pan0 + rng.uniform(-.3, .3), -.9, .9)) * g * .9, int(t0 * SR))
            t0 += per * np.exp(rng.normal(0, .16))
    return out


@sound('pour', 'nature', 'Liquid filling a glass, a cup or a bucket.', want=('Pour', 'Fill (with liquid)', 'Liquid', 'Water', 'Water tap, faucet', 'Trickle, dribble'), space='desk', distance=0.3,
       dur='seconds of pouring', vessel='0 small glass .. 1 bucket', flow='0 thin stream .. 1 gush')
def pour(rng, dur=2.6, vessel=0.3, flow=0.5):
    n = n_of(dur + .5)
    on = lambda t: np.clip(t / .08, 0, 1) * np.clip((dur - t) / .18, 0, 1) * (t > 0)
    H = .09 + .24 * vessel                                        # the air left above the liquid is a whistle that shortens
    air_f = lambda t: 343 / (4 * (H * (1.03 - .86 * np.clip(t / dur, 0, 1)) + .018))
    lump = np.exp(.35 * wander(rng, 3000, 9.0))[::1]
    b = bubbles(rng, dur, lambda t: (420 + 900 * flow) * on(t), .7, 3.2 + 3.4 * vessel, 1.9, .14, .3, even=2.6, slope=.6)
    spl = cloud(rng, dur, lambda t: 900 * (.4 + flow) * on(t), drop_grains(rng, 30, 1400, 10000, .0003, .0016), 1.9, width=.4)
    jet = paint(rng, n, lambda t, f: on(t) * ridge(f, 1100, 7, 5.5), shimmer=.7, rate=18)
    res = lambda t, f: sum(g * np.exp(-.5 * (np.log2(np.maximum(f, 1) / (air_f(t) * q)) / .055) ** 2) for q, g in ((1, 1), (3.02, .45), (5.05, .2)))
    src = mono(mix((b / rms(b), 0, 0), (spl / rms(spl), 0, -4), (jet / rms(jet), 0, -3), n=n))
    tube = paint(rng, n, lambda t, f: res(t, f), nfft=2048, src=src)
    tail = [(droplet(rng, rng.uniform(1.2, 2.6)), dur + q, -9 - 20 * q, rng.uniform(-.2, .2)) for q in np.sort(rng.uniform(.03, .45, 3))]
    return mix((stereo(src) * .5 + b / rms(b) * .35 if len(b) == n else stereo(src) * .8, 0, -4), (stereo(tube / rms(tube)), 0, -5), *[(x, a, d + 6, p) for x, a, d, p in tail], n=n)


@sound('bubbling', 'nature', 'Bubbles rising under water, a potion, boiling or a diver. Loops.', want=('Gurgling', 'Boiling', 'Liquid', 'Water'), space='none', mode='loop', lufs=-24,
       dur='loop length in seconds', size='0 fizz .. 1 big slow bubbles', density='0 a few .. 1 rolling boil', thick='0 water .. 1 mud, lava, slime')
def bubbling(rng, dur=8.0, size=0.5, density=0.5, thick=0.0):
    n = n_of(dur)
    r = 1.8 + 9 * size
    L = []
    for at in poisson(rng, (1.1 + 3.0 * density) * (1.5 - .8 * size), dur):       # air leaves in gulps: a run of bubbles
        m = int(rng.integers(5, 16) * (.8 + density))
        t, pan, lev = at, rng.uniform(-.5, .5), rng.uniform(-9, 0)
        step = rng.uniform(.016, .034) * (.7 + .7 * size) * (1 + 1.6 * thick)
        for j in range(m):
            q = r * rng.beta(2.0, 2.6) * 1.5 + .6
            y = bubble(rng, q, 1, rng.uniform(.06, .22) * (1 + thick), .0015 + .006 * thick, rng.uniform(1.2, 2.2))
            y = y * (1 + .3 * wander(rng, len(y), 90, span=2))
            if thick:
                y = lp(y, 1500 - 900 * thick, 2)
            L.append((y, t, lev + rng.uniform(-10, 0) - .25 * j, pan + rng.uniform(-.35, .35)))
            t += rng.exponential(step) + .004
    fizz = bubbles(rng, dur, 160 + 420 * density * (1 - thick), .6, 2.4, 2.1, .12, even=2.4, slope=.4)
    wash = paint2(rng, n, lambda t, f: ridge(f, 480 - 200 * thick, 8, 8), nfft=2048, shimmer=.7, rate=9, coherence=.4)
    runs = mix(*L, n=n) if L else np.zeros((n, 2))
    return mix((runs / (rms(runs) + 1e-9), 0, 0), (fizz / rms(fizz), 0, -9 + 5 * (1 - size) - 14 * thick), (wash / rms(wash), 0, -12), n=n)


# ---------------------------------------------------------------- animals that code can do honestly

def _chirp(rng, f, a, harm=0.12, buzz=0.0):
    """Syrinx: a near-pure tone following a pitch path f and a level path a, both arrays."""
    ph = np.cumsum(f) / SR * TAU
    y = np.sin(ph) + harm * np.sin(2 * ph + 1) + harm * .35 * np.sin(3 * ph)
    if buzz:
        y = y * (1 + buzz * np.sin(np.cumsum(np.full(len(f), 1.0) * rng.uniform(90, 170)) / SR * TAU))
    return y * a


def _bird(rng, kind):
    """One song phrase of an invented but plausible species."""
    L, t = [], 0.0
    def syl(pts, d, lev=0, harm=.1, buzz=0.0):
        n = n_of(d)
        f = curve(n, [(p * d, h) for p, h in pts], log=True) * np.exp(.004 * wander(rng, n, 60))
        e = np.sin(np.pi * np.clip((np.arange(n) + 1) / n, 0, 1)) ** .7 * (1 + .12 * wander(rng, n, 45))
        return _chirp(rng, f, e, harm, buzz)
    b = {'tit': 4200, 'robin': 3000, 'sparrow': 3600, 'finch': 3400, 'warbler': 4700, 'dove': 470}[kind] * np.exp(rng.normal(0, .07))
    if kind == 'tit':
        for _ in range(int(rng.integers(3, 7))):
            L += [(syl([(0, b * 1.35), (1, b * 1.28)], .09), t), (syl([(0, b), (1, b * .97)], .12), t + .13)]
            t += .30 * rng.uniform(.96, 1.04)
    elif kind == 'robin':
        for _ in range(int(rng.integers(4, 9))):
            a, c = b * rng.uniform(.75, 1.7), b * rng.uniform(.75, 1.9)
            d = rng.uniform(.06, .24)
            L.append((syl([(0, a), (rng.uniform(.3, .7), c), (1, a * rng.uniform(.8, 1.2))], d, harm=.06), t, rng.uniform(-7, 0)))
            t += d + rng.uniform(.02, .12)
    elif kind == 'sparrow':
        for _ in range(int(rng.integers(2, 7))):
            L.append((syl([(0, b * 1.1), (.25, b * 1.6), (1, b * .8)], rng.uniform(.05, .09), harm=.3, buzz=.3), t, rng.uniform(-5, 0)))
            t += rng.uniform(.18, .5)
    elif kind == 'finch':
        r = rng.uniform(.055, .085)
        for i in range(int(rng.integers(8, 18))):
            L.append((syl([(0, b * 1.5 * (1 - .012 * i)), (1, b * (1 - .012 * i))], r * .75, harm=.15), t, -6 + .5 * i))
            t += r * (1 + .01 * i)
        L.append((syl([(0, b * .8), (.4, b * 1.5), (1, b * .7)], .22, harm=.2, buzz=.4), t, 1))
    elif kind == 'warbler':
        q = b * rng.uniform(.9, 1.2)
        for i in range(int(rng.integers(10, 26))):
            L.append((syl([(0, q), (.5, q * (1.35 + .2 * np.sin(i))), (1, q * .95)], .045, harm=.08), t, rng.uniform(-4, 0)))
            t += rng.uniform(.055, .075)
    elif kind == 'dove':
        for d, g in ((.25, .96), (.62, 1.1), (.40, .98)):
            n = n_of(d)
            y = syl([(0, b * g * .93), (.3, b * g * 1.04), (1, b * g * .95)], d, harm=.10)
            L.append((y + .02 * bp(rng.standard_normal(n), 300, 1400) * np.hanning(n), t))
            t += d + .09
    return mix(*L)


@sound('birds', 'nature', 'Birdsong around you. Loops.', want=('Bird', 'Bird vocalization, bird call, bird song', 'Chirp, tweet'), space='forest', distance=1.0, mode='loop', lufs=-27,
       dur='loop length in seconds', density='0 one shy bird .. 1 dawn chorus', air='soft outdoor background 0..1')
def birds(rng, dur=16.0, density=0.45, air=0.3):
    n = n_of(dur)
    out = np.zeros((n, 2))
    for b in range(2 + int(6 * density)):
        kind = rng.choice(['tit', 'robin', 'sparrow', 'finch', 'warbler', 'dove'], p=[.2, .26, .18, .14, .14, .08])
        far, pan = rng.uniform(0, 1), rng.uniform(-.9, .9)
        song = [_bird(rng, kind) for _ in range(3)]
        t = rng.uniform(0, 3.5)
        while t < dur - .2:
            y = song[int(rng.integers(0, 3))]
            y = varispeed(y, rng.uniform(.97, 1.03))
            y = lp(y, 14000 - 9500 * far, 1)
            place(out, stereo(unit(y), pan) * gain(-4 - 20 * far + rng.uniform(-3, 0)), n_of(t))
            t += len(y) / SR + rng.uniform(.8, 5.5 - 2.5 * density)
    w = paint2(rng, n, lambda t, f: ridge(f, 380, 6, 5.5) + .25 * ridge(f, 3800, 5, 6), nfft=2048, shimmer=.35, rate=1.5, coherence=.2)
    return out + w / rms(w) * gain(-46 + 20 * air)


@sound('crickets', 'nature', 'Summer night: crickets near and far. Loops.', want=('Cricket', 'Insect'), space='open', distance=0.5, mode='loop', lufs=-28,
       dur='loop length in seconds', density='0 a lone cricket .. 1 a whole field', warmth='night temperature 0..1 (warmer = faster)')
def crickets(rng, dur=12.0, density=0.5, warmth=0.5):
    n = n_of(dur)
    out = np.zeros((n, 2))
    for b in range(1 + int(9 * density)):
        f = rng.uniform(4150, 4950)
        per = rng.uniform(.42, .75) / (.7 + .6 * warmth)
        pulses, gap = int(rng.integers(3, 6)), rng.uniform(.026, .036) / (.8 + .4 * warmth)
        far, pan = (0.1 if b == 0 else rng.uniform(.25, 1)), rng.uniform(-.95, .95)
        t = rng.uniform(0, per)
        quiet = wander(rng, n, .12, .3, 2)
        ch = []
        for _ in range(5):                                        # wing strokes: many file teeth plucking a resonant plate
            y = np.zeros(n_of(gap * pulses + .03))
            for p in range(pulses):
                m = n_of(gap * rng.uniform(.60, .72))
                e = np.sin(np.pi * np.arange(m) / m) ** .8 * np.linspace(.55, 1, m)
                fr = f * (1.012 - .03 * np.arange(m) / m) * (1 + .002 * wander(rng, m, 300))
                place(y, np.sin(np.cumsum(fr) / SR * TAU) * e * (1 + .25 * wander(rng, m, 900, span=2)), n_of(p * gap * rng.uniform(.99, 1.01)), .7 + .3 * p / pulses)
            ch.append(y + .10 * np.sin(2 * np.arcsin(np.clip(y, -1, 1))))
        while t < dur:
            if quiet[min(n - 1, n_of(t))] > -1.1:
                place(out, stereo(ch[int(rng.integers(0, 5))], pan) * gain(-3 - 24 * far + rng.normal(0, .7)), n_of(t))
            t += per * np.exp(rng.normal(0, .025))
    far_field = paint2(rng, n, lambda t, f: np.exp(-.5 * (np.log2(np.maximum(f, 1) / 4700) / .07) ** 2) + .35 * np.exp(-.5 * (np.log2(np.maximum(f, 1) / 7600) / .12) ** 2)
                       + .05 * ridge(f, 300, 6, 6), nfft=2048, shimmer=.35, rate=12, coherence=.1)
    return out + far_field / rms(far_field) * gain(-40 + 12 * density)
