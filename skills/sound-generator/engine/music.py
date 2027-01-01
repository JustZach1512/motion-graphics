"""Game music. A composer writes a SCORE (plain data), then small physical instruments play it.

    score = compose('battle', seed=3)          # or write the dict yourself, see references/music.md
    mix, stems = play(score)                   # loops without a seam; stems line up sample by sample

The score is readable on purpose: change a chord, rewrite the melody, swap an instrument and play it again.
"""
import re

import numpy as np

from .bodies import *  # noqa: F403
from .bodies import Body
from .dsp import *  # noqa: F403
from .dsp import SR, TAU
from .finish import loudness, master
from .space import impulse

PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
MODES = {'major': (0, 2, 4, 5, 7, 9, 11), 'minor': (0, 2, 3, 5, 7, 8, 10), 'harmonic': (0, 2, 3, 5, 7, 8, 11), 'dorian': (0, 2, 3, 5, 7, 9, 10),
         'mixolydian': (0, 2, 4, 5, 7, 9, 10), 'lydian': (0, 2, 4, 6, 7, 9, 11), 'phrygian': (0, 1, 3, 5, 7, 8, 10), 'pentatonic': (0, 2, 4, 7, 9), 'minorpenta': (0, 3, 5, 7, 10)}
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '5': (0, 7, 12), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'mmaj7': (0, 3, 7, 11),
        'sus2': (0, 2, 7), 'sus4': (0, 5, 7), 'add9': (0, 4, 7, 14), 'madd9': (0, 3, 7, 14), '9': (0, 4, 7, 10, 14), 'm9': (0, 3, 7, 10, 14), 'maj9': (0, 4, 7, 11, 14),
        'dim': (0, 3, 6), 'dim7': (0, 3, 6, 9), 'm7b5': (0, 3, 6, 10), 'aug': (0, 4, 8), '7sus4': (0, 5, 7, 10)}


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def midi(name):
    """'C4' -> 60, 'F#3', 'Bb5'. Numbers pass through."""
    if not isinstance(name, str):
        return int(name)
    g = re.fullmatch(r'([A-Ga-g])([#b]*)(-?\d)', name.strip())
    if not g:
        raise ValueError(f"'{name}' is not a note. Write notes like C4, F#3, Bb5")
    return PC[g[1].upper()] + g[2].count('#') - g[2].count('b') + 12 * (int(g[3]) + 1)


def name_of(m):
    return f'{NAMES[m % 12]}{m // 12 - 1}'


def chord(name):
    """'Em7', 'Bbmaj9', 'G/B' -> (root pitch class, intervals, bass pitch class)."""
    g = re.fullmatch(r'([A-G])([#b]?)([^/]*)(?:/([A-G])([#b]?))?', name)
    if not g or g[3] not in QUAL:
        raise ValueError(f"unknown chord '{name}'. Qualities: {', '.join(k or '(major)' for k in QUAL)}")
    acc = {'#': 1, 'b': -1, '': 0}
    r = (PC[g[1]] + acc[g[2]]) % 12
    return r, QUAL[g[3]], (PC[g[4]] + acc[g[5] or '']) % 12 if g[4] else r


# ================================================================ instruments
# Each returns a dry stereo note: f in Hz, d seconds held, v 0..1 how hard it is played.

def _env(n, a, d, r, held, sus=1.0):
    t = t_of(n)
    e = np.minimum(1, t / max(a, 1e-4)) ** .8
    if sus < 1:
        e = e * (sus + (1 - sus) * np.exp(-np.maximum(t - a, 0) / d))
    return e * np.where(t > held, np.exp(-(t - held) / (r / 4.0)), 1)


def _string(rng, f, d, v, T, pluck=.18, soft=1.25, stiff=1.2e-4, parts=30, rel=.10, twin=.0004):
    k = np.arange(1, parts + 1)
    fr = f * k * np.sqrt(1 + stiff * k * k)
    k, fr = k[fr < 15000], fr[fr < 15000]
    a = np.abs(np.sin(np.pi * k * pluck)) / k ** soft * np.exp(-k * .10 * (1.15 - v))
    Tk = T / (1 + .30 * (k - 1))
    n = n_of(min(d + rel * 2.5, T * 1.2))
    t = t_of(n)
    y = np.zeros((n, 2))
    for s, side in ((1 + twin, .58), (1 - twin, .42)):
        for q, ak, tk in zip(fr, a, Tk):
            m = min(n, n_of(tk * 1.1))
            w = ak * np.exp(-6.908 * t[:m] / tk) * np.sin(TAU * q * s * t[:m])
            y[:m, 0] += w * side
            y[:m, 1] += w * (1 - side)
    return y * np.where(t > d, np.exp(-(t - d) / (rel / 3)), 1)[:, None] * np.minimum(1, t / .0012)[:, None]


def _piano(rng, f, d, v):
    y = _string(rng, f, max(d, .25), v, np.clip(11 * (110 / f) ** .62, .8, 14), .13, 1.02 + .5 * (1 - v), 3.2e-4 * (f / 262) ** 1.1, 26, .22, .00022)
    t = t_of(len(y))
    y *= (.55 * np.exp(-t / (.35 * (262 / f) ** .4)) + .45)[:, None]
    return mix((unit(y), 0, 0), (thud(rng, .10, 110, 1300, .06, .012, -3.5, .2), 0, -25 + 4 * v))


def _guitar(rng, f, d, v):
    y = unit(_string(rng, f, d, v, 3.0 * (196 / f) ** .35, .17, 1.28, 6e-5, 24, .09))
    y = y + .35 * formant(y, [(105, 35, 0), (205, 50, -1), (420, 110, -5)])
    return mix((unit(y), 0, 0), (clack(rng, .004, 700, 5000, 2, -3, None, width=.1), 0, -27))


def _pizz(rng, f, d, v):
    y = unit(_string(rng, f, .5, v, .55 * (220 / f) ** .3, .22, 1.15, 9e-5, 20, .2, .0025))
    return mix((y + .4 * formant(y, [(290, 90, 0), (520, 160, -3)]), 0, 0), (thud(rng, .05, 180, 1500, .03, .008, -3), 0, -20))


def _upright(rng, f, d, v):
    y = unit(_string(rng, f, d, v, 2.0 * (55 / f) ** .25, .20, 1.45, 5e-5, 22, .07))
    return mix((lp(y + .5 * formant(y, [(95, 40, 0), (190, 70, -3)]), 2600), 0, 0), (clack(rng, .006, 400, 3000, 2, -4, None, width=.1), 0, -25))


def _flute(rng, f, d, v, breath=.05, tone=(1, .42, .17, .07, .025)):
    n = n_of(d + .12)
    t = t_of(n)
    vib = np.clip((t - .22) / .35, 0, 1) * np.sin(TAU * np.cumsum(5.1 + .4 * wander(rng, n, 1)) / SR)
    F = f * (1 + .0038 * vib + .0016 * wander(rng, n, 3)) * (1 - .012 * np.exp(-t / .018))
    ph = TAU * np.cumsum(F) / SR
    y = sum(a * (.75 + .25 * v) ** i * np.sin((i + 1) * ph + i) for i, a in enumerate(tone))
    y *= _env(n, .045, .2, .10, d, .88) * (1 + .09 * vib + .04 * wander(rng, n, 7))
    br = paint(rng, n, lambda q, fr: ridge(fr, min(f * 2.1, 6000), 7, 6), nfft=512, shimmer=.3, rate=25) * _env(n, .012, .05, .09, d, .45)
    return stereo(y + breath * br / (rms(br) + 1e-9) * .5)


