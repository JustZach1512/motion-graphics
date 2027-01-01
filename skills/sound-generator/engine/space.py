"""Places. A dry sound is the loudest hint that no microphone was ever there, so almost everything goes
through a space, even if it is only the desk and the small room around a mouse click.

Indoor spaces are simulated: mirror-image reflections off six walls for the first instants, then a diffuse
tail whose level follows from the room volume and whose highs die first (walls and air absorb them).
"""
import numpy as np
from scipy import signal as _sg
from scipy.fft import irfft, rfft, rfftfreq

from .dsp import SR, TAU, conv, fit, gain, n_of, rms, t_of

C = 343.0
BANDS = np.array([63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], float)
AIR_DB_M = np.array([0.0, 0.0003, 0.001, 0.0025, 0.005, 0.010, 0.029, 0.105, 0.35])

# size in metres (x, y, height), T60 in seconds per band 63 Hz .. 16 kHz
ROOMS = {
    'booth':     ((1.6, 2.1, 2.2), (0.16, .13, .10, .08, .07, .06, .06, .05, .04)),
    'desk':      ((3.2, 3.9, 2.5), (0.30, .28, .25, .22, .20, .19, .18, .15, .11)),
    'room':      ((4.3, 5.6, 2.6), (0.45, .42, .38, .35, .33, .32, .30, .25, .18)),
    'studio':    ((8.0, 11.0, 4.6), (0.85, .80, .78, .75, .72, .68, .60, .48, .32)),
    'bathroom':  ((2.1, 2.9, 2.5), (0.60, .70, .85, .95, 1.0, .95, .80, .58, .35)),
    'corridor':  ((1.9, 17.0, 2.7), (0.9, 1.0, 1.1, 1.15, 1.1, 1.0, .85, .60, .36)),
    'garage':    ((6.5, 8.5, 3.0), (1.5, 1.45, 1.4, 1.3, 1.25, 1.15, .95, .65, .38)),
    'warehouse': ((24, 42, 10), (3.6, 3.4, 3.2, 3.0, 2.7, 2.3, 1.7, 1.0, .5)),
    'hall':      ((19, 33, 14), (2.5, 2.4, 2.3, 2.2, 2.1, 1.9, 1.5, .95, .5)),
    'church':    ((18, 48, 19), (5.2, 5.0, 4.8, 4.5, 4.0, 3.2, 2.2, 1.2, .55)),
    'cinema':    ((34, 60, 22), (4.6, 4.2, 3.6, 3.0, 2.5, 2.0, 1.4, .85, .45)),
    'cave':      ((9, 22, 7), (3.4, 3.3, 3.1, 2.8, 2.4, 1.9, 1.3, .75, .4)),
    'metal':     ((5, 14, 3.4), (1.2, 1.6, 2.1, 2.4, 2.5, 2.3, 1.8, 1.1, .5)),
}
OUTDOOR = ('outdoor', 'street', 'forest', 'canyon', 'field', 'open')     # open: for sounds that come from everywhere
SPACES = tuple(ROOMS) + OUTDOOR + ('plate', 'spring')

_cache = {}


def _bank(x):
    """Split into octave bands that sum back to the input (smooth crossovers)."""
    N = len(x) * 2
    X = rfft(x, N)
    lf = np.log2(np.maximum(rfftfreq(N, 1 / SR), 1e-3) / BANDS[0])
    k = np.arange(len(BANDS))
    out = []
    for i in k:
        w = np.clip(1 - np.abs(lf - i), 0, 1)
        if i == 0:
            w = np.where(lf < 0, 1, w)
        if i == len(BANDS) - 1:
            w = np.where(lf > i, 1, w)
        w = np.sin(w * np.pi / 2) ** 2
        out.append(irfft(X * w, N)[:len(x)])
    return out


