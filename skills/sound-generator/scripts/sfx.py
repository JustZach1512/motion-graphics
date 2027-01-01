#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "matplotlib"]
# ///
"""Make sound effects and game music from scratch.

  sfx.py list [word]                           what can be made
  sfx.py info NAME                             every control of one sound
  sfx.py make NAME [key=value ...]             takes of a ready-made sound
  sfx.py mix RECIPE.json                       several sounds layered into one
  sfx.py run FILE.py [key=value ...]           your own build(rng, ...) written with the engine
  sfx.py music STYLE | --score FILE.json       looping game music, with stems
  sfx.py stinger KIND                          victory, defeat, item, level_complete, danger, secret
  sfx.py check FILE ...                        measure and draw any audio file
  sfx.py kit --out DIR                         a full set plus manifest for the sound-effects skill

Common options: --takes 4  --seed 1  --out sounds  --name NAME  --formats wav,mp3  --lang es  --no-ear
"""
import argparse
import importlib.util
import json
import os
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
    sys.exit('Missing libraries. Run:\n  python3 -m venv .sound-generator\n  .sound-generator/bin/pip install numpy scipy matplotlib\nthen use .sound-generator/bin/python for this script.')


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


# ---------------------------------------------------------------- jobs (top level so they can run in parallel)