def _ensemble(rng, f, d, v, a=.16, r=.35, bright=.42, voices=12, spread=.0060, vib=.0035, peaks=None, body_=.75, drift=.003):
    n = n_of(d + r)
    e = _env(n, a, 1, r, d)
    B = np.clip(bright * (.55 + .45 * v) * (.55 + .45 * np.minimum(1, t_of(n) / (a * 1.3))), .05, 1)
    y = saw_choir(rng, f, n, voices, spread, drift, bright=B, harmonics=3800 / f * 1.3, vibrato=vib)
    if peaks:
        y = body_ * formant(y, peaks) + (1 - body_) * y
    return unit(y) * e[:, None]


_VIOLIN = [(285, 110, 0), (460, 150, -1), (880, 260, -3), (1500, 480, -5), (2700, 900, -8)]
_HORN = [(340, 190, 0), (720, 320, -4), (1500, 700, -11)]
_AAH = [(680, 110, 0), (1120, 130, -4), (2600, 220, -13), (3300, 300, -17)]


def _strings(rng, f, d, v): return hp(_ensemble(rng, f, d, v, .14, .40, .55, 13, peaks=_VIOLIN), f * .7)
def _spicc(rng, f, d, v):
    y = _ensemble(rng, f, min(d, .11), v, .012, .16, .85, 9, .007, 0, peaks=_VIOLIN)
    b = paint2(rng, len(y), lambda t, fr: np.exp(-np.maximum(t, 0) / .03) * (t > 0) * ridge(fr, 2600, 6, 6), nfft=256)
    return y + .10 * b / (np.abs(b).max() + 1e-9)


def _brass(rng, f, d, v):
    y = _ensemble(rng, f, d, v, .050, .16, .62, 6, .0035, .0018, peaks=_HORN, body_=.55)
    return drive(y, .9 + 1.2 * v)


def _choir(rng, f, d, v): return _ensemble(rng, f, d, v, .22, .5, .70, 14, .007, .0060, peaks=_AAH, body_=.93)
def _pad(rng, f, d, v): return _ensemble(rng, f, d, v, .45, .8, .34, 8, .0042, 0, drift=.0015)
def _wide(rng, f, d, v): return _ensemble(rng, f, d, v, .02, .25, .60, 9, .0075, 0)


def _osc(f, n, duty=None):
    """Band-limited saw, or a pulse when duty is given."""
    F = np.full(n, float(f)) if np.ndim(f) == 0 else f
    dt = np.clip(F / SR, 1e-6, .45)
    def saw(ph):
        p = ph % 1.0
        y = 2 * p - 1
        a = p < dt
        u = p[a] / dt[a]
        y[a] -= u + u - u * u - 1
        a = p > 1 - dt
        u = (p[a] - 1) / dt[a]
        y[a] -= u * u + u + u + 1
        return y
    ph = np.cumsum(F) / SR
    return saw(ph) if duty is None else (saw(ph) - saw(ph + duty)) * .5 + 0.0


def _filt(x, fc):
    """Low-pass with a moving cutoff."""
    out = np.empty_like(x)
    zi = np.zeros((2, 2))
    for a in range(0, len(x), 96):
        sos = _sg.butter(4, float(np.clip(fc[a], 40, 18000)), 'low', fs=SR, output='sos')
        out[a:a + 96], zi = _sg.sosfilt(sos, x[a:a + 96], zi=zi)
    return out


from scipy import signal as _sg  # noqa: E402


def _synthbass(rng, f, d, v):
    n = n_of(d + .05)
    t = t_of(n)
    x = _osc(f, n) + .6 * _osc(f * 1.004, n) + .5 * _osc(f, n, .5)
    y = _filt(x, f * 2.2 + (900 + 1700 * v) * np.exp(-t / .11)) + .6 * np.sin(TAU * f * t)
    return stereo(drive(unit(y), 1.5) * _env(n, .003, .3, .05, d, .8))


def _synthpluck(rng, f, d, v):
    n = n_of(.55)
    t = t_of(n)
    x = np.stack([_osc(f * (1 + .0025 * s), n) + .7 * _osc(f * (1 - .004 * s), n, .5) for s in (-1, 1)], 1)
    fc = f * 1.5 + (1400 + 4200 * v) * np.exp(-t / .07)
    return unit(np.stack([_filt(x[:, c], fc) for c in (0, 1)], 1)) * (np.exp(-t / .16) * np.minimum(1, t / .002))[:, None]


def _lead(rng, f, d, v):
    n = n_of(d + .10)
    t = t_of(n)
    F = f * (1 + .006 * np.clip((t - .2) / .3, 0, 1) * np.sin(TAU * 5.4 * t)) * (1 - .03 * np.exp(-t / .012))
    x = np.stack([_osc(F * (1 + .0022 * s), n) + .8 * _osc(F * (1 - .003 * s), n, .42) for s in (-1, 1)], 1)
    fc = np.full(n, f * 2 + 2600 + 1600 * v)
    return unit(np.stack([_filt(x[:, c], fc) for c in (0, 1)], 1)) * _env(n, .008, .5, .10, d, .8)[:, None]


def _chip(duty):
    def go(rng, f, d, v):
        n = n_of(d + .02)
        t = t_of(n)
        F = f * (1 + .005 * np.clip((t - .18) / .1, 0, 1) * np.sign(np.sin(TAU * 6 * t)))
        e = np.round(15 * v * np.where(t < d, .55 + .45 * np.exp(-t / .12), 0)) / 15                  # 4-bit volume
        return stereo(_osc(F, n, duty) * np.minimum(e, np.minimum(1, (len(t) / SR - t) / .002)))
    return go


def _chiptri(rng, f, d, v):
    n = n_of(d + .004)
    p = (np.cumsum(np.full(n, float(f))) / SR) % 1
    y = np.round(15 * np.abs(2 * p - 1)) / 7.5 - 1                                                    # the stepped NES triangle
    return stereo(lp(y, 9000, 1) * np.minimum(1, (n / SR - t_of(n)) / .003) * np.minimum(1, t_of(n) / .001))


def _mallet(name):
    def go(rng, f, d, v):
        from .sounds.interface import note
        return note(rng, name, f, v, 1.8 if name not in ('wood', 'marimba') else 1.2)
    return go


INSTRUMENTS = {
    'piano': _piano, 'guitar': _guitar, 'pizzicato': _pizz, 'upright': _upright, 'flute': _flute, 'strings': _strings, 'spiccato': _spicc, 'brass': _brass, 'choir': _choir, 'pad': _pad,
    'supersaw': _wide, 'synthbass': _synthbass, 'synthpluck': _synthpluck, 'lead': _lead, 'pulse': _chip(.5), 'pulse25': _chip(.25), 'pulse12': _chip(.125), 'triangle': _chiptri,
    'ocarina': lambda rng, f, d, v: _flute(rng, f, d, v, .028, (1, .10, .05, .01)),
    **{k: _mallet(k) for k in ('marimba', 'glass', 'bell', 'kalimba', 'vibraphone', 'wood', 'chime', 'harp', 'celesta')},
}


