"""Finding the pulse of a piece of music and the place where it can turn back on itself without anyone noticing."""
import numpy as np
from scipy.signal import resample_poly

from .dsp import SR, n_of

_HOP = 240                                                                  # at 24 kHz: 10 ms


def _bands(x):
    """Log energy in 48 bands and the 12 notes, every 10 ms."""
    m = x.mean(1) if x.ndim == 2 else x
    m = resample_poly(m, 1, 2)
    N = 2048
    m = np.pad(m, N // 2)
    F = np.lib.stride_tricks.sliding_window_view(m, N)[::_HOP] * np.hanning(N)
    P = np.abs(np.fft.rfft(F, axis=1)) ** 2
    f = np.fft.rfftfreq(N, 1 / 24000)
    e = np.geomspace(45, 11000, 49)
    idx = np.searchsorted(e, f) - 1
    B = np.stack([P[:, idx == i].sum(1) if (idx == i).any() else np.zeros(len(P)) for i in range(48)], 1)
    note = np.round(12 * np.log2(np.maximum(f, 1) / 440)).astype(int) % 12
    use = (f > 90) & (f < 2500)
    C = np.stack([P[:, use & (note == i)].sum(1) for i in range(12)], 1)
    return np.log1p(B / (B.mean() + 1e-12) * 20), np.sqrt(C)


def pulse(x):
    B, _ = _bands(x)
    o = np.maximum(0, np.diff(B, axis=0, prepend=B[:1])).sum(1)
    k = 40
    o = o - np.convolve(np.pad(o, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    return np.maximum(0, o)


def tempo(x, asked=None):
    """(beats per minute, how clear the pulse is from 0 to 1, time of a beat in seconds). Looks near `asked` when given."""
    o = pulse(x)
    n = len(o)
    o = o - o.mean()
    S = np.fft.rfft(o, 2 * n)
    ac = np.fft.irfft(np.abs(S) ** 2)[:n] / np.arange(n, 0, -1)
    ac = ac / (ac[0] + 1e-12)
    lag = np.arange(n)

    def comb(b):
        t = np.arange(1, max(2, min(17, int(n * .8 * b / 6000)))) * 6000 / b
        return float(np.mean(np.interp(t, lag, ac)))
    grid = np.arange(asked * .95, asked * 1.05, .05) if asked else np.arange(60, 180, .1)
    s = np.array([comb(b) for b in grid])
    if not asked:
        s = s * np.exp(-.5 * (np.log2(grid / 115) / .9) ** 2)
    b = float(grid[int(np.argmax(s))])
    per = 6000 / b
    ph = np.arange(0, per, 1.0)
    at = np.array([np.interp(np.arange(p, n - 1, per), lag, o).mean() for p in ph])
    return round(b, 2), float(np.clip(s.max() * 2, 0, 1)), float(ph[int(np.argmax(at))] / 100)


def turn(x, bpm, beat0=0.0, per_bar=4, want=None, exact=False, skip=0.5):
    """The best loop inside x: (start, length in samples, bars, likeness 0..1). It compares the music around every beat
    with the music N bars later, in notes, colour and loudness, and picks the pair that matches best. want: bars wished
    for; exact=False also considers a few bars more or less when they turn back better."""
    B, C = _bands(x)
    F = np.concatenate([B / (np.linalg.norm(B, axis=1, keepdims=True) + 1e-9), 1.2 * C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-9)], 1)
    F = F / np.linalg.norm(F, axis=1, keepdims=True)
    m = x.mean(1) if x.ndim == 2 else x
    k = n_of(.01)
    E = np.sqrt((m[:len(m) // k * k].reshape(-1, k) ** 2).mean(1)) + 1e-5
    w = 40
    E = 20 * np.log10(np.convolve(np.pad(E, w, mode='edge'), np.ones(2 * w + 1) / (2 * w + 1), 'valid'))
    n = min(len(F), len(E))
    F, E = F[:n], E[:n]
    beat = 6000 / bpm
    bar = beat * per_bar
    body = np.percentile(E, 70)
    alive = np.nonzero(E > body - 14)[0]
    last = int(alive[-1]) + 1 if len(alive) else n                                     # leave out the fade at the end
    if want and not exact:
        sizes = sorted({q for q in (want, want + 4, want - 4, want + 8, want // 2, want * 3 // 4) if q >= min(4, want)}, reverse=True)
    else:
        sizes = [want] if want else [32, 24, 16, 12, 8, 4, 2]
    best = None
    wide = int(bar)
    for bars in sizes:
        D = bars * bar
        if skip * 100 + D + beat > last:
            continue
        d = int(round(D))
        same = np.sum(F[:n - d] * F[d:], 1)
        apart = np.abs(E[:n - d] - E[d:])
        for t in np.arange(beat0 * 100 % beat, last - D - 1, beat):
            if t < skip * 100:
                continue
            i = int(round(t))
            a, b = max(0, i - wide), min(n - d, i + wide)
            if b - a < wide // 2:
                continue
            q = float(same[a:b].mean())
            quiet = max(0.0, body - 5 - E[i:i + wide].mean())                           # an intro is a bad place to come back to
            s = q - .012 * float(apart[a:b].mean()) - .02 * quiet - (.08 * abs(np.log2(bars / want)) if want else -.012 * np.log2(bars))
            if best is None or s > best[0]:
                best = (s, int(round(t * SR / 100)), int(round(D * SR / 100)), bars, q)
    return best[1:] if best else None


def close(x, start, length, seam=.03):
    """Cut the loop out and melt its last moments into what came just before its start."""
    k = min(n_of(seam), start)
    y = x[start:start + length].copy()
    if k > 8 and len(y) > 2 * k:
        th = np.linspace(0, np.pi / 2, k)[:, None]
        y[-k:] = y[-k:] * np.cos(th) + x[start - k:start] * np.sin(th)
    return y


def kept(x, tune):
    """How much of a tune survives in x, 0 to 1: the notes heard at each moment against the notes of the tune, compared
    with what two unrelated moments of the same piece would share by chance."""
    k = 12                                                                            # 120 ms steps
    A, B = (np.sqrt(_bands(q)[1]) for q in (x, tune))
    n = min(len(A), len(B)) // k * k
    A, B = (q[:n].reshape(-1, k, 12).mean(1) for q in (A, B))
    A, B = ((q - q.mean(1, keepdims=True)) for q in (A, B))
    A, B = (q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9) for q in (A, B))
    same = float(np.mean(np.sum(A * B, 1)))
    other = float(np.mean([np.mean(np.sum(A * np.roll(B, int(len(B) * s) + 3, axis=0), 1)) for s in (.21, .37, .58, .79)]))
    top = float(np.mean([np.mean(np.sum(B * np.roll(B, int(len(B) * s) + 3, axis=0), 1)) for s in (.21, .37, .58, .79)]))
    return float(np.clip((same - other) / max(1 - top, .2), 0, 1))


def weave(x, want, reach=None, seam=.8):
    """Loop for backgrounds: look for two moments about `want` seconds apart that sound alike (the same point of a wave,
    of a heartbeat, of a gust) and melt one into the other. Returns a loop of `want` seconds, give or take `reach`
    (an eighth by default)."""
    reach = reach or min(1.2, want / 8)
    B, _ = _bands(x)
    k = 5
    n = len(B) // k
    B = B[:n * k].reshape(n, k, -1).mean(1)                                             # every 50 ms
    f = int(round(seam * 20))
    best = None
    for d in range(max(f + 2, int((want - reach) * 20)), int((want + reach) * 20) + 1):
        if n - d - f < 1:
            break
        q = np.abs(B[:n - d] - B[d:]).mean(1)
        q = np.convolve(q, np.ones(f) / f, 'valid')                                      # the stretch that will be melted: f steps before the start
        i = int(np.argmin(q[:max(1, n - d - f)]))
        s = q[i] * (1 + .25 * abs(d / 20 - want) / reach)
        if best is None or s < best[0]:
            best = (s, i + f, d)
    if best is None:
        from .finish import loop
        return loop(x, min(seam, len(x) / SR * .2))
    a, d, m = best[1] * SR // 20, best[2] * SR // 20, n_of(seam)
    a = max(a, m)
    d = min(d, len(x) - a)
    y = x[a:a + d].copy()
    th = np.linspace(0, np.pi / 2, m)[:, None]
    out, into = y[-m:], x[a - m:a]
    c = float(np.clip((out * into).sum() / (np.sqrt((out ** 2).sum() * (into ** 2).sum()) + 1e-12), 0, 1))
    g, h = np.cos(th), np.sin(th)
    y[-m:] = (out * g + into * h) / np.sqrt(1 + 2 * c * g * h)                           # the level stays put whether they are alike or not
    return y
