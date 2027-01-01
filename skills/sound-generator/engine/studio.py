"""From a sentence to finished files: many takes, cut, choose, loop, level. This is what the command line uses."""
import re
import time

import numpy as np

from . import beat, finish, measure, pick
from .dsp import SR, hp, lp, n_of
from .neural import LIMIT, Voice, pick_family

_voices = {}


def voice(family, fine=False, quiet=False):
    k = (family, fine)
    if k not in _voices:
        _voices[k] = Voice(family, quiet=quiet, fine=fine)
    return _voices[k]


def tagged(prompt, music=False):
    """The catalogue tag in front of the sentence makes the model stay on the subject."""
    if re.search(r'TrackType\s*:', prompt):
        return prompt
    return ('TrackType: Music, VocalType: Instrumental, ' if music else 'TrackType: SFX, ') + prompt.strip()


def land(x, at):
    """Move a sound so its loudest moment falls exactly `at` seconds after the file starts."""
    p = int(np.argmax(pick.level(x, 2))) * n_of(.002)
    s = p - n_of(at)
    if s <= 0:
        return np.pad(x, ((-s, 0), (0, 0)))
    return finish.fade(x[s:], min(.04, at * .6), 0)


def _splice(old, new, span, seam=.06):
    """Only the seconds of `span` come from the new sound; the rest is the old one, untouched."""
    t = np.arange(len(old)) / SR
    g = np.clip((t - span[0] + seam) / seam, 0, 1) * np.clip((span[1] + seam - t) / seam, 0, 1)
    g = (.5 - .5 * np.cos(np.pi * g))[:, None]
    new = np.pad(new, ((0, max(0, len(old) - len(new))), (0, 0)))[:len(old)]
    return old * (1 - g) + new * g


LOW = r'rumbl|deep|\blow\b|engine|bass|thunder|\bhum|drone|ship|machine|factory|motor|helicopter|train|heart|underwater|cave|explo|boom|growl|roar'


def _field(x, prompt, loop=False):
    """Recordings carry wind, traffic and room rumble that nobody asked for. Cut it, as a sound editor would, unless the
    sound is low by nature or the low part belongs to a hit."""
    if re.search(LOW, prompt, re.I):
        return x
    m = x.mean(1)
    P = np.abs(np.fft.rfft(m)) ** 2
    if P[:int(90 * len(m) / SR)].sum() < .12 * P.sum():
        return x
    constant = np.median(pick.level(lp(x, 90, 4), 50)) > -15
    return hp(x, 110, 4) if loop or constant else x


