"""The skill's ears. Claude cannot hear, so two listeners that were trained with real sounds and real people do it.

match    CLAP (LAION, Apache-2.0), a network that learned to connect sounds with descriptions. It hears a take and says
         how close it is to the words that were asked for, and what else it could be.
quality  a tiny judge (judge.json) that predicts the score people would give to the recording itself. It learned by
         imitating Audiobox Aesthetics (Meta, CC-BY 4.0), which learned from human listeners.

They are very good at throwing away bad takes and fair at choosing between good ones. The last word is the user's.
Needs onnxruntime and a 163 MB download on first use."""
import hashlib
import json
import os
import re
from math import gcd

import numpy as np
from scipy.signal import resample_poly

from . import store

FILES = ['ear-sound', 'ear-text', 'ear-tokens']
WORDS = """water splash|stone dropping into water|pouring water|dripping water|swimming|bubbles underwater|boiling water|toilet flushing|heavy rain|light rain|thunder|strong wind|leaves rustling|campfire crackling|river stream|ocean waves|birds singing|crickets at night|frogs|insects buzzing|owl|explosion|distant explosion|cinematic boom|punch|slap|body falling|rocks falling|glass breaking|glass clinking|wood cracking|knocking on wood|door closing|door creaking|metal clang|metal scraping|sword clash|sword swing|hammer on anvil|hammering|sawing wood|gunshot|machine gun|reloading a gun|arrow shot|keys jingling|coins|paper crumpling|page turning|zipper|cloth rustling|light switch|button click|mouse click|keyboard typing|camera shutter|clock ticking|lighting a match|footsteps on gravel|footsteps on wood|footsteps on grass|footsteps on snow|running footsteps|monster roar|zombie groan|dog barking|cat meowing|horse galloping|wolf howling|rooster|cow|sheep|lion roaring|wings flapping|slime squelch|eating food|drinking|car engine starting|car passing by|car horn|motorcycle|helicopter|airplane|train|boat|electric drill|robot servo motor|factory machine|vacuum cleaner|fan hum|alarm siren|police siren|bell ringing|church bells|doorbell|telephone ringing|electric spark|laser gun|energy shield|teleport|magic spell|fireball|magic chimes|power up game sound|coin pickup game sound|game over sound|8-bit game sound|error buzzer|notification chime|soft pop|whoosh|deep whoosh|riser building tension|reverse cymbal|sub bass drop|digital glitch|radio static|white noise|electric hum|synthesizer tone|pure beep|city traffic|restaurant crowd talking|crowd cheering|applause|children playing|man speaking|woman speaking|laughing|screaming|coughing|heartbeat|breathing|whistling|singing|cave ambience|spaceship interior|office room tone|silence|acoustic guitar|electric guitar|piano|violin|orchestra|epic orchestral music|flute|drums|electronic dance music|hip hop beat|rock band|jazz|ambient music|chiptune music|music box|choir|bass guitar|marimba|horror music|folk music|synthwave music""".split('|')
_s = {}


def available():
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False, 'pip install onnxruntime'
    try:
        store.get(FILES)
        return True, ''
    except store.Unavailable as e:
        return False, str(e)


def _session(name):
    if name not in _s:
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads = min(4, os.cpu_count() or 2)
        o.log_severity_level = 3
        _s[name] = ort.InferenceSession(store.get([name])[name], o, providers=['CPUExecutionProvider'])
    return _s[name]


# ---------------------------------------------------------------- sound -> 512 numbers

def _mel():
    f = np.linspace(0, 24000, 513)
    hz = lambda m: np.where(m < 15, 200 * m / 3, 1000 * np.exp((m - 15) * np.log(6.4) / 27))
    top = 15 + 27 * np.log(14.0) / np.log(6.4)
    p = hz(np.linspace(0.75, top, 66))
    W = np.zeros((513, 64))
    for i in range(64):
        a, b, c = p[i:i + 3]
        W[:, i] = np.maximum(0, np.minimum((f - a) / (b - a), (c - f) / (c - b))) * 2 / (c - a)
    return W