def _room_ir(rng, size, t60, distance, order=5):
    L = np.array(size, float)
    T = np.array(t60, float)
    V = L.prod()
    S = 2 * (L[0] * L[1] + L[0] * L[2] + L[1] * L[2])
    absorb = 1 - np.exp(-0.161 * V / (S * T))
    refl = np.sqrt(np.clip(1 - absorb, 0.02, 0.995))
    ear = np.array([L[0] * rng.uniform(.38, .46), L[1] * rng.uniform(.30, .40), min(1.5, L[2] * .55)])
    ang = rng.uniform(-0.35, 0.35)
    d = min(distance, L[1] * 0.45)
    src = ear + d * np.array([np.sin(ang), np.cos(ang), rng.uniform(-.12, .05)])
    src = np.clip(src, 0.15, L - 0.15)
    d = np.linalg.norm(src - ear)
    n = n_of(T.max() * 1.15 + 0.05)
    tm = np.clip(0.0028 * np.sqrt(V) + 0.006, 0.012, 0.10)
    k = np.arange(-order, order + 1)
    trains = np.zeros((len(BANDS), n, 2))
    for ix in k:
        for iy in k:
            for iz in k:
                o = abs(ix) + abs(iy) + abs(iz)
                if o == 0 or o > order + 1:
                    continue
                idx = np.array([ix, iy, iz])
                img = np.where(idx % 2 == 0, idx * L + src, (idx + 1) * L - src)
                v = img - ear
                r = np.linalg.norm(v)
                if r / C > tm * 1.8:
                    continue
                g = refl ** o / r * gain(-AIR_DB_M * r) * np.exp(rng.normal(0, 0.18))
                lat = v[0] / r
                for c, s in ((0, -1), (1, 1)):
                    at = ((r - d) / C - s * lat * 0.00028) * SR + rng.uniform(0, 2)
                    i = int(at)
                    if 0 <= i < n - 1:
                        fr = at - i
                        h = g * (0.78 + 0.22 * s * lat)
                        trains[:, i, c] += h * (1 - fr)
                        trains[:, i + 1, c] += h * fr
    t = t_of(n)
    late_level = np.sqrt(4 * np.pi * C / V / SR)
    ramp = np.clip((t - tm * 0.45) / (tm * 0.9), 0, 1) ** 1.5
    peaky = 1 + 1.6 * np.exp(-t / (tm * 1.5))          # sparse echoes first, dense tail later
    out = np.zeros((n, 2))
    src_n = [rng.standard_normal(n) for _ in range(3)]
    src_n = [np.sign(s) * np.abs(s) ** peaky for s in src_n]
    m, a, b = (_bank(s / s.std()) for s in src_n)
    for i, fb in enumerate(BANDS):
        e = np.exp(-6.908 * t / T[i]) * late_level * ramp
        co = max(0.0, np.sinc(2 * fb * 0.22 / C)) ** 0.5
        q = np.sqrt(1 - co * co)
        late = np.stack([co * m[i] + q * a[i], co * m[i] + q * b[i]], 1) * e[:, None]
        for c in (0, 1):
            out[:, c] += _bank_one(trains[i, :, c], i) + late[:, c]
    # room modes: small rooms boom a little at a few low frequencies
    if V < 400:
        for p in ((1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 2, 0), (1, 0, 1), (2, 1, 0), (0, 0, 1)):
            f = C / 2 * np.sqrt(((np.array(p) / L) ** 2).sum())
            if f < 220:
                y = np.sin(TAU * f * t + rng.uniform(0, TAU)) * np.exp(-6.908 * t / (T[0] * 1.1))
                y *= 1 - np.exp(-t / 0.012)
                out += (y * late_level * 0.13)[:, None]
    # below its first resonances a real room leaks (doors, windows, thin walls) instead of pumping up the bass
    fc = float(np.clip(1.5 * C / V ** (1 / 3), 30, 190))
    out = _sg.sosfilt(_sg.butter(2, fc, 'high', fs=SR, output='sos'), out, axis=0)
    return out * d                                     # relative to a direct sound of 1


def _bank_one(x, i):
    N = len(x) * 2
    lf = np.log2(np.maximum(rfftfreq(N, 1 / SR), 1e-3) / BANDS[0])
    w = np.clip(1 - np.abs(lf - i), 0, 1)
    if i == 0:
        w = np.where(lf < 0, 1, w)
    if i == len(BANDS) - 1:
        w = np.where(lf > i, 1, w)
    return irfft(rfft(x, N) * np.sin(w * np.pi / 2) ** 2, N)[:len(x)]


def _smear(rng, n, at, width, level, dull):
    """One outdoor echo: a smeared cluster of arrivals, duller the farther it travelled."""
    out = np.zeros((n, 2))
    m = n_of(width * 2.2)
    i = n_of(at)
    if i + 8 >= n:
        return out
    k = np.arange(m) / m
    e = np.exp(-k * 7) * (1 - np.exp(-k * 40)) * (1 - k) ** 2
    for c in (0, 1):
        g = _sg.sosfilt(_sg.butter(1, dull, 'low', fs=SR, output='sos'), rng.standard_normal(m) * e)
        g = g / (np.sqrt((g ** 2).sum()) + 1e-12) * level
        j = i + int(rng.integers(0, 40))
        q = min(m, n - j)
        out[j:j + q, c] += g[:q]
    return out


def _open_air(rng, n, t60, level, lo, hi, onset=0.02):
    """The faint diffuse wash of any outdoor place: ground, walls and leaves scattering sound back."""
    t = t_of(n)
    sos = _sg.butter(1, [lo, hi], 'band', fs=SR, output='sos')
    e = (1 - np.exp(-t / onset)) * np.exp(-6.908 * t / t60)
    dull = np.exp(-t / (t60 * 0.35))
    out = np.zeros((n, 2))
    for c in (0, 1):
        a = _sg.sosfilt(sos, rng.standard_normal(n))
        b = _sg.sosfilt(_sg.butter(1, hi * 0.3, 'low', fs=SR, output='sos'), a)
        out[:, c] = (a * dull + b * (1 - dull)) * e
    return out / np.sqrt((out ** 2).sum(0)).mean() * level