def load_build(path):
    sp = importlib.util.spec_from_file_location('recipe_' + os.path.basename(path)[:-3].replace('-', '_'), path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    if not hasattr(m, 'build'):
        raise ValueError(f'{path} needs a function build(rng, ...) that returns a signal')
    return m


def render_recipe(r, seed, folder='.'):
    from engine import dsp, finish
    from engine.sounds import dress, render, rng_for
    L = []
    for i, l in enumerate(r['layers']):
        sd = seed * 100 + i + int(l.get('seed', 0))
        if 'sound' in l:
            x, _ = render(l['sound'], sd, **l.get('set', {}))
        elif 'file' in l:
            x = finish.read_audio(os.path.join(folder, l['file']))
        elif 'run' in l:
            m = load_build(os.path.join(folder, l['run']))
            x = m.build(np.random.default_rng(sd), **l.get('set', {}))
            x = x if x.ndim == 2 else dsp.stereo(x)
        else:
            raise ValueError(f"layer {i + 1} needs 'sound', 'file' or 'run'")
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
    x = dress(x, rng, r.get('space'), float(r.get('distance', 1)), float(r.get('wet', 0)), floor=r.get('floor', -74))
    return finish.master(x, r.get('peak', -1.0), r.get('lufs'), cut='tail')     # never move the start: the times in the recipe are exact


def job(a):
    """One take. a = (kind, what, seed, params, options)"""
    kind, what, seed, kw, opt = a
    try:
        from engine import finish, measure
        from engine.sounds import CATALOG, dress, render, rng_for
        loop = False
        want = ()
        stems = None
        if kind == 'make':
            x, used = render(what, seed, **kw)
            loop = CATALOG[what].mode == 'loop'
            want = CATALOG[what].want
        elif kind == 'run':
            m = load_build(what)
            o = {**getattr(m, 'OPTIONS', {})}
            own = {k: v for k, v in kw.items() if k not in ('space', 'distance', 'wet', 'pitch', 'tone', 'grit', 'width', 'backwards')}
            used = {**own, **o}
            rng = rng_for(os.path.basename(what), seed)
            x = m.build(rng, **own)
            loop = bool(o.get('loop'))
            want = tuple(o.get('want', ()))
            pl = {k: kw.get(k, o[k]) if k in o else kw[k] for k in ('space', 'distance', 'wet', 'pitch', 'tone', 'grit', 'width', 'backwards') if k in o or k in kw}
            x = dress(x, rng, floor=o.get('floor', -74), **pl)
            if loop:
                x = finish.loop(x, min(1.2, len(x) / 48000 * .2))
            x = finish.master(x, o.get('peak', -1.0 if not loop else -1.5), o.get('lufs', -24 if loop else None), cut=not loop, out=0.0 if loop else None)
        elif kind == 'mix':
            x, used = render_recipe(what, seed, opt['folder']), {}
        else:
            from engine import music
            x, stems = music.play(what, stems=opt.get('stems', True))
            used, loop = {}, not what.get('ending')
        if opt.get('lufs') is not None or opt.get('peak') is not None:
            x = finish.master(x, opt.get('peak') if opt.get('peak') is not None else -1.0, opt.get('lufs'), cut=False, out=0.0)
        r = {'seed': seed, 'used': used, 'audio': x, 'loop': loop, 'stems': stems, 'numbers': measure.measure(x), 'tells': measure.tells(x, loop, kind == 'music')}
        if opt.get('ear'):
            from engine import ear
            ok, why = ear.available()
            r['ear'] = ear.opinion(x, want) if ok else None
            r['ear_why'] = why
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


def report(name, rs):
    for r in rs:
        q = r['numbers']
        line = f"  {r['file']}: {q['seconds']:.2f} s, loudest {q['loudest_lufs']:.0f} LUFS, peak {q['true_peak_db']:.1f} dBTP | sub {q['sub_db']} low {q['low_db']} mid {q['mid_db']} presence {q['presence_db']} air {q['air_db']} dB"
        if r.get('ear'):
            e = r['ear']
            line += '\n      independent ear: ' + ', '.join(f'{k} {v}' for k, v in e['hears'][:4]) + (f"  (wanted {e['match_label']}: {e['match']:.2f})" if e['match'] is not None else '') + (f"  SOUNDS SYNTHETIC ({e['synthetic_label']} {e['synthetic']})" if e['synthetic'] > .35 and e['synthetic'] > (e['match'] or 0) else '')
        print(line)
        for w in r['tells']:
            print('      tell:', w)


def deliver(name, rs, a, about='', source=None, stems_from=None):
    """Write audio, picture, page and the recipe that reproduces it."""
    from engine import finish, measure, page
    bad = [r for r in rs if 'error' in r]
    if bad:
        die(bad[0]['error'])
    d = os.path.join(a.out, name)
    os.makedirs(d, exist_ok=True)
    fm = tuple(f.strip().lstrip('.') for f in a.formats.split(',') if f.strip())
    for i, r in enumerate(rs):
        r['file'] = f'{name}-{i + 1:02d}' if len(rs) > 1 else name
        finish.export(os.path.join(d, r['file']), r['audio'], fm, name, r['seed'])
        if r.get('stems'):
            for k, s in r['stems'].items():
                finish.export(os.path.join(d, r['file'] + '-stems', k), s, fm, f'{name} {k}', r['seed'])
    try:
        measure.draw([r['audio'][:48000 * 20] for r in rs], os.path.join(d, 'picture.png'), [r['file'] for r in rs], min(4, len(rs)))
    except ImportError:
        print('  (matplotlib missing: no picture)')
    finish.save_json(os.path.join(d, 'recipe.json'), {'made_with': 'sound-generator', 'source': source, 'takes': [{'file': r['file'], 'seed': r['seed'], 'settings': r['used'], 'numbers': r['numbers'], 'ear': r.get('ear')} for r in rs]})
    page.write(os.path.join(d, 'listen.html'), [{'name': name.replace('-', ' ').replace('_', ' '), 'about': about, 'takes': [{'id': r['file'], 'audio': r['audio'], 'loop': r['loop'], 'info': f"{r['numbers']['seconds']:.1f} s"} for r in rs]}],
               name.replace('-', ' ').replace('_', ' ').capitalize(), a.lang, best=max(rs, key=lambda r: (r.get('ear') or {}).get('match') or 0)['file'])
    print(f'{d}/')
    report(name, rs)
    if rs[0].get('ear_why') and rs[0].get('ear') is None and a.ear:
        print(f"  (no independent ear: {rs[0]['ear_why']})")
    print('  listen.html to hear and choose, picture.png to look at, recipe.json to repeat')


# ---------------------------------------------------------------- commands

def cmd_list(a):
    from engine.sounds import CATALOG
    fam = {}
    for s in CATALOG.values():
        if not a.word or a.word.lower() in f'{s.name} {s.family} {s.about}'.lower():
            fam.setdefault(s.family, []).append(s)
    if not fam:
        print(f"Nothing ready-made matches '{a.word}'. Write it with the engine: see references/build-your-own.md")
    for f, L in fam.items():
        print(f'\n{f}')
        for s in L:
            print(f"  {s.name:13s} {s.about}{'  [loop]' if s.mode == 'loop' else ''}")
    if not a.word:
        from engine.music import STINGERS, STYLES
        print('\nmusic (sfx.py music STYLE)')
        for k, v in STYLES.items():
            print(f"  {k:13s} {v['about']}")
        print(f"  stingers: {', '.join(STINGERS)}")


def cmd_info(a):
    from engine.sounds import CATALOG, COMMON, render  # noqa: F401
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
    from engine.sounds import CATALOG
    kw = pairs(a.settings)
    rs = work([('make', a.name_, a.seed + i, kw, opts(a)) for i in range(a.takes)])
    deliver(a.name or a.name_, rs, a, CATALOG[a.name_].about if a.name_ in CATALOG else '', {'make': a.name_, 'set': kw})


def cmd_mix(a):
    r = read_json(a.recipe)
    if 'layers' not in r:
        die("a recipe needs 'layers': [{'sound': ..., 'at': 0, 'db': 0, 'set': {...}}]")
    rs = work([('mix', r, a.seed + i, {}, opts(a, folder=os.path.dirname(os.path.abspath(a.recipe)))) for i in range(a.takes)])
    deliver(a.name or r.get('name', 'mix'), rs, a, r.get('about', ''), r)


def cmd_run(a):
    if not os.path.exists(a.file):
        die(f'{a.file} not found')
    kw = pairs(a.settings)
    rs = work([('run', os.path.abspath(a.file), a.seed + i, kw, opts(a)) for i in range(a.takes)])
    deliver(a.name or os.path.splitext(os.path.basename(a.file))[0], rs, a, '', {'run': os.path.basename(a.file), 'set': kw})


def read_json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        die(f'{p} not found')
    except json.JSONDecodeError as e:
        die(f'{p} is not valid JSON: {e}')


def cmd_music(a):
    from engine import music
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
        from engine.finish import save_json
        save_json(a.write_score, scores[0])
        print(f'{a.write_score}: {scores[0]["bpm"]} bpm, {scores[0]["key"]}, {scores[0]["chords"]}')
        return
    t = time.time()
    rs = work([('music', s, int(s.get('seed', 1)), {}, opts(a, stems=a.stems)) for s in scores])
    nm = a.name or (f'music-{a.style}' if a.style else os.path.splitext(os.path.basename(a.score))[0])
    deliver(nm, rs, a, scores[0].get('title', ''), None)
    for s, r in zip(scores, rs):
        from engine.finish import save_json
        save_json(os.path.join(a.out, nm, r['file'] + '-score.json'), s)
    print(f"  {scores[0]['bpm']} bpm, {scores[0].get('key', '')}, {scores[0]['bars']} bars, {'loops without a seam' if not scores[0].get('ending') else 'ends by itself'} ({time.time() - t:.0f} s to play)")


def cmd_stinger(a):
    from engine import music
    try:
        s = [music.stinger(a.kind, a.seed + i) for i in range(a.takes)]
    except ValueError as e:
        die(e)
    rs = work([('music', q, q['seed'], {}, opts(a, stems=False)) for q in s])
    deliver(a.name or f'stinger-{a.kind}', rs, a, '', {'stinger': a.kind})


def cmd_check(a):
    from engine import finish, measure
    X, N = [], []
    for f in a.files:
        try:
            x = finish.read_audio(f, 60)
        except RuntimeError as e:
            die(f'{f}: {e}')
        X.append(x)
        N.append(os.path.basename(f))
        r = {'file': os.path.basename(f), 'numbers': measure.measure(x), 'tells': measure.tells(x)}
        if a.ear:
            from engine import ear
            ok, why = ear.available()
            r['ear'] = ear.opinion(x) if ok else None
            if not ok:
                print(f'  (no independent ear: {why})')
        report('', [r])
    o = a.picture or 'check.png'
    measure.draw([x[:48000 * 20] for x in X], o, N, min(4, len(X)))
    print('  picture:', o)


KIT = [  # category for sound-effects/sound_pass.py, sound, settings, length tag
    # the sound pass starts a whoosh two frames before the cut, so these are loudest about 80 ms in
    ('whoosh', 'whoosh', {'dur': .55, 'peak': .15}, 'short'), ('whoosh', 'whoosh', {'dur': .9, 'size': .65, 'style': 'deep', 'weight': .6, 'peak': .12}, 'long'), ('whoosh', 'whoosh', {'dur': .5, 'style': 'stick', 'size': .3, 'peak': .16}, 'short'),
    ('transition', 'swish', {}, 'short'), ('transition', 'whoosh', {'dur': .7, 'style': 'energy', 'peak': .12}, 'short'), ('pop', 'pop', {}, None), ('pop', 'pop', {'kind': 'bubble'}, None), ('pop', 'pop', {'kind': 'soft', 'size': .6}, None),
    ('click', 'click', {}, None), ('click', 'click', {'kind': 'button'}, None), ('typing', 'typing', {'dur': 3}, None), ('typing', 'typing', {'dur': 3, 'board': 'mechanical'}, None),
    ('riser', 'riser', {'dur': 2.5}, None), ('riser', 'riser', {'dur': 1.2, 'style': 'air'}, None), ('riser', 'suck', {'dur': 1.0}, None), ('impact', 'impact', {}, None), ('impact', 'impact', {'made_of': 'metal', 'hard': .6}, None), ('impact', 'boom', {}, None),
    ('tick', 'tick', {}, None), ('tick', 'tick', {'material': 'glass', 'pitch_hz': 2200}, None), ('ding', 'notify', {'mood': 'done', 'instrument': 'glass'}, None), ('ding', 'notify', {'mood': 'success', 'instrument': 'marimba'}, None),
    ('glitch', 'glitch', {}, None), ('glitch', 'glitch', {'chaos': .9, 'dur': .4}, None), ('ui-blip', 'notify', {'mood': 'single', 'instrument': 'celesta'}, None), ('ui-blip', 'toggle', {}, None), ('ambience', 'ambience', {'place': 'room', 'dur': 20}, None)]


def cmd_kit(a):
    """A set with the manifest format of the sound-effects skill, so its sound pass can place these sounds."""
    from engine import finish, page
    rs = work([('make', s, a.seed + i, kw, {}) for i, (_, s, kw, _l) in enumerate(KIT)])
    B, G, D = [], {}, {}
    lic = 'CC0 1.0 (generated by the sound-generator skill, contains no recordings)'
    for i, ((cat, s, kw, ln), r) in enumerate(zip(KIT, rs)):
        if 'error' in r:
            die(r['error'])
        nm = f'{s}-' + '-'.join(str(v).replace('.', '') for v in kw.values()) if kw else s
        rel = f'{cat}/{nm}'.replace(' ', '')
        fm = 'ogg' if finish.ffmpeg() else 'wav'
        finish.export(os.path.join(a.out, rel), r['audio'], (fm,), nm, a.seed + i)
        e = {'file': f'{rel}.{fm}', 'category': cat, 'duration_s': r['numbers']['seconds'], **({'length': ln} if ln else {}), 'source_url': '', 'license': lic,
             'attribution': 'sound-generator via this project (no credit needed)', 'note': f"{s} {' '.join(f'{k}={v}' for k, v in kw.items())}".strip(), 'bundled': True}
        B.append(e)
        D.setdefault(cat, e)
        G.setdefault(cat, []).append({'id': e['file'], 'audio': r['audio'], 'loop': r['loop'], 'info': e['note']})
    man = {'version': 1, 'format': 'generated, 48 kHz', 'category_map': {'movement': 'whoosh', 'scene_cut': 'whoosh', 'appear': 'pop', 'click': 'click', 'typing': 'typing', 'build_up': 'riser', 'reveal': 'impact', 'success': 'ding', 'error_or_tech': 'glitch', 'hover_or_small_ui': 'tick', 'bed': 'ambience'},
           'alt_categories': {'whoosh': ['whoosh', 'transition'], 'click': ['click', 'tick'], 'tick': ['tick', 'ui-blip', 'click'], 'pop': ['pop', 'ui-blip'], 'ding': ['ding', 'ui-blip'], 'impact': ['impact'], 'riser': ['riser'], 'glitch': ['glitch'], 'typing': ['typing'], 'ambience': ['ambience']},
           'default_kit': [{k: v for k, v in e.items()} for e in D.values()], 'bundled': B, 'runtime': []}
    finish.save_json(os.path.join(a.out, 'manifest.json'), man)
    page.write(os.path.join(a.out, 'listen.html'), [{'name': k, 'takes': v} for k, v in G.items()], 'Kit', a.lang, 128)
    print(f'{a.out}/manifest.json: {len(B)} sounds in {len(G)} categories\n  use it with: sound_pass.py --manifest {a.out}/manifest.json ...')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    def common(q, takes=4):
        q.add_argument('--takes', type=int, default=takes)
        q.add_argument('--seed', type=int, default=1)
        q.add_argument('--out', default='sounds')
        q.add_argument('--name')
        q.add_argument('--formats', default='wav,mp3')
        q.add_argument('--lufs', type=float)
        q.add_argument('--peak', type=float)
        q.add_argument('--lang', default='en', choices=['en', 'es'])
        q.add_argument('--no-ear', dest='ear', action='store_false')
    q = sub.add_parser('list'); q.add_argument('word', nargs='?'); q.set_defaults(f=cmd_list)
    q = sub.add_parser('info'); q.add_argument('name'); q.set_defaults(f=cmd_info)
    q = sub.add_parser('make'); q.add_argument('name_', metavar='NAME'); q.add_argument('settings', nargs='*'); common(q); q.set_defaults(f=cmd_make)
    q = sub.add_parser('mix'); q.add_argument('recipe'); common(q, 3); q.set_defaults(f=cmd_mix)
    q = sub.add_parser('run'); q.add_argument('file'); q.add_argument('settings', nargs='*'); common(q); q.set_defaults(f=cmd_run)
    q = sub.add_parser('music'); q.add_argument('style', nargs='?'); q.add_argument('--score'); q.add_argument('--write-score'); q.add_argument('--bars', type=int, default=16); q.add_argument('--bpm', type=int); q.add_argument('--key')
    q.add_argument('--energy', type=float, default=.7); q.add_argument('--ending', action='store_true'); q.add_argument('--stems', action='store_true'); common(q, 1); q.set_defaults(f=cmd_music)
    q = sub.add_parser('stinger'); q.add_argument('kind'); common(q, 1); q.set_defaults(f=cmd_stinger)
    q = sub.add_parser('check'); q.add_argument('files', nargs='+'); q.add_argument('--picture'); q.add_argument('--no-ear', dest='ear', action='store_false'); q.set_defaults(f=cmd_check)
    q = sub.add_parser('kit'); common(q, 1); q.set_defaults(f=cmd_kit)
    a = p.parse_args()
    if getattr(a, 'takes', 1) < 1:
        die('--takes must be at least 1')
    a.f(a)


if __name__ == '__main__':
    main()
