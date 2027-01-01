"""Signal primitives.

Conventions used everywhere in the engine
  * 48 kHz, float64. Mono is shape (n,), stereo is shape (n, 2).
  * Times are seconds, levels are dB, frequencies are Hz.
  * Anything random takes a numpy Generator `rng` first, so a seed always
    gives the same take and a different seed gives a different take.
"""
import numpy as np
from scipy import signal as _sg
from scipy.fft import irfft, next_fast_len, rfft, rfftfreq
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

SR = 48000
TAU = 2 * np.pi


# ---------------------------------------------------------------- basics

def n_of(sec):
    """Seconds -> samples."""
    return max(1, int(round(sec * SR)))


def t_of(n):
    """Time axis in seconds for n samples."""
    return np.arange(n) / SR


def gain(db):
    """dB -> linear gain."""
    return 10.0 ** (np.asarray(db, float) / 20.0)


def to_db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-12))


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)) + 1e-30))


def unit(x):
    """Scale to peak 1."""
    p = np.abs(x).max()
    return x / p if p > 0 else x


def unit_rms(x):
    return x / rms(x)


def mono(x):
    return x if x.ndim == 1 else x.mean(1)


def stereo(x, pan=0.0):
    """Mono -> stereo with an equal-power pan (-1 left .. 1 right). Stereo input gets a balance."""
    th = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    l, r = np.cos(th) * np.sqrt(2), np.sin(th) * np.sqrt(2)
    if x.ndim == 1:
        return np.stack([x * l, x * r], 1)
    return np.stack([x[:, 0] * np.minimum(l, 1.0), x[:, 1] * np.minimum(r, 1.0)], 1)


def fit(x, n):
    """Trim or zero-pad to n samples."""
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros((n - len(x),) + x.shape[1:])])


def fade(x, a=0.002, b=0.01):
    """Raised-cosine fade in (a seconds) and out (b seconds)."""
    x = np.array(x, float)
    na, nb = min(n_of(a), len(x)), min(n_of(b), len(x))
    sh = (-1,) + (1,) * (x.ndim - 1)
    if a > 0:
        x[:na] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(na) / na)).reshape(sh)
    if b > 0:
        x[-nb:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(1, nb + 1) / nb)).reshape(sh)
    return x


def mix(*layers, n=None):
    """Sum layers. Each layer is a signal or a tuple (signal, at_seconds=0, gain_db=0, pan=0).

    The result is stereo as soon as one layer is stereo or panned."""
    L = []
    for l in layers:
        if l is None:
            continue
        l = l if isinstance(l, tuple) else (l,)
        x, at, db, pan = (l + (0.0, 0.0, None)[len(l) - 1:]) if len(l) < 4 else l[:4]
        L.append((x, max(0, int(round(at * SR))), gain(db), pan))
    wide = any(x.ndim == 2 or p is not None for x, _, _, p in L)
    N = n or max(len(x) + i for x, i, _, _ in L)
    out = np.zeros((N, 2)) if wide else np.zeros(N)
    for x, i, g, p in L:
        if i >= N:
            continue
        if wide:
            x = stereo(x, p or 0.0) if (x.ndim == 1 or p) else x
        x = x[:N - i]
        out[i:i + len(x)] += x * g
    return out


def place(out, x, at, g=1.0):
    """Add x into out (same number of channels) starting at sample index `at`. Clips at the edges."""
    a = max(0, at)
    b = min(len(out), at + len(x))
    if b > a:
        out[a:b] += x[a - at:b - at] * g


# ---------------------------------------------------------------- control curves

def curve(n, pts, log=False):
    """Smooth monotone curve through [(seconds, value), ...]. log=True for frequencies and gains."""
    t = np.array([p[0] for p in pts], float)
    v = np.array([p[1] for p in pts], float)
    t = t + np.arange(len(t)) * 1e-9
    if log:
        v = np.log(np.maximum(v, 1e-9))
    y = PchipInterpolator(t, v)(np.clip(t_of(n), t[0], t[-1]))
    return np.exp(y) if log else y


def decay(n, t60):
    """Exponential decay that falls 60 dB in t60 seconds."""
    return np.exp(-6.908 * t_of(n) / t60)


def wander(rng, n, rate=3.0, rough=1.0, span=5, sr=SR):
    """Organic control signal (mean 0, std 1). Slow drift below `rate` Hz plus finer and finer detail
    above it. This is what replaces LFOs: it never repeats."""
    hi = rate * 2.0 ** span
    cr = float(np.clip(12 * hi, 100, sr))
    dur = n / sr + 1.0 / cr
    m = int(max(dur, 6.0 / rate) * cr) + 16
    N = next_fast_len(m)
    f = rfftfreq(N, 1 / cr)
    H = 1.0 / (1 + (f / rate) ** 2) ** (0.5 + rough / 2) * (f < hi)
    H[0] = 0
    y = irfft(rfft(rng.standard_normal(N)) * H, N)
    y = (y - y.mean()) / (y.std() + 1e-12)
    k = rng.integers(0, max(1, N - int(dur * cr) - 4))
    return np.interp(np.arange(n) * cr / sr, np.arange(N - k), y[k:])


