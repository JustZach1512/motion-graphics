---
name: sound-generator
description: Create original sound effects and video-game music from a description, synthesized from scratch with a physics-based Python engine (no recordings, no ElevenLabs, no API key, no credits). Makes water splashes, rain, thunder, fire, whooshes, impacts, explosions, risers, clicks, pops, typing, footsteps, doors, glass, swords, magic, lasers, engines, ambiences and seamless game music loops with stems, then delivers several takes as WAV/MP3/OGG with a page to listen and choose. Use it whenever someone asks to make, generate, design or invent a sound, SFX, foley, ambience, jingle, notification, loop, soundtrack or game music, wants sounds for a game (Roblox, Unity, Godot) or a video, says a sound is too robotic or sounds like cheap beeps, or asks in Spanish for "hazme un sonido", "genera un efecto de sonido", "música para mi juego", "sonido de agua". Not for speech, singing or voice cloning.
---

# Sound generator

You design sounds; the engine in `engine/` plays the physics. Every sound is built the way the real one is: something is struck, torn, bubbled or blown, inside a place, in front of a microphone.

**You cannot hear.** So never say a sound "sounds good" or "sounds real". Measure it, look at its picture, ask the independent ear, then let the user listen and decide. The user's ears win over every number here.

## What it cannot do
Say so plainly before making anything, and offer the alternative:
- **Speech, singing, shouting, crowds, laughter**: not possible here. Needs a voice tool or a recording.
- **Cats, dogs, horses, monsters, squeaky hinges**: tried and failed the listening test. Use a real recording (the `sound-effects` skill in this repo has a CC0 library and search links). Birds and crickets do work.
- **Music that passes for live musicians**: the instruments are good small simulations, not an orchestra on tape. Chiptune, synthwave, ambient, mallets, plucked strings and percussion are the strong side.

## Set up (once per project)
```
python3 -m venv .sound-generator
.sound-generator/bin/pip install numpy scipy matplotlib
.sound-generator/bin/pip install ai-edge-litert      # optional: the independent ear
```
ffmpeg is needed for MP3, OGG and for reading audio files; without it you still get WAV. Below, `sfx` means `.sound-generator/bin/python <this skill>/scripts/sfx.py`.

## Workflow
1. **Work out the moment, not just the noun.** What makes the sound, how big, how hard, how far, where, how long, and what it is for (frame-exact video hit, game event that repeats, background loop). Fill gaps with sensible defaults and say what you assumed. Ask only if the answer would change the whole thing.
2. **Pick the shortest road.**
   - One thing happens → `sfx make NAME key=value ...`. Search with `sfx list water`, see controls with `sfx info splash`.
   - Several things happen → a layered recipe, `sfx mix recipe.json`.
   - Nothing fits → write it: read `references/build-your-own.md`, then `sfx run my_sound.py` (`examples/robot_hand.py`).
   - Music → `sfx music STYLE`, or compose it yourself: read `references/music.md`.
3. **Make 4 takes** (the default). Every seed is a different performance, as four recordings would be.
4. **Read the report and look at `picture.png`.** Fix what it shows (next section), change one thing, render again. Two or three rounds is normal; more than that means the recipe is wrong, not the numbers.
5. **Deliver** the audio and `listen.html` (send both; the page plays offline on a phone and lets them copy their choice). Use `--lang es` when you are talking in Spanish. Say what you made in one or two sentences, name the take you would start with and why, and ask which one they prefer.
6. **Revise with their words** using the table below. Keep the seed they liked: `--seed N --takes 1`.

## Reading the report
- **`tell:`** lines name things that make a listener think "a computer made that". Fix every one or explain why it is intended.
- **`independent ear`** is a small classifier trained on two million real clips that was never told what you tried. Real recordings usually score 0.3-0.9 on their own label. If it hears your target, good. If it says *Synthesizer*, *Beep* or *Sine wave* for something physical, redo it. It is weak on sounds under 0.3 s, single footsteps and invented sounds: there, trust the picture. For real clicks it often hears nothing.
- **Phones**: if `mid` and `presence` are both below -24 dB, most of the audience will hear silence. Raise `hard`, `bright` or `grit`.
- **Picture**: real sounds are brightest at the loudest instant and lose their highs first, have grain instead of smooth bands, and never show perfectly flat horizontal lines or solid black gaps between events. A lone bright vertical line late in the tail is a stray click: change the seed.

