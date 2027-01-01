"""Air and movement: whooshes, swishes, fly-bys, risers, drops."""
import numpy as np

from ..bodies import *  # noqa: F403
from ..dsp import *  # noqa: F403
from ..space import put_in
from . import sound


def _u(x):
    return x / (np.abs(x).max() + 1e-9)


def _swing(dur, peak, rise=1.8, fall=1.6, floor=-52.0):
    """Loudness of a moving object: a parabola in dB (that is what recorded whooshes show). Returns level(t)."""
    tp = dur * peak
    return lambda t: np.where((t > 0) & (t < dur), gain(floor * np.where(t < tp, np.abs(tp - t) / tp, np.abs(t - tp) / (dur - tp)) ** np.where(t < tp, rise, fall)), 0)


def _travel(x, pan, tp, dur, sharp=3.2):
    """Cross the stereo field from -pan to +pan, fastest when closest."""
    if not pan:
        return x
    t = t_of(len(x))
    p = np.tanh((t - tp) / dur * sharp * 2) * pan
    th = (p + 1) * np.pi / 4
    return np.stack([x[:, 0] * np.cos(th), x[:, 1] * np.sin(th)], 1) * 1.414


STYLES = ('air', 'cloth', 'stick', 'blade', 'deep', 'energy')


@sound('whoosh', 'motion', 'Air pushed aside by something moving: transitions, slides, camera moves, punches that miss.',
       want=('Whoosh, swoosh, swish', 'Arrow'), space='studio', distance=0.9,
       dur='seconds', size='0 small and bright .. 1 huge and dark', style='what moves: ' + ', '.join(STYLES),
       bright='0 muffled .. 1 airy top', weight='low-end push 0..1', pan='travel: 0 none, 1 full left to right, -1 right to left',
       peak='where the loudest moment falls, 0..1 of the length')
def whoosh(rng, dur=0.7, size=0.45, style='air', bright=0.5, weight=0.35, pan=0.6, peak=0.42):
    if style not in STYLES:
        raise ValueError(f'style must be one of {STYLES}')
    n = n_of(dur + .05)
    tp = dur * peak
    lev = _swing(dur, peak, rng.uniform(1.6, 2.1), rng.uniform(1.35, 1.75))
    fpk = 2100 * 0.11 ** size * {'deep': .6, 'blade': 1.7, 'stick': 1.1}.get(style, 1)
    u = lambda t: np.maximum(lev(t), 1e-6) ** (1 / 3.0)                 # radiated pressure grows as speed cubed...
    fc = lambda t: fpk * np.maximum(u(t), .12)                         # ...and pitch with speed: louder IS brighter
    hi = 8.6 - 4.2 * bright
    sh, rt = {'cloth': (.62, 26), 'deep': (.32, 9)}.get(style, (.42, 15 / max(dur, .2) ** .4))
    parts = [(r, r ** 2.2) for r in (.45, .7, 1.0, 1.35)]              # the tip moves faster than the handle
    main = paint2(rng, n, lambda t, f: lev(t) * sum(a * ridge(f, fc(t) * r, 8, hi) for r, a in parts), nfft=1024 if dur > .3 else 512,
                  shimmer=sh, rate=rt, coherence=.55)
    top = paint2(rng, n, lambda t, f: lev(t) ** 1.7 * ridge(f, 5200, 6, 6.5), nfft=512, shimmer=.4, rate=30, coherence=.3)
    L = [(_u(main), 0, 0), (_u(top), 0, -27 + 17 * bright)]
    if weight:
        push = paint(rng, n, lambda t, f: lev(t) ** .8 * ridge(f, 58 + 60 * (1 - size), 9, 12), nfft=2048, shimmer=.45, rate=7)
        L.append((_u(push), 0, -17 + 17 * weight, 0))
    if style == 'cloth':                                               # the fabric flaps
        fl = np.zeros(n)
        t = dur * .08
        while t < dur * .92:
            g = thud(rng, .05, 130, 2200, .035, .010, -3, 0)[:, 0]
            place(fl, g, n_of(t), float(lev(np.array(t))) ** .6 * rng.uniform(.4, 1))
            t += rng.uniform(.030, .065) * (1.3 - .5 * float(lev(np.array(t))))
        L.append((_u(fl), 0, -7, 0))
    if style == 'stick':                                               # a thin rod sings: f = 0.2 * speed / thickness
        tone = paint2(rng, n, lambda t, f: lev(t) * sum(a * np.exp(-.5 * (np.log2(np.maximum(f, 1) / (fc(t) * 1.15 * r)) / .16) ** 2) for r, a in ((.72, .5), (1, 1), (2, .25))),
                      nfft=1024, shimmer=.3, rate=14, coherence=.8)
        L.append((_u(tone), 0, 1))
    if style == 'blade':                                               # the steel rings faintly under the air
        b = body(rng, 'steel', 'bar', rng.uniform(1500, 2100), 7, 1.6, .7, .02)
        w = ring(b, mono(main) / rms(mono(main)) * np.minimum(1, t_of(n) / (tp + .01)), n, .5, rng)
        L.append((_u(hp(w, 1200)), 0, -11))
    if style == 'energy':                                              # two delayed copies sweeping against each other
        m = mono(_u(main))
        d = .0006 + .0052 * (1 - u(t_of(n)))
        y = m + .8 * read_at(m, np.arange(n) - d * SR)
        L = [(_u(stereo(y)) * .75 + _u(main) * .35, 0, 0), *L[1:]]
    x = mix(*L, n=n)
    return _travel(alive(rng, x, 1.3, 11 / dur ** .5), pan, tp, dur)