def alive(rng, x, depth_db=1.5, rate=9.0):
    """Break up a too-perfect envelope with irregular level changes."""
    g = gain(depth_db * wander(rng, len(x), rate))
    return x * (g if x.ndim == 1 else g[:, None])


def poisson(rng, rate, dur, rmax=None):
    """Event times of a Poisson process. rate is a number or a function of time (events per second)."""
    if callable(rate):
        rmax = rmax or float(np.max(rate(np.linspace(0, dur, 500)))) * 1.05 + 1e-9
        t = np.sort(rng.uniform(0, dur, rng.poisson(rmax * dur)))
        return t[rng.uniform(0, rmax, len(t)) < rate(t)]
    return np.sort(rng.uniform(0, dur, rng.poisson(rate * dur)))


# ---------------------------------------------------------------- noise

def noise(rng, n, tilt=0.0, lo=20.0, hi=20000.0):
    """Gaussian noise, rms 1, falling `tilt` dB per octave (0 white, -3 pink, -6 brown) between lo and hi."""
    N = next_fast_len(n + 2048)
    f = rfftfreq(N, 1 / SR)
    f[0] = f[1]
    H = (f / 1000.0) ** (tilt / 6.0206)
    H = H / np.sqrt(1 + (lo / f) ** 6) / np.sqrt(1 + (f / hi) ** 10)
    return unit_rms(irfft(rfft(rng.standard_normal(N)) * H, N)[:n])


def wide_noise(rng, n, tilt=0.0, lo=20.0, hi=20000.0, coherence=0.5, mono_below=180.0):
    """Stereo noise like a pair of real microphones: lows identical on both sides, highs different."""
    m, a, b = (noise(rng, n, tilt, lo, hi) for _ in range(3))
    c, d = np.sqrt(coherence), np.sqrt(1 - coherence)
    l, r = c * m + d * a, c * m + d * b
    return mono_lows(np.stack([l, r], 1), mono_below)


def mono_lows(x, fc=180.0):
    """Collapse the lows to the centre (phones, subwoofers and real rooms all do this)."""
    if x.ndim == 1:
        return x
    sos = _sg.butter(2, fc, 'low', fs=SR, output='sos')
    side = (x[:, 0] - x[:, 1]) / 2
    side = side - _sg.sosfilt(sos, side)
    m = x.mean(1)
    return np.stack([m + side, m - side], 1)


def _turbulence(rng, T, hop, f, depth, rate):
    """Log-normal gain field (frames x bins): eddies that are faster and smaller at high frequencies."""
    B = 26
    fb = np.geomspace(60, 18000, B)
    g = np.empty((T, B))
    dt = hop / SR
    common = wander(rng, max(2, int(T * dt * 400)), rate * 0.25, 0.6, 3, 400)     # the whole gust breathes, slowly and a little
    common = np.interp(np.linspace(0, len(common) - 1, T), np.arange(len(common)), common)
    for b in range(B):
        r = rate * (fb[b] / 800.0) ** 0.55
        y = gaussian_filter1d(rng.standard_normal(T + 64), max(0.3, 1 / (TAU * r) / dt))[32:32 + T]
        g[:, b] = y / (y.std() + 1e-9)
    g = gaussian_filter1d(g, 0.8, axis=1)
    g = g / (g.std() + 1e-9) * 0.95 + common[:, None] * 0.25
    lf = np.log(np.maximum(f, 40.0))
    W = np.zeros((B, len(f)))
    j = np.clip(np.searchsorted(np.log(fb), lf) - 1, 0, B - 2)
    w = np.clip((lf - np.log(fb)[j]) / (np.log(fb)[j + 1] - np.log(fb)[j]), 0, 1)
    k = np.arange(len(f))
    W[j, k] = 1 - w
    W[j + 1, k] += w
    return np.exp(depth * (g @ W) - 0.5 * depth ** 2)