def effects(prompt, seconds=None, takes=3, tries=None, seed=1, one=False, loop=False, model='auto', like=None, change=.6,
            redo=None, listener=True, hit_at=None, lufs=None, peak=-1.0, family=None, say=lambda s: None):
    """Sound effects from a description. Returns the best `takes`, best first, as dicts ready for a file.

    one: cut out single hits. loop: a background without a seam. like, change: start from 48 kHz audio and move away
    from it, keeping its timing. redo=(start, end): keep `like` and rewrite only those seconds. hit_at: second where the
    loudest moment must land."""
    fam = family or pick_family(False, model)
    v = voice(fam)
    text = tagged(prompt)
    if like is not None:
        source = like
        want = long = len(like) / SR
    else:
        want = seconds or (8.0 if loop else 4.0)
        long = want + 3.5 if loop else want                                            # room to look for a good place to turn back
    # the model needs room: below 3 s it only makes noise, and tiny sounds come out better as a run of them
    long = max(long, 5.0 if one and like is None and want < 3 else 3.0)
    if long > LIMIT[fam]:
        raise ValueError(f'this model makes at most {LIMIT[fam]:.0f} seconds')
    if like is not None:
        like = np.pad(like, ((0, max(0, n_of(long) - len(like))), (0, 0)))
    tries = max(takes, tries or (6 if fam == 'large' else 12) // (2 if long > 12 else 1))
    t = time.time()
    C = []
    for i in range(tries):
        x = hp(v.make(text, long, seed + i, like=like, change=change, redo=redo), 24, 2)
        if like is None:
            x = _field(x, prompt, loop)
        if redo:
            Y = [_splice(source, x, redo)]
        elif one:
            Y = pick.harvest(x)[:6]
        elif like is not None:
            Y = [finish.fade(x[:len(source)], 0, .01)]                                  # same start and length as the source
        elif loop:
            Y = [x[:pick.stop(x)]]
        else:
            y = pick.begin(finish.trim(x, pre=.004, tail_db=-50))
            Y = [finish.fade(y[:pick.stop(y)], min(.25, want * .05), min(1.0, want * .15)) if pick.steady(y) else pick.ending(y)]
        for j, y in enumerate(Y):
            if seconds and not loop and like is None:
                y = pick.shorten(y, seconds)
            C.append({'audio': y, 'seed': seed + i, 'part': j + 1 if one else None, 'loop': loop})
    say(f'  {tries} takes' + (f', {len(C)} separate hits' if one else '') + f' in {time.time() - t:.0f} s')
    out = []
    for c in pick.rank(C, prompt, listener, tex=True if loop or redo else None):
        if sum(o['seed'] == c['seed'] for o in out) < max(2, -(-takes // tries)):       # variety: few hits from the same take
            out.append(c)
        if len(out) == takes:
            break
    for c in out:
        y = c['audio']
        if loop:
            y = beat.weave(y, want)
        if hit_at is not None:
            y = land(y, hit_at)
        if not redo or finish.true_peak(y) > peak + .6:                                    # a repaired file keeps its own level
            to = lufs if lufs is not None else (-24.0 if loop else None)
            y = finish.master(y, peak, to, cut=False, out=0.0)
            if to is None and len(y) > .8 * SR:                                            # one sharp peak can leave the rest too quiet: hold it back a little
                now = finish.loudness(y)[0]
                if now < -17:
                    y = finish.master(y, peak, min(-17.0, now + 4.5), cut=False, out=0.0)
        c['audio'] = y
        _describe(c, {'prompt': text, 'seconds': long, 'model': fam, **({'change': change} if like is not None and not redo else {}), **({'redo': list(redo)} if redo else {})})
    return out


def _describe(c, used):
    c['used'] = used
    c['numbers'] = measure.measure(c['audio'])
    c['tells'] = [w for _, w in c['flaws']]
    c['stems'] = None


def song(prompt, seconds=45.0, bpm=None, bars=None, takes=2, tries=None, seed=1, loop=False, model='auto', like=None, change=.6,
         listener=True, lufs=-16.0, peak=-1.0, family=None, say=lambda s: None):
    """Instrumental music from a description. loop=True cuts it on the bar so it can repeat for ever.
    like: 48 kHz audio of a tune to keep (its notes and timing), played by what the prompt describes."""
    fam = family or pick_family(True, model)
    v = voice(fam)
    m = re.search(r'(\d{2,3})\s*BPM', prompt, re.I)
    bpm = float(bpm or (m[1] if m else 0)) or None
    if bpm:                                              # the sentence and the option must agree
        prompt = re.sub(r'\d{2,3}\s*BPM', f'{bpm:.0f} BPM', prompt, flags=re.I) if m else f'{prompt.rstrip(" .,")}, {bpm:.0f} BPM'
    text = tagged(prompt, True)
    beats = 3 if re.search(r'\b(3/4|waltz|6/8)\b', prompt, re.I) else 4
    bar = 60 / bpm * beats if bpm else None
    exact = bool(bars)
    if loop and bar and not bars:
        bars = max(2, int(round(seconds / bar / 4)) * 4) if seconds / bar >= 4 else max(1, round(seconds / bar))
    lead = 0
    if like is not None:
        tune, n = like, len(like)
        if loop:                                     # play into and out of the loop, so its first and last bars know each other
            lead = min(n_of(bar or 2.0), n)
            like = np.concatenate([like[-lead:], like, like[:n_of(1.0)]])
        long = len(like) / SR
    elif loop:
        long = (bars * bar if bars and bar else seconds) + max(14.0, 6 * (bar or 2.5))       # the model writes an intro and an ending: leave room to avoid them
    else:
        long = seconds
    if long > LIMIT[fam]:
        raise ValueError(f'this model makes at most {LIMIT[fam]:.0f} seconds ({LIMIT[fam] - 10:.0f} as a loop); the large one reaches {LIMIT["large"]:.0f}')
    tries = max(takes, tries or (3 if fam == 'large' else 5))
    t = time.time()
    C = []
    for i in range(tries):
        x = hp(v.make(text, long, seed + i, like=like, change=change), 22, 2)
        c = {'seed': seed + i, 'loop': loop, 'raw': x}
        real, clear, first = beat.tempo(x, bpm)
        c['bpm'], c['clear'] = real, round(clear, 2)
        if like is not None:
            x = np.pad(x, ((0, max(0, lead + n - len(x))), (0, 0)))
            c['audio'] = beat.close(x, lead, n) if loop else x[:n]                        # exactly as long as the tune
            c['kept'] = round(beat.kept(c['audio'], tune), 2)
            c['bars'] = int(round(n / SR / bar)) if loop and bar else None
        elif loop:
            u = beat.turn(x, real, first, beats, bars, exact) or beat.turn(x, real, first, beats)
            if u:
                c['audio'], c['bars'], c['likeness'], c['cut'] = beat.close(x, u[0], u[1]), u[2], round(u[3], 2), u[:2]
            else:
                c['audio'], c['bars'], c['likeness'] = finish.loop(x, 1.5), None, None
        else:
            c['audio'] = finish.trim(x)
        C.append(c)
    say(f'  {tries} takes of {long:.0f} s in {time.time() - t:.0f} s')
    best = pick.rank(C, prompt, listener, music=True, tex=True)
    for c in best:
        c['score'] += 2.0 * ((c.get('likeness') or .9) - .9) + 2.0 * c.get('kept', 0)
    best.sort(key=lambda c: -c['score'])
    for c in best[:takes]:
        y = c.pop('audio')
        c.pop('raw')
        if loop and (c.get('likeness') or 1) < .93:                                          # the music moved on: let the model write a way back
            y = v.loop(y, text, c['seed'], window=min(2.5, (bar or 2.0) / 2))
        c['audio'] = finish.master(y, peak, lufs, cut=False, out=0.0 if loop else min(2.0, len(y) / SR * .05))
        _describe(c, {'prompt': text, 'seconds': round(long, 3), 'model': fam, 'bpm': c['bpm'], 'bars': c.get('bars'), 'kept': c.get('kept')})
    return best[:takes]
