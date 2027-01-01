# Setup, models and problems

## What gets installed
```
python3 -m venv .sound-generator
.sound-generator/bin/pip install numpy scipy matplotlib "ai-edge-litert>=2.2.0" sentencepiece onnxruntime
```
On Windows the folder is `.sound-generator\Scripts` instead of `.sound-generator/bin`. No PyTorch, no graphics card, no account. ffmpeg is needed for MP3 and OGG and to read audio files; without it you still get WAV.

## What gets downloaded
Only what a request needs, once, into `~/.cache/sound-generator` (or the folder in `SOUND_GENERATOR_CACHE`). Every file is pinned to one version and checked byte for byte. An interrupted download carries on where it stopped.

| For | Download | Extra disk | Memory |
|---|---|---|---|
| The large model: effects and music | 2.8 GB | 2 GB | about 5 GB |
| The small model, effects | 1.2 GB | 0.6 GB | about 2.6 GB |
| The small model, music | 0.5 GB more | 0.5 GB | about 2.6 GB |
| The ears | 0.2 GB | | 0.5 GB |

`--model auto` is the default: the large one where there is room for it, the small one otherwise. The large one follows descriptions better and is about four times slower: 3 seconds per take on four ordinary cores, against 0.7. The small one is fine for hits, glass, steps, animals and engines, and weak with big water splashes, interface sounds and magic. `sfx setup` downloads everything beforehand.

## When something fails
- **"not reachable" or "the download was refused"**: the network blocks Hugging Face. In a Claude cloud session the environment's network settings must allow `huggingface.co`, `us.aws.cdn.hf.co`, `us.gcp.cdn.hf.co` and `cas-bridge.xethub.hf.co`. Tell the user which hosts and why (to download the open model), and let them decide. Ordinary chats with code execution normally reach package managers only: on Team and Enterprise plans an owner can add these domains in Organization settings > Capabilities; otherwise, use this skill from Claude Code, on a computer or in the cloud.
- **"limiting anonymous downloads"**: too many downloads from the same network. Wait, or set `HF_TOKEN` to a free read token.
- **Not enough disk or memory**: `--model small`, or point `SOUND_GENERATOR_CACHE` to a bigger disk.
- **No way to get the model**: the exact tools (`sfx list`, `make`, `tune`) need only numpy and scipy. They sound clearly more synthetic. Say that to the user before using them in place of the real thing.

## The pieces
- **Voice**: [Stable Audio 3](https://huggingface.co/stabilityai/stable-audio-3-optimized) by Stability AI, trained on 1,278,902 recordings (806,284 licensed from AudioSparx, 472,618 from Freesound under Creative Commons). It turns noise into sound in 8 steps, guided by the description.
- **Ears**: CLAP by LAION (does it sound like the words?) and a small judge that imitates Meta's Audiobox Aesthetics, which learned from human listeners (does it sound like a good recording?).
- **Everything around them**: cutting single hits out of a take, loops on the bar, loudness, export: plain Python in `engine/`.

## Rights
The sounds and music are the user's, also to sell, while they earn under a million US dollars a year. Commercial use asks for a free registration at https://stability.ai/community-license. Nobody may use the results to train a foundational generative model. A game shop that asks whether AI made part of the content (Steam does) should be told yes. Full texts in `licenses/` and `NOTICE`.
