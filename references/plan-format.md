# plan.json format (version 1)

`plan.json` is the single description of the picture. All paths are relative to the folder that holds `plan.json`.
Times are in **seconds** (floats); renderers convert to frames with `format.fps`.

## Top level

| Key | Required | Meaning |
|---|---|---|
| `version` | yes | `1` |
| `title` | yes | working title (also used for file names) |
| `format` | yes | `{ "width": 1080, "height": 1920, "fps": 30 }`. Keep 1080x1920 unless the user asks. |
| `audio.voice` | yes | narration file (wav or mp3) |
| `audio.mix` | yes | where `mix_audio.py` writes the final mix; renderers play this file |
| `audio.music` | no | `{ "file", "gainDb" (default -20), "duck" (default true) }` |
| `captions` | no | `{ "file": "captions.json", "burnIn": true, "uppercase": true }` |
| `style` | no | `background`, `text`, `accent` (CSS colours), `font` (family name for browser engines), `fontFile` (a .ttf for MoviePy) |
| `scenes` | yes | list of scenes, in order, back to back |

## Scenes

Every scene has `id`, `start`, `end`, `layout`, and optional `motion` and `sfx`.

| Layout | Extra keys | Draws |
|---|---|---|
| `title` | `text` | big centred words on the background colour |
| `image` | `src`, optional `text` | full-frame image (cover crop), optional lower text panel |
| `video` | `src`, optional `trimStart`, `text` | full-frame muted clip (cover crop), starting `trimStart` s into the file |
| `stat` | `value`, `label` | one huge number or word in the accent colour, label under it |
| `list` | `heading`, `items` (2-4 short strings) | heading, then items appearing one by one |
| `quote` | `text`, optional `by` | quote in large italics with an accent bar |
| `stage` | `set`, `props` and/or `actors`, optional `camera`, `text`, `clip` | cartoon characters and moving objects, drawn by `render_stage.py` into `assets/stage/<id>.mp4` (or `clip`); see `characters-and-stage.md` |

`motion` (optional, default `none`, ignored on `stage`, which has its own camera): `none`, `zoom-in`, `zoom-out`, `pan-left`, `pan-right`. On `image`/`video` it moves
the picture; on text layouts it moves the whole card gently.

`sfx` (optional): list of `{ "file", "at" (seconds from the scene start), "gainDb" (default -6) }`.

## Rules the checker enforces (`scripts/check_plan.py`)

- Scenes are back to back: each `start` equals the previous `end` (gaps or overlaps are errors).
- The first scene starts at 0. The last scene ends no earlier than the voice length, and at most 1.5 s after it.
- No scene shorter than 0.8 s; a warning above 4 s.
- Every file it names exists.
- Text length: `title` up to 8 words, `list` items up to 4 words, `quote` up to 14 words (warnings).
- `stat.value` up to 6 characters.

## Captions file (`captions.json`, written by `make_captions.py`)

```json
{ "groups": [ { "text": "SOLDIERS BROKE", "start": 0.00, "end": 0.71 } ] }
```

## Word timings file (`audio/words.json`, written by `word_timings.py`)

```json
{ "words": [ { "word": "Soldiers", "start": 0.00, "end": 0.42 } ], "duration": 16.0 }
```

## Adding a layout

Add it to `LAYOUTS` in `scripts/check_plan.py`, then to every renderer you use (`templates/remotion/src/Scene.tsx`,
`scripts/render_moviepy.py`, `scripts/plan_to_hyperframes.py`). A renderer that meets an unknown layout draws it as a
`title` card with the scene id, so nothing silently disappears.
