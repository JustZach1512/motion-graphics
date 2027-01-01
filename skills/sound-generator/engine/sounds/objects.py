"""Things you can hold, hit, open, tear and break."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


SOLID = ('wood', 'hardwood', 'metal', 'glass', 'ceramic', 'plastic', 'stone', 'cardboard')
_KIT = {  # material, shape, lowest mode, modes, damping, brightness, hardness, click
    'wood': ('hardwood', 'shell', 105, 80, 2.6, .45, .60, .30), 'hardwood': ('hardwood', 'shell', 165, 80, 2.6, .46, .62, .30),
    'metal': ('tin', 'plate', 210, 260, 2.6, .68, .88, .8), 'glass': ('glass', 'plate', 560, 46, 4.0, .58, .80, .5),
    'ceramic': ('ceramic', 'bowl', 980, 12, 2.2, .50, .72, .35), 'plastic': ('plastic', 'shell', 300, 60, 1.6, .48, .60, .30),
    'stone': ('stone', 'block', 520, 90, 1.4, .50, .78, .60), 'cardboard': ('cardboard', 'shell', 120, 70, 1.0, .42, .42, .15),
}


def _hit(rng, what, force=1.0, size=.5, **kw):
    m, sh, f0, nm, dm, br, hd, ck = _KIT[what]
    f0 = f0 * 4.0 ** (.5 - size) * np.exp(rng.normal(0, .015))
    if what == 'metal':
        f = np.sort(rng.uniform(f0 * 1.6, 11000, 16))
        b = Body(f, .22 * (2400 / f) ** .5 * np.exp(rng.normal(0, .5, 16)), np.abs(rng.normal(.6, .6, 16)) * np.minimum(1, (f / 2200) ** .9))
        return strike(rng, b, hd * (.9 + .1 * force), force, click=ck, width=.4, **kw)
    return strike(rng, body(rng, m, sh, f0, nm, dm, br), hd * (.9 + .1 * force), force, click=ck, width=.4, **kw)


@sound('knock', 'objects', 'Knuckles or an object on a surface: doors, desks, walls.', want=('Knock', 'Door', 'Tap', 'Wood', 'Wood block', 'Thump, thud'), space='room', distance=0.4, floor=-54.0,
       on=', '.join(SOLID), times='how many knocks', every='seconds between them', size='0 small thing .. 1 big panel')
def knock(rng, on='wood', times=3, every=0.17, size=0.5):
    L, t = [], 0.0
    for i in range(int(times)):
        f = rng.uniform(.75, 1.0)
        L.append((_hit(rng, on, f, size), t, 0))
        if on not in ('wood', 'hardwood', 'cardboard'):
            L.append((thud(rng, .09, 130 * 2.2 ** (.5 - size), 1500, .055, .014, -2.8, .15), t, -8))
        t += every * np.exp(rng.normal(0, .07))
    return mix(*L)


@sound('drop', 'objects', 'Something falls, bounces and settles.', want=('Thump, thud', 'Bouncing', 'Breaking', 'Clatter', 'Clang', 'Knock', 'Coin (dropping)', 'Chink, clink', 'Glass', 'Wood', 'Cutlery, silverware'), space='room', distance=0.45, floor=-54.0,
       what=', '.join(SOLID), size='0 small .. 1 big', bounces='how many', bounce='0 dead .. 1 lively')
def drop(rng, what='metal', size=0.4, bounces=5, bounce=0.5):
    L, t, v = [], 0.0, 1.0
    gap = .10 + .28 * bounce
    for i in range(int(bounces) + 1):
        L.append((_hit(rng, what, v, size * rng.uniform(.9, 1.1)), t, 0, rng.uniform(-.25, .25) + .05 * i))
        L += [(thud(rng, .10, 90, 1400, .06, .012, -3.2), t, -10 + 8 * size + 20 * np.log10(v)), (clack(rng, .009, 700, 14000, 5, -1, None), t, -3 + 20 * np.log10(v))]
        t += gap * v
        v *= (.50 + .26 * bounce) * rng.uniform(.85, 1.1)
    return mix(*L)


@sound('clang', 'objects', 'Metal struck hard: pipes, anvils, tools, sheets.', want=('Clang', 'Ding', 'Hammer', 'Cowbell', 'Bell', 'Chink, clink', 'Gong'), space='studio', distance=0.9,
       kind='pipe, anvil, sheet, pan, chain_link', size='0 small, high .. 1 big, low', ring_out='0 damped .. 1 rings freely')
def clang(rng, kind='pipe', size=0.5, ring_out=0.6):
    k = 3.2 ** (.5 - size)
    dm = 5.0 * .12 ** ring_out
    b, h = {'pipe': (lambda: body(rng, 'steel', 'tube', 430 * k, 18, dm, .55, .01), .85), 'anvil': (lambda: body(rng, 'steel', 'block', 1250 * k, 40, dm * .8, .55), .95),
            'sheet': (lambda: body(rng, 'tin', 'sheet', 95 * k, 300, dm, .62), .75), 'pan': (lambda: body(rng, 'aluminium', 'shell', 360 * k, 50, dm, .5), .8),
            'chain_link': (lambda: body(rng, 'iron', 'block', 2100 * k, 22, dm * 1.5, .6), .9)}[kind]
    return mix((strike(rng, b(), h, click=.45, width=.6, bounces=int(rng.integers(0, 2)), gap=.05), 0, 0), (clack(rng, .005, 1200, 16000, 3, 0, None), 0, -10), (thud(rng, .08, 120 * k, 1200, .05, .01, -3), 0, -15))


@sound('clink', 'objects', 'Glasses, cups and bottles touching.', want=('Chink, clink', 'Glass', 'Ding', 'Dishes, pots, and pans'), space='room', distance=0.35,
       what='glass, crystal, ceramic', size='0 small .. 1 big', times='how many touches')
def clink(rng, what='glass', size=0.45, times=1):
    L, t = [], 0.0
    for _ in range(int(times)):
        for j in range(2):                                          # two objects meet: both sing
            f = 1500 * 2.2 ** (.5 - size) * rng.uniform(.8, 1.35)
            b = body(rng, what, 'goblet', f, 7, {'glass': 1.7, 'crystal': 3.2, 'ceramic': 1.8}[what], .62, .02) + body(rng, what, 'plate', f * 1.3, 24, 5, .66, .03).scaled(level=.6)
            L.append((strike(rng, b, .8, rng.uniform(.7, 1), click=.4, width=.5, bounces=int(rng.integers(0, 2)), gap=.018), t + .0004 * j, -3 * j, rng.uniform(-.3, .3)))
        t += rng.uniform(.25, .6)
    return mix(*L)


@sound('glass_break', 'objects', 'Glass shattering and its pieces raining down.', want=('Shatter', 'Glass', 'Breaking', 'Smash, crash', 'Chink, clink'), space='room', distance=0.6,
       size='0 a small glass .. 0.5 a bottle .. 1 a shop window', scatter='how long pieces keep falling 0..1')
def glass_break(rng, size=0.5, scatter=0.5):
    dur = .7 + 1.3 * scatter + .5 * size
    L = [(thud(rng, .12, 260 * .5 ** size, 9000, .05, .02, -.8, .4), 0, -3), (clack(rng, .022, 1400, 18000, 9, 1.0, 3200, .02, .35, .6), 0, 0)]
    # the crack races through the pane
    L.append((crackle(rng, .16 + .2 * size, lambda t: 900 * np.exp(-t / .06), 1800, 14000, .0003, .0016, 1.5), .002, -5))
    big = body(rng, 'glass', 'plate', 480 * .5 ** size, 60, 7, .6)
    L.append((strike(rng, big, .8, click=.5, width=.7), 0, -7))
    # shards: each falls, rings and bounces
    shard = [strike(rng, body(rng, 'glass', 'plate', rng.uniform(1900, 7200) * .75 ** size, int(rng.integers(6, 14)), rng.uniform(1.6, 5), .62, .02), rng.uniform(.8, .95), 1.0, click=.5, width=.5) for _ in range(34)]
    rate = lambda t: (110 + 130 * size) * np.exp(-((t - .12) / (.16 + .12 * size)) ** 2) + (34 + 40 * size) * np.exp(-t / (.25 + .55 * scatter))
    for at in poisson(rng, rate, dur):
        y = shard[int(rng.integers(0, len(shard)))]
        y = varispeed(y, rng.uniform(.8, 1.3))
        v = rng.uniform(.06, 1) ** 1.8 * (1.0 if at < .4 else .55)
        p = rng.uniform(-.85, .85)
        L.append((y, at, 20 * np.log10(v) - 7, p))
        if rng.uniform() < .35:
            L.append((y, at + rng.uniform(.03, .11), 20 * np.log10(v) - 15, np.clip(p + rng.uniform(-.2, .2), -1, 1)))
    dust = cloud(rng, dur, lambda t: 1500 * np.exp(-t / .22), drop_grains(rng, 24, 4000, 15000, .0002, .0009, .5), 1.8)
    L.append((_u(dust), .01, -15))
    return mix(*L)


@sound('wood_crack', 'objects', 'Wood snapping: branches, planks, crates.', want=('Crack', 'Breaking', 'Splinter', 'Crushing', 'Wood', 'Crunch'), space='studio', distance=1.0,
       size='0 twig .. 1 beam', splinters='0 clean snap .. 1 long tearing')
def wood_crack(rng, size=0.45, splinters=0.5):
    d = .05 + .55 * splinters
    k = .4 ** size
    pre = crackle(rng, d, lambda t: 60 + 420 * (t / d) ** 2, 900 * k ** .5, 9000, .0003, .0022, 1.5)
    b = body(rng, 'wood', 'bar', 420 * k, 26, 1.8, .6, .03) + body(rng, 'wood', 'block', 700 * k, 60, 2.2, .6, .05).scaled(level=.8)
    snap = mix((strike(rng, b, .85, click=1.0, bounces=2, gap=.006), 0, 0), (clack(rng, .014, 700 * k, 15000, 7, -.5, 1400 * k, .008, .4), 0, 1), (thud(rng, .12, 130 * k, 2500, .07, .014, -2.5), 0, -4 + 5 * size))
    post = crackle(rng, .35, lambda t: 320 * splinters * np.exp(-t / .07) + 1, 1200 * k ** .5, 9000, .0003, .0025, 1.6)
    return mix((_u(pre) * np.linspace(.2, 1, len(pre))[:, None], 0, -11), (_u(snap), d, 0), (_u(post), d + .004, -9))


@sound('coins', 'objects', 'Coins dropped, tossed or counted.', want=('Coin (dropping)', 'Chink, clink', 'Glass', 'Jingle, tinkle', 'Cutlery, silverware', 'Keys jangling'), space='desk', distance=0.28, floor=-58.0,
       count='how many coins', spin='1 lets the last one spin and settle')
def coins(rng, count=4, spin=1):
    L, t = [], 0.0
    for c in range(int(count)):
        f = rng.uniform(2600, 4300)
        def one(v, f=f):
            b = body(rng, 'brass', 'plate', f * .8, 34, 5.5 + 3 * (1 - v), .74, .03)
            return mix((strike(rng, b, .93, v, click=.5, width=.35), 0, 0), (clack(rng, .0025, 2500, 17000, 3, 1, None), 0, -5 + 20 * np.log10(v)))
        a, v, g = t, 1.0, rng.uniform(.09, .15)
        for _ in range(int(rng.integers(3, 6))):
            L.append((one(v), a, rng.uniform(-3, 0), rng.uniform(-.4, .4)))
            a += g * v
            v *= rng.uniform(.5, .72)
        if spin and c == count - 1:                                 # rattles faster and faster until it lies flat
            g, v = .075, .34
            while g > .006:
                L.append((one(v), a, -3, .1))
                a += g
                g *= .87
                v *= .955
        t += rng.uniform(.04, .30)
    return mix(*L)


@sound('keys', 'objects', 'A bunch of keys shaken, picked up or dropped.', want=('Keys jangling', 'Jingle, tinkle', 'Coin (dropping)', 'Chink, clink', 'Cutlery, silverware'), space='desk', distance=0.28, floor=-58.0, dur='seconds', energy='0 gentle .. 1 shaken')
def keys(rng, dur=1.1, energy=0.5):
    ks = [body(rng, rng.choice(['brass', 'steel']), 'plate', rng.uniform(1500, 3600), 46, rng.uniform(9, 17), .76, .04) for _ in range(7)]
    beat = np.sort(rng.uniform(0, dur * .9, int(2 + 7 * energy)))
    rate = lambda t: 16 + (150 + 150 * energy) * np.max([np.exp(-((t - b) / .045) ** 2) * (t > b - .04) for b in beat], 0) * np.exp(-.6 * np.asarray(t) / dur)
    L = []
    for at in poisson(rng, rate, dur):
        v = rng.uniform(.15, 1) ** 1.5
        L.append((mix((strike(rng, ks[int(rng.integers(0, 7))], rng.uniform(.88, .97), v, click=.6, width=.4), 0, 0), (clack(rng, .002, 2200, 17000, 2, 1, None), 0, -5 + 20 * np.log10(v))), at, 0, rng.uniform(-.4, .4)))
    return mix(*L) if L else strike(rng, ks[0], .9)


@sound('paper', 'objects', 'Paper: a page turned, a sheet crumpled, torn or slid.', want=('Crumpling, crinkling', 'Tearing', 'Rustle', 'Shuffling cards', 'Scrape', 'Crackle', 'Whoosh, swoosh, swish'), space='desk', distance=0.35, floor=-60.0,
       action='page, crumple, tear, slide', dur='seconds', stiff='0 tissue .. 1 card')
def paper(rng, action='page', dur=0.8, stiff=0.45):
    n = n_of(dur)
    lo, hi = 700 + 500 * (1 - stiff), 9500 - 2500 * stiff
    sheet = Body(*(lambda f: (f, .010 * (1200 / f) ** .4 * (1 + stiff), np.abs(rng.normal(.8, .4, len(f)))))(np.geomspace(500, 9000, 40) * np.exp(rng.normal(0, .03, 40))))
    def skin(x, w=.55):
        y = np.stack([ring(sheet, x[:, c], len(x), 0) for c in (0, 1)], 1)
        return _u(x) * (1 - w) + _u(y) * w
    if action == 'crumple':
        push = np.sort(rng.uniform(.02, .92, int(3 + dur * 3))) * dur
        r = lambda t: 50 + 1000 * np.max([np.exp(-np.abs(t - p) / .07) * q for p, q in zip(push, rng.uniform(.3, 1, len(push)))], 0) * np.minimum(1, (dur - t) / .15)
        x = crackle(rng, dur, r, lo, hi, .0002, .0018, 1.25, burst=.5)
        hush = paint2(rng, len(x), lambda t, f: np.interp(t, np.linspace(0, dur, 200), r(np.linspace(0, dur, 200)) / 1000) * ridge(f, 3200, 5, 6), nfft=512, shimmer=.8, rate=40, coherence=.3)
        return mix((skin(x), 0, 0), (_u(hush), 0, -15))
    if action == 'tear':
        v = lambda t: np.clip(t / .05, 0, 1) * np.clip((dur - t) / .05, 0, 1) * (.65 + .35 * np.sin(7 * t / dur) ** 2)
        x = crackle(rng, dur, lambda t: 2600 * v(t), lo * 1.3, hi, .00015, .0008, 2.2, burst=.2)
        rip = paint2(rng, len(x), lambda t, f: v(t) * ridge(f, 1700 + 2600 * np.clip(t / dur, 0, 1), 7, 6), nfft=512, shimmer=.7, rate=55, coherence=.5)
        return mix((skin(x, .4), 0, 0), (_u(rip), 0, -4))
    if action == 'slide':
        v = lambda t: np.sin(np.pi * np.clip(t / dur, 0, 1)) ** .8
        x = paint2(rng, n, lambda t, f: v(t) * ridge(f, 2200 * (1 + .5 * v(t)), 6, 6.5), nfft=512, shimmer=.55, rate=45, coherence=.4)
        return mix((_u(x), 0, 0), (_u(crackle(rng, dur, lambda t: 260 * v(t), 1500, 8000, .0002, .001, 2)), 0, -16))
    # page: it lifts with a rub, flies with a swish, flaps, and lands
    t1, t2 = dur * .42, dur * .72
    rub = paint2(rng, n, lambda t, f: np.exp(-((t - t1 * .45) / (t1 * .36)) ** 2) * ridge(f, 2600, 6, 6.5), nfft=512, shimmer=.6, rate=50, coherence=.4)
    fly = paint2(rng, n, lambda t, f: np.exp(-((t - (t1 + t2) / 2) / (dur * .13)) ** 2) * ridge(f, 1500 - 400 * stiff, 6, 5.5), nfft=512, shimmer=.45, rate=30, coherence=.5)
    fl = crackle(rng, dur, lambda t: 210 * np.exp(-((t - t1) / (dur * .16)) ** 2) + 12, 900, 7500, .0003, .0022, 1.5, burst=.4)
    land = mix((thud(rng, .07, 210, 4200, .035, .012, -2.2, .3), 0, 0), (clack(rng, .018, 900, 9000, 5, -2, None), .004, -6))
    return mix((_u(rub), 0, -4), (_u(fly), 0, 0), (skin(fl), 0, -13), (_u(land), t2, -8))


# a building block only: on its own it did not pass the listening test
def cloth(rng, dur=0.7, weight=0.5, energy=0.5):
    n = n_of(dur)
    mv = np.sort(rng.uniform(.12, .88, 1 + int(rng.integers(1, 3) + 2 * energy))) * dur
    am = rng.uniform(.45, 1, len(mv))
    wd = rng.uniform(.07, .16, len(mv)) * (1.5 - .8 * energy)
    v = lambda t: sum(a * np.exp(-((t - m) / w) ** 2) for a, m, w in zip(am, mv, wd))
    c = 1500 * .36 ** weight
    x = paint2(rng, n, lambda t, f: v(t) * ridge(f, c * (1 + .35 * v(t)), 5, 6.5), nfft=512, shimmer=.45, rate=26, coherence=.4)
    fib = cloud(rng, dur, lambda t: 2600 * v(t), drop_grains(rng, 24, c * .8, 9000, .0003, .0016, 0), 2.2)
    low = [(thud(rng, .09, 75, 600, .06, .015, -4), m, -13 + 7 * weight + 20 * np.log10(a)) for a, m in zip(am, mv)]
    return mix((_u(x), 0, 0), (_u(fib), 0, -20), *[(a, b, c - 9) for a, b, c in low])


@sound('door', 'objects', 'Doors: open, close or slam.', want=('Door', 'Slam', 'Knock', 'Cupboard open or close', 'Thunk', 'Thump, thud', 'Wood', 'Sliding door'), space='room', distance=0.5, floor=-56.0,
       action='open, close, slam', made_of='wood, metal', size='0 cupboard .. 1 gate', dur='seconds of movement')
def door(rng, action='close', made_of='wood', size=0.5, dur=0.9):
    k = 3.0 ** (.5 - size)
    wood = made_of == 'wood'
    panel = body(rng, 'wood' if wood else 'steel', 'plate', (62 if wood else 88) * k, 130, 2.6 if wood else 3.0, .42 if wood else .5)
    def latch(v=1.0):
        return mix((clack(rng, .008, 900, 15000, 4, -.5, 1700, .012, .6), 0, 0), (clack(rng, .006, 700, 12000, 3, -1, 1300, .012, .6), rng.uniform(.018, .04), -3),
                   (strike(rng, body(rng, 'brass', 'plate', 900 * k ** .4, 26, 12, .5), .8, width=.3), .001, -9)) * v
    def shut(v):
        return mix((strike(rng, panel, .42 + .15 * v, v, click=.25, bounces=int(rng.integers(1, 3)), gap=.028), 0, 0), (thud(rng, .22, 62 * k, 1500, .13, .018, -3.2, .3), 0, 0), (clack(rng, .016, 350, 9000, 6, -3, 700, .012, .4), 0, -8 + 4 * v))
    L = []
    if action == 'open':
        air = paint2(rng, n_of(dur), lambda t, f: np.sin(np.pi * np.clip(t / dur, 0, 1)) * ridge(f, 380, 6, 7), shimmer=.5)
        return mix((latch(), 0, 0), (_u(shut(.35)), .05, -13), (_u(air), .05, -25), (clack(rng, .008, 500, 7000, 3, -2, 900, .012), .05 + dur * .9, -20))
    v = {'close': .55, 'slam': 1.0}[action]
    sw = paint2(rng, n_of(.30), lambda t, f: np.clip(t / .30, 0, 1) ** 2 * ridge(f, 330 + 500 * v, 6, 6.5), nfft=1024, shimmer=.45)
    L = [(_u(sw), 0, -26 + 8 * v), (_u(shut(v)), .30, 0), (clack(rng, .007, 1100, 15000, 4, -.5, 1900, .010, .5), .286, -9), (latch(), .33 + .10 * (1 - v), -7), (clack(rng, .006, 900, 14000, 3, -1, 1500, .010, .5), .33 + rng.uniform(.10, .20), -12)]
    if action == 'slam':
        L.append((strike(rng, body(rng, 'wood', 'plate', 140 * k, 80, 3, .5), .5, bounces=4, gap=.05), .33, -15))
    return mix(*L)


@sound('sword', 'objects', 'Blades: drawn, swung, or clashing.', want=('Clang', 'Chink, clink', 'Whoosh, swoosh, swish', 'Ding', 'Scrape', 'Zing', 'Shatter', 'Glass', 'Sound effect', 'Cutlery, silverware'), space='studio', distance=1.0,
       action='clash, draw, swing', size='0 dagger .. 1 greatsword', ring_out='0 dull .. 1 singing steel')
def sword(rng, action='clash', size=0.5, ring_out=0.6):
    k = 2.2 ** (.5 - size)
    def steel(scale):                # a few unrelated short modes. A hundred of them would be a cymbal
        f = np.sort(rng.uniform(900 * k, 13000, 14))
        return Body(f, .30 * scale * (3000 / f) ** .5 * np.exp(rng.normal(0, .5, 14)), np.abs(rng.normal(.6, .6, 14)) * np.minimum(1, (f / 3600) ** 1.2))
    dm = .35 * 5.5 ** ring_out / 1.0
    if action == 'swing':
        from .motion import whoosh
        return whoosh(rng, .42 + .25 * size, .28 + .4 * size, 'blade', .6, .15 + .3 * size, .5, .45)
    if action == 'draw':
        d = .32 + .25 * size
        n = n_of(d)
        u = np.linspace(0, 1, n)
        sc = paint(rng, n, lambda t, f: np.clip(t / d, 0, 1) ** .8 * ridge(f, 2600 * 2.0 ** np.clip(t / d, 0, 1) * k ** .5, 6, 6), nfft=256, shimmer=.7, rate=70)
        grit_ = stick_slip(rng, d, 420 + 900 * u, .25, .95, .2) * u
        y = ring(steel(dm), _u(sc) * .5 + grit_ * .8, n + n_of(1.0), .5, rng)
        return mix((_u(y), 0, -2), (_u(stereo(sc)), 0, 0), (strike(rng, steel(dm * 2.2), .95, click=.3, width=.5), d * .98, -5))
    L = []
    for j in range(2):
        L.append((strike(rng, steel(dm), .97, rng.uniform(.8, 1), click=.7, width=.6, bounces=int(rng.integers(1, 4)), gap=.014), .0006 * j, -2 * j, rng.uniform(-.35, .35)))
    L += [(clack(rng, .016, 1500, 18000, 8, 1.0, 3400, .016, .45, .5), 0, -8), (thud(rng, .07, 240 * k, 5000, .04, .010, -1.5), 0, -14)]
    if rng.uniform() < .6:                                            # the edges slide off each other
        n = n_of(.16)
        g = stick_slip(rng, .16, np.linspace(1900, 900, n), .2, .95, .2, .6) * np.linspace(1, 0, n)
        L.append((_u(ring(steel(dm * .7), g, n + n_of(.4), .5, rng)), .018, -11))
    return mix(*L)


@sound('slap', 'objects', 'Flat hit: a slap, a book on a table, a clap.', want=('Slap, smack', 'Clapping', 'Hands', 'Whack, thwack', 'Thump, thud', 'Sound effect'), space='room', distance=0.35, what='hand, book, clap', force='0..1')
def slap(rng, what='hand', force=0.8):
    lo, hi, d, low = {'hand': (900, 11000, .009, 190), 'book': (260, 5200, .015, 80), 'clap': (800, 8000, .012, 260)}[what]
    L = [(clack(rng, d, lo, hi, 5, -2.2, lo * 1.5, .010, .35, .4), 0, 0), (thud(rng, .12, low, lo * 3, .05, .012, -2.2), 0, -9 if what != 'book' else 0)]
    air = paint2(rng, n_of(.10), lambda t, f: np.exp(-np.maximum(t, 0) / .012) * (t > 0) * ridge(f, lo * 1.8, 8, 7), nfft=256, shimmer=.5, rate=80, coherence=.6)
    return mix(*L, (_u(air), 0, -6)) * (.4 + .6 * force)


@sound('spring', 'objects', 'Cartoon or mechanical boing.', want=('Boing', 'Sound effect', 'Plucked string instrument', 'Music'), space='desk', distance=0.5, size='0 tiny .. 1 mattress', wobble='0..1')
def spring(rng, size=0.45, wobble=0.6):
    dur = .7 + .6 * size
    n = n_of(dur)
    t = t_of(n)
    f0 = 210 * 2.4 ** (.5 - size) * 1.0
    w = 11 * 1.6 ** (.5 - size) * (1 + .6 * t / dur)
    f = f0 * (1 + (.10 + .28 * wobble) * np.sin(TAU * np.cumsum(w) / SR + 1.2) * np.exp(-t / (dur * .45)) + .25 * np.exp(-t / .03))
    ph = np.cumsum(f) / SR * TAU
    y = sum(np.sin(ph * q + rng.uniform(0, 6)) * a * np.exp(-t * (3.2 + 1.9 * i) / dur * 1.6) for i, (q, a) in enumerate(((1, 1), (2.02, .65), (3.05, .5), (4.11, .32), (5.2, .22), (6.3, .15))))
    y = y * (1 + .35 * np.sin(TAU * np.cumsum(w) / SR))
    b = body(rng, 'steel', 'bar', f0 * 2.7, 9, 3.0, .6, .03)
    return mix((stereo(_u(y)), 0, 0), (strike(rng, b, .8, click=.5, width=.4, dur=dur), 0, -13), (clack(rng, .006, 800, 12000, 3, -1, 1500, .01), 0, -9))


@sound('crunch', 'objects', 'Bites, dry leaves, snacks, gravel under a tyre.', want=('Crunch', 'Crushing', 'Chewing, mastication', 'Biting', 'Crackle', 'Breaking', 'Crumpling, crinkling'), space='desk', distance=0.3, floor=-58.0, dur='seconds', size='0 crisps .. 1 ice and bones', wet_='juiciness 0..1')
def crunch(rng, dur=0.35, size=0.4, wet_=0.0):
    r = lambda t: 950 * np.exp(-((t - dur * .22) / (dur * .20)) ** 2) + 420 * np.exp(-((t - dur * .62) / (dur * .24)) ** 2)
    x = crackle(rng, dur, r, 420 * .5 ** size, 8500, .0004, .0042, 1.3, burst=.4)
    b = body(rng, 'bone', 'block', 420 * .5 ** size, 50, 1.6, .5, .04)
    y = ring(b, mono(_u(x)), len(x) + n_of(.06), .3, rng)
    L = [(_u(x), 0, 0), (_u(y), 0, -1), (thud(rng, .1, 130, 900, .06, .015, -3), dur * .2, -11 + 6 * size)]
    if wet_:
        L.append((_u(bubbles(rng, dur, lambda t: 260 * np.exp(-((t - dur * .5) / (dur * .3)) ** 2), 1, 5, 1.8, .2)), 0, -14 + 12 * wet_))
    return mix(*L)
