"""The main voice of this skill: Stable Audio 3, a neural network that Stability AI trained on 1,278,902 real recordings.

It is the same kind of technology as the paid sound-effect services, but open and running here: no account, no key,
no credits, and no graphics card. Works on Linux, macOS and Windows (x64) through LiteRT.

    v = Voice('effects')                                  # or 'music', or 'large' for both at top quality
    x = v.make('TrackType: SFX, a deep water splash ...', seconds=3, seed=1)        # (n, 2) at 48 kHz

The LiteRT runtime below is adapted from github.com/Stability-AI/stable-audio-3 (optimized/tflite), MIT License,
Copyright (c) 2026 Stability AI. The model weights are downloaded from Stability AI's own repository on first use, are
NOT part of this skill, and are licensed under the Stability AI Community License. Powered by Stability AI."""
import atexit
import os
import shutil
import sys

import numpy as np
from scipy.signal import resample_poly

from . import store
from .dsp import SR
from .store import Unavailable

LIMIT = {'effects': 120.0, 'music': 120.0, 'large': 380.0}       # seconds
RATE = 44100
HOP = 4096                                                       # samples per latent frame
CH, TOK, DIM, MEM = 256, 256, 768, 64


def needs(family, fine=False):
    return ['tokens', 'text', family] + (['out-fine'] if family == 'large' else ['out', 'out-fine'] if fine else ['out'])


def pick_family(music=False, prefer='auto'):
    """'large' when this machine has the memory and disk for it, otherwise the small specialist."""
    small = 'music' if music else 'effects'
    if prefer in ('small', 'fast'):
        return small
    if prefer == 'large':
        return 'large'
    try:
        free = os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 1e9
        total = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 1e9
    except (ValueError, OSError, AttributeError):
        free = total = 8.0
    os.makedirs(store.CACHE, exist_ok=True)
    room = shutil.disk_usage(store.CACHE).free / 1e9
    return 'large' if max(free, total * .55) > 6.5 and room > 2.2 * store.missing(needs('large')) / 1e9 + 2 else small


# ---------------------------------------------------------------- LiteRT plumbing (adapted from Stability AI, MIT)

def _quiet():
    os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')
    try:
        from ai_edge_litert.compiled_model import CompiledModel, Options
        from ai_edge_litert.cpu_options import CpuOptions
        from ai_edge_litert.interpreter import Interpreter
        import sentencepiece
    except ImportError as e:
        raise Unavailable(f'missing library ({e.name}). Run: pip install "ai-edge-litert>=2.2.0" sentencepiece onnxruntime')
    return CompiledModel, Options, CpuOptions, Interpreter, sentencepiece


class _hush:
    """LiteRT prints harmless warnings straight to the terminal; keep them out of the way."""

    def __enter__(self):
        if os.environ.get('SFX_DEBUG'):
            self.o = None
            return
        sys.stderr.flush()
        self.o = os.dup(2)
        n = os.open(os.devnull, os.O_WRONLY)
        os.dup2(n, 2)
        os.close(n)

    def __exit__(self, *a):
        if self.o is not None:
            os.dup2(self.o, 2)
            os.close(self.o)


class _Rungs:
    """One file holding the same network compiled for several lengths, sharing its weights."""

    def __init__(self, path, threads):
        CompiledModel, Options, CpuOptions, self.Interpreter, _ = _quiet()
        self.path = path
        self.m = CompiledModel.from_file(path, options=Options(cpu_options=CpuOptions(num_threads=int(threads), xnnpack_weight_cache_path=path + '.xnnwc')))
        self.keys = {self.m.get_signature_by_index(i)['key']: i for i in range(self.m.get_num_signatures())}
        self.sig = {int(k[1:]): v for k, v in self.keys.items() if k.startswith('s') and k[1:].isdigit()}
        self.sizes = sorted(self.sig)
        self._b = {}

    def bufs(self, si):
        if si not in self._b:
            self._b[si] = (self.m.create_input_buffers(si), self.m.create_output_buffers(si))
        return self._b[si]


class _Codec(_Rungs):
    """Sound <-> latent frames, in overlapping tiles."""

    def __init__(self, path, threads, overlap, encode=False):
        super().__init__(path, threads)
        self.over, self.enc = overlap, encode

    def _windows(self, L, C):
        if L <= C:
            return [0]
        step = C - 2 * self.over
        s = list(range(0, L - C, step))
        return s + [L - C] if not s or s[-1] != L - C else s

    def _size(self, L):
        c = [((len(self._windows(L, R)) * R, len(self._windows(L, R))), R) for R in self.sizes if R == L or (R < L and R > 2 * self.over)]
        return min(c)[1] if c else next((R for R in self.sizes if R >= L), self.sizes[-1])

    def _one(self, x, R):
        u, v = (HOP, 1) if self.enc else (1, HOP)
        L = x.shape[2] // u
        if L < R:
            x = np.concatenate([x, np.repeat(x[:, :, -u:], R - L, 2) if u == 1 else np.zeros(x.shape[:2] + ((R - L) * u,), np.float32)], 2)
        i, o = self.bufs(self.sig[R])
        i[0].write(np.ascontiguousarray(x[:, :, :R * u], np.float32))
        self.m.run_by_index(self.sig[R], i, o)
        c = CH if self.enc else 2
        return np.asarray(o[0].read(c * R * v, np.float32)).reshape(1, c, R * v)[:, :, :L * v]

    def __call__(self, x):
        u, v = (HOP, 1) if self.enc else (1, HOP)
        L = x.shape[2] // u
        R = self._size(L)
        if L <= R:
            return self._one(x, R)
        out = np.zeros((1, CH if self.enc else 2, L * v), np.float32)
        half = min(self.over, 8 if not self.enc else 12)
        for s in self._windows(L, R):
            y = self._one(x[:, :, s * u:(s + R) * u], R)
            a, b = 0 if s == 0 else half, R if s + R >= L else R - half
            out[:, :, (s + a) * v:(s + b) * v] = y[:, :, a * v:b * v]
        return out