def _picture(x):
    """10 s of 48 kHz mono as the log-mel picture CLAP was trained on; shorter sounds are repeated to fill it."""
    N = 480000
    if len(x) < N:
        x = np.tile(x, N // len(x))
        x = np.pad(x, (0, N - len(x)))
    x = np.pad(x[:N], 512, mode='reflect')
    if 'mel' not in _s:
        _s['mel'] = (_mel(), np.hanning(1025)[:-1])
    M, w = _s['mel']
    F = np.lib.stride_tricks.sliding_window_view(x, 1024)[::480] * w
    return (10 * np.log10(np.maximum(np.abs(np.fft.rfft(F, axis=1)) ** 2 @ M, 1e-10)))[None, None].astype(np.float32)


def hear(x, sr=48000):
    """A take as 512 numbers of length 1: its position in the map of sounds and words."""
    x = np.asarray(x, float)
    x = x.mean(1) if x.ndim > 1 else x
    if sr != 48000:
        g = gcd(sr, 48000)
        x = resample_poly(x, 48000 // g, sr // g)
    x = x / (np.abs(x).max() + 1e-9) * .9
    N = 480000
    at = [0] if len(x) <= N * 1.25 else np.linspace(0, len(x) - N, min(4, int(np.ceil(len(x) / N)))).astype(int)
    e = np.mean([_session('ear-sound').run(None, {'input_features': _picture(x[a:a + N])})[0][0] for a in at], 0)
    return e / np.linalg.norm(e)


# ---------------------------------------------------------------- words -> 512 numbers

def _tokens(s):
    """Byte-level BPE, as RoBERTa does it."""
    if 'bpe' not in _s:
        with open(store.get(['ear-tokens'])['ear-tokens'], encoding='utf-8') as f:
            m = json.load(f)['model']
        keep = [*range(33, 127), *range(161, 173), *range(174, 256)]
        by = {b: chr(b) for b in keep}
        by.update({b: chr(256 + i) for i, b in enumerate(q for q in range(256) if q not in keep)})
        _s['bpe'] = (m['vocab'], {tuple(q.split(' ')) if isinstance(q, str) else tuple(q): i for i, q in enumerate(m['merges'])}, by)
    vocab, rank, by = _s['bpe']
    out = [0]
    for w in re.findall(r"'s|'t|'re|'ve|'m|'ll|'d| ?[^\W\d_]+| ?\d+| ?(?:[^\s\w]|_)+|\s+(?!\S)|\s+", s):
        p = [by[b] for b in w.encode()]
        while len(p) > 1:
            r = [rank.get(q, 1 << 30) for q in zip(p, p[1:])]
            i = min(range(len(r)), key=r.__getitem__)
            if r[i] == 1 << 30:
                break
            p[i:i + 2] = [p[i] + p[i + 1]]
        out += [vocab[q] for q in p]
    return out[:256] + [2]


def plain(prompt):
    """A prompt without the catalogue tags: the ear understands sentences."""
    return re.sub(r'\b(TrackType|VocalType|Genre|Instruments?|Format|Mood|Moods)\s*:\s*', '', re.sub(r'TrackType\s*:\s*\w+\s*,?|VocalType\s*:\s*\w+\s*,?', '', prompt)).strip(' ,')


def words(text):
    k = ('w', text)
    if k not in _s:
        e = _session('ear-text').run(None, {'input_ids': np.array([_tokens(text)], np.int64)})[0][0]
        _s[k] = e / np.linalg.norm(e)
    return _s[k]


def _map():
    if 'map' not in _s:
        h = hashlib.sha1('|'.join(WORDS).encode()).hexdigest()[:10]
        _s['map'] = np.array(store.remember(f'clap/words-{h}.json', lambda: [[round(float(q), 4) for q in words(w)] for w in WORDS]))
    return _s['map']


# ---------------------------------------------------------------- opinions

def quality(e, music=False):
    """Predicted human score, 1 to 10, of how good the recording is (real library recordings average about 7)."""
    if 'judge' not in _s:
        with open(os.path.join(os.path.dirname(__file__), 'judge.json'), encoding='utf-8') as f:
            _s['judge'] = json.load(f)
    j = _s['judge']
    return float(np.dot(e, j['weights']) + j['bias'])


def opinion(x, asked=None, e=None):
    """{'hears': [(words, closeness)], 'quality': 1-10, 'match': closeness to `asked`, 'rank': 1 = no other word fits better}"""
    e = hear(x) if e is None else e
    q = _map() @ e
    top = np.argsort(-q)[:4]
    r = {'hears': [(WORDS[i], round(float(q[i]), 2)) for i in top], 'quality': round(quality(e), 1), 'match': None, 'rank': None}
    if asked:
        m = float(words(plain(asked)) @ e)
        r['match'], r['rank'] = round(m, 2), int((q > m).sum()) + 1
    return r
