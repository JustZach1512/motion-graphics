"""Footsteps on any ground."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


GROUNDS = ('wood', 'stone', 'tile', 'metal', 'gravel', 'dirt', 'grass', 'leaves', 'snow', 'mud', 'water', 'carpet')
SHOES = {'sneaker': (.30, .55, -7), 'boot': (.52, 1.15, 0), 'heel': (.85, .35, -3), 'barefoot': (.14, .50, -12)}


def one_step(rng, ground='wood', shoe='boot', weight=.5, run=0.0, foot=0):
    """A single footfall: heel lands, the sole rolls, the toe pushes off. Loose ground is heard all the way through."""
    hard, heavy, heel = SHOES[shoe]
    roll = (.13 + .05 * weight) * (1 - .45 * run) * rng.uniform(.88, 1.12)
    v = rng.uniform(.82, 1.0)
    load = lambda t: np.exp(-((t - .030) / .026) ** 2) + .70 * np.exp(-((t - roll) / .042) ** 2) + .32 * ((t > .01) & (t < roll))
    L = []
    low = 62 + 50 * (1 - weight)
    def heel_hit(mat, shape, f0, nm, damp, br, lev, click=.25):
        b = body(rng, mat, shape, f0 * np.exp(rng.normal(0, .05)), nm, damp, br, .02)
        return [(strike(rng, b, hard * .8 + .1, v, click=click, width=.35), 0, lev), (strike(rng, b, hard * .6, v * .6, click=click * .6, width=.35), roll, lev - 5)]
    body_thud = lambda lo, hi, t, lev: (thud(rng, .16, lo, hi, t, .012, -3.4, .15), 0, lev + 5 * (heavy - .5))
    sole = lambda c, lev: (_u(paint2(rng, n_of(roll + .12), lambda t, f: load(t) * ridge(f, c, 6, 6.5), nfft=256, shimmer=.7, rate=60, coherence=.6)), 0, lev)
    tap = (clack(rng, .004 + .004 * heavy, 500 + 900 * hard, 3500 + 9000 * hard, 3, -3 + 2 * hard, None, width=.25), 0, -10 + 9 * hard)
    if ground == 'wood':
        L += heel_hit('wood', 'plate', 82, 120, 2.6, .42, 0) + [body_thud(low * .9, 520, .10, -3), tap, sole(900, -19)]
    elif ground in ('stone', 'tile'):
        L += heel_hit('stone' if ground == 'stone' else 'ceramic', 'block', 330 if ground == 'stone' else 620, 70, 2.4 if ground == 'stone' else 6, .5, -5, .7) \
            + [body_thud(low * 1.3, 900, .055, 0), (tap[0], 0, tap[2] + 5), sole(2100, -15),
               (_u(crackle(rng, roll + .08, lambda t: 190 * load(t), 1800, 9000, .0002, .001, 1.8)), 0, -19)]
    elif ground == 'metal':
        L += heel_hit('tin', 'plate', 120, 220, 3.4, .5, -3, .8) + [body_thud(low * 1.2, 700, .06, -7), (tap[0], 0, tap[2] + 4), sole(1800, -20)]
    elif ground == 'carpet':
        L += [body_thud(low, 420, .07, 0), sole(520, -9)]
    elif ground in ('gravel', 'snow', 'leaves', 'dirt', 'grass', 'mud'):
        d = roll + .16
        P = {'gravel': (1500, 550, 5200, .0005, .0034, 1.5, -6), 'dirt': (480, 400, 5000, .0004, .0026, 1.5, -2), 
             'leaves': (900, 1100, 9500, .0003, .0030, 1.3, -11), 'grass': (480, 900, 7500, .0003, .0022, 1.7, -6), 'mud': (160, 300, 2600, .0008, .004, 1.6, 0), 'snow': (1500, 500, 5200, .0004, .0024, 2.0, -6)}[ground]
        g = crackle(rng, d, lambda t: P[0] * load(t), P[1], P[2], P[3], P[4], P[5], burst=.35, width=.5)
        soft = {'dirt': .010, 'mud': .018}.get(ground, .030)
        up = lambda x: x * np.minimum(1, t_of(len(x)) / soft)[:, None] ** 1.3
        th = body_thud(low, 480, .075, P[6] - 5)
        L += [(up(_u(g)), 0, 0), (up(th[0]), .004, th[2])]
        if ground == 'gravel':                                       # stones knock against each other
            st = [strike(rng, body(rng, 'stone', 'block', rng.uniform(1100, 3400), 7, 1.4, .5), .82, width=0, dur=.03) for _ in range(14)]
            L.append((_u(cloud(rng, d, lambda t: 260 * load(t), st, 1.6, width=.5)), 0, -3))
        if ground == 'snow':                                         # crystals shear in a dry squeaky crunch
            n = n_of(d)
            tt = t_of(n)
            sq = stick_slip(rng, d, 260 + 320 * np.clip(tt / roll, 0, 1), .22, .7, .2) * load(tt)
            L += [(_u(formant(sq, [(780, 300, 0), (1500, 500, -3), (2900, 900, -7)])), .006, -6), sole(1300, -8)]
        if ground in ('leaves', 'grass'):
            L.append((_u(paint2(rng, n_of(d), lambda t, f: load(t) * ridge(f, 3600 if ground == 'leaves' else 2700, 6, 6.5), nfft=256, shimmer=.9, rate=70, coherence=.35)), 0, -5))
        if ground == 'mud':
            sq = bubbles(rng, d, lambda t: 260 * load(t - .03), 2, 9, 1.6, .25)
            L += [(_u(sq), 0, -3), (_u(paint2(rng, n_of(d), lambda t, f: load(t) * ridge(f, 620, 7, 7), nfft=512, shimmer=.9, rate=45)), 0, -1)]
    elif ground == 'water':
        from .nature import splash
        L += [(_u(splash(rng, .22 + .2 * weight, .25, .6, .35)), 0, 0), (_u(splash(rng, .12, .1, .7, .25)), roll + .03, -8), body_thud(low, 380, .05, -13)]
    return mix(*L)


@sound('footsteps', 'steps', 'Walking or running: every step is different, left and right feet too.', want=('Walk, footsteps', 'Run', 'Crunch', 'Shuffle', 'Clip-clop', 'Tap', 'Knock', 'Splash, splatter', 'Slosh', 'Squish', 'Rustle'),
       space='room', distance=0.25, floor=-52.0,
       ground=', '.join(GROUNDS), steps='how many', pace='seconds between steps (walk 0.55, run 0.30)', shoe=', '.join(SHOES), weight='0 light .. 1 heavy')
def footsteps(rng, ground='wood', steps=6, pace=0.55, shoe='boot', weight=0.5):
    if ground not in GROUNDS:
        raise ValueError(f'ground must be one of {GROUNDS}')
    run = float(np.clip((.5 - pace) / .22, 0, 1))
    L, t = [], 0.0
    for i in range(int(steps)):
        x = one_step(rng, ground, shoe, weight, run, i % 2)
        L.append((_u(x), t, rng.uniform(-2.8, 0) - (.8 if i % 2 else 0), .16 * (1 if i % 2 else -1)))
        if weight > .3 and ground not in ('water',) and rng.uniform() < .7:      # clothes move with every step
            from .objects import cloth
            L.append((_u(cloth(rng, pace * .7, .6, .4)), max(0, t - pace * .2), -31 + 5 * weight))
        t += pace * np.exp(rng.normal(0, .035)) * (1.02 if i % 2 else .98)
    return mix(*L)