class _Mind(_Rungs):
    """The diffusion transformer: turns noise into latent sound, guided by the text."""

    def __init__(self, path, threads):
        super().__init__(path, threads)
        self.slot, self.gc_n = {}, 9216
        for j, d in enumerate(self.Interpreter(model_path=path).get_input_details()):
            s = [int(q) for q in d['shape']]
            k = ('am' if len(s) == 4 else 't5m' if len(s) == 2 and s[1] == TOK else 'gc' if len(s) == 2 else 'lac' if len(s) == 3 and s[1] == CH + 1
                 else 't5h' if len(s) == 3 and s[2] == DIM else 'x' if len(s) == 3 else 'sec')
            self.slot[k] = j
            if k == 'gc':
                self.gc_n = s[1]

    def bind(self, L, hidden, mask, seconds, keep=None):
        R = next((r for r in self.sizes if r >= L), None)
        if R is None:
            raise ValueError('that is longer than this model can make')
        self.L, self.R, self.si, self.sec = L, R, self.sig[R], np.array([seconds], np.float32)
        self.i, self.o = self.bufs(self.si)
        am = np.zeros((1, 1, 1, MEM + R), np.float32)
        am[..., MEM + L:] = -1e9
        self._w('sec', self.sec)
        self._w('lac', np.zeros((1, CH + 1, R), np.float32) if keep is None else self._pad(keep))
        self._w('am', am)
        self._w('t5h', hidden.reshape(1, TOK, DIM))
        self._w('t5m', mask.reshape(1, TOK))
        self._gc = {}

    def _pad(self, a):
        return np.pad(a, ((0, 0), (0, 0), (0, self.R - a.shape[2])))

    def _w(self, k, a):
        self.i[self.slot[k]].write(np.ascontiguousarray(a, np.float32))

    def __call__(self, x, t):
        if t not in self._gc:
            gi, go = self.bufs(self.keys['gcond'])
            gi[0].write(self.sec)
            gi[1].write(np.array([t], np.float32))
            self.m.run_by_index(self.keys['gcond'], gi, go)
            self._gc[t] = np.asarray(go[0].read(self.gc_n, np.float32)).reshape(1, self.gc_n).copy()
        self._w('x', self._pad(x))
        self._w('gc', self._gc[t])
        self.m.run_by_index(self.si, self.i, self.o)
        return np.asarray(self.o[0].read(CH * self.R, np.float32)).reshape(1, CH, self.R)[:, :, :self.L].copy()


def _schedule(steps, top=1.0):
    """Noise levels from `top` down to 0. Float32 all the way, so a seed gives the same sound as the official program."""
    t = np.linspace(1.0, 0.0, steps + 1).astype(np.float32)
    s = 1.0 / (1.0 + np.exp(2.0 - t * (2.0 + 6.2)))
    s = np.where(t >= 1, 1.0, np.where(t <= 0, 0.0, s)).astype(np.float32) * np.float32(top)
    s[0] = np.float32(top)
    return s


# ---------------------------------------------------------------- the voice

