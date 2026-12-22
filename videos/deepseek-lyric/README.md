# They call me DEEPSEEK

A 20.5 s lyric video (1058x1382, 30 fps) drawn in code: the DeepSeek whale as a hand-drawn character with 13 facial expressions, and lyrics that swap font every 5 frames. No footage and no image assets. The song is not in this repository.

```bash
node fetch-fonts.mjs                                   # once: builds fonts.css from Google Fonts
node render.mjs out.mp4 --song song.mp4                # full render, audio stream copied untouched
node render.mjs sheet.png --frames 1-615/20 --cols 8   # contact sheet for checking
```

Open `index.html?audio=song.mp4` for a live preview (space pauses, arrows step one frame).

| File | What it holds |
|---|---|
| `scene.js` | The choreography, verse by verse. `seek(t)` draws any frame from its time alone. |
| `whale.js` | The logo outline as a bendable character: tail, fin, squash, faces, sweatband, water spout. |
| `type.js` | Word timings, slots and font sequences. |
| `vox.js` | Vocal loudness per frame (one digit each), which drives the mouth. |
| `render.mjs` | Headless Chromium to ffmpeg. |

DeepSeek and its logo belong to their owner. This is a fan-made piece with no affiliation.
