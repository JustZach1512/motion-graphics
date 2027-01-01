"""From a raw signal to a file someone can use: microphone colour, levels, loops and export."""
import json
import os
import shutil
import subprocess
import wave

import numpy as np
from scipy import signal as _sg

from .dsp import (SR, drive, fade, gain, hp, limit, n_of, noise, stereo, to_db, wide_noise)


def capture(x, rng, warmth=0.35, floor_db=-74.0, low_cut=28.0, air_hz=17500.0):
    """As if a microphone and a preamp had been there: no subsonics, soft top end, a hint of harmonic
    warmth and a noise floor that breathes out with the sound instead of a digital black."""
    x = hp(x if x.ndim == 2 else stereo(x), low_cut, 2)
    x = _sg.sosfilt(_sg.butter(1, air_hz, 'low', fs=SR, output='sos'), x, axis=0)
    p = np.abs(x).max() + 1e-12
    if warmth:
        x = x * (1 - 0.5 * warmth) + drive(x, 0.9) * 0.5 * warmth
    if floor_db is not None:
        f = wide_noise(rng, len(x), -2.0, 40, 15000, coherence=0.3) * gain(floor_db) * p
        x = x + fade(f, 0.01, min(0.4, len(x) / SR * 0.5))
    return x


# ---------------------------------------------------------------- meters

_K = None


def _kweight(x):
    """ITU-R BS.1770 K-weighting at 48 kHz."""
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621]
    return _sg.lfilter(b2, a2, _sg.lfilter(b1, a1, x, axis=0), axis=0)


def loudness(x):
    """(integrated LUFS, loudest 400 ms LUFS). Short sounds are padded to one 400 ms block."""
    x = x if x.ndim == 2 else stereo(x)
    y = _kweight(x)
    w, h = n_of(0.4), n_of(0.1)
    if len(y) < w:
        y = np.concatenate([y, np.zeros((w - len(y), 2))])
    e = np.concatenate([[0], np.cumsum((y ** 2).sum(1))])
    i = np.arange(0, len(y) - w + 1, h)
    p = (e[i + w] - e[i]) / w
    l = -0.691 + 10 * np.log10(p + 1e-12)
    k = l > -70
    if not k.any():
        return -99.0, float(l.max())
    r = -0.691 + 10 * np.log10(p[k].mean()) - 10
    k &= l > r
    return float(-0.691 + 10 * np.log10(p[k].mean())), float(l.max())


def true_peak(x):
    """True peak in dBTP (4x oversampled)."""
    return float(to_db(np.abs(_sg.resample_poly(x, 4, 1, axis=0)).max()))


# ---------------------------------------------------------------- master

def trim(x, head_db=-46.0, tail_db=-64.0, pre=0.002, head=True):
    """Cut dead air so the sound starts on the exact frame it is placed on. head=False only trims the end."""
    e = np.abs(x).max(1) if x.ndim == 2 else np.abs(x)
    p = e.max() + 1e-12
    a = np.argmax(e > p * gain(head_db)) if head else 0
    k = n_of(0.01)
    m = len(e) // k
    b = len(e)
    if m > 1:
        q = np.sqrt((e[:m * k].reshape(m, k) ** 2).mean(1))
        b = min(len(e), (np.max(np.nonzero(q > p * gain(tail_db))[0], initial=0) + 2) * k)
    return x[max(0, a - n_of(pre)):b]


def master(x, peak=-1.0, lufs=None, cut=True, head_db=-46.0, out=None):
    """Level a sound. peak: true-peak ceiling in dBTP. lufs: target loudness (integrated for long sounds),
    reached with a look-ahead limiter; without it the sound is just normalised to the peak.
    cut: True trims silence at both ends, 'tail' only at the end (anything with exact timing inside), False nothing."""
    x = x if x.ndim == 2 else stereo(x)
    x = x - x.mean(0)
    if cut:
        x = trim(x, head_db, head=cut != 'tail')
        x = fade(x, 0.0008, out if out is not None else min(0.35, len(x) / SR * 0.18))
    if np.abs(x).max() < 1e-9:
        raise ValueError('the sound is silent')
    x = x * gain(peak - true_peak(x))
    if lufs is not None:
        for _ in range(4):
            i, _m = loudness(x)
            x = limit(x * gain(lufs - i), float(gain(peak - 0.25)))
            if abs(loudness(x)[0] - lufs) < 0.3:
                break
        if true_peak(x) > peak:
            x = x * gain(peak - true_peak(x))
    return x


def loop(x, seam=0.6):
    """Make a texture loop with no audible seam: its tail is cross-faded under its own beginning
    (the result is `seam` seconds shorter)."""
    k = min(n_of(seam), len(x) // 3)
    th = np.linspace(0, np.pi / 2, k)
    sh = (-1,) + (1,) * (x.ndim - 1)
    y = x[:-k].copy()
    y[:k] = y[:k] * np.sin(th).reshape(sh) + x[-k:] * np.cos(th).reshape(sh)
    return y


# ---------------------------------------------------------------- files

def write_wav(path, x, bits=24, seed=0):
    x = x if x.ndim == 2 else stereo(x)
    q = 2.0 ** (bits - 1)
    r = np.random.default_rng(seed)
    d = (r.random(x.shape) - r.random(x.shape))
    v = np.clip(np.round(x * (q - 1) + d), -q, q - 1).astype('<i4')
    raw = v.astype('<i2').tobytes() if bits == 16 else v.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(bits // 8)
        w.setframerate(SR)
        w.writeframes(raw)


def ffmpeg():
    return shutil.which('ffmpeg')


def export(path, x, formats=('wav',), title=None, seed=0):
    """Write path.wav (24 bit / 48 kHz) and, with ffmpeg, path.mp3 / path.ogg / path.m4a / path.flac."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    wav = path + '.wav'
    write_wav(wav, x, 24, seed)
    done = [wav]
    codec = {'mp3': ['-c:a', 'libmp3lame', '-b:a', '320k'], 'ogg': ['-c:a', 'libvorbis', '-q:a', '7'],
             'm4a': ['-c:a', 'aac', '-b:a', '256k'], 'flac': ['-c:a', 'flac']}
    for f in formats:
        if f == 'wav':
            continue
        if not ffmpeg():
            print(f'  (ffmpeg not found: skipped .{f})')
            continue
        o = f'{path}.{f}'
        r = subprocess.run([ffmpeg(), '-y', '-v', 'error', '-i', wav, *codec[f], '-metadata',
                            f'title={title or os.path.basename(path)}', o], capture_output=True, text=True)
        if r.returncode:
            print(f'  (ffmpeg could not write .{f}: {r.stderr.strip()[:160]})')
        else:
            done.append(o)
    if 'wav' not in formats and len(done) > 1:
        os.remove(wav)
        done = done[1:]
    return done


def read_audio(path, maxs=None):
    """Any audio file -> (n, 2) at 48 kHz, through ffmpeg."""
    if not ffmpeg():
        raise RuntimeError('reading audio files needs ffmpeg')
    r = subprocess.run([ffmpeg(), '-v', 'error', '-i', path, *(['-t', str(maxs)] if maxs else []), '-f', 'f32le',
                        '-ac', '2', '-ar', str(SR), '-'], capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[:200])
    return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).astype(float)


def save_json(path, data):
    with open(path, 'w') as f:
        json.dump(data, f, indent=1, ensure_ascii=False, default=float)