def _drum(rng, kit, name, v):
    h = .25 + .5 * v
    def cym(size, dur, hard=.8): return hp(strike(rng, cymbal(rng, size, dur), hard, width=.8, dur=dur * 1.1), 380)
    if kit == 'chip':
        def nz(rate, T):
            n = n_of(T * 1.6)
            x = rng.choice([-1., 1.], int(n * rate / SR) + 2)
            return stereo(x[(np.arange(n) * rate / SR).astype(int)] * np.round(15 * np.exp(-t_of(n) / (T * .4))) / 15)
        def sweep(a, b, T):
            n = n_of(T)
            f = a * (b / a) ** np.linspace(0, 1, n)
            return stereo((np.round(15 * np.abs(2 * ((np.cumsum(f) / SR) % 1) - 1)) / 7.5 - 1) * np.linspace(1, 0, n) ** .6)
        return {'kick': lambda: mix((sweep(210, 42, .13), 0, 0), (nz(3000, .02), 0, -10)), 'snare': lambda: mix((nz(9000, .14), 0, 0), (sweep(260, 120, .06), 0, -3)), 'hat': lambda: nz(24000, .035) * .6,
                'openhat': lambda: nz(20000, .16) * .6, 'crash': lambda: nz(12000, .6), 'tomlo': lambda: sweep(170, 60, .18), 'tomhi': lambda: sweep(300, 110, .15)}.get(name, lambda: nz(16000, .05))()
    if kit == 'synth80' or kit == 'electro':
        n = n_of(.45)
        t = t_of(n)
        if name == 'kick':
            f = 47 + 150 * np.exp(-t / .022)
            return mix((drive(np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / (.13 if kit == 'synth80' else .18)), 1.8), 0, 0, 0), (clack(rng, .003, 1200, 9000, 2, -2, None), 0, -14))
        if name in ('snare', 'clap'):
            g = np.where(t < .20, 1, np.exp(-(t - .20) / .018)) if kit == 'synth80' else np.exp(-t / .07)
            w = paint2(rng, n, lambda q, f: ridge(f, 2300, 4, 4.5), nfft=512) * (g * (.45 + .55 * np.exp(-t / .05)))[:, None]
            b = np.sin(TAU * np.cumsum(185 + 90 * np.exp(-t / .02)) / SR) * np.exp(-t / .06)
            c = [(clack(rng, .005, 800, 9000, 2, -1, None), .010 * i, -6) for i in range(4)] if name == 'clap' else []
            return mix((w / np.abs(w).max(), 0, 0), (b, 0, -5 if name == 'snare' else -40, 0), *c)
        if name in ('tomlo', 'tommid', 'tomhi'):
            f0 = {'tomlo': 78, 'tommid': 115, 'tomhi': 165}[name]
            return stereo(drive(np.sin(TAU * np.cumsum(f0 * (1 + 1.1 * np.exp(-t / .05))) / SR) * np.exp(-t / .16), 1.5))
    if name == 'kick':
        return mix((drumhead(rng, 54, .34, .8, .42, 12, .25, bend_time=.016), 0, 0), (thud(rng, .05, 90, 3200, .03, .006, -2.5, .1), 0, -11), (clack(rng, .003, 1500, 7000, 2, -3, None, width=.1), 0, -19))
    if name == 'snare':
        w = paint2(rng, n_of(.24), lambda q, f: np.exp(-np.maximum(q, 0) / .052) * (q > 0) * ridge(f, 3100, 4, 5), nfft=256, shimmer=.3, rate=60, coherence=.5)
        return mix((drumhead(rng, 188, .16, .3, .6, 14, .35), 0, -3), (w / (np.abs(w).max() + 1e-9), 0, 0), (clack(rng, .004, 900, 12000, 3, -1, None), 0, -9))
    if name == 'brush':
        w = paint2(rng, n_of(.26), lambda q, f: np.sin(np.pi * np.clip(q / .24, 0, 1)) ** .7 * ridge(f, 3600, 5, 6), nfft=256, shimmer=.4, rate=45)
        return w / (np.abs(w).max() + 1e-9)
    if name in ('hat', 'openhat'): return cym(.0, .09 if name == 'hat' else .55, .85)
    if name == 'ride': return mix((cym(.45, 1.5, .8), 0, 0), (strike(rng, body(rng, 'brass', 'plate', 2400, 14, 3, .5), .85, dur=.4), 0, -11))
    if name == 'crash': return cym(.6, 2.8, .75)
    if name == 'swell': return reverse(fit(cym(.7, 2.2, .6), n_of(2.0)))
    if name in ('tomlo', 'tommid', 'tomhi'): return drumhead(rng, {'tomlo': 84, 'tommid': 118, 'tomhi': 160}[name], .5, .35, .45, 14, .55)
    if name in ('taiko', 'taikohi'):
        f0 = 62 if name == 'taiko' else 104
        return mix(*[(drumhead(rng, f0 * np.exp(rng.normal(0, .025)), .95 if name == 'taiko' else .55, .35, h, 16, .5), abs(rng.normal(0, .006)), -1.5 * i, rng.uniform(-.6, .6)) for i in range(3)],
                   (clack(rng, .006, 500, 5000, 3, -2, None), 0, -15), (thud(rng, .10, 100, 2500, .05, .010, -3), 0, -9))
    if name == 'frame': return mix((drumhead(rng, 96, .42, .2, .30, 14, .5), 0, 0), (thud(rng, .05, 200, 2500, .03, .008, -3), 0, -12))
    if name == 'clap': return mix(*[(clack(rng, .008, 800, 8000, 4, -2, 1200, .008, .3, .6), abs(rng.normal(0, .009)), -rng.uniform(0, 5), rng.uniform(-.6, .6)) for _ in range(5)])
    if name == 'shaker':
        w = paint2(rng, n_of(.10), lambda q, f: np.sin(np.pi * np.clip(q / .085, 0, 1)) ** 1.5 * ridge(f, 6200, 7, 6), nfft=256, shimmer=.6, rate=90)
        return w / (np.abs(w).max() + 1e-9)
    if name == 'tamb': return mix(*[(strike(rng, body(rng, 'brass', 'plate', rng.uniform(5200, 8000), 9, 7, .7), .9, width=.5, dur=.16), rng.uniform(0, .02), -rng.uniform(0, 6)) for _ in range(6)])
    if name in ('block', 'rim'): return strike(rng, body(rng, 'hardwood', 'shell', 900 if name == 'block' else 1500, 10, 1.3, .4), .75, click=.3, width=.2, dur=.2)
    if name == 'anvil': return strike(rng, Body(np.sort(rng.uniform(900, 9000, 16)), .5 * np.exp(rng.normal(0, .4, 16)), rng.uniform(.3, 1, 16)), .95, click=.6, width=.6, dur=1.0)
    raise ValueError(f"no drum '{name}'")


# Average balance measured on a published orchestral game soundtrack (dB per octave band, 31 Hz to 16 kHz).
_TARGET = [(42, -16), (85, -7), (170, -8), (350, -7), (700, -8), (1400, -11), (2800, -17), (5600, -25), (11000, -33)]


