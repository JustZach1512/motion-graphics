"""Beds: places you can stand in. All of them loop."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _R(x):
    return x / (rms(x) + 1e-9)


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


PLACES = ('room', 'office', 'forest_day', 'forest_night', 'rainy_window', 'storm', 'seaside', 'city', 'cave', 'dungeon', 'spaceship', 'factory', 'underwater', 'desert', 'campfire', 'horror')


@sound('ambience', 'ambience', 'A whole place, layered: the bed plus the small things that happen in it.',
       want=('Inside, small room', 'White noise', 'Pink noise', 'Wind', 'Bird', 'Cricket', 'Rain', 'Thunderstorm', 'Ocean', 'Waves, surf', 'Traffic noise, roadway noise', 'Vehicle', 'Hum', 'Air conditioning', 'Mechanical fan', 'Fire', 'Ambient music', 'Scary music', 'Drip', 'Outside, rural or natural', 'Outside, urban or manmade', 'Mechanisms', 'Aircraft', 'Rumble', 'Water', 'Wind noise (microphone)', 'Noise', 'Gurgling', 'Environmental noise', 'Crackle', 'Music', 'Owl', 'Insect'),
       space='none', mode='loop', lufs=-28, dur='loop length in seconds', place=', '.join(PLACES), life='how much happens 0..1')
def ambience(rng, dur=20.0, place='forest_day', life=0.5):
    from . import nature as N, machines as M
    n = n_of(dur)
    L = []
    def add(x, db=0.0, sp=None, dist=1.0, pan=None, at=0.0):
        if sp:
            x = put_in(x, sp, dist)
        L.append((x, at, db, pan) if pan is not None else (x, at, db))
    def bed(c, lo, hi, db, sh=.15, rate=1.5, coh=.35):
        add(_R(paint2(rng, n, lambda t, f: ridge(f, c, lo, hi), nfft=2048, shimmer=sh, rate=rate, coherence=coh)), db)
    def sometimes(rate, make, db, sp='room', dist=3.0, spread=.9):
        for at in poisson(rng, rate * (.3 + 1.4 * life), dur * .96):
            add(_u(make()), db + rng.uniform(-8, 0), sp, dist, rng.uniform(-spread, spread), at)
    if place == 'room':
        bed(75, 5, 8.5, 0, .10, .8); bed(900, 5, 6.5, -24, .1, 1)
        add(stereo(np.sin(TAU * 100 * t_of(n)) + .4 * np.sin(TAU * 200 * t_of(n) + 1)), -27)
        sometimes(.05, lambda: settle(rng), -9)
    elif place == 'office':
        bed(130, 4, 8, 0, .08); bed(1500, 5, 6, -21)
        add(stereo(sum(a * np.sin(TAU * f * t_of(n) + p) for f, a, p in ((118, 1, 0), (236, .4, 1), (354, .2, 2)))), -23)
        from .interface import typing, click
        sometimes(.10, lambda: typing(rng, rng.uniform(1, 3), rng.uniform(70, 120)), -7, 'room', 4)
        sometimes(.10, lambda: click(rng), -14, 'room', 4)
    elif place == 'forest_day':
        add(_R(N.birds(rng, dur, .25 + .7 * life, .1)), 0, 'forest', 1.4); add(_R(N.wind(rng, dur, .18, .5, .1, .10)), -9)
    elif place == 'forest_night':
        add(_R(N.crickets(rng, dur, .3 + .6 * life, .45)), 0); add(_R(N.wind(rng, dur, .12, .4, .1, 0)), -10)
    elif place == 'rainy_window':
        add(_R(N.rain(rng, dur, .45, 'window', .6)), 0); add(_R(lp(N.rain(rng, dur, .6, 'ground', .1), 2200)), -3); bed(160, 4, 6, -12)
    elif place == 'storm':
        add(_R(N.rain(rng, dur, .85, 'ground', .5)), 0); add(_R(N.wind(rng, dur, .85, .7, .5, 0)), -4)
        for at in np.arange(rng.uniform(1, 4), dur, 11 - 6 * life):
            add(_u(N.thunder(rng, rng.uniform(.8, 3.5), 6, .7)), 13, None, 1, rng.uniform(-.5, .5), at)
    elif place == 'seaside':
        add(_R(N.waves(rng, dur, .45, 8, .25)), 0); add(_R(N.wind(rng, dur, .30, .4, .05, 0)), -10)
    elif place == 'city':
        bed(95, 4, 7.5, 0, .25, .8); bed(620, 4, 6, -11, .3, 1.2)
        def car():
            d = rng.uniform(4, 7)
            m = n_of(d)
            tyre = paint(rng, m, lambda t, f: ridge(f, 880, 5, 6) + .7 * ridge(f, 120, 6, 8), nfft=1024, shimmer=.3, rate=14)
            from ..dsp import flyby
            return fade(flyby(_u(tyre), m, rng.uniform(7, 15), rng.uniform(9, 15), d / 2, rng.choice([-1, 1]), .1), d * .35, d * .35)
        for at in poisson(rng, .16 + .30 * life, dur):
            add(_u(car()), 7 + rng.uniform(-10, 0), 'street', 1.5, None, max(0, at - 1))
    elif place == 'cave':
        bed(120, 4, 8, -3, .3, .6); add(_R(N.wind(rng, dur, .15, .5, .5, 0)), -6, 'cave', 6)
        sometimes(.65, lambda: stereo(N.droplet(rng, rng.uniform(1.5, 4))), 11, 'cave', 7)
    elif place == 'dungeon':
        bed(70, 5, 9, 0, .4, .5); add(_R(N.wind(rng, dur, .2, .7, .8, 0)), -5, 'cave', 9)
        sometimes(.30, lambda: stereo(N.droplet(rng, rng.uniform(2, 5))), 9, 'cave', 8)
        from .objects import keys
        sometimes(.05, lambda: keys(rng, .8, .3), 2, 'cave', 11); sometimes(.05, lambda: settle(rng), 4, 'cave', 11)
    elif place == 'spaceship':
        t = t_of(n)
        hum = sum(a * np.sin(TAU * f * t * 1.0 + .6 * wander(rng, n, .3) + p) for f, a, p in ((55, 1, 0), (110.3, .6, 1), (165.2, .28, 2), (221, .16, 3)))
        add(stereo(drive(hum * (1 + .12 * wander(rng, n, .8)), 1.2)), -4); bed(85, 5, 8.5, 0, .15, 1); bed(700, 5, 7, -19, .15, 2)
        from .scifi import scanner
        from .machines import servo
        sometimes(.06, lambda: scanner(rng, .7, 1, .8), -3, 'metal', 6); sometimes(.05, lambda: servo(rng, .9, .6), -3, 'metal', 6)
    elif place == 'factory':
        add(_R(M.engine(rng, dur, 620, 6, .5, 0)), -6, 'warehouse', 9); bed(240, 4, 6, 0, .25, 3)
        from .objects import clang, drop
        from .machines import steam
        sometimes(.40, lambda: clang(rng, rng.choice(['pipe', 'sheet', 'anvil']), rng.uniform(.3, .8), .5), 5, 'warehouse', 12); sometimes(.14, lambda: steam(rng, 1.1, .6), 1, 'warehouse', 9)
    elif place == 'underwater':
        bed(130, 5, 9, 0, .35, 1.0, .7); add(_R(lp(N.bubbling(rng, dur, .45, .15 + .3 * life), 1500, 2)), -5)
    elif place == 'desert':
        add(_R(N.wind(rng, dur, .5, .8, .45, 0)), 0)
        sand = cloud(rng, dur, 900, drop_grains(rng, 24, 3000, 12000, .0002, .001, 0), 2.8)
        add(_R(sand), -23)
    elif place == 'campfire':
        add(_R(N.fire(rng, dur, .35, .6)), 0); add(_R(N.crickets(rng, dur, .3 * life + .15, .4)), -13); add(_R(N.wind(rng, dur, .1, .4, .1, 0)), -14)
    elif place == 'horror':
        g = body(rng, 'steel', 'sheet', 62, 260, .7, .35)
        ex = paint(rng, n, lambda t, f: ridge(f, 240, 5, 7), nfft=2048, shimmer=1.0, rate=.5) * np.clip(wander(rng, n, .25, .5, 3) + .3, 0, 2)
        add(_R(ring(g, ex, n, .9, rng)), 0, 'church', 12); bed(48, 6, 10, -2, .5, .4)
        sometimes(.10, lambda: settle(rng), 2, 'church', 14)
    else:
        raise ValueError(f'place must be one of {PLACES}')
    return mix(*L, n=n)


def settle(rng):
    """A house or a hull settling: one dull knock somewhere."""
    from .objects import _hit
    return _hit(rng, 'wood', .6, rng.uniform(.6, .95))


@sound('drone', 'ambience', 'Dark, evolving tone bed for tension, menus and title screens. Loops.', want=('Music', 'Ambient music', 'Scary music', 'Gong', 'Singing bowl', 'Soundtrack music'), space='cinema', distance=8.0, mode='loop', lufs=-24, dur='loop length in seconds', root='Hz of the lowest note', mood='dark, warm, cold', motion='0 still .. 1 restless')
def drone(rng, dur=16.0, root=55.0, mood='dark', motion=0.4):
    n = n_of(dur)
    iv = {'dark': (1, 1.498, 2, 2.378, 3.0), 'warm': (1, 1.5, 2, 2.52, 3, 3.78), 'cold': (1, 1.5, 2.245, 3, 4.49)}[mood]
    L = []
    for i, q in enumerate(iv):
        g = np.clip(.65 + (.25 + .5 * motion) * wander(rng, n, .10 + .10 * i, .5, 3), .04, 2)
        b = np.clip(.26 + .09 * i + .22 * motion * wander(rng, n, .15, .5, 3), .12, .8)
        L.append((saw_choir(rng, root * q, n, 6, .006, .005, bright=b) * g[:, None], 0, -2.5 * i))
    bowl = ring(body(rng, 'brass', 'bowl', root * 4, 6, .6, .5), paint(rng, n, lambda t, f: ridge(f, 500, 4, 6), nfft=2048, shimmer=.8, rate=.8), n, .9, rng)
    air = paint2(rng, n, lambda t, f: ridge(f, {'dark': 260, 'warm': 420, 'cold': 1500}[mood], 4, 6), nfft=2048, shimmer=.45, rate=.7, coherence=.15)
    return mix((_R(mix(*L)), 0, 0), (_R(bowl), 0, -12), (_R(air), 0, -14), n=n)
