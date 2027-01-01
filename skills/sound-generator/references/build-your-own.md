# Building a sound by hand, with physics

This is the exact toolbox, for when a description is not enough: a sound that must follow given numbers, a precise rhythm, a tone at a given pitch, or a computer where the neural model cannot be installed. For anything that should pass for a recording, `sfx sound` is the better tool. Both can be combined: build the timing here, then `sfx sound "..." --like mine.wav --change 0.5`.

Contents: [the idea](#the-idea) · [lessons that cost hours](#lessons-that-cost-hours) · [template](#template) · [toolbox](#toolbox) · [physics you can steal](#physics-you-can-steal) · [worked example](#worked-example) · [when it still sounds fake](#when-it-still-sounds-fake)

## The idea
Ask four questions and give each one code:
1. **What moves?** An impact, rubbing, air, liquid, a motor → an excitation (`contact`, `stick_slip`, `paint`, `bubbles`, `cloud`).
2. **What does it shake?** Wood, steel, a cavity → a body (`body`, `drumhead`, `thud`, `ring`).
3. **Where?** → `OPTIONS['space']` and a small `distance`.
4. **What else happens by accident?** A rattle, a second contact, cloth, debris. This is what people call "real".

## Lessons that cost hours
Each of these was measured against real recordings while building this engine. The number is how the independent ear scored the target before → after.
- **Small objects make noise, not notes.** A recorded click or key is 5-15 ms of bright noise from several micro-contacts. Modelled as a resonance it came back as "beatboxing"; with `clack()` it became typing (0.00 → 0.98).
- **Real pauses are never silent.** Put `floor: -45` on sequences so the room's air is there between events (same 0.98).
- **Few modes, short.** A sword with 130 modes is a cymbal; with 8-20 modes lasting 0.3 s it is a sword (0.03 → 0.85).
- **A pop is not a decay.** It is about ten equal waves that stop dead (0.26 → 0.89).
- **Sounds that come from everywhere have no echo of their own.** Rain, surf, fire and engines through a single ground reflection turn hollow and metallic. Use `space: 'open'` (rain 0.41 → 0.97).
- **Dark and smooth beats detailed.** Wind with sparkle reads as rain. Almost everything in nature falls 6-12 dB per octave at the top.
- **Real splashes live between 400 and 2000 Hz**, as hundreds of bubbles sliding up in pitch, not as white noise.
- **Small rooms, close microphones.** Distances of 0.2-0.5 m for foley. Too much room ruins even a real recording.
- **Less bass than you think.** One extra rumble layer turned an explosion into a basketball (0.53 → 0.36).
- **Louder is brighter.** Let the frequency centre follow the level (`fc * level ** 0.33`), as moving air does.

## Template
```python
from engine import *

OPTIONS = {'space': 'room', 'distance': 0.4, 'floor': -58, 'about': 'knocking on a wooden door'}   # add 'loop': True for beds

def build(rng, size=0.5, dur=0.8):            # every parameter becomes key=value on the command line
    hit = strike(rng, body(rng, 'wood', 'shell', 140, 80, 2.6), 0.6)
    air = paint2(rng, n_of(dur), lambda t, f: np.exp(-np.maximum(t, 0) / .1) * (t > 0) * ridge(f, 900), shimmer=.5)
    return mix((hit, 0, 0), (air / np.abs(air).max(), 0, -12))
```
Run it with `sfx run my_sound.py size=0.8`. `about` is what the listening network should hear. Always use the `rng` you are given: that is what makes takes differ and seeds repeat.

## Toolbox
48 kHz, mono `(n,)` or stereo `(n, 2)`, times in seconds, levels in dB. Read the docstrings in `engine/dsp.py` and `engine/bodies.py` for every argument.

| Need | Call |
|---|---|
| Put layers together | `mix((signal, at_s, db, pan), ...)` |
| Sculpt noise in time and frequency | `paint(rng, n, mag)` mono, `paint2(...)` stereo; `mag(t, f)` returns a gain, `ridge(f, centre, low_slope, high_slope)` draws a hump |
| Hit something | `strike(rng, body(...), hardness, velocity, click=, bounces=)` |
| Make a body from your own modes | `Body(freqs, t60s, gains)` |
| Excite a body with any signal | `ring(body, signal, n, width, rng)` |
| Drum, punch, big impact | `drumhead(rng, f0, t60, bend)` |
| Dull dense thump | `thud(rng, dur, lo, hi, t_lo, t_hi)` |
| Clicks, latches, switches | `clack(rng, length, lo, hi, hits)` |
| Water | `bubble(rng, mm)`, `bubbles(rng, dur, rate, mm_lo, mm_hi)`, `cloud(rng, dur, rate, drop_grains(rng))` |
| Fire, paper, breakage, sparks | `crackle(rng, dur, rate, lo, hi, short, long, power)` |
| Rubbing, motors, teeth | `stick_slip(rng, dur, rate, dirt=.6)` into `ring` |
| Strings, brass, engines, drones | `saw_choir(rng, hz, n, voices)` then `formant(x, peaks)` |
| Something flying past | `flyby(mono, near=, speed=, at=)` |
| Natural movement instead of an LFO | `wander(rng, n, rate)`, `alive(rng, x)` |
| Envelopes and glides | `curve(n, [(s, value), ...], log=True)`, `decay(n, t60)` |
| Colour and density | `drive`, `squash`, `eq(x, [(hz, db), ...])`, `lp`, `hp`, `bp` |
| Speed and pitch | `varispeed(x, rate)`, `reverse(x)` |
| Reuse a catalogue sound | `from engine.sounds.nature import splash; splash(rng, size=.3)` (raw signal) |

Materials: steel iron brass aluminium tin glass crystal ceramic stone concrete ice hardwood wood bone plastic cardboard rubber skin. Shapes: bar tube bell bowl goblet string membrane plate sheet block shell marimba vibraphone tine.

## Physics you can steal
- **Impact duration sets brightness**: felt 12 ms, fist 5 ms, knuckle 1 ms, steel on steel 0.1 ms (`hardness` 0 to 1).
- **Size sets pitch**: half the size, about twice the frequency. Door ~100 Hz, plank ~250, mug ~1400, coin ~4000.
- **Bubble**: `3260 / radius_mm` Hz, rising as it nears the surface.
- **Air past an object**: pitch `0.2 * speed / thickness`, pressure grows with speed cubed.
- **Breakage and crackle** follow a power law: many tiny events, very few big ones. Equal-size events sound like a machine.
- **Anything dropped** bounces with gaps and levels shrinking by the same ratio (0.5-0.75).
- **Rotating machines**: pulses per second = rpm / 60 × blades, teeth, or cylinders / 2. Make no two pulses equal.

## Worked example
A suitcase landing on a hall floor: a heavy soft body, a hard corner, its contents shifting, the floor answering.
```python
from engine import *

OPTIONS = {'space': 'corridor', 'distance': 1.2, 'floor': -60, 'about': 'a suitcase dropped on a floor, heavy thud'}

def build(rng, weight=0.7):
    shell = strike(rng, body(rng, 'plastic', 'shell', 170, 70, 1.6), .5, click=.3, bounces=2, gap=.11)
    floor = thud(rng, .25, 70, 900, .14, .02)
    corner = clack(rng, .008, 600, 9000, 4, -2, 900)
    inside = [(clack(rng, .012, 400, 5000, 4, -3, 700), t, -16 - 20 * t, rng.uniform(-.5, .5)) for t in np.sort(rng.uniform(.02, .35, 7))]
    return mix((shell, 0, 0), (floor, 0, -6 + 8 * weight), (corner, .001, -8), *inside)
```

## When it still sounds fake
Work down this list; the first three fix most cases.
1. Is one layer doing everything? Add the accident: a rattle, a second contact, cloth, dust.
2. Is any part a plain tone? Replace it with a struck `body`, add `clack` at the start.
3. Compare the picture with a real recording: `sfx check real.wav mine.wav`. Look at where the energy is and how fast the highs die, and copy that, not the audio.
4. Halve every decay time, halve the distance.
5. Remove layers one at a time and re-check. One of them is often the problem.
6. If it still fails, say so and point the user to a real recording. Shipping a bad sound is worse than admitting a limit.