def _match(x, strength=.55, most=5.0):
    """EQ curve that moves a mix part of the way towards the balance of real game music."""
    m = mono(x)
    lv = np.array([10 * np.log10(np.mean(bp(m, f / 1.414, min(f * 1.414, 20000), 2) ** 2) + 1e-12) for f, _ in _TARGET])
    lv -= 10 * np.log10(np.sum(10 ** (lv / 10)))
    d = np.clip(strength * (np.array([t for _, t in _TARGET]) - lv), -most, most)
    return [(f, float(q)) for (f, _), q in zip(_TARGET, d - np.median(d))]


# ================================================================ playing a score

def _events(tr, score):
    """Track -> [(start beat, beats, [midi], velocity)]."""
    beats = score['meter'] * score['bars']
    ev = []
    if 'notes' in tr:
        t = 0.0
        for tok in tr['notes'].replace('|', ' ').split():
            m = re.fullmatch(r'([^:]+):([\d./]+)(!|\?)?', tok)
            if not m:
                raise ValueError(f"cannot read '{tok}' in track '{tr['name']}'. Write NOTE:beats, for example C4:1 E4+G4:.5 r:2")
            d = eval_len(m[2])
            if m[1] not in ('r', 'R', '-'):
                ev.append((t, d, [midi(q) for q in m[1].split('+')], {'!': 1.0, '?': .5, None: .78}[m[3]]))
            t += d
        L = t
    elif 'chords' in tr:
        t, prev = 0.0, None
        centre = midi(tr.get('around', 'C4'))
        for tok in tr['chords'].replace('|', ' ').split():
            nm, d = tok.rsplit(':', 1)
            d = eval_len(d)
            if nm != 'r':
                prev = voice(nm, centre, prev, tr.get('voices', 4))
                ev.append((t, d, prev, .72))
            t += d
        L = t
    else:
        L = 0
    if L and L < beats - 1e-6:                            # short parts repeat until the loop is full
        k = int(np.ceil(beats / L))
        ev = [(a + i * L, d, n, v) for i in range(k) for a, d, n, v in ev if a + i * L < beats - 1e-6]
    return ev


def eval_len(s):
    a, _, b = s.partition('/')
    return float(a) / float(b) if b else float(a)


def voice(name, centre, prev=None, voices=4):
    """Put a chord on the keyboard near the previous one, so the hands barely move."""
    r, iv, _ = chord(name)
    pcs = [(r + i) % 12 for i in iv]
    best = None
    for shift in range(-7, 8):
        low = centre + shift - 5
        v = []
        m = low
        for j in range(voices):
            while (m % 12) not in pcs or (v and m - v[-1] < 3 and voices < 5):
                m += 1
            v.append(m)
            m += 1
        if len({q % 12 for q in v}) < min(len(pcs), voices):
            continue
        cost = abs(np.mean(v) - centre) * .6 + (sum(abs(a - b) for a, b in zip(v, prev)) * .5 if prev else 0)
        if best is None or cost < best[0]:
            best = (cost, v)
    return best[1] if best else [centre + i for i in iv][:voices]


def play(score, stems=True):
    """Perform a score. Returns (stereo mix, {track: stereo}) of exactly the loop length. Tails of the last bar
    wrap around into the first, so it loops like tape. With score['ending'] it stops instead on a final ring."""
    rng = np.random.default_rng([int(score.get('seed', 1)), 77])
    bpm, meter, bars = float(score['bpm']), int(score['meter']), int(score['bars'])
    beat = 60.0 / bpm
    N = int(round(meter * bars * beat * SR))
    tail = n_of(4.0)
    human = float(score.get('human', .5))
    swing = float(score.get('swing', 0))
    when = lambda b: (b + (swing * (1 / 6) * 2 if abs((b % 1) - .5) < .02 else 0)) * beat
    cache = {}
    dry = {}
    for tr in score['tracks']:
        out = np.zeros((N + tail, 2))
        late = tr.get('late', 0.0)
        if 'pattern' in tr:
            kit = tr.get('kit', 'acoustic')
            for nm, pat in tr['pattern'].items():
                lev = gain(tr.get('levels', {}).get(nm, 0))
                steps = [c for c in pat if c in 'xXo.-']
                per = tr.get('steps', 16)
                total = per * bars
                for i in range(total):
                    c = steps[i % len(steps)]
                    if c in '.-':
                        continue
                    v = {'X': 1.0, 'x': .74, 'o': .38}[c] * np.exp(rng.normal(0, .07 * human))
                    key = (kit, nm, c, int(rng.integers(0, 4)))
                    if key not in cache:
                        y = _drum(rng, kit, nm, {'X': 1.0, 'x': .74, 'o': .38}[c])
                        cache[key] = y / (np.abs(y).max() + 1e-9)
                    at = when(i * meter / per) + rng.normal(0, .0035 * human) + late
                    place(out, cache[key], max(0, n_of(at) - 1), v * lev)
        else:
            inst = tr['instrument']
            if inst not in INSTRUMENTS:
                raise ValueError(f"no instrument '{inst}'. There are: {', '.join(INSTRUMENTS)}")
            strum = tr.get('strum', 0.0)
            leg = tr.get('legato', 1.0 if inst in ('strings', 'choir', 'pad', 'flute', 'ocarina', 'lead', 'supersaw') else .92)
            for b, d, notes, v in _events(tr, score):
                acc = 1.06 if (b % meter) < .01 else (.97 if (b % 1) < .01 else .90)
                for j, m in enumerate(sorted(notes)):
                    vel = float(np.clip(v * acc * np.exp(rng.normal(0, .05 * human)), .15, 1))
                    D = d * beat * leg
                    key = (inst, m, round(D, 3), round(vel * 5), int(rng.integers(0, 2)))
                    if key not in cache:
                        cache[key] = INSTRUMENTS[inst](rng, hz(m), D, vel)
                    y = cache[key]
                    at = when(b) + j * strum + rng.normal(0, .006 * human) + late
                    place(out, y, max(0, n_of(max(at, 0)) - 1), vel ** 1.4 / max(1, len(notes)) ** .5)
        if 'ride' in tr:                                  # volume automation: [(bar, dB), ...]
            g = gain(np.interp(np.arange(len(out)) / SR / beat / meter, [p[0] for p in tr['ride']], [p[1] for p in tr['ride']]))
            out *= g[:, None]
        if tr.get('low_cut'):
            out = hp(out, tr['low_cut'])
        if tr.get('tone'):
            out = eq(out, [(80, -tr['tone']), (1000, 0), (8000, tr['tone'])])
        if tr.get('pan'):
            out = stereo(out, tr['pan'])
        dry[tr['name']] = out
    loop_ = not score.get('ending')
    res = {}
    duck = None
    for tr in score['tracks']:
        if tr.get('duck') and duck is None:
            k = dry.get(tr['duck'])
            if k is not None:
                e = envelope(lp(k, 140), 12)
                duck = 1 - .72 * np.clip(e / (e.max() + 1e-9) * 1.4, 0, 1)
        x = dry[tr['name']]
        if tr.get('duck') and duck is not None:
            x = x * duck[:, None]
        sp, wet = tr.get('space', score.get('space', 'hall')), tr.get('wet', -12)
        h = impulse(sp, 3.0)
        h = h / np.sqrt((h ** 2).sum(0)).mean()
        if loop_:
            y = x[:N].copy()
            y[:tail] += x[N:N + tail]                     # notes that outlive the loop come back at its start
            w = conv(np.concatenate([y, y]), hp(h, 180))[N:2 * N]
            y = y + w * gain(wet)
        else:
            y = conv(x, hp(h, 180))[:N + tail] * gain(wet)
            y[:len(x)] += x[:len(y)]
            y = fade(y, 0, 1.2)
        res[tr['name']] = y
    # balance by measured loudness, not by guesswork
    for tr in score['tracks']:
        l = loudness(res[tr['name']])[0]
        res[tr['name']] = mono_lows(res[tr['name']] * gain(-20 + tr.get('level', -6) - l), 130) if l > -90 else res[tr['name']]
        if tr.get('instrument') in ('strings', 'choir', 'pad', 'supersaw', 'harp', 'guitar', 'spiccato', 'synthpluck', 'kalimba', 'brass'):
            x = res[tr['name']]
            a, b = x.mean(1), (x[:, 0] - x[:, 1]) * .5 * 1.7                 # real sections fill the stage
            res[tr['name']] = mono_lows(np.stack([a + b, a - b], 1), 160)
    if score.get('match', .55):
        curve_ = _match(sum(res.values()), score.get('match', .55))
        for k_ in res:
            y = res[k_]
            if loop_:                                 # filter a doubled loop and keep the second pass: no seam
                res[k_] = eq(np.concatenate([y, y]), curve_)[len(y):]
            else:
                res[k_] = eq(y, curve_)
    m = sum(res.values())
    full = master(m, -1.0, score.get('lufs', -16.0), cut=False, out=0.0)
    if not loop_:                                         # an ending stops when its echo does
        e = np.abs(full).max(1)
        last = min(len(full), int(np.max(np.nonzero(e > e.max() * .002)[0])) + n_of(.1))
        full = fade(full[:last], 0, .5)
        res = {k: v[:last] for k, v in res.items()}
        m = m[:last]
    g = float(np.sqrt((full ** 2).mean() / ((m ** 2).mean() + 1e-12)))
    return full, {k: v * g for k, v in res.items()} if stems else {}