class Voice:
    """Loads once, then makes as many takes as you like."""

    def __init__(self, family='effects', threads=None, quiet=False, fine=False):
        if family not in LIMIT:
            raise ValueError(f"family must be one of {', '.join(LIMIT)}")
        self.family, self.threads, self.fine = family, threads or min(8, os.cpu_count() or 4), fine or family == 'large'
        *_, Interpreter, spm = _quiet()
        p = store.get(needs(family, fine), quiet)
        if not os.environ.get('SFX_DEBUG'):
            atexit.register(lambda: os.dup2(os.open(os.devnull, os.O_WRONLY), 2))      # LiteRT also talks while it closes
        with _hush():
            self.sp = spm.SentencePieceProcessor()
            self.sp.LoadFromFile(p['tokens'])
            self.t5 = Interpreter(model_path=p['text'], num_threads=self.threads)
            self.t5.allocate_tensors()
            self.mind = _Mind(p[family], self.threads)
            self.out = _Codec(p['out'], self.threads, 16) if 'out' in p else None
            self.out_fine = _Codec(p['out-fine'], self.threads, 12) if 'out-fine' in p else None
        self.inn = None
        self._texts = {}

    def _read(self, text):
        if text not in self._texts:
            ids, mask = np.zeros((1, TOK), np.int32), np.zeros((1, TOK), np.int32)
            k = self.sp.Encode(text)[:TOK]
            ids[0, :len(k)] = k
            mask[0, :len(k)] = 1
            a, b = (d['index'] for d in sorted(self.t5.get_input_details(), key=lambda d: d['name']))
            self.t5.set_tensor(a, ids)
            self.t5.set_tensor(b, mask)
            self.t5.invoke()
            self._texts[text] = (self.t5.get_tensor(self.t5.get_output_details()[0]['index']).copy(), mask.astype(np.float32))
        return self._texts[text]

    def hear(self, x, frames=None):
        """48 kHz audio -> latent frames."""
        if self.inn is None:
            p = store.get(['in'])['in']
            with _hush():
                self.inn = _Codec(p, self.threads, 12, True)
        y = resample_poly(x if x.ndim == 2 else np.stack([x, x], 1), 147, 160, axis=0)
        L = frames or max(1, int(np.ceil(len(y) / HOP)))
        E = L + L % 2
        y = np.pad(y[:E * HOP], ((0, max(0, E * HOP - len(y))), (0, 0)))
        with _hush():
            return self.inn(y.T[None].astype(np.float32))[:, :, :L]

    def sketch(self, prompt, seconds=3.0, seed=1, like=None, change=1.0, redo=None, steps=8):
        """The sound as latent frames. Arguments as in make()."""
        if not 0.3 <= seconds <= LIMIT[self.family]:
            raise ValueError(f'seconds must be between 0.3 and {LIMIT[self.family]:.0f} for this model')
        L = max(1, int(np.ceil(seconds * RATE / HOP)))
        rng = np.random.default_rng(int(seed))
        x = rng.standard_normal((1, CH, L)).astype(np.float32)
        extra = [rng.standard_normal((1, CH, L)).astype(np.float32) for _ in range(steps)]
        top, base, keep = 1.0, None, None
        if like is not None:
            base = self.hear(like, L)
            if redo:
                a, b = (int(round(q * RATE / HOP)) for q in redo)
                keep = np.ones((1, 1, L), np.float32)
                keep[:, :, max(0, a):min(L, max(b, a + 1))] = 0
            else:
                top = float(np.clip(change, .05, 1))
                x = base * (1 - top) + x * top
        s = _schedule(steps, top)
        with _hush():
            h, m = self._read(prompt)
            self.mind.bind(L, h, m, seconds, None if keep is None else np.concatenate([keep, base * keep], 1))
            for i in range(steps):
                t, n = float(s[i]), float(s[i + 1])
                clean = x - t * self.mind(x, t)
                x = (1 - n) * clean + n * extra[i] if i < steps - 1 and n > 0 else clean
                if keep is not None:
                    x = base * keep + x * (1 - keep)
        return x

    def render(self, latent, seconds, fine=None):
        """Latent frames -> (n, 2) at 48 kHz. fine: the larger, more faithful decoder."""
        L = latent.shape[2]
        out = self.out_fine if self.out_fine and (fine or self.out is None or (fine is None and self.fine)) else self.out
        with _hush():
            y = out(np.concatenate([latent, latent[:, :, -1:]], 2) if L % 2 else latent)[0, :, :int(round(seconds * RATE))]
        return resample_poly(y.T.astype(float), 160, 147, axis=0)[:int(round(seconds * SR))]

    def make(self, prompt, seconds=3.0, seed=1, like=None, change=1.0, redo=None, steps=8, fine=None):
        """One take as (n, 2) at 48 kHz.

        like: existing 48 kHz audio to start from. change: how far to move away from it (0.3 a touch, 0.5 same
        timing and notes with a new sound, 0.8 only the gist). redo=(start, end): keep `like` and only rewrite those seconds."""
        return self.render(self.sketch(prompt, seconds, seed, like, change, redo, steps), seconds, fine)

    def loop(self, x, prompt, seed=1, window=None):
        """Turn 48 kHz audio into a loop: put its end against its beginning and let the model rewrite the join,
        so the sound really continues instead of being cross-faded. window: seconds rewritten on each side of the join."""
        n = len(x)
        w = window or min(2.0, n / SR * .22)
        side = int(min(n / 2, max(6.0, 4 * w) * SR))               # enough around the join to understand it
        y = np.concatenate([x[-side:], x[:side]])
        z = self.make(prompt, len(y) / SR, seed, like=y, redo=(side / SR - w, side / SR + w))
        z = np.pad(z, ((0, max(0, len(y) - len(z))), (0, 0)))[:len(y)]
        t = np.abs(np.arange(len(y)) - side) / SR
        g = np.clip((w + .10 - t) / .12, 0, 1)
        g = (0.5 - 0.5 * np.cos(np.pi * g))[:, None]
        y = y * (1 - g) + z * g
        out = x.copy()
        k = min(side, int((w + .15) * SR))
        out[-k:] = y[side - k:side]
        out[:k] = y[side:side + k]
        return out
