"""Interface and small objects under the finger: clicks, keys, pops, notifications."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


def _snap(rng, kind='mouse', force=1.0):
    """One mechanical contact: chatter of the moving part + a hint of its shell + what it sits on."""
    ln, lo, hi, hits, hz, low, lowdb = {
        'mouse':  (.0075, 1100, 17000, 3, 1900, 320, -21),
        'button': (.0100, 700, 13000, 4, 1000, 210, -13),
        'pen':    (.0060, 1500, 18000, 3, 2600, 500, -26),
        'switch': (.0130, 600, 14000, 5, 850, 170, -10),
        'soft':   (.0090, 350, 5000, 3, 620, 190, -9),
        'camera': (.0110, 900, 16000, 5, 1500, 240, -17),
    }[kind]
    k = np.exp(rng.normal(0, .06))
    c = clack(rng, ln * (1.15 - .15 * force), lo * k, hi, hits + int(rng.integers(-1, 2)), -1.5 * (1.3 - force), hz * k, .010, .55)
    t = thud(rng, .05, low * k, low * 5, .035, .010, -3, .1)
    return mix((c, 0, 0), (t, .0004, lowdb)) * (.4 + .6 * force)


@sound('click', 'interface', 'A real button: it goes down AND comes back up.', want=('Single-lens reflex camera', 'Camera', 'Clicking', 'Mechanisms', 'Sound effect', 'Computer keyboard'), space='desk', distance=0.22,
       kind='mouse, button, pen, switch, soft', hold='seconds between press and release (0 = press only)', force='0.3 gentle .. 1 firm')
def click(rng, kind='mouse', hold=0.050, force=0.9):
    L = [(_snap(rng, kind, force), 0, 0)]
    if hold:
        up = varispeed(_snap(rng, kind, force * .8), rng.uniform(1.05, 1.22))
        L.append((up, hold * rng.uniform(.9, 1.15), rng.uniform(-9, -6)))
    return mix(*L)


@sound('tick', 'interface', 'Tiny dry tick for hovers, counters, sliders and list items.', want=('Tick', 'Clicking', 'Sound effect', 'Plop', 'Tap'), space='desk', distance=0.22,
       material='plastic, wood, glass, steel, bone, stone...', pitch_hz='size of the little object in Hz')
def tick(rng, material='plastic', pitch_hz=1500.0):
    hz = pitch_hz * np.exp(rng.normal(0, .04))
    damp = {'plastic': 1.6, 'wood': 1.6, 'bone': 1.4, 'stone': 1.6, 'rubber': 1}.get(material, 14)
    b = body(rng, material, 'block', hz, 22, damp, .62, .03)
    return mix((clack(rng, .0022, hz * 1.2, 15000, 2, -1, hz * 2.4, .005, .5), 0, 0), (strike(rng, b, .78, click=.2, width=.3), 0, -5), (thud(rng, .02, 420, 3000, .010, .004, -3, .1), 0, -18))


KEYBOARDS = ('laptop', 'mechanical', 'office', 'typewriter')


def key(rng, board='laptop', where=0.5, force=1.0, big=False):
    """One keystroke: the finger lands, the key bottoms out in a burst of tiny contacts, the desk gives, the key comes back."""
    ln, lo, hi, hits, hz, desk, ddb, tilt = {
        'laptop':     (.0065, 800, 14000, 4, 1100, 150, -11, -1.0), 'mechanical': (.0090, 850, 17000, 6, 1500, 190, -8, 0.0),
        'office':     (.0085, 600, 12000, 5, 850, 130, -8, -1.5), 'typewriter': (.0130, 700, 16000, 7, 1300, 120, -5, 0.0)}[board]
    q = .72 if big else 1.0
    k = q * np.exp(rng.normal(0, .10))
    down = clack(rng, ln * (1.5 if big else 1) * rng.uniform(.8, 1.3), lo * k, hi, hits + int(rng.integers(-1, 3)), tilt + rng.normal(0, .8), hz * k, .006, .4, .35)
    touch = clack(rng, .004, 900 * k, 8000, 2, -2, None)
    give = thud(rng, .12, desk * q * np.exp(rng.normal(0, .08)), desk * 5, .075, .014, -3.5, .15)
    sink = np.sin(TAU * rng.uniform(38, 56) * t_of(n_of(.12))) * decay(n_of(.12), .11) * np.minimum(1, t_of(n_of(.12)) / .004)
    up = clack(rng, ln * .65, lo * 1.25 * k, hi, 3 + int(rng.integers(0, 2)), tilt, hz * 1.3 * k, .008, .45, .35)
    t0 = rng.uniform(.006, .012)
    L = [(touch, 0, rng.uniform(-21, -13)), (down, t0, 0), (give, t0 + .0006, ddb + (4 if big else 0)), (sink, t0, ddb - 9 + rng.uniform(-6, 2)),
         (up, t0 + rng.uniform(.065, .115), rng.uniform(-15, -8))]
    if board == 'mechanical':
        L.append((clack(rng, .003, 2200, 17000, 2, 1, 2900, .007, .6), t0 - .003, -5))
    if board == 'typewriter':                                       # the type bar flies up and hits the paper
        L += [(clack(rng, .010, 500, 15000, 4, -.5, 900, .020, .6), t0 + .021, 3), (strike(rng, body(rng, 'iron', 'plate', 620 * k, 40, 9, .55), .85, click=.5, width=.3), t0 + .021, -10)]
    return stereo(mix(*L), (where - .5) * 1.1) * force


@sound('typing', 'interface', 'Someone typing, with words, pauses and a human rhythm. Every key is different.', want=('Typing', 'Computer keyboard', 'Typewriter'), space='desk', distance=0.17, floor=-43.0,
       dur='seconds', speed='words per minute', board=', '.join(KEYBOARDS), end='1 finishes with a firm Enter')
def typing(rng, dur=2.5, speed=90.0, board='laptop', end=0):
    if board not in KEYBOARDS:
        raise ValueError(f'board must be one of {KEYBOARDS}')
    L, t = [], 0.01
    beat = 60.0 / (speed * 5.5)
    left = int(rng.integers(2, 9))
    hand = .3
    while t < dur - (.35 if end else .12):
        space_bar = left == 0
        hand = .5 if space_bar else np.clip((.27 if rng.uniform() < .5 else .73) + rng.normal(0, .1), .05, .95)
        L.append((key(rng, board, hand, rng.uniform(.55, 1.0), space_bar), t, rng.uniform(-2.5, 0)))
        if space_bar:
            left = int(rng.integers(2, 10))
            t += beat * np.exp(rng.normal(.10, .30)) * (1 if rng.uniform() > .15 else rng.uniform(2, 4))
        else:
            left -= 1
            t += beat * np.exp(rng.normal(-.06, .34))
            if rng.uniform() < .15:                                   # two fingers almost together
                t -= beat * .6
    if end:
        L.append((key(rng, board, .9, 1.0, True), max(t, dur - .25), 2))
    return mix(*L)


POPS = ('mouth', 'bubble', 'cork', 'soft')


@sound('pop', 'interface', 'Round little pop for things that appear.', want=('Plop', 'Burst, pop', 'Sound effect'), space='desk', distance=0.22,
       kind=', '.join(POPS), size='0 tiny .. 1 fat')
def pop(rng, kind='mouth', size=0.45):
    if kind not in POPS:
        raise ValueError(f'kind must be one of {POPS}')
    # recorded pops are about ten equal waves that stop dead: a cavity opening, not a decaying note
    f0 = {'mouth': 760, 'bubble': 980, 'cork': 560, 'soft': 620}[kind] * 2.2 ** (1 - 2 * size) ** 1 * np.exp(rng.normal(0, .05))
    last = {'mouth': .0098, 'bubble': .0125, 'cork': .0085, 'soft': .0115}[kind] * (.7 + .65 * size) * rng.uniform(.92, 1.08)
    n = n_of(.16)
    t = t_of(n)
    f = f0 * (.72 + .28 * (1 - np.exp(-t / .0016)) + (.30 if kind != 'cork' else .12) * t / last * (t < last * 1.6))
    ph = TAU * np.cumsum(f) / SR
    flat = np.minimum(1, t / .0011) * (.82 + .18 * np.sin(np.pi * np.clip(t / last, 0, 1))) / (1 + np.exp((t - last) / (last * .085)))
    main = (np.sin(ph) + .10 * np.sin(2 * ph + .6) + .03 * np.sin(3 * ph)) * flat * (1 + .05 * wander(rng, n, 400, span=2))
    rest = np.sin(TAU * f0 * rng.uniform(1.25, 1.45) * t + 1) * np.exp(-np.maximum(t - last, 0) / .011) * (1 - np.exp(-t / last)) * (t > last * .7)
    lip = clack(rng, .0022, 1200, 7000, 2, -3, None, width=.1)
    breath = paint(rng, n, lambda q, fr: np.exp(-np.maximum(q - last, 0) / .016) * (q > 0) * ridge(fr, f0 * 1.15, 14, 12), nfft=256, shimmer=.4, rate=60)
    L = [(main, 0, 0), (rest, 0, -21), (lip, 0, {'mouth': -19, 'bubble': -28, 'cork': -12, 'soft': -32}[kind]), (_u(breath), 0, -25)]
    if kind == 'cork':
        hiss = paint(rng, n_of(.5), lambda q, fr: np.exp(-np.maximum(q - .01, 0) / .10) * (q > .008) * ridge(fr, 5200, 6, 7), nfft=512, shimmer=.4, rate=30)
        L += [(_u(hiss), .004, -25), (thud(rng, .05, 150, 700, .030, .012, -3, 0)[:, 0], 0, -9)]
    return stereo(mix(*L))


@sound('toggle', 'interface', 'Switch flipping on or off: light switches, toggles, latches.', want=('Clicking', 'Mechanisms', 'Single-lens reflex camera', 'Camera', 'Sound effect', 'Door', 'Cupboard open or close'), space='room', distance=0.5,
       on='1 on (rises) or 0 off (falls)', big='0 small toggle .. 1 industrial breaker')
def toggle(rng, on=1, big=0.3):
    r = .55 ** big
    a = varispeed(_snap(rng, 'pen', .5), r * (1.0 if on else 1.12))
    b = varispeed(_snap(rng, 'switch', 1.0), r * (1.12 if on else .94))
    L = [(a, 0, -11), (b, .011 + .030 * big, 0)]
    if big > .5:
        L.append((put_in(strike(rng, body(rng, 'iron', 'plate', 240, 60, 3, .5), .8, bounces=2, gap=.02), 'warehouse', 3.0), .012 + .03 * big, -8 + 6 * big))
    return mix(*L)


INSTRUMENTS = ('marimba', 'glass', 'bell', 'kalimba', 'vibraphone', 'wood', 'chime', 'harp', 'celesta')


def note(rng, instrument, hz, force=.8, dur=1.6):
    """One note of a small real instrument (never a bare sine)."""
    f = hz * np.exp(rng.normal(0, .0012))
    if instrument == 'marimba':
        b, h, c = body(rng, 'hardwood', 'marimba', f, 4, .30, .35), .38, .18
        tube = np.sin(TAU * f * t_of(n_of(.5))) * decay(n_of(.5), .45) * np.minimum(1, t_of(n_of(.5)) / .012)
        return mix((strike(rng, b, h, force, c, width=.2, dur=dur * .6), 0, 0), (tube, .002, -11, 0))
    if instrument == 'glass':
        return strike(rng, body(rng, 'crystal', 'goblet', f, 5, 3.0 * (700 / f) ** .3, .42), .62, force, .16, width=.35, dur=dur)
    if instrument == 'bell':
        return strike(rng, body(rng, 'brass', 'bell', f / 1.0, 11, 1.6, .45), .62, force, .16, width=.5, dur=dur)
    if instrument == 'kalimba':
        b = body(rng, 'steel', 'tine', f, 3, 2.8 * (500 / f) ** .2, .30)
        box = strike(rng, body(rng, 'wood', 'shell', 190, 24, 1.6, .4), .5, force, 0, width=.3)
        return mix((strike(rng, b, .46, force, .30, width=.15, dur=dur), 0, 0), (box, 0, -15))
    if instrument == 'vibraphone':
        y = strike(rng, body(rng, 'aluminium', 'vibraphone', f, 3, .55, .32), .42, force, .08, width=.2, dur=dur)
        return y * (1 + .16 * np.sin(TAU * 4.6 * t_of(len(y)) + rng.uniform(0, 6)))[:, None]
    if instrument == 'wood':
        return strike(rng, body(rng, 'hardwood', 'shell', f, 9, 1.1, .32), .55, force, .22, width=.25, dur=.5)
    if instrument == 'chime':
        return strike(rng, body(rng, 'steel', 'tube', f, 6, 1.3, .42), .66, force, .12, width=.5, dur=dur)
    if instrument == 'harp':
        y = ring(Body(*(lambda k: (f * k * np.sqrt(1 + 1.2e-4 * k * k), 1.9 * (220 / f) ** .3 / (1 + .32 * (k - 1)), np.abs(np.sin(np.pi * k * .21)) / k ** 1.25))(np.arange(1, 22.0))),
                 contact(rng, .52), n_of(dur), .25, rng)
        box = strike(rng, body(rng, 'wood', 'shell', 130, 30, 1.5, .4), .5, force, 0, width=.3)
        return mix((_u(y) * force, 0, 0), (box, 0, -17))
    if instrument == 'celesta':
        a = strike(rng, body(rng, 'steel', 'bar', f, 3, 2.4, .22), .48, force, .05, width=.2, dur=dur)
        knock = strike(rng, body(rng, 'wood', 'shell', 420, 20, 2.5, .4), .5, force, 0, width=.2)
        return mix((a, 0, 0), (knock, 0, -19))
    raise ValueError(f'instrument must be one of {INSTRUMENTS}')


MOODS = {
    'message': ((0, 0), (7, .095)), 'success': ((0, 0), (4, .085), (7, .17), (12, .27)), 'done': ((7, 0), (12, .12)),
    'error': ((1, 0), (0, .13)), 'warning': ((6, 0), (6, .16)), 'single': ((0, 0),), 'open': ((0, 0), (5, .07), (9, .14)),
    'close': ((9, 0), (5, .07), (0, .14)), 'coin': ((0, 0), (5, .075)), 'levelup': ((0, 0), (4, .08), (7, .16), (12, .24), (16, .34), (19, .44)),
    'question': ((0, 0), (2, .12), (7, .26)),
}


@sound('notify', 'interface', 'Notifications, confirmations, errors, rewards: played on small physical instruments.', want=('Ding', 'Chime', 'Marimba, xylophone', 'Glockenspiel', 'Mallet percussion', 'Bell', 'Ringtone', 'Music', 'Vibraphone', 'Wood block', 'Harp', 'Plucked string instrument', 'Tubular bells', 'Percussion'),
       space='plate', distance=1.0, wet=-17.0,
       mood=', '.join(MOODS), instrument=', '.join(INSTRUMENTS), key_hz='the home note in Hz (523 = C5)', speed='1 normal, 2 twice as fast')
def notify(rng, mood='message', instrument='marimba', key_hz=587.3, speed=1.0):
    if mood not in MOODS:
        raise ValueError(f'mood must be one of {tuple(MOODS)}')
    low = {'error': .5, 'warning': .75}.get(mood, 1.0)
    L = []
    for i, (st, at) in enumerate(MOODS[mood]):
        y = note(rng, instrument, key_hz * low * 2 ** (st / 12), rng.uniform(.72, .95) * (1 if mood != 'error' else .9), 1.5)
        L.append((y, at / speed * rng.uniform(.97, 1.04), rng.uniform(-1.5, 0) - (2 if i == 0 and len(MOODS[mood]) > 1 else 0), rng.uniform(-.18, .18)))
    return put_in(mix(*L), 'desk', .5, -6) * 1.0