# ================================================================ the composer

def _roman(s, key):
    g = re.fullmatch(r'([b#]?)([ivIV]+)(.*)', s)
    deg = {'i': 0, 'ii': 2, 'iii': 4, 'iv': 5, 'v': 7, 'vi': 9, 'vii': 11}[g[2].lower()] + {'b': -1, '#': 1, '': 0}[g[1]]
    q = g[3]
    if g[2].islower():
        q = {'': 'm', '7': 'm7', 'add9': 'madd9', '9': 'm9', '6': 'm6'}.get(q, q)
    return NAMES[(key + deg) % 12] + q


CELLS = {  # bars of rhythm; negative = silence
    'calm': [(2, 2), (3, 1), (1.5, .5, 2), (1, 1, 2), (4,), (-1, 1, 2), (2, 1, 1), (-.5, .5, 1, 2)],
    'song': [(1, 1, 1, 1), (1.5, .5, 1, 1), (1, .5, .5, 2), (.5, .5, 1, 2), (1, 1, 2), (1.5, .5, 2), (-.5, .5, 1, 1, 1), (1, .5, .5, 1, 1)],
    'hero': [(1.5, .5, 1, 1), (2, 1, 1), (1.5, .5, 2), (.75, .25, 1, 2), (1, .5, .5, 2), (2, 1.5, .5), (3, .5, .5)],
    'busy': [(.5, .5, 1, .5, .5, 1), (.75, .75, .5, 1, 1), (1, .5, .5, .5, .5, 1), (.5, .5, .5, .5, 1, 1), (.75, .25, .5, .5, 1, 1), (-.5, .5, .5, .5, .5, .5, 1), (.75, .75, .5, .75, .75, .5)],
    'waltz': [(2, 1), (1, 1, 1), (1.5, .5, 1), (3,), (1, .5, .5, 1), (-1, 1, 1)],
    'sparse': [(4,), (-1, 3), (-2, 2), (3, -1), (2, -2), (-1, 1, 2)],
}


def _melody(rng, chords, scale, key, meter, feel, lo, hi, tries=140):
    """Eight bars that behave like a tune: a two-bar idea, the idea again over new chords, something higher that
    answers it, the idea once more and a landing. Many candidates are written; the most singable one wins."""
    notes = [m for m in range(lo, hi + 1) if (m - key) % 12 in scale]
    idx = {m: i for i, m in enumerate(notes)}
    near = lambda m: min(notes, key=lambda q: abs(q - m))
    cells = [c for c in CELLS[feel] if abs(sum(abs(x) for x in c) - meter) < 1e-6]
    tones = []
    for c in chords:
        r, iv, _ = chord(c)
        pcs = {(r + i) % 12 for i in iv}
        tones.append([m for m in notes if m % 12 in pcs] or notes)
    best = None
    for _ in range(tries):
        a, b, c, e = (cells[int(rng.integers(0, len(cells)))] for _ in range(4))
        last = (meter,) if rng.uniform() < .6 else (meter - 1, -1)
        form = [a, b, a, b, c, e, a, last]
        base = near((lo + hi) / 2 - 3 + rng.integers(-3, 4))
        arc = [0, 1, 0, 2, 4, 6, 3, 0]
        line, motif, cur = [], {}, base
        for bar, cell in enumerate(form):
            t = 0.0
            row = []
            ref = motif.get(bar % 2) if bar in (2, 3, 6) else None
            for j, d in enumerate(cell):
                if d < 0:
                    row.append((None, -d))
                    t += -d
                    continue
                strong = (t % 2 < .01) or d >= 1.5
                if ref is not None and j < len(ref) and ref[j] is not None:
                    want = cur if j == 0 else notes[int(np.clip(idx[cur] + ref[j], 0, len(notes) - 1))]
                    m = min(tones[bar], key=lambda q: abs(q - want) + .01 * rng.uniform()) if strong else near(want)
                else:
                    goal = base + arc[bar] + rng.normal(0, 2.2)
                    if strong:
                        m = min(tones[bar], key=lambda q: abs(q - goal) * .8 + abs(q - cur) * .55 + rng.uniform(0, 2.5))
                    else:
                        step = int(rng.choice([-2, -1, -1, 1, 1, 2]))
                        m = notes[int(np.clip(idx[cur] + step, 0, len(notes) - 1))]
                row.append((m, d))
                cur = m
                t += d
            if bar in (0, 1):
                mv, pv = [], None
                for m, d in row:
                    mv.append(None if m is None else (0 if pv is None else idx[m] - idx[pv]))
                    pv = m if m is not None else pv
                motif[bar] = mv
            line.append(row)
        home = [m for m in tones[-1] if (m - key) % 12 in (0, 4, 3, 7)] or tones[-1]
        q = min(home, key=lambda m: abs(m - cur))
        line[-1] = [(q if m is not None else None, d) for m, d in line[-1]]
        seq = [m for row in line for m, _ in row if m is not None]
        if len(seq) < 6:
            continue
        iv = np.diff(seq)
        s = -.9 * np.sum(np.abs(iv) > 7) - .8 * np.sum(np.abs(iv) == 6) - .35 * np.sum((iv[1:] == 0) & (iv[:-1] == 0)) * 2
        s += 2.0 * np.mean((np.abs(iv) > 0) & (np.abs(iv) <= 2)) + .8 * np.mean((np.abs(iv) == 3) | (np.abs(iv) == 4)) - 1.2 * np.mean(iv == 0)
        rg = max(seq) - min(seq)
        s += 1.0 if 7 <= rg <= 15 else -.15 * abs(rg - 11)
        top = [b for b, row in enumerate(line) for m, _ in row if m == max(seq)]
        s += .9 if all(4 <= b <= 6 for b in top) else 0
        s += .5 * (len(set(a + b)) > 1) + .4 * (c != a) - .5 * (sum(d < 0 for r in form for d in r) == 0)
        s -= .12 * np.sum(np.sign(iv[1:]) * np.sign(iv[:-1]) < 0) ** .5
        if best is None or s > best[0]:
            best = (s, line)
    return [x for row in best[1] for x in row]


