# sound-generator

**Describe a sound and get it, as if it had been recorded.** Claude Code writes the description, a neural network trained on 1.3 million real recordings performs it, and a second network listens to every take and keeps the best. It is the kind of technology behind the paid sound-effect services, but open, free and running on your own computer: no account, no API key, no credits, no graphics card.

Powered by Stability AI.

Ask for things like:

- *"water splash for when my character falls in the river"*
- *"five different sword hits, short, for a Roblox game"*
- *"riser into a hit for my logo, the hit at exactly 1.8 s"*
- *"cosy village music in a loop, and a battle version I can fade into"*
- *"hazme un sonido de lluvia en bucle"*

## What you get
- **The best takes as audio files**: WAV and MP3, or OGG for games. Claude sends them to you directly.
- Single hits cut out clean, backgrounds and music that **loop with no seam**, several sounds in one file **at exact times**.
- Your own melody **played by real-sounding instruments**, in a calm and a combat version that stay in sync.
- `recipe.json`, to make any of them again or change them.

## What it can make
Water, weather, fire, animals, monsters, footsteps, doors, glass, metal, swords, shots, explosions, engines, magic, lasers, interface sounds, whooshes, risers, hits, crowds, places, and instrumental music in any style. [107 descriptions and 20 pieces of music](references/ideas.md) were generated and checked; anything else you can describe is worth trying.

## What it can't
Words, whether spoken or sung. Exact notes from a description alone. Famous sounds by name. And nobody but you can say if a sound is good: Claude can't hear, so it tells you what the listening network heard and lets you choose.

## How good is it
Every score below comes from [Audiobox Aesthetics](https://github.com/facebookresearch/audiobox-aesthetics), a network by Meta that learned to predict how people rate a recording, from 1 to 10.

| | Quality |
|---|---|
| 105 effects made and chosen by this skill | 7.0 |
| 80 real recordings used in games | 6.8 |
| Music made by this skill | 7.8 |

That means "recorded as well as", not "as beautiful as": your ears decide, which is why you get several takes.

## Install
Copy this folder into your project's `.claude/skills/`, or into `~/.claude/skills/` to use it everywhere. You need Python 3.11 or newer on Windows, Linux or a Mac with Apple silicon, and ffmpeg for MP3 and OGG. The first time, Claude installs four libraries in a local folder and downloads the models: 2.9 GB for the large one, which is used when the computer can carry it (about 8 GB of memory), or 1.4 GB for the small one.

In a Claude cloud session the network must allow the download: see [`references/setup.md`](references/setup.md).

On four ordinary cores, choosing among six takes of a four-second sound takes about 15 seconds.

## Use it with a video
`sfx.py kit` makes a set of sounds with a manifest that the [`sound-effects`](../sound-effects/README.md) skill understands, so that skill can place them on your cuts and mix them.

## Rights
The sounds you make are yours, also to sell, while you earn less than a million dollars a year; for commercial use, Stability AI asks for a [free registration](https://stability.ai/community-license). The code in this folder is MIT. The models are not in this folder: they are downloaded from their authors and keep their own licences. See [`NOTICE`](NOTICE).