@sound('swish', 'motion', 'Light quick swipe for interface elements, cards and text sliding in.', want=('Whoosh, swoosh, swish', 'Arrow', 'Sound effect'), space='desk', distance=0.5,
       dur='seconds', soft='0 crisp .. 1 very soft', pan='travel -1..1')
def swish(rng, dur=0.32, soft=0.45, pan=0.35):
    return whoosh(rng, dur, .14 + .26 * soft, 'air', .80 - .6 * soft, .04, pan, rng.uniform(.38, .48))


PASSERS = ('air', 'arrow', 'ship', 'jet', 'bullet')


@sound('flyby', 'motion', 'Something flies past your head, with real Doppler shift and travel.', want=('Whoosh, swoosh, swish', 'Arrow', 'Aircraft', 'Jet engine', 'Vehicle', 'Fixed-wing aircraft, airplane', 'Race car, auto racing', 'Car passing by'),
       space='open', distance=0.6,
       dur='seconds', what='what passes: ' + ', '.join(PASSERS), speed='metres per second (12 thrown object, 40 arrow, 90 jet)', near='closest distance in metres', side='1 left to right, -1 right to left')
def flyby(rng, dur=2.4, what='ship', speed=45.0, near=4.0, side=1):
    if what not in PASSERS:
        raise ValueError(f'what must be one of {PASSERS}')
    from ..dsp import flyby as pass_by
    n = n_of(dur)
    t = t_of(n)
    at = dur * .46
    if what == 'bullet':
        src = paint(rng, n, lambda t, f: ridge(f, 2600, 6, 6), nfft=512, shimmer=.4, rate=40)
        x = pass_by(_u(src), n, .5, 260, at, side, .2)
        crack = thud(rng, .03, 900, 12000, .012, .003, 1, .6)
        return mix((_u(x), 0, -3), (crack, at - .004, 1))
    if what == 'arrow':
        src = paint(rng, n, lambda t, f: ridge(f, 1500, 7, 6), nfft=512, shimmer=.5, rate=50)
        src = src * (1 + .55 * np.sin(TAU * 62 * t + 2 * wander(rng, n, 8)))         # fletching flutter
        return fade(pass_by(_u(src), n, near * .25, speed, at, side, .15), at * .6, (dur - at) * .6)
    if what == 'air':
        src = paint(rng, n, lambda t, f: ridge(f, 480, 6, 6), nfft=1024, shimmer=.45, rate=12)
    elif what == 'jet':
        roar = paint(rng, n, lambda t, f: ridge(f, 260, 4, 5), nfft=1024, shimmer=.55, rate=18)
        whine = sum(a * np.sin(TAU * np.cumsum(f * np.exp(.002 * wander(rng, n, 6))) / SR) for f, a in ((1870, .5), (2740, .35), (3790, .2)))
        src = roar / rms(roar) + .22 * whine
    else:
        hum = mono(saw_choir(rng, 62.0, n, 10, .006, .004, bright=.42))
        tur = paint(rng, n, lambda t, f: ridge(f, 340, 5, 5.5), nfft=1024, shimmer=.5, rate=16)
        air = paint(rng, n, lambda t, f: ridge(f, 2600, 7, 6), nfft=512, shimmer=.45, rate=24)
        src = drive(hum / rms(hum) * .8 + tur / rms(tur) + .35 * air / rms(air), 1.6)
    x = pass_by(_u(src), n, near, speed, at, side, .18)
    return fade(x, at * .7, (dur - at) * .7)