def _text(line):
    return ' '.join(f"{name_of(m) if m is not None else 'r'}:{d:g}" for m, d in line)


def _arp(chords, pattern, step, centre, meter, span=5):
    """Broken chords. pattern: indices into the chord stacked upwards."""
    out, prev = [], None
    for c in chords:
        prev = voice(c, centre, prev, span)
        k = int(round(meter / step))
        out += [(prev[pattern[i % len(pattern)] % len(prev)], step) for i in range(k)]
    return _text(out)


def _bassline(rng, chords, kind, key, scale, meter, low=33):
    out = []
    for i, c in enumerate(chords):
        r, iv, b = chord(c)
        m = low + (b - low) % 12
        fifth = m + (7 if 7 in iv else iv[2])
        fifth = fifth - 12 if fifth > low + 14 else fifth
        nxt = low + (chord(chords[(i + 1) % len(chords)])[2] - low) % 12
        if kind == 'long':
            out += [(m, meter)]
        elif kind == 'two':
            out += [(m, meter / 2), (fifth, meter / 2)]
        elif kind == 'eight':
            out += [(m, .5)] * int(meter * 2 - 1) + [(fifth if rng.uniform() < .5 else m, .5)]
        elif kind == 'octave':
            out += [(m, .5), (m + 12, .5)] * meter
        elif kind == 'gallop':
            out += [(m, .5), (m, .25), (m, .25)] * meter
        elif kind == 'walk':
            tone = [m + iv[1], fifth, m + 12 if m + 12 < 52 else m]
            out += [(m, 1), (tone[int(rng.integers(0, 3))], 1), (fifth, 1), (nxt + int(rng.choice([-1, 1])), 1)][:meter]
        elif kind == 'waltz':
            out += [(m, 1), (None, meter - 1)]
        elif kind == 'synco':
            out += [(m, 1.5), (m, .5), (None, .5), (m, .5), (fifth, 1)]
    return _text(out)


