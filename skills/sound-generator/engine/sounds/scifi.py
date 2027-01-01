"""Things that do not exist but must sound as if someone had recorded them: built from physical layers, not bare oscillators."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


@sound('laser', 'scifi', 'Energy weapon shot.', want=('Sound effect', 'Gunshot, gunfire', 'Whoosh, swoosh, swish', 'Arrow', 'Zing', 'Music', 'Boing', 'Explosion'), space='warehouse', distance=3.0, size='0 pistol .. 1 cannon', gritty='0 clean .. 1 dirty')
def laser(rng, size=0.4, gritty=0.5):
    # like hitting a long steel cable: highs arrive first, lows after. That dispersion is the classic blaster.
    k = 2.6 ** (.5 - size)
    d = .22 + .30 * size
    n = n_of(d + .25)
    t = t_of(n)
    L = []
    for v in range(4):
        q = (.0045 + .0075 * size) * rng.uniform(.8, 1.25)
        f = np.clip((q / np.maximum(t + .0012, 1e-4)) ** 1.15 * 5200 * k * rng.uniform(.9, 1.1), 55, 15000)
        y = np.sin(TAU * np.cumsum(f) / SR + rng.uniform(0, 6)) * np.exp(-t / (d * .24)) * np.minimum(1, t / .0008)
        L.append((y, rng.uniform(0, .006), -2 * v, rng.uniform(-.6, .6)))
    z = drive(mix(*L), 1.5 + 4 * gritty)
    blast = paint2(rng, n, lambda q, f: np.exp(-np.maximum(q, 0) / (.03 + .05 * size)) * (q > 0) * ridge(f, 2600 * k * np.exp(-np.maximum(q, 0) / .09) + 200, 6, 6), nfft=256, shimmer=.6, rate=60)
    return mix((_u(z), 0, 0), (_u(blast), 0, -6 + 4 * gritty), (drumhead(rng, 70 * k ** .6, .20, 1.3, .5, 8, .3), 0, -10 + 7 * size), (clack(rng, .006, 1200, 17000, 4, .5, None), 0, -6), (clack(rng, .010, 700, 9000, 4, -2, 900, .02), .06 + .05 * size, -19))


@sound('power_up', 'scifi', 'Energy building and locking in: charging, activating, starting a machine.', want=('Music', 'Sound effect', 'Whoosh, swoosh, swish', 'Vehicle', 'Synthesizer', 'Accelerating, revving, vroom', 'Jet engine', 'Aircraft'), space='garage', distance=1.6, dur='seconds', down='1 powers down instead', big='0 gadget .. 1 reactor')
def power_up(rng, dur=1.4, down=0, big=0.5):
    n = n_of(dur)
    u = t_of(n) / dur
    k = 3.0 ** (.5 - big)
    f = 62 * k * 2 ** (2.6 * u ** 1.25)
    e = np.minimum(1, u / .05) * (.25 + .75 * u ** .8) * np.clip((1 - u) / .03, 0, 1)
    coil = saw_choir(rng, f, n, 6, .006, .004, bright=.25 + .5 * u)
    whine = sum(a * np.sin(TAU * np.cumsum(f * q * np.exp(.002 * wander(rng, n, 8))) / SR) for q, a in ((11.02, .5), (17.9, .3), (29.3, .14)))
    air = paint2(rng, n, lambda q, fr: np.clip(q / dur, 0, 1) ** 1.3 * ridge(fr, 420 * k * 9 ** np.clip(q / dur, 0, 1), 6, 6), shimmer=.45, rate=16, coherence=.4)
    arc = crackle(rng, dur, lambda q: 220 * np.clip(q / dur, 0, 1) ** 2, 1800, 12000, .0001, .0008, 1.4)
    L = [(_u(drive(coil, 2.5) * e[:, None]), 0, -2), (stereo(_u(whine) * e), 0, -18), (_u(air), 0, -3), (_u(arc), 0, -15)]
    x = mix(*L, n=n)
    if down:
        return mix((reverse(_u(x)) * np.exp(-1.5 * u)[:, None], 0, 0), (clack(rng, .012, 500, 9000, 4, -2, 800, .03), 0, -6))
    lock = mix((clack(rng, .012, 600, 14000, 5, -.5, 900 * k, .03, .6), 0, 0), (strike(rng, body(rng, 'steel', 'plate', 320 * k, 70, 2.5, .5), .8, width=.5), 0, -4), (drumhead(rng, 75 * k, .3, .6, .5, 8), 0, -3))
    return mix((_u(x), 0, -1), (_u(lock), dur * .985, -1))


@sound('forcefield', 'scifi', 'Shield, portal or energy barrier humming in place. Loops.', want=('Hum', 'Music', 'Ambient music', 'Mains hum', 'Synthesizer', 'Throbbing', 'Buzz', 'Aircraft'), space='garage', distance=1.0, mode='loop', lufs=-24, dur='loop length in seconds', energy='0 calm .. 1 unstable', tone='base frequency in Hz')
def forcefield(rng, dur=6.0, energy=0.4, tone=58.0):
    n = n_of(dur)
    b = [saw_choir(rng, tone * q, n, 5, .010, .006, bright=.28 + .2 * energy) * (1 + .5 * wander(rng, n, rng.uniform(.6, 2.5)))[:, None] for q in (1, 1.5, 2.01, 3.02)]
    x = drive(_u(sum(b)), 1.5 + 2.5 * energy)
    m = mono(x)
    d = .0025 + .0019 * np.sin(TAU * .11 * t_of(n) + 2 * wander(rng, n, .2, .4, 2))
    x = .6 * x + .5 * stereo(read_at(m, np.arange(n) - d * SR))
    wash = paint2(rng, n, lambda t, f: ridge(f, 900, 5, 5.5), nfft=2048, shimmer=.7, rate=5, coherence=.25)
    arcs = crackle(rng, dur, 8 + 70 * energy, 1500, 12000, .0002, .0015, 1.2)[:n]
    return mix((_u(x), 0, 0), (_u(wash), 0, -12), (_u(arcs), 0, -17 + 11 * energy), n=n)


@sound('scanner', 'scifi', 'Scanning, analysing, hologram appearing: glassy movement with data in it.', want=('Sound effect', 'Music', 'Synthesizer', 'Whoosh, swoosh, swish', 'Ding', 'Chime', 'Beep, bleep', 'Sonar'), space='plate', distance=1.0, wet=-9.0, dur='seconds', sweeps='passes of the beam', data='chatter of little blips 0..1')
def scanner(rng, dur=1.6, sweeps=2, data=0.5):
    n = n_of(dur)
    u = t_of(n) / dur
    s = .5 - .5 * np.cos(TAU * u * sweeps)
    gl = Body(900 * np.sort(rng.uniform(1, 11, 46)), np.full(46, .09), rng.uniform(.3, 1, 46))
    beam = paint(rng, n, lambda t, f: np.exp(-.5 * (np.log2(np.maximum(f, 1) / (900 * 7 ** (.5 - .5 * np.cos(TAU * t / dur * sweeps)))) / .22) ** 2), nfft=1024, shimmer=.5, rate=25)
    y = ring(gl, _u(beam) * (.5 + .5 * s), n + n_of(.2), .8, rng)
    L = [(_u(y), 0, 0), (_u(stereo(beam)), 0, -11)]
    t = .02
    while t < dur * .95 and data:
        b = strike(rng, body(rng, 'glass', 'plate', float(rng.choice([1, 1.26, 1.5, 2, 2.5])) * 2100, 5, 14, .5), .8, rng.uniform(.3, 1), click=.3, width=.3, dur=.05)
        L.append((b, t, -17 + 9 * data, rng.uniform(-.8, .8)))
        t += rng.choice([.03, .045, .06, .06, .12, .18])
    return fade(mix(*L), .03, .2)


@sound('glitch', 'scifi', 'Digital failure: buffers repeating, bits crushed, signal tearing.', want=('Sound effect', 'Static', 'Noise', 'Effects unit', 'Music', 'Scratching (performance technique)', 'Mechanisms', 'Typing', 'Electronic music', 'Printer'), space='none', dur='seconds', chaos='0 a hiccup .. 1 total breakdown', body_='0 thin and bright .. 1 heavy')
def glitch(rng, dur=0.7, chaos=0.5, body_=0.4):
    n = n_of(dur)
    from .machines import static, electricity
    src = mix((_u(static(rng, .6, .8, .6)), 0, -2), (_u(saw_choir(rng, 98, n_of(.6), 5, .01, bright=.8)), 0, -6), (_u(electricity(rng, 'arc', .6, .9)), 0, -3), (clack(rng, .02, 500, 16000, 9, 0, 900, .02), .1, 2), (_u(wide_noise(rng, n_of(.6), -1)), 0, -12))
    out = np.zeros((n, 2))
    t = 0
    while t < n:
        seg = n_of(rng.choice([.008, .012, .018, .025, .04, .065, .09]) * (1.5 - chaos))
        a = int(rng.integers(0, len(src) - seg - 1))
        g = src[a:a + seg].copy()
        kind = rng.uniform()
        if kind < .35 + .25 * chaos:                                  # stuck buffer
            r = int(rng.integers(3, 12))
            m = max(24, seg // r)
            g = np.tile(g[:m] * np.hanning(m)[:, None] ** .15, (r, 1))[:seg]
        if kind > .55:                                                # sample-rate collapse
            h = int(rng.choice([4, 8, 14, 24]))
            g = np.repeat(g[::h], h, 0)[:len(g)]
            q = 2.0 ** rng.integers(2, 6)
            g = np.round(g * q) / q
        if rng.uniform() < .22:
            g = reverse(g)
        if rng.uniform() < .30 - .18 * chaos:
            g *= 0
        g = fade(g, .0006, .0008) * rng.uniform(.5, 1)
        if rng.uniform() < .4:
            g = g * np.array([rng.uniform(.2, 1), rng.uniform(.2, 1)])
        place(out, g, t)
        t += len(g)
    thump = mix(*[(thud(rng, .09, 60, 1400, .05, .01, -3), float(a), rng.uniform(-6, 0)) for a in rng.uniform(0, dur * .8, 2 + int(3 * chaos))], n=n)
    return mix((_u(out), 0, 0), (thump, 0, -14 + 14 * body_))


@sound('teleport', 'scifi', 'Appearing or vanishing in a fold of space.', want=('Whoosh, swoosh, swish', 'Sound effect', 'Music', 'Chime', 'Synthesizer', 'Explosion'), space='hall', distance=5.0, dur='seconds', arrive='1 arriving (ends in a hit) or 0 leaving')
def teleport(rng, dur=1.3, arrive=1):
    from .motion import suck, whoosh
    a = suck(rng, dur * .62, .55)
    gl = mix(*[(strike(rng, body(rng, 'crystal', 'goblet', f, 5, 5, .5), .7, rng.uniform(.3, 1), width=.9, dur=.5), rng.uniform(0, dur * .6), -8, rng.uniform(-.9, .9)) for f in rng.choice([1046, 1318, 1568, 2093, 2637, 3136], 14)])
    b = mix((drumhead(rng, 58, .6, .8, .4, tone=.4), 0, 0), (_u(whoosh(rng, dur * .5, .55, 'energy', .6, .5, .9, .12)), 0, -2), (thud(rng, .15, 120, 8000, .08, .015, -1.5), 0, -5), (_u(crackle(rng, .5, lambda t: 700 * np.exp(-t / .1), 2500, 14000, .0001, .0008, 1.4)), 0, -11))
    return mix((_u(a), 0, -2), (_u(gl), 0, -13), (_u(b), dur * .61, 0)) if arrive else mix((_u(b), 0, 0), (_u(gl), 0, -11), (reverse(_u(a)), .02, -5))


@sound('magic', 'scifi', 'Spells, sparkles, rewards and things that shimmer.', want=('Chime', 'Wind chime', 'Jingle, tinkle', 'Music', 'Glockenspiel', 'Ding', 'Jingle bell', 'Bell', 'Sound effect'), space='plate', distance=1.0, wet=-6.0,
       kind='sparkle, cast, heal, curse', dur='seconds', density='0 a few .. 1 a cascade')
def magic(rng, kind='sparkle', dur=1.6, density=0.5):
    n = n_of(dur)
    sc = {'sparkle': (1568, [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]), 'cast': (880, [0, 3, 7, 10, 12, 15, 19, 22, 24]), 'heal': (1046, [0, 4, 7, 11, 12, 16, 19, 23, 24]), 'curse': (311, [0, 1, 6, 7, 11, 13, 18, 19])}[kind]
    L = []
    for at in poisson(rng, lambda t: (9 + 34 * density) * np.exp(-.9 * np.asarray(t) / dur), dur * .85):
        st = sc[1]
        pos = np.clip((at / dur) * len(st) * 1.1 + rng.normal(0, 1.6), 0, len(st) - 1) if kind != 'curse' else np.clip(len(st) * (1 - at / dur) + rng.normal(0, 1.5), 0, len(st) - 1)
        f = sc[0] * 2 ** (st[int(pos)] / 12) * np.exp(rng.normal(0, .004))
        y = strike(rng, body(rng, 'steel' if rng.uniform() < .6 else 'crystal', 'tube', f, 4, 2.2 if kind != 'curse' else 1.0, .5), .72, rng.uniform(.2, 1) ** 1.3, click=.10, width=.7, dur=min(1.3, dur))
        L.append((y, at, 0, rng.uniform(-.9, .9)))
    tink = _u(mix(*L)) if L else np.zeros((n, 2))
    dust = cloud(rng, dur, lambda t: 900 * density * np.exp(-1.4 * t / dur), drop_grains(rng, 20, 5000, 15000, .0002, .0011, .9), 2.0)
    Z = [(tink, 0, 0), (_u(dust), 0, -21)]
    if kind in ('cast', 'curse'):
        from .motion import whoosh
        Z += [(_u(whoosh(rng, dur * .7, .5 if kind == 'cast' else .85, 'energy' if kind == 'cast' else 'deep', .6, .5, .7, .30)), 0, -3), (drumhead(rng, 66 if kind == 'cast' else 44, .5, .5, .35, tone=.5), dur * .20, -6)]
    if kind in ('heal', 'curse'):
        ch = saw_choir(rng, sc[0] / (4 if kind == 'heal' else 3), n, 10, .008, .005, bright=.45, vibrato=.004) + saw_choir(rng, sc[0] / (4 if kind == 'heal' else 3) * (1.5 if kind == 'heal' else 1.414), n, 8, .008, .005, bright=.45, vibrato=.004)
        vow = formant(ch, [(700, 110, 0), (1150, 130, -3), (2700, 220, -12)] if kind == 'heal' else [(350, 90, 0), (650, 120, -3), (2300, 260, -16)])
        Z.append((_u(vow) * (np.sin(np.pi * np.linspace(0, 1, n)) ** .8)[:, None], 0, -9))
    return mix(*Z)
