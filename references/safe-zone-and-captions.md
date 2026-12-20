# Safe zone and captions

## Safe zone (1080x1920)

Each app draws buttons, the channel name, the description and a progress bar over the video. The renderers keep text
and the key subject inside this conservative box:

| Edge | Keep clear | Pixels at 1080x1920 | What sits there |
|---|---|---|---|
| top | 10 % | 192 px | search / camera / "Shorts" label |
| bottom | 22 % | 422 px | channel name, description, music line, progress bar |
| left | 6 % | 65 px | rounded corners, swipe area |
| right | 14 % | 151 px | like, comment, share, remix buttons |

So the usable box is x 65-929, y 192-1498. Backgrounds and full-frame images can fill the whole frame; only text,
faces and the object the narration talks about must stay inside the box. The value lives in `SAFE` in each renderer
(`templates/remotion/src/theme.ts`, `scripts/render_moviepy.py`, `scripts/plan_to_hyperframes.py`); change all three
together.

## Captions

Made once by `make_captions.py` into `captions.json`, drawn by every renderer the same way:

- 1-3 words per caption, uppercase, heavy sans-serif, white with a thick black outline and a hard shadow (readable on
  any background without a box).
- Centre of the caption at **68 %** of the frame height: under faces, above the app's bottom text.
- Each caption appears with a 5-frame pop (0.85 -> 1.06 -> 1) on its first word and holds until the next one.
- Never ends on a glue word, never crosses a sentence end or a comma, never bridges a pause in the voice.

Tuning (`make_captions.py`): `--max-words 2` for a faster feel, `--no-upper` for sentence case, `--strip-punct` to
drop trailing punctuation.

### Separate caption clip

If the user finishes the edit in CapCut, Premiere, DaVinci Resolve or After Effects, don't burn captions in:
- set `"burnIn": false` in `plan.json` and render the film;
- Remotion: `node render.mjs <short> --captions` writes `out/captions.mov` (ProRes 4444 with alpha);
- HyperFrames: render the caption layer alone with `--format mov` (ProRes 4444 keeps alpha) from a copy of
  `index.html` that only has the `.cap` elements;
- MoviePy: no alpha export in this skill; offer a green (#00FF00) background version instead.
