---
name: sound-generator
description: Generate realistic sound effects and video-game music from a text description with an open neural model (Stable Audio 3) that runs on this computer. Same kind of technology as ElevenLabs sound effects, but free, with no account, API key or credits. Makes water splashes, rain, thunder, fire, footsteps, doors, glass, swords, explosions, monsters, animals, engines, magic, lasers, whooshes, impacts, risers, clicks, UI sounds, ambiences, seamless loops and instrumental tracks. Generates many takes, listens to them with a second network and delivers the best as WAV/MP3/OGG. Use it whenever someone asks to make, generate or design a sound, SFX, foley, ambience, jingle, loop, soundtrack or game music, needs sounds for a game (Roblox, Unity, Godot) or a video, says a sound feels fake or robotic, or asks in Spanish for "hazme un sonido", "efecto de sonido", "música para mi juego". Not for speech, singing or voice cloning.
---

# Sound generator

You write the description. A neural network trained on 1.3 million real recordings performs it, many times. A second network listens to every take and keeps the best. Powered by Stability AI.

**You cannot hear.** Never say a sound "sounds good" or "sounds real". Report what the listening network says, suggest a take, and let the user's ears decide. They win over every number here.

## Set up (once per project)
```
python3 -m venv .sound-generator
.sound-generator/bin/pip install numpy scipy matplotlib "ai-edge-litert>=2.2.0" sentencepiece onnxruntime
```
Python 3.11 or newer; ffmpeg for MP3 and OGG. Below, `sfx` means `.sound-generator/bin/python <this skill>/scripts/sfx.py`.

Then run `sfx setup`, in the background or with a long timeout: it downloads 2.9 GB of open models, once (1.4 GB with `--model small`). Tell the user before you start. After that a sound takes about 20 seconds and a loop of music about a minute on four cores. If a download or an install fails, read `references/setup.md`: it has the cause, the hosts a cloud session must allow, and the fallback.

## Workflow
1. **Work out the moment, not just the noun.** What makes the sound, how big, how many times, where, how long, and what it is for (a hit on an exact frame, a game event that repeats, a background). Fill gaps with sensible defaults and say what you assumed. Ask only if the answer would change everything.
2. **Write the description in English**, whatever language the user speaks: the model only understands English. `sfx ideas water` lists descriptions that were tested; adapt the nearest one.
3. **Generate**:
   ```
   sfx sound "A stone drops into calm water, one short plop with a few droplets, close microphone" --seconds 3
   ```
4. **Read the report, look at `picture.png`**, and fix the description if the ear hears something else. Two or three rounds is normal.
5. **Deliver the audio files themselves** in the conversation, with the file-sending tool if there is one, otherwise with their paths. Do not build a web page or a player for them. Send two to four takes, name the one you would start with and why, and ask which one they prefer.
6. **Revise with their words** (table below). To keep a take they liked and change it a little, start from it: `--like take.wav --change 0.4`.

## Writing the description
One or two plain sentences: **what makes the sound + what it does and how many times + its character + where the microphone is.**

| Weak | Strong |
|---|---|
| water splash | A person jumps into a lake, one deep splash with spray and droplets falling back, close stereo recording outdoors |
| sword | Two steel swords clash once, bright metallic ring with fast decay, close recording, film foley |
| click | One computer mouse click, short crisp plastic click, close dry recording |
| magic | Magic spell, shimmering chimes swirl and burst into sparkles, fantasy video game |

- Say **one**, **once** or **twice** when the number matters, and name the place (*dry studio, stone hallway, outdoors*): it decides the echo.
- One event per sound. For a sequence or several things at once, make them apart and layer them (see *Exact times*).
- No names of films, games, artists or brands: describe the sound instead.
- More advice and what the experiments showed: `references/prompts.md`.

## Options that matter
| Option | Use it for |
|---|---|
| `--one` | a single hit, click, step or clash. The skill generates runs of them, cuts each one out and keeps the cleanest |
| `--seconds 3` | the longest it may be. Short is better for effects; the skill generates extra and trims |
| `--loop` | rain, wind, engines, rooms, crowds: a background that repeats with no seam. It may last a little more or less than asked, to close well |
| `--takes 5` | how many to keep (3 by default). For things that repeat in a game, ask for 4 to 6 |
| `--tries 20` | how many to generate before choosing (6 by default). Raise it when the results are close but not there |
| `--hit-at 1.8` | puts the loudest moment exactly at 1.8 s of the file |
| `--like FILE --change 0.5` | keep the timing of an existing sound and give it a new one. 0.3 a touch, 0.8 only the idea |
| `--like FILE --redo 1.2,2.0` | rewrite only that part of a file |
| `--model small` | four times faster and lighter, less faithful to the description. The default picks the large one when the computer can carry it |
| `--seed 50` | a different batch |
| `--formats ogg` | Roblox, Unity and Godot |

