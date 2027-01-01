"""An independent ear: YAMNet, a small classifier Google trained on two million real clips (Apache-2.0).

It was never told what we tried to make, so its answer is honest: if a 'door' comes back as 'Synthesizer', the
sound needs work. It is reliable for water, weather, glass, typing, knocks, whooshes, explosions, birds, music.
It is weak on very short or invented sounds, so read it as a second opinion, not a verdict.

Optional: needs `pip install ai-edge-litert` and one 4 MB download from Google on first use."""
import os
import urllib.request
import zipfile
from math import gcd

import numpy as np
from scipy.signal import resample_poly

URL = 'https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite'
CACHE = os.environ.get('SOUND_GENERATOR_CACHE', os.path.join(os.path.expanduser('~'), '.cache', 'sound-generator'))
FAKE = ('Synthesizer', 'Sine wave', 'Beep, bleep', 'Chirp tone', 'Electronic music', 'White noise', 'Theremin', 'Dial tone', 'Busy signal', 'Electronic tuner', 'Sidetone')
_net = None


def available():
    try:
        _load()
        return True, ''
    except ImportError:
        return False, 'pip install ai-edge-litert'
    except Exception as e:
        return False, f'could not download the model: {e}'


def _load():
    global _net
    if _net is None:
        try:
            from ai_edge_litert.interpreter import Interpreter
        except ImportError:
            from tflite_runtime.interpreter import Interpreter
        p = os.path.join(CACHE, 'yamnet.tflite')
        if not os.path.exists(p):
            os.makedirs(CACHE, exist_ok=True)
            urllib.request.urlretrieve(URL, p + '.part')
            os.replace(p + '.part', p)
        labels = zipfile.ZipFile(p).read('yamnet_label_list.txt').decode().strip().splitlines()
        it = Interpreter(model_path=p, num_threads=2)
        it.allocate_tensors()
        _net = (it, it.get_input_details()[0], it.get_output_details()[0], labels)
    return _net


def listen(x, sr=48000):
    """{label: best score over the sound}"""
    it, i, o, labels = _load()
    x = np.asarray(x, float)
    x = x.mean(1) if x.ndim > 1 else x
    g = gcd(16000, sr)
    x = resample_poly(x, 16000 // g, sr // g)
    x = x / (np.abs(x).max() + 1e-12) * .5
    W = 15600
    if len(x) < W:
        x = np.pad(x, (0, W - len(x)))
    best = np.zeros(len(labels))
    for a in range(0, len(x) - W + 1, W // 2):
        it.set_tensor(i['index'], x[a:a + W].astype(np.float32).reshape(i['shape']))
        it.invoke()
        best = np.maximum(best, it.get_tensor(o['index']).reshape(-1))
    return dict(zip(labels, map(float, best)))


def opinion(x, want=()):
    """Top guesses, how well it matches what we wanted, and how synthetic it sounds."""
    s = listen(x)
    top = sorted(s.items(), key=lambda q: -q[1])[:5]
    w = max(((s.get(k, 0.0), k) for k in want), default=(None, None))
    f = max((s[k], k) for k in FAKE)
    return {'hears': [(k, round(v, 2)) for k, v in top], 'match': w[0], 'match_label': w[1], 'synthetic': round(f[0], 2), 'synthetic_label': f[1]}
