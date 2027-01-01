"""Downloads the open models once, checks them byte for byte, and keeps them outside the skill folder."""
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request

CACHE = os.environ.get('SOUND_GENERATOR_CACHE', os.path.join(os.path.expanduser('~'), '.cache', 'sound-generator'))

_SA3 = ('stable-audio-3', 'stabilityai/stable-audio-3-optimized', '30cb2644da54bfa63275d1bc7f1fa67fc718680f')
_CLAP = ('clap', 'Xenova/clap-htsat-unfused', 'c28f2883575e590e04d3146ff0713c2448d691ba')

FILES = {   # short name: (collection, path in its Hugging Face repository, bytes, sha256). Pinned, so they never change under us
    'tokens':     (_SA3, 'tokenizer.model', 4241003, '61a7b147390c64585d6c3543dd6fc636906c9af3865a5548f27f31aee1d4c8e2'),
    'text':       (_SA3, 'tflite/t5gemma/encoder_fp16.tflite', 563818608, '8530d0b3e6b9b9dcf1239145c2a853fb749708eaddbb472ff8f0802b50059372'),
    'effects':    (_SA3, 'tflite/sa3-sm-sfx/dit_w8a8.tflite', 539350360, 'd3f99409f446eff9a625768ba2ee09a2347ea90c4897c1662fbcd8837fae3045'),
    'music':      (_SA3, 'tflite/sa3-sm-music/dit_w8a8.tflite', 539350360, '1d8ef99bf10f51cc52b68f7b527d3773828e700758b253edd8a8e088a906e241'),
    'large':      (_SA3, 'tflite/sa3-m/dit_w8a8.tflite', 1667708664, 'e60ea3a8b530de93ee7f1fd7b4426597006dbcde7bce45750d39c439f4ef9602'),
    'out':        (_SA3, 'tflite/same-s/dec_w8a8.tflite', 94092016, '2fc31cdc42a54342233fb8c6da636565b1191d97002665e21812e981490434a6'),
    'out-fine':   (_SA3, 'tflite/same-l/dec_w8a8.tflite', 515381432, '53dbca41ec9620257834bda4f3008a2cd5072afba564b84906f8ffdfca2647e7'),
    'in':         (_SA3, 'tflite/same-s/enc_w8a8.tflite', 66416616, 'e052fc9b4dcf40a17a1c9207e947d7f7488848ca83fc2eb9e84e5d69d763f88e'),
    'ear-sound':  (_CLAP, 'onnx/audio_model_quantized.onnx', 34301667, '3fcff2c8824e7bcb83a983f2a49edab3b60cbcf4872ac70efee517355173bd1f'),
    'ear-text':   (_CLAP, 'onnx/text_model_quantized.onnx', 126603263, '1a3df8b197e249816e08415fd040434c44762b2eea7eb7bf8a48a0f0bf3c14e5'),
    'ear-tokens': (_CLAP, 'tokenizer.json', 2108774, 'dc239041d98de27ffc3975473a1a23e3db4c937b23c138c38bbc66588bd247e5'),
}
HOSTS = 'huggingface.co, cas-bridge.xethub.hf.co, us.aws.cdn.hf.co, us.gcp.cdn.hf.co'


class Unavailable(RuntimeError):
    """A model cannot be used here. The message says what to do about it."""


def where(name):
    (folder, _, _), path, _, _ = FILES[name]
    return os.path.join(CACHE, folder, *path.split('/'))


def have(name):
    p = where(name)
    return os.path.exists(p) and os.path.getsize(p) == FILES[name][2]


def missing(names):
    """Bytes still to download."""
    return sum(FILES[n][2] for n in names if not have(n))


def get(names, quiet=False):
    """{name: local path}, downloading whatever is missing."""
    mb = missing(names) / 1e6
    if mb > 1:
        os.makedirs(CACHE, exist_ok=True)
        if shutil.disk_usage(CACHE).free < mb * 1e6 * 1.1 + 5e8:
            raise Unavailable(f'not enough disk space in {CACHE} for {mb / 1000:.1f} GB (set SOUND_GENERATOR_CACHE to another folder)')
        if not quiet and mb > 10:
            print(f"  first use: downloading {f'{mb / 1000:.1f} GB' if mb > 950 else f'{mb:.0f} MB'} of open models to {CACHE} (only once)", file=sys.stderr, flush=True)
    return {n: _fetch(n, quiet) for n in names}


def _fetch(name, quiet):
    (_, repo, rev), path, size, sha = FILES[name]
    p = where(name)
    if have(name):
        return p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    part = p + '.part'
    url = f'https://huggingface.co/{repo}/resolve/{rev}/{path}'
    for attempt in range(5):
        got = os.path.getsize(part) if os.path.exists(part) else 0
        if got > size:
            os.remove(part)
            got = 0
        if got < size:
            h = {'User-Agent': 'sound-generator'}
            if got:
                h['Range'] = f'bytes={got}-'                                   # carry on where a cut download stopped
            if os.environ.get('HF_TOKEN'):
                h['Authorization'] = 'Bearer ' + os.environ['HF_TOKEN']
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60) as r:
                    more = got and r.status == 206
                    got = got if more else 0
                    last = time.time()
                    with open(part, 'ab' if more else 'wb') as f:
                        for b in iter(lambda: r.read(1 << 20), b''):
                            f.write(b)
                            got += len(b)
                            if not quiet and time.time() - last > 5:
                                last = time.time()
                                print(f'  {os.path.basename(path)}: {got / size:4.0%} of {size / 1e6:.0f} MB', file=sys.stderr, flush=True)
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    raise Unavailable('Hugging Face is limiting anonymous downloads from this network. Wait a while, or set HF_TOKEN to a free read token from huggingface.co/settings/tokens.')
                if e.code in (401, 403, 407):
                    raise Unavailable(f'the download was refused (HTTP {e.code}). In a cloud session, its network settings must allow: {HOSTS}')
                if attempt == 4:
                    raise Unavailable(f'the download failed (HTTP {e.code}); try again later')
                time.sleep(2 ** attempt)
                continue
            except OSError as e:                                              # URLError, timeouts and resets are all OSError
                why = str(getattr(e, 'reason', e))
                if attempt == 4 or '403' in why or 'Forbidden' in why:
                    raise Unavailable(f'huggingface.co is not reachable from here ({why}). In a cloud session, its network settings must allow: {HOSTS}')
                time.sleep(2 ** attempt)
                continue
        if os.path.getsize(part) < size:
            continue
        h = hashlib.sha256()
        with open(part, 'rb') as f:
            for b in iter(lambda: f.read(1 << 22), b''):
                h.update(b)
        if h.hexdigest() == sha:
            os.replace(part, p)
            return p
        os.remove(part)
    raise Unavailable(f'{path} could not be downloaded whole; try again later')


def remember(name, make):
    """Small computed things worth keeping between runs, as JSON."""
    p = os.path.join(CACHE, name)
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        v = make()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + '.part', 'w', encoding='utf-8') as f:
            json.dump(v, f)
        os.replace(p + '.part', p)
        return v