def paint(rng, n, mag, nfft=1024, shimmer=0.0, rate=10.0, src=None):
    """Sculpt sound freely in time AND frequency. The workhorse for air, water, fire, friction...

    mag(t, f) returns a linear magnitude; t has shape (T,1) in seconds, f has shape (1,F) in Hz.
    shimmer is turbulence depth: 0.3 calm air, 0.5 natural, 0.8 violent. It is the difference between
    'filtered white noise' and something that moves. src defaults to white noise; pass any mono signal
    to use paint as a time-varying filter. Use nfft=256 for fast transients, 2048+ for slow lows."""
    hop = nfft // 4
    pad = nfft
    T = (n + 2 * pad) // hop + 1
    L = (T - 1) * hop + nfft
    if src is None:
        x = rng.standard_normal(L)
    else:
        x = np.zeros(L)
        x[pad:pad + min(len(src), L - pad)] = src[:L - pad]
    win = _sg.get_window('hann', nfft)
    f = rfftfreq(nfft, 1 / SR)
    t = (np.arange(T) * hop + nfft / 2 - pad) / SR
    F = _turbulence(rng, T, hop, f, shimmer, rate) if shimmer > 0 else None
    out = np.zeros(L + 4 * nfft)
    fr = np.lib.stride_tricks.sliding_window_view(x, nfft)[::hop]
    for a in range(0, T, 1024):
        a4 = a - a % 4
        b = min(T, a + 1024)
        M = mag(t[a:b, None], f[None, :])
        if F is not None:
            M = M * F[a:b]
        y = irfft(rfft(fr[a:b] * win, axis=1) * M, nfft, axis=1) * win
        for k in range(4):
            s = y[k::4]
            i = (a + k) * hop
            out[i:i + s.size] += s.ravel()
    return out[pad:pad + n] / 1.5


def paint2(rng, n, mag, coherence=0.55, mono_below=180.0, **kw):
    """Stereo paint(): shared centre plus independent sides, lows in the centre."""
    m = paint(rng, n, mag, **kw)
    a, b = paint(rng, n, mag, **kw), paint(rng, n, mag, **kw)
    c, d = np.sqrt(coherence), np.sqrt(1 - coherence)
    return mono_lows(np.stack([c * m + d * a, c * m + d * b], 1), mono_below)


def ridge(f, fc, lo_slope=9.0, hi_slope=7.0):
    """Skewed spectral hump centred on fc, for use inside paint(). Slopes in dB per octave.
    Moving air falls off gently above its centre, so keep hi_slope around 5-9."""
    x = np.log2(np.maximum(f, 1.0) / fc)
    k = 2.2
    up = np.logaddexp(0, -x * k) / k
    dn = np.logaddexp(0, x * k) / k
    return gain(-(lo_slope * up + hi_slope * dn))


# ---------------------------------------------------------------- filters

def _sos(x, sos):
    return _sg.sosfilt(sos, x, axis=0)


def lp(x, fc, order=2):
    return _sos(x, _sg.butter(order, min(fc, SR * 0.49), 'low', fs=SR, output='sos'))


def hp(x, fc, order=2):
    return _sos(x, _sg.butter(order, fc, 'high', fs=SR, output='sos'))


def bp(x, lo, hi, order=2):
    return _sos(x, _sg.butter(order, [lo, min(hi, SR * 0.49)], 'band', fs=SR, output='sos'))