## Turning words into settings
| They say | Do |
|---|---|
| bigger, heavier / más grande, con más peso | `size` up, `weight` up, `pitch=-3` |
| smaller, cuter / más pequeño | `size` down, `pitch=4` |
| closer, drier, more intimate / más cerca, más seco | `distance` down, `space=desk` or `booth`, `wet=-6` |
| farther, epic, in a cave / más lejos, épico | `distance` up, `space=hall`, `cinema`, `canyon`, `cave` |
| softer, more elegant / más suave | `hard`, `bright`, `force` down, `tone=-4` |
| more punch / con más golpe | `hard` up, `grit=0.3`, layer a `punch` or `impact` 6 dB lower |
| robotic, fake / suena a robot, artificial | add a second layer, more takes, a real `space`; see the lessons in `build-your-own.md` |
| louder / más fuerte | `--lufs -14` (a limiter keeps it clean) |

Every sound also takes `space`, `distance`, `wet`, `pitch`, `tone`, `grit`, `width`, `backwards`.

## Layered recipes
Real designers stack three to five sounds with different jobs: a body, an attack, a movement, a detail, a tail.
```json
{"name": "logo-hit", "layers": [
  {"sound": "riser",  "at": 1.6, "align": "end",  "db": -5,  "set": {"dur": 1.6}},
  {"sound": "impact", "at": 1.6,                  "db": 0,   "set": {"made_of": "metal"}},
  {"sound": "magic",  "at": 1.7,                  "db": -13, "set": {"dur": 1.4}}]}
```
(`examples/logo-hit.json`, with the hit at 1.8 s.) `align: "end"` makes a riser finish exactly at `at`; `align: "peak"` puts a whoosh's loudest moment there. Layers can also be `{"file": "voice.wav"}` or `{"run": "my_sound.py"}`. Keep one layer clearly in front (0 dB) and the rest 5-15 dB under it: equal layers blur into mush. A `"space"` on the whole recipe glues the layers into one place. Times are exact from the start of the file, so a recipe can be dropped at 0:00 of an animation.

## Game music
`sfx music adventure --bars 16 --stems` writes a tune (a motif that returns, an answer, a landing), plays it on simulated instruments and exports a loop whose last echo wraps into its first bar.
- Styles: adventure, battle, boss, village, menu, shop, dungeon, horror, chiptune, synthwave, space, puzzle, racing. Controls: `--bpm`, `--key Am`, `--energy 0..1`, `--seed` (a different tune), `--ending`.
- **Adaptive music**: stems are sample-aligned. Start them together and fade by danger: `pads` + `arp` for calm, add `bass` + `melody` when moving, add `drums` and the rest for combat.
- Signals: `sfx stinger victory|defeat|item|level_complete|danger|secret`.
- For a tune made for *this* game, write the score yourself: `sfx music village --write-score theme.json`, edit the notes and chords, `sfx music --score theme.json`. That beats trying random seeds. See `references/music.md`.
- `examples/theme-village.json` and `examples/theme-battle.json` are one tune written by hand in two moods, with the same tempo and bars, so a game can swap them on any bar line. Copy that idea.

## Delivering for a job
- **Video**: one-shots start within 2 ms of the file start, so place them on the exact frame. Risers end on their last sample: align the end with the cut. To score a whole video, `sfx kit --out my-kit` writes a set whose `manifest.json` works with this repo's `sound-effects` skill (`sound_pass.py --manifest my-kit/manifest.json`). That skill normally forbids synthesized audio because most of it is beeps; only mix the two when the user asked for generated sounds.
- **Games**: give 3-5 takes of anything that repeats (steps, hits, clicks) and have the game pick one at random with a little pitch change; a single repeated file is the quickest way to sound cheap. `--formats ogg` for Roblox, Godot and Unity. Anything marked `[loop]` loops perfectly as a file: MP3 adds a gap, so ship loops as OGG or WAV.
- **Rights**: nothing here contains a recording or a sample, so there is no third-party licence to clear. `recipe.json` records exactly how each file was made.

## Report to the user
What you made, the take you suggest first, what you assumed, and what you could not verify (you did not hear it). If the ear did not recognise it, say that too. Never describe a measurement as if it were listening.

`scripts/selftest.py` checks every sound, style and loop after you change the engine.
