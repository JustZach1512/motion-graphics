# Writing descriptions that work

Contents: [how the model thinks](#how-the-model-thinks) · [the sentence](#the-sentence) · [by type of sound](#by-type-of-sound) · [when it gives you something else](#when-it-gives-you-something-else) · [changing a sound you already have](#changing-a-sound-you-already-have) · [what was measured](#what-was-measured)

For descriptions that were tested, with the sounds they gave, see `references/ideas.md` or run `sfx ideas [word]` (it also searches in Spanish).

## How the model thinks
It learned from two sound libraries: recordings with the title and description their authors wrote. So it does best when your sentence reads like the description of a recording: *"Footsteps walking on fresh snow, soft squeaky crunch, close recording"*. It knows objects, actions, materials, places and microphones. It does not know feelings (*"make it epic"*), instructions (*"don't add music"*), numbers of a screen (*"for frame 24"*) or proper names.

It only understands English. Translate what the user said and add what they left out.

## The sentence
**source + action, how many times + character + place and microphone**

| Part | Examples |
|---|---|
| Source | a heavy old wooden door, two steel swords, a large dog |
| Action and number | slams shut **once**, clash **once**, barks **twice** |
| Character | low thump and the latch clicking, bright metallic ring, deep and loud |
| Place and microphone | quiet stone hallway, close dry recording, outdoors, stereo field recording |

- For sounds from films and games, say so at the end: *film foley, cinematic sound design, video game sound effect, fantasy game*. It changes the finish as much as the words before it.
- Say what follows the hit if you want it: *"...debris raining down, long tail fading out"*. Say *"no reverb, dry"* if you do not.
- Two things in one sentence work when they belong together (an arrow: string, air, thud). Three unrelated things do not: make them apart and use `sfx mix`.
- The tag `TrackType: SFX` is added for you. You can write others from the library (`Genre:`, `Instruments:`) for music.

## By type of sound
- **Hits, clicks, steps, clashes**: write *one* or *once*, and use `--one`. Tiny sounds (a click, a switch) come out as little runs; `--one` cuts out the best of them.
- **Backgrounds**: name the place and what is **not** there (*"no thunder"*, *"no voices"*), add *stereo field recording*, and use `--loop --seconds 12`.
- **Creatures**: give size and distance (*huge, deep guttural growl, close*). Real animals work as well as monsters.
- **Interface and rewards**: name the instrument and the number of notes (*"soft marimba, two notes"*, *"short ascending arpeggio, bright bells"*). *"Nice notification"* gives noise.
- **Magic and science fiction**: describe the physics of it: *"whoosh of energy and glittering particles"*, *"electric hum rising, then a soft burst"*.
- **Transitions**: *"ends abruptly at the peak"* for risers, *"passing by"* for whooshes.
- **Crowds and voices**: cheering, murmur, groans and laughter in the distance work. Words never do.

## When it gives you something else
1. Read what the ear **hears**. It is usually the strongest word in the sentence: *"a body falls into the lake"* can sound like a fall, not water. Put the sound you want first and repeat it (*splash, water, droplets*).
2. Remove adjectives before adding more. Plain nouns and verbs steer better.
3. Ask for a real thing that sounds like it: an energy door is *"pneumatic hiss and a smooth heavy slide"*.
4. Raise `--tries 20`, or change `--seed`.
5. `--model large` follows descriptions better than the small one, above all water, footsteps, interface sounds and places.
6. If three descriptions fail, tell the user. Some things are not in the model.

## Changing a sound you already have
- **A close variation** (round-robin steps, hits): `sfx sound "same description" --like take.wav --change 0.3 --takes 5`.
- **Same timing, another material**: `--like steps-wood.wav --change 0.6` with a description of snow.
- **Your own mouth or table recording as a guide**: `--like voice-memo.m4a --change 0.7` with the description of the real thing. It keeps when and how hard, and changes what.
- **Repair a moment**: `--like file.wav --redo 1.2,2.0` rewrites those seconds and leaves the rest as it was.

## What was measured
Scores by Audiobox Aesthetics, a network by Meta that predicts what people would answer about the quality of a recording, from 1 to 10. Closeness is measured by CLAP, which says how near a sound is to some words.

How the sentence is written (ten sounds, two takes each, large model; closeness to the same two words in every row):

| | Quality | Closeness |
|---|---|---|
| Two words (*water splash*) | 6.7 | 0.21 |
| Two words with the SFX tag | 6.9 | 0.31 |
| A full sentence | 7.0 | 0.34 |
| A full sentence with the SFX tag | 7.1 | 0.32 |

Which model (the same 90 effects and 20 pieces of music; closeness of each to its own sentence, any take):

| | Quality | Closeness |
|---|---|---|
| Effects, small model | 6.5 | 0.43 |
| Effects, large model | 6.9 | 0.49 |
| Effects recorded for commercial and open games, for comparison | 6.8 | |
| Music, small model | 7.7 | 0.55 |
| Music, large model | 7.8 | 0.59 |

Choosing among takes matters more for getting what was asked than for the quality score: with four tries the chosen effects scored 7.0 in quality and 0.52 in closeness, and for 87 of 105 at most two other words fitted better. Below 3 seconds the small model only makes noise, which is why the skill always generates at least 3 and trims. Stronger guidance made things worse. None of this replaces a person listening.