RISERS = ('cinematic', 'air', 'strings', 'metal', 'engine')


@sound('riser', 'motion', 'Tension that climbs and stops dead on the hit. The last sample is the peak: align the END with your cut.',
       want=('Whoosh, swoosh, swish', 'Music', 'Vehicle', 'Ocean', 'Aircraft', 'Jet engine', 'Accelerating, revving, vroom', 'Scary music'), space='none', finish_kw={'out': 0.006},
       dur='seconds', style='; '.join(['cinematic (everything)', 'air', 'strings', 'metal', 'engine']), climb='octaves the pitch rises', pulse='0 smooth .. 1 throbbing faster and faster',
       dark='0 bright .. 1 dark', tail='seconds of echo left after the stop (0 = clean cut)')
def riser(rng, dur=3.0, style='cinematic', climb=1.0, pulse=0.35, dark=0.35, tail=0.0):
    if style not in RISERS:
        raise ValueError(f'style must be one of {RISERS}')
    n = n_of(dur)
    t = t_of(n)
    u = t / dur
    sw = gain(-46 * (1 - u) ** 1.25)                                   # swell
    top = 7500 * .45 ** dark
    L = []
    if style in ('cinematic', 'air'):
        a = paint2(rng, n, lambda q, f: gain(-44 * np.clip(1 - q / dur, 0, 1) ** 1.2) * (ridge(f, 260 * (top / 260) ** np.clip(q / dur, 0, 1) ** 1.5, 6, 6.5)
                                                                                       + .35 * ridge(f, 120 * 9 ** np.clip(q / dur, 0, 1), 8, 8)), shimmer=.30, rate=8, coherence=.35)
        L.append((_u(a), 0, 0 if style == 'air' else -1))
    if style in ('cinematic', 'strings'):
        root = 73.4 * 2 ** (rng.integers(-2, 4) / 12)
        ens = np.zeros((n, 2))
        for k, (iv, g) in enumerate(((0, 1), (7, .8), (12, .8), (13 if style == 'strings' else 15, .6), (19, .5))):
            f = root * 2 ** (iv / 12) * 2 ** (climb * u ** rng.uniform(1.3, 2.1))
            ens += saw_choir(rng, f, n, 7, .010, .006, .05, 26, .30 + .55 * u ** 1.5 * (1 - .4 * dark), .006) * g
        ens = formant(ens, [(290, 120, 0), (480, 160, -2), (950, 260, -5), (1700, 500, -8), (2900, 900, -12)]) + ens * .25
        bow = paint2(rng, n, lambda q, f: ridge(f, 2600, 5, 7), nfft=1024, shimmer=.5, rate=24, coherence=.1)
        L.append((_u(ens * sw[:, None]), 0, -2 if style == 'strings' else -6))
        L.append((_u(bow * (sw ** 1.1)[:, None]), 0, -24))
    if style in ('cinematic', 'metal'):
        g = body(rng, 'steel', 'sheet', rng.uniform(150, 210), 240, 1.1, .62) + cymbal(rng, .7, dur * .9).scaled(level=1.6)
        y = strike(rng, g, .66, width=.9, dur=dur)[::-1]
        m = _u(fit(y, n) if len(y) >= n else np.concatenate([np.zeros((n - len(y), 2)), y]))
        L.append((m * (u ** .6)[:, None], 0, -8 if style == 'cinematic' else 0))
        if style == 'metal':
            sc = paint2(rng, n, lambda q, f: gain(-36 * np.clip(1 - q / dur, 0, 1)) * ridge(f, 900 * 3 ** np.clip(q / dur, 0, 1), 5, 6), shimmer=.6, rate=14)
            L.append((_u(ring(g.scaled(1.0, .25), mono(_u(sc)) * .2, n, .8, rng)), 0, -4))
    if style in ('cinematic', 'engine'):
        f = 38 * 2 ** ((.9 if style == 'cinematic' else 2.2) * u ** 1.6)
        s = np.sin(TAU * np.cumsum(f * np.exp(.004 * wander(rng, n, 5))) / SR)
        s = drive(s * (1 + .2 * wander(rng, n, 9)), 2.2)
        L.append((_u(s * sw ** .8), 0, -12 if style == 'cinematic' else -8))
        if style == 'engine':
            e = saw_choir(rng, f * 2, n, 8, .005, .006, bright=.25 + .6 * u)
            w = np.sin(TAU * np.cumsum(f * 23.0) / SR) * u
            h = paint2(rng, n, lambda q, fr: ridge(fr, 300 * 12 ** np.clip(q / dur, 0, 1), 6, 6), shimmer=.4, rate=14)
            L += [(_u(drive(e, 2.5) * sw[:, None]), 0, -3), (stereo(w * sw), 0, -22), (_u(h * sw[:, None]), 0, -5)]
    x = mix(*L, n=n)
    if pulse:
        rate = 2.2 * 9 ** (u ** 1.4)
        ph = np.cumsum(rate * np.exp(.03 * wander(rng, n, 3))) / SR
        ph = ph - ph[-1] + .5                              # the last throb peaks exactly on the cut
        g = 1 - pulse * .85 * np.clip(u * 1.4, 0, 1) * (.5 + .5 * np.cos(TAU * ph)) ** 1.5
        x = x * g[:, None]
    x = put_in(_u(x), 'hall', 9.0, -3)[:n] * 1.0
    x = squash(drive(_u(x), .8), -20, 2.2, .02, .25)
    k = n_of(.004)
    x[-k:] *= np.linspace(1, 0, k)[:, None]
    if tail:
        y = put_in(x, 'hall', 9.0, -6, tail=tail)
        return fade(y[:n + n_of(tail)], 0, tail * .7)
    return x


