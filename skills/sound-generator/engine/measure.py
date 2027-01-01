"""Instead of ears: measurements, a picture, and the tells that give synthetic sound away.

Claude cannot hear. Every take is therefore measured, drawn, and (optionally) shown to an independent
classifier (ear.py). None of this proves a sound is good; it catches most of what makes one bad."""
import numpy as np
from scipy import signal as _sg
from scipy.ndimage import uniform_filter1d

from .dsp import SR, mono, to_db
from .finish import loudness, true_peak

BANDS = [(40, 120, 'sub'), (120, 400, 'low'), (400, 1500, 'mid'), (1500, 5000, 'presence'), (5000, 16000, 'air')]


def measure(x):
    """Numbers that describe a take."""
    m = mono(x)
    e = np.sqrt(uniform_filter1d(m ** 2, 480) + 1e-14)
    on = e > e.max() * 0.0316
    i, mo = loudness(x)
    sp = [10 * np.log10(np.mean(_sg.sosfilt(_sg.butter(4, [a, b], 'band', fs=SR, output='sos'), m) ** 2) + 1e-14) for a, b, _ in BANDS]
    sp = np.array(sp) - max(sp)
    f, _, Z = _sg.stft(m, SR, nperseg=2048, noverlap=1536)
    P = np.abs(Z) ** 2
    act = P.sum(0) > P.sum(0).max() * 1e-3
    A = P[:, act] + 1e-16
    flat = float(np.exp(np.log(A[20:700]).mean()) / A[20:700].mean())
    # how much energy sits in lines that do not move at all
    top = np.sort(A / A.sum(0), 0)[-3:].sum(0).mean() if A.shape[1] else 0
    steady = 0.0
    if A.shape[1] > 12:
        k = A.mean(1).argsort()[-3:]
        fr = 10 * np.log10(A[k])
        steady = float(np.mean([np.std(np.diff(q, 2)) < 0.25 for q in fr]))
    c = 1.0
    if x.ndim == 2 and x[:, 0].std() > 0 and x[:, 1].std() > 0:
        c = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1])
    cen = float((f[:, None] * A).sum() / A.sum())
    return {'seconds': round(len(m) / SR, 3), 'starts_at_ms': round(1000 * int(np.argmax(np.abs(m) > np.abs(m).max() * 0.1)) / SR, 1), 'peak_at_s': round(int(np.argmax(e)) / SR, 3),
            'active_s': round(float(on.sum() / SR), 2), 'lufs': round(i, 1), 'loudest_lufs': round(mo, 1), 'true_peak_db': round(true_peak(x), 1), 'centroid_hz': round(cen),
            **{f'{n}_db': round(float(v)) for (_, _, n), v in zip(BANDS, sp)}, 'noisiness': round(flat, 3), 'line_energy': round(float(top), 2), 'frozen_lines': round(steady, 2), 'stereo_match': round(c, 2)}


