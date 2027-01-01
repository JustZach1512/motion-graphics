"""Impacts, booms, explosions, cinematic hits."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


def _sub(rng, f0=95.0, f1=36.0, t60=1.3, slide=0.09, dirt=1.5):
    """Low sine that drops as it dies, with enough harmonics to be heard on a phone."""
    n = n_of(t60 * 1.3)
    t = t_of(n)
    f = (f1 + (f0 - f1) * np.exp(-t / slide)) * np.exp(.004 * wander(rng, n, 3))
    y = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-6.908 * t / t60) * np.minimum(1, t / .004)
    return drive(y, dirt, .2)


MADE_OF = ('drum', 'metal', 'wood', 'stone', 'glass')


@sound('impact', 'hits', 'Cinematic hit: logo reveals, titles slamming in, big cuts.', want=('Explosion', 'Boom', 'Thump, thud', 'Bang', 'Smash, crash', 'Bass drum', 'Drum', 'Music', 'Timpani', 'Artillery fire', 'Burst, pop'),
       space='none',
       weight='low end 0..1', made_of='what gets hit: ' + ', '.join(MADE_OF), hard='0 soft and round .. 1 violent', debris='bits flying off 0..1',
       place='the place that answers: hall, cinema, warehouse, church, canyon, room...', tail='amount of room in dB')
def impact(rng, weight=0.6, made_of='drum', hard=0.55, debris=0.25, place='cinema', tail=0.0):
    if made_of not in MADE_OF:
        raise ValueError(f'made_of must be one of {MADE_OF}')
    # several things struck almost, but never exactly, together
    f0 = 64 * 2 ** (-.5 * weight)
    L = []
    for k in range(3):
        d = drumhead(rng, f0 * rng.choice([1, 1.12, 1.33, .89]) * np.exp(rng.normal(0, .02)), .75 + .5 * weight, rng.uniform(.25, .5), .28 + .35 * hard, tone=.45)
        L.append((d, abs(rng.normal(0, .007)) + .006 * k, -2.0 * k, rng.uniform(-.5, .5)))
    L.append((drumhead(rng, f0 * rng.uniform(2.3, 2.9), .38, .4, .5, tone=.4), .002, -4, rng.uniform(-.3, .3)))     # what a phone can play
    smack = thud(rng, .24, 120, 5000 + 7000 * hard, .13, .018, -2.6 + 1.6 * hard, .5)
    L.append((smack, 0, -5 + 7 * hard))
    if made_of == 'metal':
        L.append((strike(rng, body(rng, 'steel', 'sheet', rng.uniform(85, 130), 360, 1.1, .5 + .2 * hard), .45 + .35 * hard, width=.9), 0, -4))
        L.append((strike(rng, body(rng, 'iron', 'tube', rng.uniform(190, 300), 8, 1.2, .5), .7, width=.5), .002, -13))
    elif made_of == 'wood':
        L.append((strike(rng, body(rng, 'wood', 'plate', rng.uniform(75, 120), 120, 1.3, .5), .6, click=.5, bounces=1, gap=.03), 0, 0))
    elif made_of == 'stone':
        L.append((strike(rng, body(rng, 'stone', 'block', rng.uniform(160, 260), 90, 1.0, .5), .75, click=.7, bounces=2, gap=.03), 0, 0))
    elif made_of == 'glass':
        for _ in range(7):
            L.append((strike(rng, body(rng, 'glass', 'plate', rng.uniform(900, 2600), 18, 1.5, .6), .85, rng.uniform(.3, 1), width=.9), rng.uniform(0, .06), -10, rng.uniform(-.7, .7)))
    blast = paint2(rng, n_of(1.8), lambda t, f: np.exp(-np.maximum(t, 0) / .16) * (t > -.003) * ridge(f, np.maximum(150, (1400 + 2600 * hard) * np.exp(-np.maximum(t, 0) / .10)), 5, 6.5),
                   nfft=512, shimmer=.45, rate=18, coherence=.5)
    L.append((_u(blast), 0, -10 + 5 * hard))
    hit = mix(*[(l if isinstance(l, tuple) else (l,)) for l in L])
    hit = squash(_u(hit), -16, 2.5, .006, .18)
    far = put_in(hit, place, 7.0, tail)
    sub = _sub(rng, 88 + 30 * hard, 34, .9 + 1.1 * weight)
    Z = [(_u(far), 0, 0), (sub, 0, -15 + 13 * weight, 0)]
    if debris:
        cr = crackle(rng, 1.6, lambda t: 130 * debris * np.exp(-t / .35), 500, 6500, .0008, .006, 1.5)
        Z.append((put_in(_u(cr), place, 4.0, tail), .03, -21 + 12 * debris))
    return drive(mix(*Z), 1.1 + .6 * hard)


@sound('boom', 'hits', 'Deep distant boom with a long low tail.', want=('Boom', 'Explosion', 'Thunder', 'Rumble', 'Artillery fire', 'Thunderstorm'), space='none',
       dur='seconds of tail', depth='0 thump .. 1 floor-shaking', far='0 next door .. 1 on the horizon')
def boom(rng, dur=3.5, depth=0.6, far=0.5):
    n = n_of(dur)
    e = lambda t: np.exp(-np.maximum(t, 0) / (dur * .17)) * (1 - np.exp(-np.maximum(t, 0) / (.006 + .03 * far)))
    roll = paint2(rng, n, lambda t, f: e(t) * ridge(f, 52 + 40 * (1 - depth), 8, 9 + 3 * far), nfft=4096, shimmer=.55, rate=6, coherence=.5)
    grit = paint2(rng, n, lambda t, f: e(t) ** 1.6 * ridge(f, 380 * (1 - .6 * far), 5, 7), nfft=1024, shimmer=.6, rate=16, coherence=.3)
    x = mix((_u(roll), 0, 0), (_u(grit), 0, -9 - 6 * far), (_sub(rng, 78, 31, .8 + 1.2 * depth), 0, -8 + 6 * depth, 0), (drumhead(rng, 47, 1.0, .35, .25, tone=.35), 0, -5))
    return put_in(_u(x), 'canyon' if far > .4 else 'street', 1.0, -4 + 3 * far)


@sound('explosion', 'hits', 'Blast, fireball and falling debris.', want=('Explosion', 'Boom', 'Eruption', 'Artillery fire', 'Burst, pop', 'Gunshot, gunfire'), space='none',
       size='0 grenade .. 1 building', far='0 in your face .. 1 far away', debris='rubble raining down 0..1', dur='seconds')
def explosion(rng, size=0.5, far=0.15, debris=0.5, dur=4.0):
    n = n_of(dur)
    k = 1.8 ** (size * 2 - 1)
    # the shock: a Friedlander pulse, then a few more as the fireball folds
    m = n_of(.03 * k)
    q = np.arange(m) / m
    pulse = (1 - 1.35 * q) * np.exp(-2.2 * q)
    shock = np.zeros(n_of(.4))
    for a, g in ((0, 1), (rng.uniform(.010, .022) * k, .7), (rng.uniform(.03, .06) * k, .5), (rng.uniform(.07, .12) * k, .35)):
        place(shock, varispeed(pulse, rng.uniform(.6, 1.3)), n_of(a), g * rng.choice([1, 1, -1]))
    crack = thud(rng, .15 * k, 200, 11000, .08 * k, .018, -1.2, .6)
    life = lambda t: np.exp(-np.maximum(t, 0) / (.34 * k)) * (1 - np.exp(-np.maximum(t, 0) / .003))
    fire = paint2(rng, n, lambda t, f: life(t) * ridge(f, np.maximum(85, 1900 * np.exp(-np.maximum(t, 0) / (.20 * k))), 4, 5.4), nfft=1024, shimmer=.55, rate=20, coherence=.5)
    low = paint2(rng, n, lambda t, f: np.exp(-np.maximum(t, 0) / (.60 * k)) * ridge(f, 62 / k ** .5, 8, 10), nfft=4096, shimmer=.5, rate=6, coherence=.7)
    core = mix((shock, 0, 0, 0), (crack, 0, -3), (_u(fire), 0, 1), (_u(low), 0, -14), (_sub(rng, 100, 30, 1.1 * k), 0, -6, 0))
    core = drive(_u(core), 3.2)
    if far:
        core = mix((lp(core, 9000 * .05 ** far, 2) / (.35 + .65 * (1 - far)), .0))
    x = put_in(_u(core), 'street' if far < .1 else 'canyon', 1.0, -4 + 4 * far)
    L = [(_u(x), 0, 0)]
    if debris:
        fall = lambda t: np.exp(-((t - .9 * k) / (.55 * k)) ** 2) + .8 * np.exp(-t / .2)
        dust = crackle(rng, dur * .9, lambda t: 130 * debris * fall(t), 500, 7000, .0006, .004, 1.5)
        bits = np.zeros((n, 2))
        for at in poisson(rng, lambda t: 15 * debris * fall(t), dur * .85):
            b = body(rng, rng.choice(['stone', 'concrete', 'wood', 'cardboard']), 'block', rng.uniform(200, 1200), 40, 2.6, .5, .05)
            place(bits, stereo(strike(rng, b, rng.uniform(.5, .8), rng.uniform(.15, .8), click=.8, bounces=int(rng.integers(0, 3))), rng.uniform(-.8, .8)), n_of(at))
        L += [(put_in(_u(dust), 'street', 1.5), .05, -19 + 6 * debris - 8 * far), (put_in(_u(bits), 'street', 1.5), .1, -31 + 7 * debris - 8 * far)]
    return squash(drive(squash(mix(*L), -26, 5, .002, .5), 1.4), -12, 2, .003, .2)


@sound('punch', 'hits', 'Body hit: fights, comic slams, text that lands with force.', want=('Whack, thwack', 'Thump, thud', 'Slap, smack', 'Sound effect', 'Thunk'), space='studio', distance=0.8,
       power='0 jab .. 1 knockout', bone='crack on top 0..1', swing='air before the hit 0..1')
def punch(rng, power=0.6, bone=0.25, swing=0.3):
    flesh = thud(rng, .14, 130 - 35 * power, 2600, .075, .018, -2.2, .25)
    drum = drumhead(rng, 92 - 22 * power, .11 + .07 * power, .35, .4, 10, .1, bend_time=.012)
    slap = paint2(rng, n_of(.09), lambda t, f: np.exp(-np.maximum(t, 0) / .011) * (t > 0) * ridge(f, 1900, 7, 6), nfft=256, shimmer=.5, rate=90, coherence=.7)
    L = [(flesh, 0, 0), (drum, 0, -8 + 6 * power), (_u(slap), 0, 0), (clack(rng, .012, 700, 9000, 4, -2, 900, .008, .3), .001, -6)]
    if bone:
        for a in (0, .007, .016):
            L.append((strike(rng, body(rng, 'bone', 'block', rng.uniform(800, 1500), 18, 1.2, .55), .8, width=.3), a, -17 + 12 * bone, rng.uniform(-.2, .2)))
    x = drive(mix(*L), 1.6 + 1.8 * power)
    if swing:
        from .motion import swish
        w = swish(rng, .17, .55, 0)
        x = mix((_u(w), 0, -20 + 13 * swing), (_u(x), len(w) / SR * .62, 0))
    return x


@sound('braam', 'hits', 'The trailer horn: a wall of low brass.', want=('Music', 'Brass instrument', 'French horn', 'Trombone', 'Foghorn', 'Orchestra', 'Scary music', 'Soundtrack music'), space='none',
       note='root in Hz (41 = low E, 55 = A)', dur='seconds', anger='0 noble .. 1 distorted', fall='semitones it sags at the end')
def braam(rng, note=46.2, dur=3.6, anger=0.6, fall=0.5):
    n = n_of(dur)
    t = t_of(n)
    u = t / dur
    f = note * 2 ** (-fall / 12 * np.clip((u - .45) / .55, 0, 1) ** 1.5) * (1 - .012 * np.exp(-t / .05))
    swell = (1 - np.exp(-t / .045)) * (.78 + .22 * np.exp(-((t - .12) / .12) ** 2)) * np.exp(-np.maximum(t - dur * .30, 0) / (dur * .20))
    L = []
    for mult, g in ((1, 1), (2, .9), (3, .45), (4, .30)):
        s = saw_choir(rng, f * mult, n, 9, .0045, .003, bright=(.42 + .36 * anger) * swell + .05, harmonics=120 / mult, vibrato=.0015)
        L.append(s * g)
    x = sum(L)
    x = formant(x, [(230, 140, 1), (520, 220, 0), (1150, 420, -4), (2300, 900, -9)]) + .3 * x
    x = drive(_u(x), 1.4 + 4.5 * anger, .25) * swell[:, None]
    breath = paint2(rng, n, lambda q, fr: ridge(fr, 900, 5, 6), shimmer=.4, rate=14, coherence=.2)
    x = mix((_u(x), 0, 0), (_u(breath) * (swell ** 1.5)[:, None], 0, -26), (_sub(rng, note * 1.6, note * .5 if note > 60 else note, dur * .7), 0, -7, 0),
            (thud(rng, .2, 70, 3500, .12, .02, -3.5), 0, -8))
    return put_in(_u(x), 'cinema', 9.0, 1)


@sound('sub_drop', 'hits', 'Pure low-end drop that you feel more than hear.', want=('Music', 'Bass drum', 'Boom', 'Rumble', 'Sine wave', 'Hum', 'Throbbing'), space='none', dur='seconds', start='Hz at the start', end='Hz at the end')
def sub_drop(rng, dur=2.2, start=110.0, end=30.0):
    n = n_of(dur)
    u = t_of(n) / dur
    f = end * (start / end) ** ((1 - u) ** 2.0) * np.exp(.003 * wander(rng, n, 2))
    e = np.minimum(1, t_of(n) / .010) * np.minimum(1, (1 - u) / .30) ** 1.5
    y = drive(np.sin(TAU * np.cumsum(f) / SR) * (1 + .08 * wander(rng, n, 12)), 2.0, .25) * e
    skin = paint2(rng, n, lambda t, fr: ridge(fr, 70, 8, 10), nfft=4096, shimmer=.4, rate=5)
    return mix((stereo(y), 0, 0), (_u(skin) * e[:, None], 0, -15), (drumhead(rng, 55, .5, .6, .35, 12, .3), 0, -8))
