# sound-generator

**Describe a sound and get it, made from nothing.** Claude Code writes the physics of it (what gets hit, what it is made of, where it happens) and a Python engine plays it. No recordings, no sample packs, no API key, no credits.

Ask for things like:

- *"water splash for when my character falls in the river"*
- *"riser into a metal hit for my logo, the hit at 1.8 s"*
- *"music for a cosy shop in my game, and a battle version I can fade into"*
- *"hazme un sonido de lluvia sobre un techo de metal, en bucle"*

## What you get
- **Several takes** of every sound (each one is a new performance, not a copy) as WAV, MP3 or OGG.
- **`listen.html`**: one page, works offline and on a phone, to play the takes and copy the ones you choose.
- **`picture.png`** and **`recipe.json`**: what it looks like, and everything needed to make it again or change it.
- For music: a **loop with no seam**, its **stems** in sync so a game can fade from calm to combat, and the **score** as editable text.

## What it can make
Whooshes, risers, impacts, explosions, clicks, pops, typing, notifications, knocks, doors, glass, coins, swords, paper, footsteps on twelve grounds, water, rain, thunder, wind, fire, sea, birds, crickets, engines, sparks, alarms, lasers, portals, magic, glitches, and sixteen ambiences, plus thirteen styles of game music. Full list with every control: [`references/catalog.md`](references/catalog.md). Anything else can be built with the engine: [`references/build-your-own.md`](references/build-your-own.md).

## What it can't
Speech, singing, crowds, dogs, cats and monsters, or music that passes for live musicians. Some things were tried and removed because they did not pass the listening test (creaking hinges, zips, whips, cloth). For those, use a recording: the [`sound-effects`](../sound-effects/README.md) skill has a free library.

## How it was checked
Claude can't hear, so the engine was tuned against real recordings, band by band, and then judged by [YAMNet](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet), a classifier Google trained on two million real clips. It wasn't told what each sound was meant to be. 1 means "certain".

| Sound | This skill (average of 3 takes) | Real recordings |
|---|---|---|
| Keyboard typing | 0.98 | 1.00 |
| Rain | 0.92 | not measured |
| Pop | 0.86 | 0.33 to 0.99 |
| Birds | 0.78 | 0.67 to 0.98 |
| Breaking glass | 0.77 | 0.33 to 0.96 |
| Thunder | 0.76 | 0.59 to 0.92 |
| Explosion | 0.53 | 0.59 to 0.94 |
| Water splash | 0.33 | 0.26 to 0.50 |
| Fire | 0.42 | 0.41 to 0.74 |
| Whoosh | 0.36 | 0.11 to 0.67 |

That says "recognisable", not "beautiful". Your ears decide, which is why you always get takes to choose from.

## Install
Copy this folder into your project's `.claude/skills/` (or `~/.claude/skills/` to use it everywhere). It needs Python 3.10+ and, for MP3 and OGG, ffmpeg. Claude installs numpy, scipy and matplotlib in a local folder the first time. The independent ear is optional (`pip install ai-edge-litert`, plus a 4 MB model downloaded from Google the first time).

## Use it with a video
`sfx.py kit` writes a set of generated sounds with a manifest the [`sound-effects`](../sound-effects/README.md) skill understands, so that skill can place them on your cuts and mix them.

## Licence
MIT. The sounds contain no third-party audio: use them anywhere. The YAMNet model is Apache-2.0, is only used to check the results and isn't stored here.
