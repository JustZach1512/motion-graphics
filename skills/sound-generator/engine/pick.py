"""Choosing. A neural voice never gives the same thing twice, and some takes are bad. So the skill makes many, cuts each
one to the sound itself, throws away the broken ones, and hands over the best, in order."""
import numpy as np
from scipy.ndimage import median_filter

from .dsp import SR, n_of, to_db
from .finish import fade


def level(x, ms=5.0):
    """Loudness curve in dB below the loudest moment, one value every `ms`."""
    m = x.mean(1) if x.ndim == 2 else x
    k = max(1, n_of(ms / 1000))
    n = len(m) // k
    r = np.sqrt((m[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-9
    return to_db(r / r.max())


def steady(x):
    """True for textures (rain, crowd, engine): they are loud most of the time instead of hitting and fading."""
    l = level(x, 20)
    return bool(np.median(l) > -15 and np.percentile(l, 15) > -24)


def hits(x, apart=.34, rise=14.0, floor=-10.0):
    """[(start, loudest, end)] in samples for every separate hit. Things that belong together (a slam and its latch,
    a crash and its shards) stay together: a new hit has to jump up from something clearly quieter and be loud itself."""
    k = n_of(.005)
    l = level(x)
    n = len(l)
    s = np.array([l[max(0, i - 2):i + 1].max() for i in range(n)])                       # short hold, so ringing does not look like gaps
    on = []
    for i in range(n):
        before = s[max(0, i - 18):max(1, i - 1)]
        if l[i] > floor and (i < 3 or l[i] - before.min() > rise) and l[i] >= l[max(0, i - 3):i + 1].max():
            pk = i + int(np.argmax(l[i:i + 14]))
            if not on or (pk - on[-1][1]) * .005 > apart:
                valley = s[on[-1][1]:i + 1].min() if on else -99
                if not on or l[pk] - valley > rise:
                    on.append([i, pk])
            elif l[pk] > l[on[-1][1]]:
                on[-1][1] = pk
    if not on:
        on = [[0, int(np.argmax(l))]]
    out = []
    for j, (i, pk) in enumerate(on):
        a = i
        quiet = l[pk] - 40
        while a > 0 and l[a - 1] > quiet and l[a - 1] <= l[a] + 1.5 and (i - a) * .005 < .6:      # walk back down the attack
            a -= 1
        b = on[j + 1][0] if j + 1 < len(on) else n
        if j + 1 < len(on):
            b = pk + int(np.argmin(s[pk:b])) if b > pk else b
        out.append((a * k, pk * k, min(len(x), b * k)))
    return out


def harvest(x):
    """Every separate hit of a take as its own clean sound, loudest first: from a run of clicks, each click."""
    k = n_of(.005)
    l = level(x)
    floor = float(np.percentile(l, 12))                                             # the room noise of this take
    out = []
    for a, p, b in hits(x):
        i, j = p // k, b // k
        s = np.array([l[q:min(j, q + 12)].max() for q in range(i, j)]) if j > i else np.array([0.0])      # 60 ms ahead: a dip is not the end
        gone = np.nonzero(s < max(l[i] - 46, floor + 5))[0]
        e = i + int(gone[0]) + 6 if len(gone) else j
        e = min(j, max(e, i + 8))
        y = x[max(0, a - n_of(.003)):e * k]
        out.append((l[i], fade(y, .0015, min(.25, max(.02, (e - i) * .005 * .35)))))
    return [y for _, y in sorted(out, key=lambda q: -q[0])]


def begin(x):
    """Start on the sound. Takes often open with a second of quiet room before anything happens; in a game that is lag."""
    l = level(x, 10)
    p = int(np.argmax(l))
    if p < 15 or np.median(l[:p]) > -26:                                           # what comes before the peak is part of the sound
        return x
    floor = float(np.median(l[:p]))
    up = [i for i in range(p + 1) if l[i] > max(floor + 10, -36) and l[i:i + 6].mean() > floor + 5]
    i = max(0, (up[0] if up else p) - 3)
    return fade(x[n_of(i * .01):], min(.015, i * .01), 0) if i > 4 else x


def stop(x):
    """Where the model stopped writing: a steady level that drops dead near the end. Samples, or the whole length."""
    l = median_filter(level(x, 10), 9)
    n = len(l)
    drop = np.array([l[i] - l[i + 10:].max() if i + 10 < n else 0 for i in range(n)])
    bad = (drop > 11) & (l > -50) & (np.arange(n) > max(25, n * .35))
    if not bad.any():
        return len(x)
    i = int(np.nonzero(bad)[0][-1])
    while i > 0 and bad[i - 1]:                                                    # the first moment that has the cliff 100 ms ahead
        i -= 1
    b = l[max(0, i - 20):i + 1]
    still = np.std(b) < 3 and abs(np.polyfit(np.arange(len(b)), b, 1)[0]) * len(b) < 7
    return n_of((i + 7) * .01) if still else len(x)


def ending(x):
    """Give a take a natural way out. The model often stops dead on top of the room noise of the recording: start to
    fade where only that noise is left. A sound that stops at full level (a riser, a buzzer) keeps its hard stop."""
    x = x[:stop(x)]
    l = level(x, 10)
    n = len(l)
    if n < 8:
        return fade(x, 0, .005)
    l = median_filter(l, min(15, n // 2 * 2 - 1))
    end = float(np.median(l[-min(12, n // 3):]))
    if end > -14:
        return fade(x, 0, .012)
    if end < -50:
        return fade(x, 0, min(.15, n * .002))
    over = np.nonzero(l > end + 6)[0]                                              # the last moment that stands clear of the noise
    a = int(over[-1]) if len(over) else 0
    k = n_of(min(1.6, max(.08, (n - a) * .01)))
    y = x[:min(len(x), n_of(a * .01) + k)].copy()
    t = np.linspace(0, 1, min(k, len(y)))
    y[-len(t):] *= (.5 + .5 * np.cos(np.pi * t))[:, None] if y.ndim == 2 else .5 + .5 * np.cos(np.pi * t)
    return y


def grows(x):
    """True for a sound that builds up and stops at its loudest: a riser, a reversed cymbal."""
    l = median_filter(level(x, 20), 5)
    n = len(l)
    return bool(n > 15 and np.argmax(l) > .55 * n and l[-15:].max() > -5 and np.median(l[:n // 3]) < -9)


def shorten(x, seconds):
    """Cut a sound to a length. Something that grows until it stops keeps its arrival; the rest, its start."""
    n = n_of(seconds)
    if grows(x):
        l = level(x, 20)
        fall = [i for i in range(len(l) - 12) if l[i] - l[i + 3] > 12 and l[i] > -25]          # an earlier swell that broke off
        x = x[max(0, len(x) - n, (fall[-1] + 3) * n_of(.02) if fall else 0):]
        return fade(x, min(.6, len(x) / SR * .35), .004)
    if len(x) <= n:
        return x
    return fade(x[:n], 0, min(.6, seconds * .25))


def flaws(x, asked_steady=None):
    """What is wrong with a take, as [(points, words)]. Points are on the scale of the quality score."""
    F = []
    l = level(x, 10)
    n = len(l)
    if n < 6 or np.abs(x).max() < 2e-3:
        return [(9.0, 'almost silent')]
    tex = steady(x) if asked_steady is None else asked_steady
    if not tex:
        end = l[-3:].max()
        if end > -22 and not grows(x):
            F.append((min(1.6, (end + 22) * .11), 'it is cut off while still sounding: ask for more seconds'))
        first = int(np.argmax(l > -36))
        if first > 40:
            F.append((.25, f'{first / 100:.1f} seconds of near silence before the sound'))
    m = x.mean(1) if x.ndim == 2 else x
    P = np.abs(np.fft.rfft(m)) ** 2
    if P[:int(45 * len(m) / SR)].sum() > .6 * P.sum():
        F.append((.4, 'mostly rumble below 45 Hz'))
    c = np.abs(x).max()
    flat = np.mean(np.abs(x) > .985 * c)
    if flat > .004:
        F.append((min(1.0, flat * 60), 'distorted: the peaks are squared off'))
    if x.ndim == 2:
        a, b = np.sqrt((x ** 2).mean(0) + 1e-14)
        if abs(to_db(a / b)) > 9:
            F.append((.3, 'nearly all of it is on one side'))
    return F


def rank(takes, asked, listener=True, music=False, tex=None):
    """Sort takes best first. Each take is a dict with 'audio'; adds 'ear', 'flaws' and 'score'."""
    from . import ear
    ok, why = ear.available() if listener else (False, '')
    for t in takes:
        t['flaws'] = flaws(t['audio'], tex)
        t['score'] = -sum(p for p, _ in t['flaws'])
        t['ear_why'] = why
        if ok:
            o = ear.opinion(t['audio'], asked)
            t['ear'] = o
            t['score'] += o['quality'] + 6.0 * (o['match'] or 0)
    return sorted(takes, key=lambda t: -t['score'])