STYLES = {
    'adventure': dict(about='open world, heroic, sunny', bpm=(104, 118), keys='D G C A', mode='mixolydian', a=['I bVII IV I I bVII IV V', 'I V vi IV I V IV V'], b=['vi IV I V vi IV bVII V', 'IV V iii vi IV V bVI bVII'], feel='hero',
                      lead=('brass', 'G3', 'G4', 'D5'), second='flute', pads='strings', arp=('harp', [0, 1, 2, 3, 4, 3, 2, 1], .5, 'D4'), bass=('upright', 'two'), ostinato='spiccato',
                      drums=('acoustic', {'taiko': 'X.....x.x.......|X.....x.x...x.x.', 'snare': '........o...o.oo', 'tamb': '....x.......x...', 'crash': 'X' + '.' * 127}), space='hall'),
    'battle': dict(about='fight, chase, danger', bpm=(142, 158), keys='D E C A', mode='minor', a=['i i bVI bVII i i bVI V', 'i bVII bVI V i bVII bVI bVII'], b=['iv i bVI bVII iv i V V', 'bVI bVII i i bVI bVII V V'], feel='hero',
                   lead=('brass', 'A3', 'F4', 'D5'), second='strings', pads='choir', arp=('spiccato', [0, 0, 2, 0, 3, 0, 2, 1], .5, 'D4'), bass=('synthbass', 'gallop'), ostinato=None,
                   drums=('acoustic', {'taiko': 'X..x..x.X..x..x.|X..x..x.X.x.X.x.', 'taikohi': '..x...x...x.x.xx', 'snare': '....X.......X...', 'hat': 'x.x.x.x.x.x.x.x.', 'crash': 'X' + '.' * 63}), space='hall'),
    'boss': dict(about='huge enemy, doom', bpm=(128, 142), keys='C D Eb', mode='phrygian', a=['i bII i bII i bII bVII V', 'i i bII i i bVI bII V'], b=['bVI bII i V bVI bII V V'], feel='hero', lead=('brass', 'C3', 'Eb4', 'C5'), second='choir', pads='choir',
                 arp=('spiccato', [0, 1, 0, 2, 0, 1, 0, 3], .5, 'C4'), bass=('synthbass', 'eight'), ostinato='strings',
                 drums=('acoustic', {'taiko': 'X..X..X.X.X...X.', 'taikohi': 'x.xxx.xxx.xxxxxx', 'anvil': '....x.......x...', 'kick': 'X.......X.......', 'crash': 'X' + '.' * 63}), space='cinema'),
    'village': dict(about='town, home, friendly people', bpm=(92, 104), keys='G F C D', mode='major', a=['I vi IV V I iii IV V', 'I IV I V I IV V I'], b=['IV V iii vi ii V I I', 'vi iii IV I ii V I I'], feel='song', lead=('flute', 'G4', 'C5', 'G5'), second='guitar', pads='strings',
                    arp=('guitar', [0, 2, 3, 2, 4, 2, 3, 2], .5, 'D4'), bass=('upright', 'two'), ostinato=None, drums=('acoustic', {'frame': 'X.....x.x.....o.', 'shaker': 'x.o.x.o.x.o.x.o.', 'tamb': '....o.......o...'}), space='studio'),
    'menu': dict(about='title screen, settings, calm focus', bpm=(72, 82), keys='C Eb F G', mode='major', a=['Imaj7 vi7 IVmaj7 Vsus4 Imaj7 iii7 IVmaj7 Vsus4', 'IVmaj7 Iadd9 Vsus4 vi7 IVmaj7 Iadd9 ii7 Vsus4'], b=['vi7 IVmaj7 Iadd9 Vsus4 vi7 IVmaj7 ii7 V7'], feel='calm',
                 lead=('piano', 'G4', 'D5', 'A5'), second='celesta', pads='pad', arp=('kalimba', [0, 2, 4, 3, 2, 4, 1, 3], .5, 'G4'), bass=('upright', 'long'), ostinato=None, drums=None, space='hall'),
    'shop': dict(about='store, cosy corner, jazz-tinged', bpm=(88, 100), keys='F Bb Eb C', mode='major', a=['ii7 V7 Imaj7 vi7 ii7 V7 Imaj7 Imaj7', 'Imaj7 vi7 ii7 V7 iii7 vi7 ii7 V7'], b=['IVmaj7 iv6 iii7 vi7 ii7 V7 Imaj7 V7'], feel='song', lead=('vibraphone', 'F4', 'C5', 'A5'), second='piano', pads='piano',
                 arp=None, bass=('upright', 'walk'), ostinato=None, drums=('acoustic', {'brush': 'x...x...x...x...', 'hat': '....x.......x...', 'kick': 'o.......o.......', 'rim': '......o.......o.'}), swing=1.0, space='room'),
    'dungeon': dict(about='caves, ruins, mystery', bpm=(66, 76), keys='A C D', mode='harmonic', a=['i i bVI i i iv bII V', 'i bVI i bVI iv i bII V'], b=['iv bVI i V iv bII V V'], feel='calm', lead=('celesta', 'A4', 'E5', 'C6'), second='ocarina', pads='strings',
                    arp=('harp', [0, 2, 1, 3], 1, 'A3'), bass=('upright', 'long'), ostinato=None, drums=('acoustic', {'taiko': 'x...........o...|................', 'frame': '......o.........'}), space='cave'),
    'horror': dict(about='something is wrong', bpm=(56, 64), keys='C B A', mode='phrygian', a=['i i bII i i i bII bII', 'i i i bII i i bVI bII'], b=['bII bII i i bVI bII i i'], feel='sparse', lead=('piano', 'C5', 'G5', 'C6'), second=None, pads='choir', arp=None, bass=('strings', 'long'), ostinato=None,
                   drums=('acoustic', {'taiko': 'o...............|................'}), space='church'),
    'chiptune': dict(about='8-bit console', bpm=(140, 160), keys='C G A E', mode='major', a=['I V vi IV I V IV V', 'I IV vi V I IV V V'], b=['vi IV I V vi IV V V', 'IV V iii vi ii V I V'], feel='busy', lead=('pulse25', 'C5', 'G5', 'E6'), second='pulse12', pads=None,
                     arp=('pulse12', [0, 1, 2, 3], .25, 'C5'), bass=('triangle', 'eight'), ostinato=None, drums=('chip', {'kick': 'x...x...x...x...|x...x...x..xx...', 'snare': '....x.......x...|....x.......x.xx', 'hat': 'x.x.x.x.x.x.x.x.'}), human=0, space='none', lufs=-15),
    'synthwave': dict(about='neon night, racing, 80s', bpm=(100, 114), keys='A F# D E', mode='minor', a=['i bVI bIII bVII i bVI bIII bVII', 'i bVII bVI V i bVII bVI bVII'], b=['bVI bVII i i bVI bVII bIII V'], feel='song', lead=('lead', 'A4', 'E5', 'C6'), second='supersaw', pads='supersaw',
                      arp=('synthpluck', [0, 2, 4, 2, 3, 2, 4, 1], .25, 'A4'), bass=('synthbass', 'octave'), ostinato=None, drums=('synth80', {'kick': 'X...x...X...x...', 'snare': '....X.......X...', 'hat': 'x.xxx.xxx.xxx.xx', 'tomlo': '.' * 60 + 'x.x.'}), human=.15, duck=1, space='plate'),
    'space': dict(about='stars, science, wonder', bpm=(62, 72), keys='D F C', mode='lydian', a=['Iadd9 II Iadd9 II vi7 II Iadd9 Iadd9', 'Imaj9 vi7 Imaj9 II Imaj9 vi7 IVmaj7 II'], b=['vi7 iii7 IVmaj7 II vi7 iii7 II II'], feel='sparse', lead=('glass', 'D5', 'A5', 'E6'), second='choir', pads='pad',
                  arp=('synthpluck', [0, 2, 4, 3, 1, 4, 2, 3], .5, 'D5'), bass=('pad', 'long'), ostinato=None, drums=None, space='church'),
    'puzzle': dict(about='thinking, playful, light', bpm=(104, 118), keys='C F G', mode='major', a=['I ii V I I IV ii V', 'I vi ii V I vi IV V'], b=['IV I ii vi IV I V V'], feel='song', lead=('marimba', 'C5', 'G5', 'E6'), second='celesta', pads=None, arp=('pizzicato', [0, 2, 1, 2], .5, 'E4'), bass=('pizzicato', 'two'), ostinato=None,
                   drums=('acoustic', {'block': 'x..x..x...x.x...', 'shaker': '..x...x...x...x.', 'rim': '............o...'}), space='room'),
    'racing': dict(about='speed, arcade, electronic', bpm=(168, 176), keys='E F# A', mode='minor', a=['i i bVI bVII i i bIII bVII', 'i bVI bIII bVII i bVI iv V'], b=['bVI bVII i i bVI bVII V V'], feel='song', lead=('lead', 'B4', 'E5', 'D6'), second='supersaw', pads='supersaw', arp=('synthpluck', [0, 3, 1, 4, 2, 3, 0, 4], .5, 'E5'),
                   bass=('synthbass', 'synco'), ostinato=None, drums=('electro', {'kick': 'X.........X.....', 'snare': '....X.......X..o', 'hat': 'x.x.x.x.x.x.x.x.', 'shaker': '.x.x.x.x.x.x.x.x', 'crash': 'X' + '.' * 127}), human=.1, duck=1, space='plate'),
}
LEVELS = {'melody': -1, 'drums': -2, 'bass': -4, 'pads': -8, 'arp': -9, 'ostinato': -7, 'second': -5}


