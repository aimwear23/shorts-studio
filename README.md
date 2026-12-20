# Shorts Studio

An agent skill for Claude Code (and other agents that read `SKILL.md`) that makes vertical short videos for
YouTube Shorts, TikTok and Instagram Reels, from idea to finished MP4, with **free renderers that run on your own
computer**. No paid AI video generator, no game engine, no subscription.

You describe the short once as a `plan.json`: scenes with cartoon characters that walk, point, wave and lip-sync to
the voice, moving objects (bridges that swing, rivers, signs, splashes), camera moves, text and timing. Then you pick a
renderer, and you can switch later without rewriting the video.

<p align="center"><img src="docs/demo.gif" width="270" alt="Demo short: a cartoon narrator tells how soldiers marching in step broke a bridge"></p>
<p align="center"><i>The demo short, made entirely by this skill with free tools: code-drawn characters, a Kokoro voice, captions.</i></p>

## Install

```bash
npx skills add aimwear23/shorts-studio
```

Or copy this folder into `~/.claude/skills/shorts-studio/`.

Then ask your agent, for example: *"Use the shorts studio skill to make a 40 second short about why bridges ban
marching in step."*

## What it does

1. **Idea**: three ideas from proven short formulas (odd fact, what-if, how it was invented, myth vs fact, countdown...).
2. **Script**: hook in the first 2.5 s, one picture per sentence, sources for every fact (`check_script.py`).
3. **Voice**: your own recording, free local voices (Kokoro, Piper), Microsoft Edge voices, or ElevenLabs with your
   own key (`voiceover.py`), with word timings for captions and lip-sync.
4. **Word timings**: faster-whisper, locally (`word_timings.py`).
5. **Shot plan**: `plan.json`, checked by `check_plan.py`. The main layout is `stage`: a cartoon set with characters
   (12 actions, moods, groups that march in or out of step, lip-sync), 19 animated props and a camera, drawn by
   `render_stage.py`. Text layouts (title, stat, list, quote) and your own images and clips mix in.
6. **Assets**: free sources with a credits file for every image, clip, sound and font.
7. **Audio mix**: voice, ducked music and sound effects, normalised to about -14 LUFS (`mix_audio.py`).
8. **Captions**: 1-3 word, word-synced, inside the Shorts safe zone (`make_captions.py`), burned in or as a separate
   transparent clip.
9. **Render + QA**: draft, full render, then size/fps/loudness checks and a contact sheet (`qa_video.py`).

## Renderers

| Renderer | Ready in this skill | Licence | Free for |
|---|---|---|---|
| [Remotion](https://www.remotion.dev) (default) | yes: `templates/remotion` | Remotion License | individuals, companies of up to 3 people, non-profits; larger companies need a paid Company License |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | yes: `plan_to_hyperframes.py` | Apache-2.0 | everyone |
| [MoviePy](https://github.com/Zulko/moviepy) + [FFmpeg](https://ffmpeg.org) | yes: `render_moviepy.py` | MIT (FFmpeg LGPL/GPL) | everyone |
| [Manim Community](https://www.manim.community) | guide | MIT | everyone |
| [Motion Canvas](https://motioncanvas.io) / [Revideo](https://github.com/redotvideo/revideo) | guide | MIT | everyone |
| [Blender](https://www.blender.org) | guide | GPL (your renders are yours) | everyone |

Licences were checked in December 2026. Check the current terms yourself before using a renderer commercially,
especially Remotion if you make videos for a company.

**Which one?** Remotion if you're on your own or in a tiny team and like React. HyperFrames for the same kind of
motion graphics in plain HTML, with no licence limits. MoviePy for quick slideshows and stock-clip edits on a modest
computer with no browser. Manim for maths and science explainers. Blender for real 3D.

## Voices

| Voice | Cost | Monetised videos |
|---|---|---|
| Your own recording | free | yes |
| [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (default, runs locally) | free | yes (Apache-2.0 model) |
| [Piper](https://github.com/OHF-Voice/piper1-gpl) (runs locally) | free | depends on the voice's licence |
| Microsoft Edge voices via [edge-tts](https://github.com/rany2/edge-tts) | free, online, unofficial | not recommended |
| [ElevenLabs](https://elevenlabs.io) with your own API key | free plan: 10,000 credits a month | free plan is non-commercial and needs a credit; paid plans include a commercial licence |

Checked December 2026. Write numbers as words in your script ("eighteen thirty-one"): synthetic voices misread digits.

## Requirements

- Python 3.9+ with `pip install pillow numpy`, and FFmpeg (every renderer uses the helper scripts and FFmpeg)
- Remotion: Node 18+ (it downloads its own headless Chrome on the first render)
- HyperFrames: Node 22.19+
- MoviePy: `pip install "moviepy>=2.1"`
- Voice: `pip install kokoro-onnx soundfile` (free local voice; ~350 MB model on first run). Optional: `piper-tts`,
  `edge-tts`, an ElevenLabs API key, `faster-whisper` (exact word timings)

## Try it without making a short

```bash
python3 scripts/make_demo.py demo-short --voice=kokoro:af_heart   # a character short with a free Kokoro voice
# (leave out --voice for a beeping placeholder voice and no downloads)
python3 scripts/render_stage.py demo-short/plan.json
python3 scripts/check_plan.py demo-short/plan.json
python3 scripts/mix_audio.py demo-short/plan.json
python3 scripts/make_captions.py demo-short/audio/words.json --out demo-short/captions.json
python3 scripts/render_moviepy.py demo-short/plan.json --draft    # or a Remotion / HyperFrames render
python3 scripts/qa_video.py demo-short/out/draft.mp4
```

## Layout

```
SKILL.md                      the workflow the agent follows
references/                   formulas, voice, plan format, characters and stage, safe zone, free assets, QA,
                              one guide per renderer
templates/SCRIPT.md           script template
templates/plan.example.json   plan example
templates/remotion/           the Remotion renderer (install once, render any short folder)
scripts/                      check_script, voiceover, word_timings, render_stage, check_plan, mix_audio,
                              make_captions, render_moviepy, plan_to_hyperframes, qa_video, make_demo
```

## Rules the skill follows

- Your idea, your script, your voice. Other shorts can inspire a format, never be copied.
- Only assets whose licence allows the use, each listed in `assets/CREDITS.md`.
- Facts in the narration need a source.
- Text and faces stay inside the Shorts safe zone.
- The agent never uploads or posts for you.

## Credits

Inspired by the idea behind [claude-shorts-skills](https://github.com/fahniazz/claude-shorts-skills) (code-rendered
shorts made with Claude). Shorts Studio is written from scratch with its own plan format, renderers and scripts.

## License

[MIT](LICENSE)
