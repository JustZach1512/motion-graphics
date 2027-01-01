#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "matplotlib", "ai-edge-litert>=2.2.0", "sentencepiece", "onnxruntime"]
# ///
"""Sound effects and game music from a description. Free, no account, offline after the first download.

  sfx.py sound "DESCRIPTION IN ENGLISH"     a sound effect (--seconds 3, --one for a single hit, --loop for a background)
  sfx.py music "DESCRIPTION, 96 BPM"        instrumental music (--seconds 45, --loop to repeat for ever)
  sfx.py ideas [word]                       descriptions that were tested and work, to use by name or adapt
  sfx.py mix RECIPE.json                    several sounds in one file, each at its exact moment
  sfx.py check FILE ...                     listen to and measure any audio file
  sfx.py setup                              download the models now instead of on first use
  sfx.py kit --out DIR                      a set with the manifest of the sound-effects skill

Exact tools that do not use the neural network. They sound more synthetic: for beeps, exact melodies and stems.
  sfx.py list [word] | info NAME | make NAME [key=value ...] | run FILE.py | tune STYLE or --score FILE.json | stinger KIND

Common options: --takes 3  --seed 1  --out sounds  --name NAME  --formats wav,mp3  --no-ear
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')
try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    sys.exit('Missing libraries. Run:\n  python3 -m venv .sound-generator\n  .sound-generator/bin/pip install numpy scipy matplotlib "ai-edge-litert>=2.2.0" sentencepiece onnxruntime\nthen use .sound-generator/bin/python for this script.')


def die(msg):
    sys.exit(f'error: {msg}')


def value(v):
    for f in (int, float):
        try:
            return f(v)
        except ValueError:
            pass
    return v


def pairs(items):
    out = {}
    for q in items:
        if '=' not in q:
            die(f"'{q}' should be key=value, for example size=0.7")
        k, v = q.split('=', 1)
        out[k] = value(v)
    return out


def read_json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        die(f'{p} not found')
    except json.JSONDecodeError as e:
        die(f'{p} is not valid JSON: {e}')


def slug(text):
    """A file name from a description."""
    w = [q for q in re.findall(r'[a-z0-9]+', re.sub(r'\w+\s*:', ' ', text.lower())) if q not in ('a', 'an', 'the', 'of', 'on', 'in', 'and', 'with', 'one', 'sfx', 'instrumental', 'by', 'to', 'from')]
    return '-'.join(w[:4]) or 'sound'


# ---------------------------------------------------------------- jobs of the exact tools (top level, to run in parallel)

def load_build(path):
    sp = importlib.util.spec_from_file_location('recipe_' + os.path.basename(path)[:-3].replace('-', '_'), path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    if not hasattr(m, 'build'):
        raise ValueError(f'{path} needs a function build(rng, ...) that returns a signal')
    return m


def render_recipe(r, seed, folder='.', take=0):
    from engine import dsp, finish
    from engine.sounds import dress, render, rng_for
    L = []
    for i, l in enumerate(r['layers']):
        sd = seed * 100 + i + int(l.get('seed', 0))
        if 'takes' in l:                              # a described sound, already made: one per take
            x = l['takes'][take % len(l['takes'])]
        elif 'file' in l:
            x = finish.read_audio(os.path.join(folder, l['file']))
        elif 'sound' in l:
            x, _ = render(l['sound'], sd, **l.get('set', {}))
        elif 'run' in l:
            m = load_build(os.path.join(folder, l['run']))
            x = m.build(np.random.default_rng(sd), **l.get('set', {}))
            x = x if x.ndim == 2 else dsp.stereo(x)
        else:
            raise ValueError(f"layer {i + 1} needs 'prompt', 'file', 'sound' or 'run'")
        if l.get('fade_in') or l.get('fade_out'):
            x = dsp.fade(x, l.get('fade_in', 0), l.get('fade_out', 0))
        at = float(l.get('at', 0))
        if l.get('align') == 'end':                   # 'at' is where this layer must END
            at -= len(x) / dsp.SR
        elif l.get('align') == 'peak':                # 'at' is where its loudest moment must land
            at -= int(np.argmax(dsp.envelope(x, 5))) / dsp.SR
        if at < 0:
            x = x[int(-at * dsp.SR):]
            at = 0
        L.append((x, at, float(l.get('db', 0)), l.get('pan')))
    x = dsp.mix(*L)
    rng = rng_for(r.get('name', 'mix'), seed)
    if r.get('glue', True):
        x = dsp.squash(x, -14, 1.8, .008, .2)
    x = dress(x, rng, r.get('space'), float(r.get('distance', 1)), float(r.get('wet', 0)), floor=r.get('floor'))
    return finish.master(x, r.get('peak', -1.0), r.get('lufs'), cut='tail')     # never move the start: the times in the recipe are exact


def job(a):
    """One take of an exact tool. a = (kind, what, seed, params, options)"""
    kind, what, seed, kw, opt = a
    try:
        from engine import finish, measure
        from engine.sounds import CATALOG, dress, render, rng_for
        loop, want, stems = False, None, None
        if kind == 'make':
            x, used = render(what, seed, **kw)
            loop, want = CATALOG[what].mode == 'loop', CATALOG[what].about
        elif kind == 'run':
            m = load_build(what)
            o = {**getattr(m, 'OPTIONS', {})}
            dressing = ('space', 'distance', 'wet', 'pitch', 'tone', 'grit', 'width', 'backwards')
            own = {k: v for k, v in kw.items() if k not in dressing}
            used = {**own, **o}
            rng = rng_for(os.path.basename(what), seed)
            x = m.build(rng, **own)
            loop, want = bool(o.get('loop')), o.get('about')
            x = dress(x, rng, floor=o.get('floor', -74), **{k: kw.get(k, o.get(k)) for k in dressing if k in o or k in kw})
            if loop:
                x = finish.loop(x, min(1.2, len(x) / 48000 * .2))
            x = finish.master(x, o.get('peak', -1.0 if not loop else -1.5), o.get('lufs', -24 if loop else None), cut=not loop, out=0.0 if loop else None)
        elif kind == 'mix':
            x, used = render_recipe(what, seed, opt['folder'], opt['take']), {}
        else:
            from engine import music
            x, stems = music.play(what, stems=opt.get('stems', True))
            used, loop = {}, not what.get('ending')
        if opt.get('lufs') is not None or opt.get('peak') is not None:
            x = finish.master(x, opt.get('peak') if opt.get('peak') is not None else -1.0, opt.get('lufs'), cut=False, out=0.0)
        r = {'seed': seed, 'used': used, 'audio': x, 'loop': loop, 'stems': stems, 'numbers': measure.measure(x), 'tells': measure.tells(x, loop, kind == 'tune')}
        if opt.get('ear'):
            from engine import ear
            ok, why = ear.available()
            r['ear'], r['ear_why'] = ear.opinion(x, want) if ok else None, why
        return r
    except Exception as e:  # a readable message instead of a traceback from a worker
        if os.environ.get('SFX_DEBUG'):
            raise
        return {'error': str(e.args[0]) if e.args else type(e).__name__, 'seed': seed}


def work(jobs):
    if len(jobs) == 1:
        return [job(jobs[0])]
    try:
        with ProcessPoolExecutor(min(4, os.cpu_count() or 1, len(jobs))) as ex:
            return list(ex.map(job, jobs))
    except (OSError, RuntimeError):
        return [job(j) for j in jobs]


# ---------------------------------------------------------------- what the person running this sees

def report(rs):
    for r in rs:
        q, e = r['numbers'], r.get('ear')
        line = f"  {r['file']}: {q['seconds']:.2f} s"
        if e:
            line += f", quality {e['quality']:.1f}/10"
            if e['match'] is not None:
                n = e['rank'] - 1
                line += f", match {e['match']:.2f} ({'no other word fits it better' if not n else f'{n} other words fit it better'})"
        if r.get('bars'):
            line += f", loop of {r['bars']} bars at {r['bpm']:.1f} BPM"
        elif r.get('clear', 0) > .3:
            line += f", {r['bpm']:.1f} BPM"
        if r.get('kept'):
            line += f", keeps {r['kept']:.0%} of the tune"
        print(line)
        if e:
            print('      hears: ' + ', '.join(f'{k} {v:.2f}' for k, v in e['hears']))
        print(f"      loudest at {q['peak_at_s']:.2f} s, {q['lufs']:.0f} LUFS, peak {q['true_peak_db']:.1f} dB | sub {q['sub_db']} low {q['low_db']} mid {q['mid_db']} presence {q['presence_db']} air {q['air_db']} dB")
        for w in r['tells']:
            print('      warning:', w)


def deliver(name, rs, a, source=None):
    """Write the audio, best take first, a picture to look at and the recipe that reproduces it."""
    from engine import finish, measure
    bad = [r for r in rs if 'error' in r]
    if bad:
        die(bad[0]['error'])
    d = os.path.join(a.out, name)
    os.makedirs(d, exist_ok=True)
    fm = tuple(f.strip().lstrip('.') for f in a.formats.split(',') if f.strip())
    for i, r in enumerate(rs):
        r['file'] = f'{name}-{i + 1}' if len(rs) > 1 else name
        finish.export(os.path.join(d, r['file']), r['audio'], fm, name, r['seed'])
        for k, s in (r.get('stems') or {}).items():
            finish.export(os.path.join(d, r['file'] + '-stems', k), s, fm, f'{name} {k}', r['seed'])
    try:
        measure.draw([r['audio'][:48000 * 20] for r in rs], os.path.join(d, 'picture.png'), [r['file'] for r in rs], min(4, len(rs)))
    except ImportError:
        print('  (matplotlib missing: no picture)')
    finish.save_json(os.path.join(d, 'recipe.json'), {'made_with': 'sound-generator', 'source': source, 'takes': [{'file': r['file'], 'seed': r['seed'], 'settings': r['used'], 'numbers': r['numbers'], 'ear': r.get('ear')} for r in rs]})
    print(f'{d}/')
    report(rs)
    if rs[0].get('ear_why') and not rs[0].get('ear') and a.ear:
        print(f"  (not listened to: {rs[0]['ear_why']})")


NO_VOICE = """error: {}
The neural voice cannot be used here. The exact tools (sfx.py list, make, tune) still work, but they sound clearly more synthetic: say so to the user."""


def with_voice(f):
    from engine.store import Unavailable
    try:
        return f()
    except Unavailable as e:
        sys.exit(NO_VOICE.format(e))
    except ValueError as e:
        die(e)


# ---------------------------------------------------------------- described sounds and music

def idea(text, music=False):
    """A tested description by name, or the text itself."""
    from engine.book import EFFECTS, MUSIC
    e = (MUSIC if music else EFFECTS).get(text.strip().lower())
    return (e, text.strip().lower()) if e else ({'say': text}, None)


def audio_file(p):
    from engine import finish
    if not os.path.exists(p):
        die(f'{p} not found')
    try:
        return finish.read_audio(p)
    except RuntimeError as e:
        die(f'{p}: {e}')


def span(s):
    try:
        a, b = (float(q) for q in s.split(','))
        assert 0 <= a < b
        return a, b
    except (ValueError, AssertionError):
        die('--redo needs two times in seconds, for example --redo 1.2,2.0')


def cmd_sound(a):
    from engine import studio
    e, nm = idea(a.say)
    like = audio_file(a.like) if a.like else None
    if a.redo and like is None:
        die('--redo needs --like FILE: the file to repair')
    one = a.one or (e.get('one', False) and not a.whole)
    rs = with_voice(lambda: studio.effects(e['say'], a.seconds or e.get('seconds'), a.takes, a.tries, a.seed, one, a.loop or e.get('loop', False), a.model, like, a.change,
                                           span(a.redo) if a.redo else None, a.ear, a.hit_at, a.lufs, a.peak if a.peak is not None else -1.0, say=print))
    deliver(a.name or nm or slug(e['say']), rs, a, {'sound': e['say'], 'seconds': a.seconds or e.get('seconds'), 'one': one, 'loop': a.loop or e.get('loop', False), 'like': a.like, 'change': a.change if a.like else None})


def cmd_music(a):
    from engine import studio
    e, nm = idea(a.say, True)
    like, bpm = None, a.bpm
    if a.like:
        if a.like.endswith('.json'):
            from engine import music
            s = read_json(a.like)
            like, _ = music.play(s, stems=False)
            bpm = bpm or s['bpm']
        else:
            like = audio_file(a.like)
    rs = with_voice(lambda: studio.song(e['say'], a.seconds or e.get('seconds', 45), bpm, a.bars, a.takes, a.tries, a.seed, a.loop, a.model, like, a.change, a.ear,
                                        a.lufs if a.lufs is not None else -16.0, a.peak if a.peak is not None else -1.0, say=print))
    deliver(a.name or ('music-' + nm if nm else slug(e['say'])), rs, a, {'music': e['say'], 'seconds': a.seconds, 'loop': a.loop, 'like': a.like, 'change': a.change if a.like else None})


def cmd_ideas(a):
    from engine.book import EFFECTS, MUSIC
    for title, B, cmd in (('sound effects', EFFECTS, 'sound'), ('music', MUSIC, 'music')):
        L = [(k, e) for k, e in B.items() if not a.word or a.word.lower() in f"{k} {e['say']} {e.get('es', '')}".lower()]
        if L:
            print(f'\n{title} (sfx.py {cmd} NAME, or adapt the sentence)')
        for k, e in L:
            how = f"{e['seconds']:g} s" + (', one hit' if e.get('one') else '') + (', loop' if e.get('loop') else '')
            print(f"  {k:15s} [{how}] {e['say']}")


def cmd_setup(a):
    from engine import ear, neural, store

    def go():
        fam = neural.pick_family(False, a.model)
        names = neural.needs(fam) + (neural.needs('music') if fam != 'large' else []) + ear.FILES
        store.get(list(dict.fromkeys(names)))
        v = neural.Voice(fam)
        v.make('TrackType: SFX, one wooden knock', 3.0)                       # the first one also prepares the model for this processor
        t = time.time()
        v.make('TrackType: SFX, one wooden knock', 3.0, 2)
        print(f"ready: {'large' if fam == 'large' else 'small'} model, 3 seconds of sound in {time.time() - t:.1f} s. Files in {store.CACHE}")
    with_voice(go)


# ---------------------------------------------------------------- the exact tools

def cmd_list(a):
    from engine.sounds import CATALOG
    fam = {}
    for s in CATALOG.values():
        if not a.word or a.word.lower() in f'{s.name} {s.family} {s.about}'.lower():
            fam.setdefault(s.family, []).append(s)
    if not fam:
        print(f"Nothing matches '{a.word}'. Describe it instead: sfx.py sound \"...\"")
    for f, L in fam.items():
        print(f'\n{f}')
        for s in L:
            print(f"  {s.name:13s} {s.about}{'  [loop]' if s.mode == 'loop' else ''}")
    if not a.word:
        from engine.music import STINGERS, STYLES
        print('\ntunes (sfx.py tune STYLE)')
        for k, v in STYLES.items():
            print(f"  {k:13s} {v['about']}")
        print(f"  stingers: {', '.join(STINGERS)}")


def cmd_info(a):
    from engine.sounds import CATALOG, COMMON
    if a.name not in CATALOG:
        import difflib
        n = difflib.get_close_matches(a.name, CATALOG, 4, .4)
        die(f"no sound called '{a.name}'." + (f" Did you mean {', '.join(n)}?" if n else ' Try: sfx.py list'))
    s = CATALOG[a.name]
    print(f'{s.name}: {s.about}')
    for k, v in s.defaults.items():
        print(f'  {k}={v!s:10} {s.params[k]}')
    print(f'  space={s.space} distance={s.distance}')
    print('every sound also takes: ' + '; '.join(f'{k} ({v})' for k, v in COMMON.items()))


def opts(a, **k):
    return {'ear': a.ear, 'lufs': a.lufs, 'peak': a.peak, **k}


def cmd_make(a):
    kw = pairs(a.settings)
    rs = work([('make', a.name_, a.seed + i, kw, opts(a)) for i in range(a.takes)])
    deliver(a.name or a.name_, rs, a, {'make': a.name_, 'set': kw})


def cmd_run(a):
    if not os.path.exists(a.file):
        die(f'{a.file} not found')
    kw = pairs(a.settings)
    rs = work([('run', os.path.abspath(a.file), a.seed + i, kw, opts(a)) for i in range(a.takes)])
    deliver(a.name or os.path.splitext(os.path.basename(a.file))[0], rs, a, {'run': os.path.basename(a.file), 'set': kw})


def cmd_mix(a):
    r = read_json(a.recipe)
    if 'layers' not in r:
        die("a recipe needs 'layers': [{'prompt': ..., 'at': 0, 'db': 0}]")
    full = json.loads(json.dumps(r))
    for i, l in enumerate(full['layers']):
        if 'prompt' in l:
            from engine import studio
            e, _ = idea(l['prompt'])
            print(f"  layer {i + 1}: {e['say'][:90]}")
            got = with_voice(lambda: studio.effects(e['say'], l.get('seconds', e.get('seconds')), a.takes, l.get('tries'), a.seed * 100 + int(l.get('seed', 0)), l.get('one', e.get('one', False)), model=a.model, listener=a.ear, say=print))
            l['takes'] = [c['audio'] for c in got]
    rs = work([('mix', full, a.seed + i, {}, opts(a, take=i, folder=os.path.dirname(os.path.abspath(a.recipe)))) for i in range(a.takes)])
    deliver(a.name or r.get('name', 'mix'), rs, a, r)


def cmd_tune(a):
    from engine import music
    from engine.finish import save_json
    if a.score:
        scores = [read_json(a.score)]
        for k in ('bpm', 'meter', 'bars', 'tracks'):
            if k not in scores[0]:
                die(f"the score needs '{k}'. See references/music.md")
    else:
        if not a.style:
            die(f"choose a style: {', '.join(music.STYLES)}")
        try:
            scores = [music.compose(a.style, a.seed + i, a.bars, a.bpm, a.key, a.energy, a.ending) for i in range(a.takes)]
        except ValueError as e:
            die(e)
    if a.write_score:
        save_json(a.write_score, scores[0])
        print(f'{a.write_score}: {scores[0]["bpm"]} bpm, {scores[0]["key"]}, {scores[0]["chords"]}')
        return
    t = time.time()
    rs = work([('tune', s, int(s.get('seed', 1)), {}, opts(a, stems=a.stems)) for s in scores])
    nm = a.name or (f'tune-{a.style}' if a.style else os.path.splitext(os.path.basename(a.score))[0])
    deliver(nm, rs, a, None)
    for s, r in zip(scores, rs):
        save_json(os.path.join(a.out, nm, r['file'] + '-score.json'), s)
    print(f"  {scores[0]['bpm']} bpm, {scores[0].get('key', '')}, {scores[0]['bars']} bars, {'loops without a seam' if not scores[0].get('ending') else 'ends by itself'} ({time.time() - t:.0f} s to play)")


def cmd_stinger(a):
    from engine import music
    try:
        s = [music.stinger(a.kind, a.seed + i) for i in range(a.takes)]
    except ValueError as e:
        die(e)
    rs = work([('tune', q, q['seed'], {}, opts(a, stems=False)) for q in s])
    deliver(a.name or f'stinger-{a.kind}', rs, a, {'stinger': a.kind})


def cmd_check(a):
    from engine import measure
    X, N = [], []
    for f in a.files:
        x = audio_file(f)[:48000 * 60]
        X.append(x)
        N.append(os.path.basename(f))
        r = {'file': os.path.basename(f), 'numbers': measure.measure(x), 'tells': measure.tells(x)}
        if a.ear:
            from engine import ear
            ok, why = ear.available()
            r['ear'] = ear.opinion(x, a.words) if ok else None
            if not ok:
                print(f'  (not listened to: {why})')
        report([r])
    o = a.picture or 'check.png'
    measure.draw([x[:48000 * 20] for x in X], o, N, min(4, len(X)))
    print('  picture:', o)


def cmd_kit(a):
    """A set with the manifest format of the sound-effects skill, so its sound pass can place these sounds."""
    from engine import finish, pick, studio
    from engine.book import EFFECTS, KIT
    B, D = [], {}
    lic = 'Generated by the sound-generator skill with Stable Audio 3; yours to use. No recordings inside'
    for cat, key, n, lead, ln in KIT:
        e = EFFECTS[key]
        print(f'{cat}: {key}')
        rs = with_voice(lambda: studio.effects(e['say'], e['seconds'], n, None, a.seed, e.get('one', False), e.get('loop', False), a.model, listener=a.ear, say=print))
        for i, r in enumerate(rs):
            x = studio.land(r['audio'], lead) if lead and int(np.argmax(pick.level(r['audio'], 2))) * .002 > lead else r['audio']
            rel, fm = f'{cat}/{key}-{i + 1}', 'ogg' if finish.ffmpeg() else 'wav'
            finish.export(os.path.join(a.out, rel), x, (fm,), key, r['seed'])
            q = {'file': f'{rel}.{fm}', 'category': cat, 'duration_s': round(len(x) / 48000, 3), **({'length': ln} if ln else {}), 'source_url': '', 'license': lic,
                 'attribution': 'sound-generator skill (no credit needed)', 'note': e['say'], 'bundled': True}
            B.append(q)
            D.setdefault(cat, q)
    man = {'version': 1, 'format': 'generated, 48 kHz', 'category_map': {'movement': 'whoosh', 'scene_cut': 'whoosh', 'appear': 'pop', 'click': 'click', 'typing': 'typing', 'build_up': 'riser', 'reveal': 'impact', 'success': 'ding', 'error_or_tech': 'glitch', 'hover_or_small_ui': 'tick', 'bed': 'ambience'},
           'alt_categories': {'whoosh': ['whoosh', 'transition'], 'click': ['click', 'tick'], 'tick': ['tick', 'ui-blip', 'click'], 'pop': ['pop', 'ui-blip'], 'ding': ['ding', 'ui-blip'], 'impact': ['impact'], 'riser': ['riser'], 'glitch': ['glitch'], 'typing': ['typing'], 'ambience': ['ambience']},
           'default_kit': list(D.values()), 'bundled': B, 'runtime': []}
    finish.save_json(os.path.join(a.out, 'manifest.json'), man)
    print(f'{a.out}/manifest.json: {len(B)} sounds in {len(D)} categories\n  use it with: sound_pass.py --manifest {a.out}/manifest.json ...')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True, metavar='COMMAND')

    def new(name, f, takes=None, **k):
        q = sub.add_parser(name, **k)
        q.set_defaults(f=f)
        if takes:
            q.add_argument('--takes', type=int, default=takes, help='how many to keep')
            q.add_argument('--seed', type=int, default=1, help='change it to get different ones')
            q.add_argument('--out', default='sounds', help='folder')
            q.add_argument('--name', help='file name')
            q.add_argument('--formats', default='wav,mp3', help='wav, mp3, ogg, flac, m4a')
            q.add_argument('--lufs', type=float, help='target loudness')
            q.add_argument('--peak', type=float, help='ceiling in dB, -1 by default')
            q.add_argument('--no-ear', dest='ear', action='store_false', help='do not listen and rank')
        return q

    def neural(q, change):
        q.add_argument('--tries', type=int, help='how many to generate before keeping the best (12 small, 6 large)')
        q.add_argument('--model', default='auto', choices=['auto', 'small', 'large'], help='auto: the large one if this computer can carry it. small: lighter and four times faster, less faithful')
        q.add_argument('--like', help='an audio file to start from: same timing, new sound')
        q.add_argument('--change', type=float, default=change, help='how far to go from --like: 0.3 a touch, 0.5 same notes or hits, 0.8 only the idea')

    q = new('sound', cmd_sound, 3, help='a sound effect from a description')
    q.add_argument('say', metavar='DESCRIPTION', help='in English, or a name from: sfx.py ideas')
    q.add_argument('--seconds', type=float, help='longest it may be')
    q.add_argument('--one', action='store_true', help='keep a single hit')
    q.add_argument('--whole', action='store_true', help='keep the whole take even if the idea says one hit')
    q.add_argument('--loop', action='store_true', help='a background that repeats without a seam')
    q.add_argument('--hit-at', type=float, help='put the loudest moment exactly at this second of the file')
    q.add_argument('--redo', help='START,END: rewrite only those seconds of the --like file')
    neural(q, .6)
    q = new('music', cmd_music, 2, help='instrumental music from a description')
    q.add_argument('say', metavar='DESCRIPTION', help='in English, with the tempo (96 BPM), or a name from: sfx.py ideas')
    q.add_argument('--seconds', type=float)
    q.add_argument('--loop', action='store_true', help='cut on the bar, to repeat for ever')
    q.add_argument('--bpm', type=float)
    q.add_argument('--bars', type=int, help='exact length of the loop')
    neural(q, .6)
    q = new('ideas', cmd_ideas, help='tested descriptions')
    q.add_argument('word', nargs='?')
    q = new('mix', cmd_mix, 3, help='layers at exact times')
    q.add_argument('recipe')
    q.add_argument('--model', default='auto', choices=['auto', 'small', 'large'])
    q = new('check', cmd_check, help='listen to and measure a file')
    q.add_argument('files', nargs='+')
    q.add_argument('--words', help='what it should sound like, in English')
    q.add_argument('--picture')
    q.add_argument('--no-ear', dest='ear', action='store_false')
    q = new('setup', cmd_setup, help='download the models now')
    q.add_argument('--model', default='auto', choices=['auto', 'small', 'large'])
    q = new('kit', cmd_kit, 1, help='a set for the sound-effects skill')
    q.add_argument('--model', default='auto', choices=['auto', 'small', 'large'])
    q = new('list', cmd_list, help='exact sounds')
    q.add_argument('word', nargs='?')
    q = new('info', cmd_info, help='controls of an exact sound')
    q.add_argument('name')
    q = new('make', cmd_make, 4, help='an exact sound')
    q.add_argument('name_', metavar='NAME')
    q.add_argument('settings', nargs='*')
    q = new('run', cmd_run, 4, help='your own build(rng) written with the engine')
    q.add_argument('file')
    q.add_argument('settings', nargs='*')
    q = new('tune', cmd_tune, 1, help='a composed melody, with stems')
    q.add_argument('style', nargs='?')
    q.add_argument('--score')
    q.add_argument('--write-score')
    q.add_argument('--bars', type=int, default=16)
    q.add_argument('--bpm', type=int)
    q.add_argument('--key')
    q.add_argument('--energy', type=float, default=.7)
    q.add_argument('--ending', action='store_true')
    q.add_argument('--stems', action='store_true')
    q = new('stinger', cmd_stinger, 1, help='a short composed fanfare')
    q.add_argument('kind')
    a = p.parse_args()
    if getattr(a, 'takes', 1) < 1:
        die('--takes must be at least 1')
    a.f(a)


if __name__ == '__main__':
    main()