def compose(style='adventure', seed=1, bars=16, bpm=None, key=None, energy=.7, ending=False):
    """Write a score in a style. energy 0..1 thins or thickens the arrangement. bars: 8, 16, 24 or 32.
    Everything returned is plain data you can edit before calling play()."""
    if style not in STYLES:
        raise ValueError(f"style must be one of {', '.join(STYLES)}")
    S = STYLES[style]
    rng = np.random.default_rng([int(seed), sum(map(ord, style))])
    bars = int(max(8, round(bars / 8) * 8))
    k = key or str(rng.choice(S['keys'].split()))
    kpc = chord(k)[0]
    scale = set(MODES[S['mode']])
    bpm = bpm or int(rng.integers(S['bpm'][0], S['bpm'][1] + 1))
    A, B = (str(rng.choice(S[q])).split() for q in 'ab')
    A, B = [[_roman(r, kpc) for r in q] for q in (A, B)]
    sections = ['A', 'B', 'A', 'B'][:bars // 8] if bars > 8 else ['A']
    chords = sum([A if s == 'A' else B for s in sections], [])
    lead, lo, _, hi = S['lead']
    lo, hi = midi(lo), midi(hi) if midi(hi) - midi(lo) >= 12 else midi(lo) + 15
    sc = lambda c: scale | {(p - kpc) % 12 for q in c for p in [(chord(q)[0] + i) % 12 for i in chord(q)[1]]} if S['mode'] == 'harmonic' else scale
    tune = {'A': _melody(rng, A, sc(A), kpc, 4, S['feel'], lo, hi), 'B': _melody(rng, B, sc(B), kpc, 4, S['feel'], lo + 2, hi + 2)}
    T = []
    def track(name, **kw): T.append({'name': name, 'level': LEVELS.get(name, -6), **kw})
    mel = ' '.join(_text(tune[s]) for s in sections)
    track('melody', instrument=lead, notes=mel, wet=-11, pan=.08)
    if S['second'] and len(sections) > 1 and energy > .35:        # the second voice sings the B part an octave away
        up = 12 if S['second'] in ('flute', 'celesta', 'strings', 'supersaw', 'choir', 'ocarina') and hi < 77 else 0
        silent = f'r:{32}'
        track('second', instrument=S['second'], notes=' '.join(silent if s == 'A' else _text([(m + up if m is not None else None, d) for m, d in tune['B']]) for s in sections), wet=-10, pan=-.22)
    ch = ' '.join(f'{c}:4' for c in chords)
    if S['pads']:
        track('pads', instrument=S['pads'], chords=ch, around='D4' if S['pads'] in ('strings', 'choir', 'pad', 'supersaw') else 'F4', voices=4, wet=-8, low_cut=150, **({'duck': 'drums'} if S.get('duck') else {}), **({'strum': .012} if S['pads'] == 'piano' else {}))
    if S['arp'] and energy > .2:
        ins, pat, st, ctr = S['arp']
        track('arp', instrument=ins, notes=_arp(chords, pat, st, midi(ctr), 4), wet=-9, pan=-.15, low_cut=180)
    track('bass', instrument=S['bass'][0], notes=_bassline(rng, chords, S['bass'][1], kpc, scale, 4, 29 if S['bass'][0] != 'triangle' else 36), wet=-26, **({'duck': 'drums'} if S.get('duck') else {}))
    if S['ostinato'] and energy > .5:
        track('ostinato', instrument=S['ostinato'], notes=_arp(chords, [0, 0, 1, 0, 2, 0, 1, 0] if S['ostinato'] == 'spiccato' else [0], .5 if S['ostinato'] == 'spiccato' else 4, 57, 4, 3), wet=-12, pan=.25, low_cut=140)
    if S['drums'] and energy > .1:
        kit, pat = S['drums']
        P = {}
        for n_, p in pat.items():
            p = p.replace('|', '')
            full = (p * (bars * 16 // len(p) + 1))[:bars * 16]
            if energy < .45 and n_ in ('snare', 'taikohi', 'hat', 'crash', 'anvil'):
                continue
            P[n_] = full
        if energy > .55 and kit != 'chip' and style not in ('shop', 'dungeon', 'horror', 'village', 'puzzle'):       # a fill into every section
            fill = {'acoustic': ('taikohi', 'x.x.xxxx'), 'synth80': ('tommid', 'x.xxx.xx'), 'electro': ('snare', 'o.o.xxXX')}[kit]
            row = list(P.get(fill[0], '.' * bars * 16))
            for s_ in range(8, bars + 1, 8):
                row[s_ * 16 - 8:s_ * 16] = fill[1]
            P[fill[0]] = ''.join(row)
        track('drums', kit=kit, pattern=P, levels={'hat': -13, 'shaker': -12, 'tamb': -13, 'crash': -8, 'ride': -12, 'rim': -8, 'block': -4, 'brush': -5, 'openhat': -12, 'anvil': -9}, wet=-15 if style != 'synthwave' else -11)
    return {'title': f'{style} {seed}', 'style': style, 'seed': int(seed), 'bpm': bpm, 'key': f"{k} {S['mode']}", 'meter': 4, 'bars': bars, 'swing': S.get('swing', 0), 'human': S.get('human', .5),
            'space': S['space'] if S['space'] != 'none' else 'booth', **({'match': 0} if style == 'chiptune' else {}), 'lufs': S.get('lufs', -16.0), 'ending': bool(ending), 'chords': ' | '.join(chords), 'tracks': T}


# layers for adaptive music: bring them in one by one as the action grows
INTENSITY = {'1_calm': ('pads', 'arp'), '2_moving': ('pads', 'arp', 'bass', 'melody'), '3_full': None}

STINGERS = {
    'victory': ('C', 132, [('brass', 'G4:.5 G4:.25 G4:.25 C5:1! E5:.5 D5:.5 E5:.5 G5:2.5!'), ('strings', 'r:1 C4+E4+G4:2 F4+A4+C5:1 C4+E4+G4+C5:3'), ('bell', 'r:4 C6:.5 E6:.5 G6:2')], {'taiko': 'X...X.x.x.x.X.......', 'crash': '..............X.....'}),
    'defeat': ('C', 76, [('piano', 'G4:1 F4:1 Eb4:1 D4:1 C4:3'), ('strings', 'C4+Eb4+G4:2 Ab3+C4+Eb4:2 C3+G3+C4+Eb4:3')], {'taiko': 'x...............o...........'}),
    'item': ('G', 140, [('celesta', 'G4:.5 B4:.5 D5:.5 G5:.5 B5:.5 D6:2'), ('harp', 'G3+D4:1 C4+G4:1 D4+A4:.5 G4+B4+D5:2')], {}),
    'level_complete': ('D', 124, [('flute', 'A5:.5 F#5:.5 D5:.5 E5:.5 F#5:.5 A5:.5 D6:3'), ('strings', 'D4+F#4+A4:2 G4+B4+D5:.5 A4+C#5+E5:.5 D4+F#4+A4+D5:3'), ('harp', 'D4:.25 F#4:.25 A4:.25 D5:.25 F#5:.25 A5:.25 D6:.5 r:1 D5+F#5+A5:3')], {'taiko': 'x...x...x.x.X...'}),
    'danger': ('E', 120, [('brass', 'E3+Bb3:.5! r:.5 E3+Bb3:.5! F3+B3:3!'), ('strings', 'E5:.25 F5:.25 E5:.25 F5:.25 E5:.25 F5:.25 E5:.25 F5:.25 E5+F5+Bb5:3')], {'taiko': 'X...X...X.x.X...', 'anvil': 'x...x...........'}),
    'secret': ('B', 120, [('celesta', 'F#5:.25 A5:.25 C6:.25 D#6:.25 G5:.25 A#5:.25 C#6:.25 E6:1.5'), ('glass', 'r:1.75 E6+B6:2')], {}),
}


def stinger(kind='victory', seed=1):
    """Short musical signals: victory, defeat, item, level_complete, danger, secret."""
    if kind not in STINGERS:
        raise ValueError(f"stinger must be one of {', '.join(STINGERS)}")
    k, bpm, parts, dr = STINGERS[kind]
    beats = max(sum(eval_len(t.rstrip('!?').split(':')[1]) for t in n.split()) for _, n in parts)
    bars = int(np.ceil(beats / 4))
    pad_ = lambda n: n + f" r:{bars * 4 - sum(eval_len(t.rstrip('!?').split(':')[1]) for t in n.split()):g}" if sum(eval_len(t.rstrip('!?').split(':')[1]) for t in n.split()) < bars * 4 else n
    T = [{'name': f'{i}_{ins}', 'instrument': ins, 'notes': pad_(n), 'level': -3 * i, 'wet': -9} for i, (ins, n) in enumerate(parts)]
    if dr:
        T.append({'name': 'drums', 'kit': 'acoustic', 'pattern': {a: (p + '.' * 256)[:bars * 16] for a, p in dr.items()}, 'level': -4, 'wet': -11, 'levels': {'crash': -7}})
    return {'title': kind, 'seed': seed, 'bpm': bpm, 'key': k, 'meter': 4, 'bars': bars, 'space': 'hall', 'ending': True, 'tracks': T}