def peak_eq(x, f, db, q=1.0):
    """Bell EQ."""
    A, w = 10 ** (db / 40), TAU * f / SR
    al, c = np.sin(w) / (2 * q), np.cos(w)
    b = [1 + al * A, -2 * c, 1 - al * A]
    a = [1 + al / A, -2 * c, 1 - al / A]
    return _sg.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def eq(x, pts, taps=4096):
    """Minimum-phase EQ from [(Hz, dB), ...], smooth between the points. No pre-ringing."""
    f = rfftfreq(taps, 1 / SR)
    lf = np.log([p[0] for p in pts])
    d = PchipInterpolator(lf, [p[1] for p in pts])(np.clip(np.log(np.maximum(f, 1)), lf[0], lf[-1]))
    full = np.concatenate([d, d[-2:0:-1]]) * np.log(10) / 20
    cep = np.fft.ifft(full).real
    cep[1:taps // 2] *= 2
    cep[taps // 2 + 1:] = 0
    h = np.fft.ifft(np.exp(np.fft.fft(cep))).real
    h[-taps // 4:] *= np.linspace(1, 0, taps // 4)
    return conv(x, h)[:len(x)]


def conv(x, h):
    """Full convolution. Any mix of mono and stereo (stereo with stereo is channel by channel)."""
    if x.ndim == 1 and h.ndim == 1:
        return _sg.fftconvolve(x, h)
    X = x if x.ndim == 2 else np.stack([x, x], 1)
    H = h if h.ndim == 2 else np.stack([h, h], 1)
    return np.stack([_sg.fftconvolve(X[:, c], H[:, c]) for c in (0, 1)], 1)


# ---------------------------------------------------------------- colour and dynamics

def drive(x, amount=1.0, bias=0.12, over=4):
    """Analogue-style saturation (oversampled, slightly asymmetric). amount 0.5 warm, 2 dirty, 6 crushed.
    Keeps the input peak level."""
    p = np.abs(x).max() + 1e-12
    y = _sg.resample_poly(x / p, over, 1, axis=0)
    y = np.tanh(amount * (y + bias * y * y)) / np.tanh(amount)
    y = _sg.resample_poly(y, 1, over, axis=0)[:len(x)]
    y = y - np.mean(y, axis=0)
    return y / (np.abs(y).max() + 1e-12) * p


def _follow(e_db, release_db_s):
    """Peak follower with an exact constant release, vectorised."""
    c = release_db_s / SR
    k = np.arange(len(e_db)) * c
    return np.maximum.accumulate(e_db + k) - k


def squash(x, thresh=-18.0, ratio=3.0, attack=0.004, release=0.12):
    """Compressor relative to the input peak. Adds density and glues layers together."""
    p = np.abs(x).max() + 1e-12
    e = np.abs(x if x.ndim == 1 else x.max(1)) / p
    e = to_db(maximum_filter1d(e, 48) + 1e-6)
    e = _follow(e, 20 / release)
    gr = -np.maximum(0, e - thresh) * (1 - 1 / ratio)
    gr = _sg.lfilter([1 - np.exp(-1 / (attack * SR))], [1, -np.exp(-1 / (attack * SR))], gr)
    g = gain(gr)
    return x * (g if x.ndim == 1 else g[:, None])


def limit(x, ceiling=1.0, look=0.0015, release=0.08):
    """Transparent look-ahead limiter: nothing ever passes the ceiling."""
    e = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    w = 2 * n_of(look) + 1
    need = np.minimum(1.0, ceiling / np.maximum(maximum_filter1d(e, 2 * w + 1), 1e-9))
    gr = -_follow(-to_db(need), 20 / release)
    h = np.hanning(w + 2)[1:-1]
    g = np.convolve(np.pad(gain(gr), (w // 2, w // 2), 'edge'), h / h.sum(), 'valid')
    return x * (g if x.ndim == 1 else g[:, None])


# ---------------------------------------------------------------- time and pitch

def read_at(x, pos, taps=16):
    """Read mono x at fractional sample positions with windowed-sinc interpolation."""
    i = np.floor(pos).astype(int)
    fr = pos - i
    k = np.arange(-taps // 2 + 1, taps // 2 + 1)
    out = np.zeros(len(pos))
    X = np.pad(x, (taps, taps))
    for a in range(0, len(pos), 65536):
        s = slice(a, a + 65536)
        d = fr[s, None] - k[None, :]
        w = np.sinc(d) * (0.5 + 0.5 * np.cos(np.pi * np.clip(d / (taps / 2), -1, 1)))
        out[s] = (X[np.clip(i[s, None] + k[None, :] + taps, 0, len(X) - 1)] * w).sum(1)
    return out


def varispeed(x, rate):
    """Play x at a changing speed (pitch follows, like tape). rate is a number or an array per output sample."""
    if np.ndim(rate) == 0:
        rate = np.full(int(len(x) / rate), float(rate))
    pos = np.concatenate([[0.0], np.cumsum(rate)[:-1]])
    pos = pos[pos < len(x) - 1]
    if x.ndim == 1:
        return read_at(x, pos)
    return np.stack([read_at(x[:, 0], pos), read_at(x[:, 1], pos)], 1)


def flyby(x, n=None, near=1.2, speed=18.0, at=0.5, side=1, ground=0.35, height=1.3, ear=0.20):
    """Move a mono sound past a listener on a straight line: Doppler shift, 1/r level, air absorption,
    left-right travel and the sliding comb filter of the ground reflection.

    near: closest distance in metres; speed in m/s; at: seconds of closest approach; side: 1 left-to-right,
    -1 right-to-left."""
    n = n or len(x)
    c = 343.0
    t = t_of(n)
    X = side * speed * (t - at)
    out = np.zeros((n, 2))
    dull = lp(x, 2600, 1)
    r0 = np.sqrt(X ** 2 + near ** 2)
    far = np.clip((r0 - near) / 30.0, 0, 0.9)
    for ch, ex in ((0, -ear / 2), (1, ear / 2)):
        for refl, g in ((0.0, 1.0), (1.0, ground)):
            r = np.sqrt((X - ex) ** 2 + near ** 2 + (2 * height * refl) ** 2)
            pos = (t - (r - near) / c) * SR
            y = read_at(x, pos) * (1 - far) + read_at(dull, pos) * far
            shade = 1.0
            if not refl:
                s = X / r0 * (1 if ch else -1)
                shade = 0.72 + 0.28 * s
            out[:, ch] += y * g * (near / r) * shade
    return out


def reverse(x):
    return x[::-1].copy()


def envelope(x, ms=5.0):
    """Smoothed amplitude envelope of a signal."""
    e = np.abs(mono(x))
    return np.sqrt(np.maximum(gaussian_filter1d(e ** 2, ms * SR / 1000), 0))
