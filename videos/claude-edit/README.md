# claude-edit

A 9.9 second hype edit starring Claude, cut to a song supplied by the user. Text in Spanish.

**Idea.** The Claude mark has twelve rays, so twelve clay bars play every part: a text caret, the O of *YO*,
code brackets, the 12 edges of a cube, an impossible triangle, 12 base pairs of DNA, the 12 keys of an octave,
the 12 hues of a colour wheel, the 12 hours of a clock and, seen from the side, a crown.

**No 3D package involved.** `pt.cpp` is a small path tracer written for this piece (soft shadows, bounce light,
glossy coat, true motion blur). Everything else is numpy.

| file | what it does |
| --- | --- |
| `edit.py` | the choreography: timing, objects, type, camera and light of each beat |
| `engine.py` | bars, quaternions, cameras, bridge to the tracer, denoiser |
| `pt.cpp` | the path tracer (AVX-512, one thread per process) |
| `post.py` | impact frames, colour fringes, bloom, tone curve, grain |
| `render.py` | builds, renders in parallel, encodes, adds the song untouched |
| `fetch_fonts.py` | downloads the two open fonts (Anybody, Newsreader) |

## Timing

108.78 BPM, drop at 1.8204 s. Every cut sits on the last frame boundary before its beat (never late), a second
action lands on the half beat, and the bars leave 0.1 s early so they are already flying when the cut comes.
To use another song, change `T0` and `BEAT` in `edit.py`.

## Render

```sh
pip install numpy pillow opencv-python-headless fonttools brotli pyoidn
python fetch_fonts.py
python render.py --audio song.mp4 --out claude-edit.mp4                          # 1080 x 1440, 60 fps
python render.py --sheet sheet.png --size 270x360 --spp 8 --frames 100:200:4      # quick contact sheet
```

`EDIT_MODEL="NAME 1.0"` puts a model name on beat 1 and in the signature. Without `pyoidn` it still renders, only
noisier: raise `--spp`. The song, the fonts and the finished video are not in the repository.