def tells(x, loop=False, music=False):
    """Plain-language warnings: what would make a listener say 'a computer made that'."""
    w = []
    q = measure(x)
    m = mono(x)
    n = len(m)
    if q['line_energy'] > 0.93 and q['frozen_lines'] > 0.6 and q['active_s'] > 0.12 and not music:
        w.append('a bare tone carries everything: strike a body() instead of an oscillator, or add contact noise and a place')
    if abs(q['stereo_match']) > 0.9995 and q['active_s'] > 0.15 and not music:
        w.append('mono, left and right are identical: right for a sound placed in 3D in a game; otherwise give it width or a place')
    if q['stereo_match'] < -0.35:
        w.append('left and right cancel each other: it will vanish on a phone. Lower width')
    if not music and max(q['mid_db'], q['presence_db']) < -24:
        w.append('almost everything is below 400 Hz: a phone will play silence. Add a mid layer or grit=0.3')
    if q['noisiness'] > 0.55 and q['air_db'] > -3:
        w.append('flat white hiss: real noise falls off towards the top. Use tilt=-3 or ridge() in paint()')
    k = n // 480
    if k > 60 and not loop and not music:
        r = np.sqrt((m[:k * 480].reshape(k, 480) ** 2).mean(1)) + 1e-9
        d = to_db(r)
        a = int(np.argmax(r))
        seg = d[a + 4:][d[a + 4:] > d[a] - 42]
        if len(seg) > 40:
            fit_ = np.polyval(np.polyfit(np.arange(len(seg)), seg, 1), np.arange(len(seg)))
            if np.std(seg - fit_) < 0.35:
                w.append('the decay is a ruler-straight exponential: use alive() or more modes')
        gaps = (r < 10 ** (-88 / 20)).mean()
        if gaps > 0.15:
            w.append('digital black between events: give the recording a floor (floor=-50)')
    if k > 90 and not loop and not music:                 # one loud tick long after everything has died down
        e = np.sqrt(uniform_filter1d(m ** 2, 96) + 1e-14)
        pk = int(np.argmax(e))
        c = e[:len(e) // 480 * 480].reshape(-1, 480)
        bg = np.array([np.median(c[max(0, i - 10):i + 11]) for i in range(len(c))])
        top = c.max(1)
        late = np.arange(len(c)) > (pk + .35 * n) / 480
        bad = late & (top > e.max() * .08) & (top > bg * 20)
        if 0 < bad.sum() <= 3:
            w.append(f'a lone tick at {np.argmax(bad) / 100:.2f} s stands far above the tail: fine if something lands there, otherwise use another seed')
    if loop:
        j = np.concatenate([x[-2400:], x[:2400]])
        h = np.abs(np.diff(mono(j), 2))
        if h[2380:2420].max() > 6 * np.percentile(h, 99.5) + 1e-6:
            w.append('the loop clicks at the seam')
        a, b = np.sqrt((x[-24000:] ** 2).mean()), np.sqrt((x[:24000] ** 2).mean())
        if abs(to_db(a / (b + 1e-12))) > 9 and not music:
            w.append('the level jumps at the loop point')
    if q['true_peak_db'] > -0.3:
        w.append('peaks above -0.3 dBTP: it may clip after MP3 or AAC encoding')
    if np.abs(m.mean()) > 0.01:
        w.append('DC offset')
    return w


def picture(x, path, title=''):
    """Spectrogram (log frequency) with the level curve on top. Look at it: you can see what you cannot hear."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    draw([x], path, [title], 1, (8, 4))


_FB = np.geomspace(30, 20000, 240)


def _logspec(x, cols=900):
    m = mono(x)
    img = None
    for nf, lo, hi in ((4096, 0, 400), (1024, 400, 3000), (512, 3000, 24000)):
        hop = max(32, len(m) // cols)
        f, t, Z = _sg.stft(np.pad(m, nf // 2), SR, nperseg=nf, noverlap=nf - min(hop, nf - 1), nfft=4096, boundary=None, padded=True, scaling='psd')
        P = np.abs(Z) ** 2
        if img is None:
            T = P.shape[1]
            img = np.zeros((len(_FB), T))
        T = min(T, P.shape[1])
        for i in np.where((_FB >= lo) & (_FB < hi))[0]:
            j = int(np.clip(np.searchsorted(f, _FB[i]), 1, len(f) - 2))
            w = max(1, int(_FB[i] * 0.015 / f[1]))
            img[i, :T] = P[max(0, j - w):j + w + 1, :T].mean(0)
    return 10 * np.log10(img[:, :T] + 1e-14)


def draw(sounds, path, titles, cols=3, size=None):
    """Several takes side by side."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows = int(np.ceil(len(sounds) / cols))
    fig, ax = plt.subplots(rows, cols, figsize=size or (cols * 4.6, rows * 2.9), squeeze=False)
    for a in ax.ravel():
        a.axis('off')
    for k, x in enumerate(sounds):
        a = ax[k // cols][k % cols]
        a.axis('on')
        S = _logspec(x)
        mx = np.percentile(S, 99.9)
        d = len(x) / SR
        a.imshow(S, origin='lower', aspect='auto', vmin=mx - 75, vmax=mx, cmap='magma', extent=[0, d, 0, len(_FB)])
        tk = [50, 100, 200, 500, 1000, 2000, 5000, 10000]
        a.set_yticks([np.searchsorted(_FB, q) for q in tk])
        a.set_yticklabels(['50', '100', '200', '500', '1k', '2k', '5k', '10k'], fontsize=6)
        m = np.abs(mono(x))
        q = max(1, len(m) // 400)
        e = to_db(m[:len(m) // q * q].reshape(-1, q).max(1) / (m.max() + 1e-12) + 1e-5)
        a.plot(np.linspace(0, d, len(e)), np.clip((e + 60) / 60, 0, 1) * len(_FB) * .97, color='cyan', lw=.7, alpha=.85)
        a.tick_params(axis='x', labelsize=6)
        a.set_title(titles[k], fontsize=8)
    plt.tight_layout()
    plt.savefig(path, dpi=100)
    plt.close()
