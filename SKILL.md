---
name: shorts-studio
description: Make a vertical short video (YouTube Shorts, TikTok, Instagram Reels) end to end with free, code-based renderers - idea, script, voice-over (free Kokoro, Piper or Edge voices, or ElevenLabs with the user's key), word timings, a shot plan with animated cartoon characters and objects (walking, pointing, lip-synced to the voice), free assets, audio mix, word-synced captions, QA and the final MP4. The short is written once as an engine-neutral plan.json and rendered with Remotion (default), HyperFrames, MoviePy + FFmpeg, Manim, Motion Canvas / Revideo or Blender. No paid AI video generator and no game engine needed. Use when the user asks to make a short, reel, TikTok, faceless video, explainer short, an AI voice-over for a short, "shorts skill", or to render a short with Remotion, MoviePy, FFmpeg, HyperFrames, Manim or Motion Canvas.
---

# Shorts Studio

Turn one idea into a finished 9:16 short, rendered on the user's own computer with free tools.

The core idea: **write the short once, render it anywhere.** Every stage writes into one project folder, and the
picture is described by `plan.json` (scenes, text, images, motion, timing). Each renderer reads the same plan, so the
user can switch engines without rewriting the video.

```
my-short/
  SCRIPT.md          idea, formula, narration, sources        (stage 2)
  audio/voice.wav    narration (recorded or free TTS)          (stage 3)
  audio/words.json   word timings                              (stage 3)
  plan.json          scenes on the timeline                    (stage 4)
  assets/stage/      character scenes drawn by render_stage.py (stage 4)
  assets/            images, clips, music, sfx + CREDITS.md    (stage 5)
  audio/mix.wav      voice + music + sfx, loudness-matched     (stage 6)
  captions.json      2-3 word caption groups                   (stage 7)
  out/short.mp4      the render                                (stage 8)
  out/PUBLISH.md     title, description, hashtags, credits     (stage 9)
```

To try a renderer before making a real short, `python3 <skill>/scripts/make_demo.py demo-short` builds a complete
demo folder from generated placeholders (no microphone, no downloads).

The scripts in `scripts/` live next to this file. Call them by path (`python3 <skill>/scripts/...`), never copy
them into the user's project.

## Stage 0: pick the renderer (once per user)

Ask which renderer they want only if they haven't said and nothing is installed yet. Otherwise use what they have.

| Renderer | Best for | Language | Free for | Reference |
|---|---|---|---|---|
| **Remotion** (default) | polished motion graphics, captions, React users | TypeScript / React | individuals, for-profit teams of up to 3 people, non-profits; bigger companies need a paid Company License | `references/engine-remotion.md` |
| **HyperFrames** | the same kind of motion graphics with plain HTML + GSAP; anyone at a bigger company | HTML / CSS / JS | everyone (Apache-2.0) | `references/engine-hyperframes.md` |
| **MoviePy + FFmpeg** | fast slideshows, stock-clip edits, no browser, Python users | Python | everyone (MIT; FFmpeg is LGPL/GPL) | `references/engine-moviepy.md` |
| **Manim** | maths, science and diagram explainers | Python | everyone (MIT) | `references/engine-manim.md` |
| **Motion Canvas / Revideo** | hand-crafted vector animation in TypeScript | TypeScript | everyone (MIT) | `references/engine-motion-canvas.md` |
| **Blender** | real 3D scenes and characters | Python (bpy) | everyone (GPL; your renders are yours) | `references/engine-blender.md` |

Rules:
- If the user (or the company they make videos for) has more than 3 people, say that Remotion needs a Company
  License for them and suggest HyperFrames or MoviePy instead. Don't decide licensing for them.
- Remotion, HyperFrames and MoviePy have ready renderers in this skill. Manim, Motion Canvas and Blender come with a
  guide for mapping `plan.json` into that tool; write the scene code there by hand.
- Check the tools once: `node -v` (Remotion 18+, HyperFrames 22.19+), `python3 --version` (3.9+), `ffmpeg -version`.
  Name what is missing and the install command; ask before installing anything on their computer.

## Stage 1: idea and formula

Read `references/formulas.md`. Offer **three** ideas, each with a different formula, one line each: the hook line, the
formula, why it could get watched to the end. Let the user pick or edit one.

## Stage 2: script (`SCRIPT.md`, from `templates/SCRIPT.md`)

- Length: say the target first (default 35-50 s). Words = seconds x pace (English narration about 2.6 words/s).
  Run `python3 <skill>/scripts/check_script.py SCRIPT.md` for the word count, time estimate and weak hook words.
- The first sentence is the hook: under 2.5 s spoken, states the surprise or the question, no greeting, no
  "in this video".
- One idea per sentence. Every sentence must be something you can **show**. Write the visual next to each line.
- End on the payoff, then stop. A loop ending (last line leads back into the first) is a bonus, not a rule.
- Facts: every factual claim gets a source link in the Sources section. Search to check claims; flag anything you
  couldn't confirm instead of keeping it.
- Show the script to the user and wait for their OK before any voice work.

## Stage 3: voice and word timings

Read `references/voice-and-timing.md`. One script covers every voice:
`python3 <skill>/scripts/voiceover.py SCRIPT.md --engine <engine> [--voice ...]` writes `audio/voice.wav` and
`audio/words.json`. Options, in this order unless the user says otherwise:
1. Their own recorded voice (best retention, no licence questions); then `word_timings.py` for word times.
2. `kokoro` (default): free, local, natural, fine for monetised videos. Audition 2-3 voices on the hook line first
   (`--line 1 --out out/try-<voice>.wav`) and let the user pick. The first run needs `--download` (~350 MB): ask first.
3. `elevenlabs` with the user's own API key in `.env`. The free plan (10,000 credits a month) is **non-commercial
   and needs a credit to ElevenLabs**: tell the user before using it for a channel they monetise.
4. `piper` (check the voice's licence) or `edge` (free but unofficial; not for monetised videos).

Write numbers as words in the narration ("eighteen thirty-one"), because voices misread digits.
For exact word times on Kokoro/Piper/own voice, run
`python3 <skill>/scripts/word_timings.py audio/voice.wav --script SCRIPT.md --out audio/words.json` (faster-whisper).

## Stage 4: shot plan (`plan.json`)

Read `references/plan-format.md` for the schema, and copy `templates/plan.example.json` as a start.
- One scene per sentence or half sentence. Change the picture every 1.5-3.5 s; never hold one still for more than 4 s.
- Scene `start`/`end` snap to word timings: a scene starts on the first word it illustrates.
- Use the layouts the renderers know: `stage`, `title`, `image`, `video`, `stat`, `list`, `quote`.
- **Default to `stage` scenes** (cartoon characters and moving objects, `references/characters-and-stage.md`) for
  anything that happens to someone or something. A short made only of text cards feels like a slideshow; keep
  `title`/`stat`/`list`/`quote` for the odd beat, at most one in three scenes.
- Most shorts have a narrator character with `"talk": true` (lip-synced to the voice) and one or two recurring
  characters with fixed colours.
- Keep all text and faces inside the safe zone (`references/safe-zone-and-captions.md`).
- Draw the stage scenes: `python3 <skill>/scripts/render_stage.py plan.json` (use `--frame <id> <seconds>` to look
  at single frames while designing, then draw all). Look at a frame from every scene before going on.
- Validate: `python3 <skill>/scripts/check_plan.py plan.json`. Fix every ERROR; read every WARN.

## Stage 5: assets

Read `references/free-assets.md`. Every image, clip, music track and sound effect gets a line in
`assets/CREDITS.md`: file, source page, author, licence. No line, no use. Never use clips from other creators'
videos, film/TV, or games the user doesn't have rights to.

If the user has no assets, `stage` scenes need none: the characters, sets and props are drawn by code. Free CC0
character and object packs can be added as `image` props.

## Stage 6: audio mix

`python3 <skill>/scripts/mix_audio.py plan.json` writes `audio/mix.wav`: the voice untouched, music ducked under the
voice, sound effects placed on their scene times, the whole mix normalised to about -14 LUFS. Every renderer uses
`audio/mix.wav`, so the mix is identical across engines.

## Stage 7: captions

`python3 <skill>/scripts/make_captions.py audio/words.json --out captions.json`. It groups 1-3 words, never ends a
group on a glue word ("the", "of", "a"...), never crosses a sentence end, and never splits a pause.
Captions are burned in by default. If the user edits elsewhere (CapCut, Premiere, After Effects), offer a separate
transparent caption clip instead (Remotion: `CaptionsOnly` composition; others: see the engine reference).

## Stage 8: render, then QA

1. Draft first: the renderer's draft mode (first 6 s, or half resolution). Look at frames before the full render.
   - Remotion: `node render.mjs <short-folder> --draft` from the shared renderer folder (`references/engine-remotion.md`)
   - HyperFrames: `python3 <skill>/scripts/plan_to_hyperframes.py plan.json`, then `npx hyperframes render -q draft --end 6`
   - MoviePy: `python3 <skill>/scripts/render_moviepy.py plan.json --draft`
2. Full render to `out/short.mp4` (1080x1920, 30 fps, H.264, AAC).
3. Run `python3 <skill>/scripts/qa_video.py out/short.mp4 --plan plan.json`. It checks size, fps, duration, audio
   loudness and the first frame, and writes a contact sheet (`out/contact.jpg`) to look at.
4. Go through `references/qa-checklist.md`. Fix and re-render until every item passes. Report what you checked.

## Stage 9: deliver

Write `out/PUBLISH.md`: 3 title options (under 60 characters, the hook in other words), a 1-2 line description,
3-5 hashtags, and the credits copied from `assets/CREDITS.md`. Uploading is the user's step: never post for them.

## Rules for every short

- The idea, script and voice are the user's own. Other shorts can inspire a format, never be copied.
- Only assets with a licence that allows this use, all listed in `assets/CREDITS.md`.
- Nothing important in the safe-zone margins; captions never cover a face or the key object.
- Sound-off test: the short still makes sense muted (captions + picture).
- Don't claim a fact the sources don't support.
- Keep secrets (TTS API keys, if any) in `.env`, never in the plan or the repo.