def _outdoor_ir(rng, kind):
    if kind == 'open':                       # rain, surf, crowds of insects: no single path, so no single echo
        return _open_air(rng, n_of(1.3), 0.9, .20, 250, 3500)
    if kind == 'field':
        n, wash = n_of(0.8), (0.5, .05, 200, 4000)
        spec = [(0.0045, .0070, .30, 3500)]
    elif kind == 'outdoor':
        n, wash = n_of(1.5), (1.0, .16, 180, 3500)
        spec = [(0.0040, .0070, .34, 4000)] + [(rng.uniform(.03, .5), rng.uniform(.03, .09), rng.uniform(.02, .06),
                                               rng.uniform(1200, 3500)) for _ in range(12)]
    elif kind == 'street':
        n, wash = n_of(2.6), (1.8, .30, 150, 3200)
        spec = [(0.005, .003, .45, 7000)] + [(0.022 * k * rng.uniform(.9, 1.1) + .008, .012 + .012 * k,
                                              .30 * .80 ** k, 5200 * .88 ** k) for k in range(1, 15)]
    elif kind == 'forest':
        n, wash = n_of(2.6), (1.9, .30, 350, 3000)
        spec = [(0.0040, .0080, .28, 3500)] + [(t, .03 + t * .15, .07 * np.exp(-t / .5) * rng.uniform(.5, 1.3),
                                              3800 * np.exp(-t) + 700) for t in np.sort(rng.uniform(.02, 1.6, 40))]
    else:   # canyon
        spec = [(0.0045, .0080, .30, 3500)]
        t, g = 0.0, 0.42
        for _ in range(7):
            t += rng.uniform(.28, .62)
            g *= rng.uniform(.52, .74)
            spec.append((t, .12 + .14 * t, g, 2600 * np.exp(-t * .5) + 350))
        n, wash = n_of(t + 2.5), (4.0, .22, 120, 1800)
    return sum(_smear(rng, n, *s) for s in spec) + _open_air(rng, n, *wash)


def _plate_ir(rng, t60=1.9):
    """Studio plate: dense at once, highs arrive first (bending waves), bright and smooth."""
    n = n_of(t60 * 1.2)
    t = t_of(n)
    out = np.zeros((n, 2))
    for c in (0, 1):
        for i, b in enumerate(_bank(rng.standard_normal(n))):
            out[:, c] += b * np.exp(-6.908 * t / (t60 * (1.15 - 0.085 * i)))
        N = 2 * n
        f = rfftfreq(N, 1 / SR)
        ph = -TAU * 0.5 * np.sqrt(np.maximum(f, 30))      # group delay 0.25/sqrt(f)
        out[:, c] = irfft(rfft(out[:, c], N) * np.exp(1j * ph), N)[:n]
    return out / np.sqrt((out ** 2).sum(0)).mean() * 0.9


def _spring_ir(rng):
    n = n_of(2.4)
    N = 2 * n
    f = rfftfreq(N, 1 / SR)
    out = np.zeros((n, 2))
    for c in (0, 1):
        for T0 in (0.037 + 0.002 * c, 0.043 - 0.0015 * c):
            H = np.zeros(len(f), complex)
            for k in range(1, 26):
                tau = T0 * k * (1 + 1.1 * (np.minimum(f, 4400) / 4400) ** 2)
                H += 0.80 ** k * np.exp(-1j * TAU * np.cumsum(tau) * (f[1] - f[0])) * (-1) ** k
            H *= 1 / np.sqrt(1 + (f / 4300) ** 12) * (f > 90)
            out[:, c] += irfft(H, N)[:n]
    return out / np.sqrt((out ** 2).sum(0)).mean() * 0.8


def impulse(name, distance=1.0, seed=1):
    """Impulse response of a place (without the direct sound), ready for conv()."""
    key = (name, round(distance, 2), seed)
    if key not in _cache:
        rng = np.random.default_rng([seed, sum(map(ord, name))])
        if name in ROOMS:
            _cache[key] = _room_ir(rng, *ROOMS[name], distance)
        elif name in OUTDOOR:
            _cache[key] = _outdoor_ir(rng, name)
        elif name == 'plate':
            _cache[key] = _plate_ir(rng)
        elif name == 'spring':
            _cache[key] = _spring_ir(rng)
        else:
            raise ValueError(f"unknown space '{name}'. Options: {', '.join(SPACES)}")
    return _cache[key]


def put_in(x, name='room', distance=1.0, wet=0.0, predelay=0.0, seed=1, tail=None):
    """Put a sound in a place. distance (metres) sets how much room you hear relative to the direct sound,
    exactly as moving a microphone back does. wet trims the room in dB. tail limits the added seconds."""
    if name in (None, 'none', 'dry'):
        return x
    h = impulse(name, distance, seed)
    if tail is not None and n_of(tail) < len(h):
        m = n_of(tail)
        h = h[:m] * (np.cos(np.linspace(0, np.pi / 2, m)) ** 0.7)[:, None]
    w = conv(x, h) * gain(wet)
    if predelay:
        w = np.concatenate([np.zeros((n_of(predelay), 2)), w])
    dry = x if x.ndim == 2 else np.stack([x, x], 1)
    w[:len(dry)] += dry
    return w
