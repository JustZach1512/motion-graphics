# Game music

Contents: [by description](#music-by-description) · [loops](#loops) · [calm and combat](#calm-and-combat) · [your own melody](#your-own-melody-played-by-real-sounding-instruments) · [the score](#the-score) · [instruments](#instruments) · [drums](#drums) · [writing a tune people remember](#writing-a-tune-people-remember) · [recipes by situation](#recipes-by-situation) · [checking](#checking)

## Music by description
```
sfx music "Genre: Orchestral, an intense battle theme for a fantasy video game, Instruments: driving strings, brass, taiko drums, heroic and urgent, 150 BPM" --seconds 40 --loop
```
The model was trained on a music library whose tracks are labelled, so these labels work inside the sentence: `Genre: Folk, Genre: Orchestral` (several are fine), `Instruments: flute, harp`, and the tempo as `96 BPM`. Then say the scene, the mood and the energy in plain words. It answers well to production words too: *warm analog tape, close-miked, wide cinematic hall, lo-fi, polished*.
- The tempo is exact: in 76 test pieces the measured tempo was the requested one within 0.15 %.
- It is always instrumental. Sometimes it adds wordless voices; if they bother, name only instruments and use another `--seed`.
- `sfx ideas` lists the game themes that were tested (village, battle, boss, exploration, dungeon, simulator, obby, chiptune, lofi, horror, racing, cyberpunk, tavern, desert, snow, puzzle, menu, shop, stealth, victory).
- The large model writes more coherent pieces, up to 6 minutes; the small one stops at 2.

## Loops
`--loop` generates a longer piece, compares every beat with the music some bars later, and cuts where both match best, on the bar. The report says how many bars it kept. Without a BPM there are no bars to cut on, so always give one. `--bars 16` forces the length. Ship loops as OGG or WAV.

## Calm and combat
Two ways to change mood without the player noticing the cut:
1. **Same tune, two arrangements** (best). Make the calm version from a score (next section) and the combat version from the same score with another description and the same `--bpm`. Both files have exactly the same length, so the game starts them together and fades from one to the other at any moment.
2. **Same tempo and length, different music**. Generate both with the same BPM and `--bars`, and cross-fade over one bar on a bar line.

## Your own melody, played by real-sounding instruments
The model cannot follow written notes, but it can *re-play* a recording of them. Write the tune as a score, and use it as the starting point:
```
sfx music "Genre: Folk, warm acoustic guitar, flute and light strings, cosy village, 96 BPM" --like examples/theme-village.json --loop
sfx music "Genre: Epic Orchestral, driving strings, brass and taiko drums, battle, 96 BPM" --like examples/theme-battle.json --loop
```
`--like` takes a score or any audio file. `--change` decides how much of it survives: 0.4 changes the sound a little, 0.6 (the default) keeps the tune with new instruments, 0.8 starts to write its own. The report says how much of the tune was kept: with the two example scores, 86 % and 70 % at 0.6. Raise `--tries` and keep the take that respects the melody and sounds best.

To write the score, start from a style and rewrite it: `sfx tune village --write-score theme.json`, edit, listen to the sketch with `sfx tune --score theme.json`. You know harmony and melody: use it. `--stems` exports every track of the sketch on its own, all the same length, for games that fade instruments in and out; the sketch is played by simulated instruments and sounds more synthetic than the model.

## The score
Plain JSON. Everything is in beats.
```json
{"title": "Harbour at dawn", "bpm": 92, "meter": 4, "bars": 8, "key": "D major", "space": "hall", "human": 0.5, "swing": 0,
 "tracks": [
  {"name": "melody", "instrument": "flute", "level": -1, "pan": 0.1, "wet": -10,
   "notes": "F#5:1.5 E5:.5 D5:2 | A4:1 D5:1 E5:2 | F#5:1.5 G5:.5 A5:2 | E5:3 r:1"},
  {"name": "pads", "instrument": "strings", "level": -9, "around": "D4", "low_cut": 150, "chords": "D:4 Bm:4 G:4 A:4"},
  {"name": "bass", "instrument": "upright", "level": -5, "notes": "D2:2 A2:2 | B1:2 F#2:2 | G1:2 D2:2 | A1:2 E2:2"},
  {"name": "drums", "kit": "acoustic", "level": -6, "levels": {"shaker": -10}, "pattern": {"frame": "X.....x.x.....o.", "shaker": "x.o.x.o.x.o.x.o."}}]}
```
- Notes: `NOTE:beats`. Chord in one hand `C4+E4+G4:2`, rest `r:1`, accent `C5:1!`, soft `C5:1?`. `|` is only for your eyes. Parts shorter than the piece repeat until it is full, so a 2-bar bass line is enough.
- `chords` are voiced automatically so the hands barely move. Qualities: major (nothing), m, 5, 6, m6, 7, maj7, m7, mmaj7, sus2, sus4, 7sus4, add9, madd9, 9, m9, maj9, dim, dim7, m7b5, aug; slash bass `G/B`.
- `pattern`: 16 characters per bar, `X` accent, `x` hit, `o` ghost, `.` rest. Longer strings make longer patterns.
- `level` is measured loudness relative to the other tracks, so -8 really is 8 dB quieter whatever the instrument. Typical: melody -1, drums -2 to -6, bass -4, pads -8, arpeggio -9.
- Also per track: `pan`, `wet` (reverb dB), `space`, `low_cut` (Hz), `tone` (+ bright), `legato`, `strum` (seconds), `duck: "drums"` (pump with the kick), `ride: [[bar, dB], ...]` (fades).
- Per piece: `swing` (1 = full shuffle), `human` (0 robot for chiptune, 0.5 players), `ending: true` (finish instead of looping), `lufs`, `match` (0 turns off the balance towards real game soundtracks).

## Instruments
| Family | Names | Comfortable range |
|---|---|---|
| Plucked and keys | piano guitar harp pizzicato upright kalimba | upright E1-G3, rest C3-C6 |
| Mallets and bells | marimba vibraphone wood celesta glass bell chime | C4-C7 |
| Sustained | strings choir brass pad flute ocarina | strings G2-E6, brass G2-D5, flute C4-C7 |
| Short strings | spiccato | G2-G5 |
| Synth | synthbass synthpluck lead supersaw | bass E1-G3 |
| 8-bit | pulse pulse25 pulse12 triangle | triangle for bass |

## Drums
Kits `acoustic`, `synth80`, `electro`, `chip`. Voices: kick snare hat openhat ride crash swell tomlo tommid tomhi taiko taikohi frame clap shaker tamb block rim brush anvil (chip: kick snare hat openhat crash tomlo tomhi).

## Writing a tune people remember
- **One idea, said again.** Two bars of melody, the same rhythm over the next two chords, something different and higher in bars 5-6, the idea again, a long note home. That is most of the game themes anyone can hum.
- **Strong beats on chord notes, steps in between.** Mostly stepwise, one leap per phrase, and after a leap turn back.
- **Leave holes.** A rest every two bars is where the player breathes.
- **One high point**, around three quarters in, touched once.
- **Loop length**: 16 to 32 bars for levels. Ending on V or bVII pulls back to the start; ending on I feels finished and makes the loop obvious.
- **Keep the melody out of the way** in places with a lot of sound effects or dialogue: pads and bass carry those.

## Recipes by situation
| Scene | Harmony | Feel |
|---|---|---|
| Hero, open world | I bVII IV I, lydian or mixolydian colour | brass or strings, dotted rhythms, 100-118 bpm |
| Village | I vi IV V, ii V I | guitar, flute, light hand drums, 90-104 |
| Battle | i bVI bVII, pedal bass | spiccato eighths, taikos, 140-160 |
| Boss | i bII (phrygian) | low brass, choir, anvil, steady toms |
| Cave, mystery | i bVI iv V (harmonic minor) | celesta, harp, long silences, 66-76 |
| Horror | one chord, a semitone above it | almost nothing happens, then something does |
| Shop | ii7 V7 Imaj7 vi7, swing 1 | vibraphone, walking bass, brushes |
| Space | I II (lydian), add9 chords | pads, slow glassy notes |
| 8-bit | I V vi IV, fast arpeggios for chords | human 0, 140-160 |

## Checking
Claude cannot hear the result. Before delivering a score: read the melody back note by note against the chords, look at the picture for holes or a wall of sound, check the report's band balance (sub to presence should fall gently, roughly 0, 0, -2, -10, -22 dB), and tell the user it still needs their ears.