## Reading the report
- **match**: how close the take is to the description, from a network that learned to connect sounds with words. Real recordings get 0.3 to 0.6 with their own description. Under 0.25, or *many other words fit it better*, means it is something else: rewrite the description.
- **hears**: what it would call the sound. Trust this line most. If you asked for a splash and it hears *rocks falling*, so will the user.
- **quality**: the score people would probably give to the recording, from 1 to 10. Real game recordings average 6.8; real wind, thunder and fire only 5 to 5.5, because they are noise. For anything else, under 6 usually means hiss, distortion or a muffled take: generate more.
- **warning**: a measured defect (cut off, distorted, one-sided). Fix it or explain it.
- **picture**: time goes right, pitch goes up, brightness is loudness. A single hit should be one bright column that fades, highs first. An even carpet where you expected a hit is noise.

## Turning words into changes
| They say | Do |
|---|---|
| bigger, heavier / más grande, con más peso | *huge, heavy, deep*; layer a low `boom` 8 dB under it |
| closer, drier / más cerca, más seco | *close microphone, dry studio recording, no reverb* |
| farther, epic, in a cave / más lejos, épico | *distant, echoing in a large cave*; or *cinematic, huge reverb tail* |
| softer, cuter / más suave, más tierno | *soft, gentle, small, rounded* |
| more like a game / más de videojuego | *video game sound effect, punchy, clean* |
| it sounds fake, robotic / suena falso | describe a real object and a real microphone instead of an effect; raise `--tries`; check that the large model is being used |
| almost, but shorter / casi, pero más corto | `--one`, or a smaller `--seconds` |

## Exact times: several sounds in one file
For a logo, a cutscene or a combo, write a recipe and run `sfx mix recipe.json`:
```json
{"name": "logo-hit", "layers": [
  {"prompt": "riser",         "at": 1.8, "align": "end",  "db": -6, "seconds": 1.8},
  {"prompt": "hit-cinematic", "at": 1.8, "align": "peak", "db": 0},
  {"prompt": "sparkle",       "at": 1.85, "db": -12, "seconds": 2}]}
```
`prompt` is a description or a name from `sfx ideas`. `align: "end"` makes a layer finish exactly at `at`; `"peak"` puts its loudest moment there. Times count from the start of the file, so it can be dropped at 0:00. Layers can also be `{"file": "voice.wav"}`. Keep one layer clearly in front (0 dB) and the rest 5 to 15 dB lower: equal layers turn to mush.

## Music
```
sfx music "Genre: Folk, a warm cosy village theme for a fantasy video game, Instruments: acoustic guitar, flute, light strings, gentle and nostalgic, 96 BPM" --seconds 40 --loop
```
Say genre, instruments, mood and **BPM** (it follows the tempo exactly). `--loop` finds the bar where the music can turn back on itself and cuts there. `sfx ideas` lists 20 tested game themes. To keep a melody of your own, to match a calm and a combat version of the same tune, or for separate stems, read `references/music.md`.

## Limits. Say them before making anything
- **No intelligible speech or singing.** It can do crowds, groans and roars, not words. For a line of dialogue the user needs a voice tool or a recording.
- **No exact notes, keys or logos of famous sounds.** For a precise melody use `sfx tune` and then `--like` (`references/music.md`).
- Plain interface beeps can come out better from the exact tools: `sfx list`, `sfx make NAME`, `references/catalog.md`. For everything else those sound more synthetic, so do not use them in place of the model without telling the user.

## Delivering for a job
- **Games**: give 4 to 6 takes of anything that repeats and have the game pick one at random with a little pitch change. Ship loops as OGG or WAV: MP3 adds a gap.
- **Video**: one-shots start on the first milliseconds of the file. `sfx kit --out my-kit` makes a whole set with the manifest that the `sound-effects` skill of this repo uses to score a video.
- **Rights**: the results belong to the user, also to sell, under a million dollars of yearly revenue. Commercial use asks for a free registration (stability.ai/community-license), and shops that ask about AI content, such as Steam, should be told. Details in `references/setup.md`.

## Report to the user
In their language: what you made, the take you suggest first, what you assumed, what the listening network heard, and that you have not heard it yourself. If it did not recognise the sound, say so.