@sound('downer', 'motion', 'Energy draining away: power-downs, closing transitions, endings.', want=('Whoosh, swoosh, swish', 'Music', 'Vehicle', 'Boom', 'Sound effect', 'Rumble'), space='hall', distance=6.0,
       dur='seconds', fall='octaves the pitch drops', dark='0 bright .. 1 dark')
def downer(rng, dur=2.2, fall=2.0, dark=0.5):
    n = n_of(dur)
    u = t_of(n) / dur
    e = gain(-44 * u ** 1.35) * np.minimum(1, t_of(n) / .012)
    f = 210 * 2 ** (-fall * (1 - (1 - u) ** 2.2))
    tone = saw_choir(rng, f, n, 12, .009, .006, bright=.62 * (1 - u) ** 1.2 * (1.2 - .7 * dark) + .05)
    sub = np.sin(TAU * np.cumsum(f * .5 * np.exp(.004 * wander(rng, n, 4))) / SR)
    air = paint2(rng, n, lambda t, fr: gain(-46 * np.clip(t / dur, 0, 1) ** 1.1) * ridge(fr, 5200 * .5 ** dark * .035 ** np.clip(t / dur, 0, 1) ** .7, 6, 6.5), shimmer=.35, rate=9, coherence=.4)
    return mix((_u(drive(tone, 1.6)) * e[:, None], 0, -4), (drive(sub, 1.8) * e, 0, -5, 0), (_u(air), 0, -3))


@sound('suck', 'motion', 'Reverse swell that is sucked into a cut: the breath before an impact.', want=('Whoosh, swoosh, swish', 'Music', 'Arrow', 'Reverberation', 'Cymbal'), space='none', finish_kw={'out': 0.004},
       dur='seconds', metal='0 pure air .. 1 reversed cymbal')
def suck(rng, dur=1.2, metal=0.5):
    n = n_of(dur)
    src = mix((thud(rng, .25, 90, 6000, .2, .06, -2, .5), 0, 0),
              (strike(rng, cymbal(rng, .5, dur * 1.1), .72, width=.9, dur=dur), 0, -14 + 15 * metal))
    y = put_in(_u(src), 'church', 14.0, -1)
    y = y[:n_of(dur * 1.05)] * np.exp(-3.2 * t_of(min(len(y), n_of(dur * 1.05))) / dur)[:, None]
    x = reverse(fit(y, n))
    air = paint2(rng, n, lambda t, f: gain(-48 * np.clip(1 - t / dur, 0, 1) ** .9) * ridge(f, 500 * 7 ** np.clip(t / dur, 0, 1) ** 2, 6, 6), shimmer=.3, rate=12, coherence=.4)
    return mix((_u(x), 0, 0), (_u(air), 0, -7))
