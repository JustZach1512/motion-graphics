#!/usr/bin/env python3
"""Checks the whole skill: every sound renders, is audible, never clips, repeats exactly with the same seed,
changes with another seed, and every loop joins without a click. Also every music style and stinger.

  selftest.py                 about a minute on 4 cores
  selftest.py --ear           adds what the independent ear hears (3 takes each) and prints a table
  selftest.py --ear --catalog references/catalog.md     and rewrites the catalogue
"""
import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np


def one(a):
    kind, name, use_ear = a
    t = time.time()
    try:
        from engine import measure
        bad = []
        if kind == 'sound':
            from engine.sounds import CATALOG, render
            s = CATALOG[name]
            kw = {'dur': min(5.0, s.defaults['dur'])} if s.mode == 'loop' else {}
            x, _ = render(name, 1, **kw)
            y, _ = render(name, 1, **kw) if s.mode != 'loop' else (x, 0)
            z, _ = render(name, 2, **kw)
            loop = s.mode == 'loop'
            if loop and abs(len(x) / 48000 - kw['dur']) > .001:
                bad.append(f'loop is {len(x) / 48000:.3f} s, asked {kw["dur"]}')
            if not np.array_equal(x, y):
                bad.append('the same seed gives a different sound')
            if len(x) == len(z) and np.allclose(x, z):
                bad.append('a new seed gives the same sound')
            if not loop and name not in ('flyby', 'riser', 'suck', 'door', 'teleport') and np.argmax(np.abs(x).max(1) > .02) > 4800:   # those swell on purpose
                bad.append('starts late')
        else:
            from engine import music
            sc = music.compose(name, 1, 8) if kind == 'music' else music.stinger(name)
            x, st = music.play(sc)
            loop = kind == 'music'
            if loop and len(x) != round(sc['meter'] * sc['bars'] * 60 / sc['bpm'] * 48000):
                bad.append('length is not a whole number of bars')
            if any(len(v) != len(x) for v in st.values()):
                bad.append('stems are not the same length as the mix')
            if any(np.abs(v).max() < 1e-4 for v in st.values()):
                bad.append('a silent stem: ' + ', '.join(k for k, v in st.items() if np.abs(v).max() < 1e-4))
        if not np.isfinite(x).all():
            bad.append('NaN or infinity')
        q = measure.measure(x)
        if q['loudest_lufs'] < -45:
            bad.append(f"almost silent ({q['loudest_lufs']} LUFS)")
        bad += [w for w in measure.tells(x, loop, kind != 'sound') if 'clicks' in w or 'clip' in w or 'DC' in w or ('jumps' in w and name != 'clock')]
        res = None
        if use_ear and kind == 'sound':
            from engine import ear
            o = [ear.opinion(v, s.want) for v in (x, z, render(name, 3, **kw)[0])]
            res = (float(np.mean([q['match'] or 0 for q in o])), float(np.max([q['match'] or 0 for q in o])), o[0]['hears'][:2], max(q['synthetic'] for q in o))
        return kind, name, bad, time.time() - t, res
    except Exception as e:
        return kind, name, [f'{type(e).__name__}: {e}'], time.time() - t, None


INVENTED = ('riser', 'downer', 'suck', 'braam', 'sub_drop', 'laser', 'power_up', 'forcefield', 'scanner', 'glitch', 'teleport', 'drone', 'tape_stop', 'magic', 'impact', 'notify')


def catalogue(path, ears):
    from engine.sounds import CATALOG, COMMON
    L = ['# Catalogue', '', 'Written by `selftest.py --ear --catalog`. Do not edit by hand.', '',
         '**Ear** is how strongly an independent classifier, trained on real recordings and not told what it was hearing, recognised the sound (average of 3 takes). '
         '*clear* 0.35 or more, *partly* 0.15 to 0.35, *unsure* below that: very short or simply not recognised, so let the user judge those with extra care. *invented* sounds exist in no recording of nature, so there is nothing to recognise. Real recordings themselves often land between 0.3 and 0.9.', '',
         'Every sound also takes: ' + '; '.join(f'`{k}` {v}' for k, v in COMMON.items()) + '.', '']
    fam = {}
    for s in CATALOG.values():
        fam.setdefault(s.family, []).append(s)
    for f, S in fam.items():
        L += [f'## {f}', '']
        for s in S:
            e = ears.get(s.name)
            tag = ' · ear: invented' if s.name in INVENTED else '' if not e else f" · ear: {'clear' if e[0] >= .35 else 'partly' if e[0] >= .15 else 'unsure'} ({e[0]:.2f})"
            L.append(f"**{s.name}** {'(loop) ' if s.mode == 'loop' else ''}{s.about}{tag}  ")
            L.append('; '.join(f'`{k}={v}` {s.params[k]}' for k, v in s.defaults.items()) + f' · `space={s.space}` `distance={s.distance}`')
            L.append('')
    with open(path, 'w') as q:
        q.write('\n'.join(L))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ear', action='store_true')
    p.add_argument('--catalog')
    p.add_argument('only', nargs='*')
    a = p.parse_args()
    from engine.music import STINGERS, STYLES
    from engine.sounds import CATALOG
    J = [('sound', n, a.ear) for n in CATALOG] + [('music', n, 0) for n in STYLES] + [('stinger', n, 0) for n in STINGERS]
    J = [j for j in J if not a.only or j[1] in a.only]
    t, fails, ears = time.time(), 0, {}
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        for k, n, bad, dt, res in ex.map(one, J):
            fails += bool(bad)
            line = f"{'FAIL' if bad else 'ok  '} {k:7s} {n:15s} {dt:5.1f} s"
            if res:
                ears[n] = res
                line += f'  ear avg {res[0]:.2f} best {res[1]:.2f} synthetic {res[3]:.2f}  hears ' + ', '.join(f'{q} {v}' for q, v in res[2])
            print(line + ('  ' + '; '.join(bad) if bad else ''), flush=True)
    if a.catalog:
        catalogue(a.catalog, ears)
    print(f'{len(J) - fails} of {len(J)} passed in {time.time() - t:.0f} s')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
