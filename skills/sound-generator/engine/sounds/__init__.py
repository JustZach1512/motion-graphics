"""Catalogue of ready-made sounds. Each one is a function (rng, **parameters) -> raw signal; render() then
puts it in a place, in front of a microphone, and masters it."""
import inspect
import zlib

import numpy as np

from .. import dsp, finish, space as _space

CATALOG = {}

# parameters every sound accepts on top of its own
COMMON = {
    'space': 'where it happens: ' + ', '.join(_space.SPACES) + ', none',
    'distance': 'metres from the microphone; more distance = more room, less detail',
    'wet': 'trim of the room sound in dB (-6 drier, +6 wetter)',
    'pitch': 'semitones up or down, like changing tape speed (also changes size and length)',
    'tone': 'tilt in dB: + brighter, - darker',
    'grit': '0 clean .. 1 heavy analogue saturation',
    'width': '0 mono .. 1 as made .. 1.5 wider',
    'backwards': '1 plays it in reverse',
}


class Sound:
    def __init__(self, fn, name, family, about, want, space, distance, wet, mode, lufs, floor, params, finish_kw):
        self.__dict__.update(locals())
        sig = inspect.signature(fn).parameters
        self.defaults = {k: v.default for k, v in sig.items() if k != 'rng'}
        missing = set(self.defaults) ^ set(params)
        if missing:
            raise TypeError(f'{name}: undocumented or unknown parameters {missing}')


def sound(name, family, about, want=(), space='room', distance=0.8, wet=0.0, mode='oneshot', lufs=None, floor=-74.0, finish_kw=None, **params):
    """Register a sound. want: what an independent listener should call it (AudioSet labels).
    floor: level of the room's own air in dB. Sequences (typing, steps) need -45: real pauses are never digital black."""
    def deco(fn):
        CATALOG[name] = Sound(fn, name, family, about, tuple(want), space, distance, wet, mode, lufs, floor, params, finish_kw or {})
        return fn
    return deco


def rng_for(name, seed):
    return np.random.default_rng([int(seed), zlib.crc32(name.encode())])


def dress(x, rng, space=None, distance=1.0, wet=0.0, pitch=0.0, tone=0.0, grit=0.0, width=1.0, backwards=0, place_seed=1, floor=-74.0):
    """Shared last steps: pitch, direction, colour, place and microphone."""
    x = x if x.ndim == 2 else dsp.stereo(x)
    if pitch:
        x = dsp.varispeed(x, 2 ** (pitch / 12))
    if backwards:
        x = dsp.reverse(x)
    if grit:
        x = dsp.drive(x, 0.6 + 5 * grit)
    if space not in (None, 'none', 'dry'):
        x = _space.put_in(x, space, distance, wet, seed=place_seed)
    if tone:
        x = dsp.eq(x, [(60, -tone), (1000, 0), (9000, tone)])
    if width != 1.0:
        m, s = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * width
        x = np.stack([m + s, m - s], 1)
    return finish.capture(x, rng, floor_db=floor)


def render(name, seed=1, raw=False, **kw):
    """Make one take of a catalogue sound, ready to export. Returns (audio, settings used)."""
    if name not in CATALOG:
        import difflib
        near = difflib.get_close_matches(name, CATALOG, 4, 0.4)
        raise KeyError(f"no sound called '{name}'." + (f" Did you mean {', '.join(near)}?" if near else ''))
    s = CATALOG[name]
    own = {**s.defaults}
    common = {'space': s.space, 'distance': s.distance, **({'wet': s.wet} if s.wet else {})}
    for k, v in kw.items():
        if k in own:
            own[k] = v
        elif k in COMMON:
            common[k] = v
        else:
            raise KeyError(f"'{name}' has no parameter '{k}'. It has: {', '.join([*own, *COMMON])}")
    rng = rng_for(name, seed)
    if s.mode == 'loop':                       # render extra, keep the steady middle, hide the seam
        seam, skip = min(1.2, own['dur'] * 0.2), 0.7
        x = s.fn(rng, **{**own, 'dur': own['dur'] + seam + skip})
        x = dress(x, rng, floor=s.floor, **common)
        a = dsp.n_of(skip)
        x = finish.loop(x[a:a + dsp.n_of(own['dur'] + seam)], seam)
        return finish.master(x, -1.5, s.lufs or -24.0, cut=False, out=0.0), {**own, **common}
    x = s.fn(rng, **own)
    if raw:
        return x, {**own, **common}
    x = dress(x, rng, floor=s.floor, **common)
    return finish.master(x, **{'peak': -1.0, 'lufs': s.lufs, **s.finish_kw}), {**own, **common}


from . import motion, hits, interface, objects, steps, nature, machines, scifi, ambience  # noqa: E402,F401
