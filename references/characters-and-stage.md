# Characters and objects (`stage` scenes)

A `stage` scene is a small cartoon set: a background, props that move, characters that walk, point, wave and
lip-sync to the voice, and a camera that zooms, pans and shakes. `scripts/render_stage.py` draws each stage scene
into `assets/stage/<scene-id>.mp4` with Pillow + FFmpeg (free, MIT/HPND/LGPL, no GPU, no browser). Every renderer
then plays that clip like a video and adds captions, text labels and the audio on top, so stage scenes work the same
in Remotion, HyperFrames and MoviePy and can be mixed with the other layouts.

```bash
python3 scripts/render_stage.py plan.json --frame s3 1.2   # one PNG to look at while designing
python3 scripts/render_stage.py plan.json --only s3        # one scene
python3 scripts/render_stage.py plan.json                  # every stage scene (about 5-10 frames per second)
```

Re-draw a scene after changing it or after changing the voice (the lip-sync reads `audio/voice.wav`).

## Coordinates

Frame pixels, 1080 x 1920, origin top left. A character's and a prop's `x, y` is the point **on the ground under
it** (feet, base of a tree, deck of a bridge). Things further back: higher `y` up the frame, smaller `scale`.

Composition that works with the captions and the safe zone:
- main character: `scale` 1, feet at `y` 1540-1580, `x` 250-800 → face around y 1120, captions land on the chest;
- background action (a bridge, a crowd): deck or ground at `y` 950-1100, `scale` 0.4-0.6 for people;
- keep faces between x 65 and 929, and nothing important above y 192.

## Scene keys

```json
{
  "id": "s1", "start": 0, "end": 2.9, "layout": "stage",
  "set": { "name": "day", "ground": 1450 },
  "camera": { "zoom": [1.0, 1.08], "x": [540, 560], "y": [960, 990], "shake": [{ "at": 1.1, "dur": 0.8, "amp": 16 }] },
  "props": [ { "type": "bridge", "x": 540, "y": 1040, "scale": 0.95, "anim": { "type": "grow-swing", "at": 0.5 } } ],
  "actors": [ { "id": "guide", "look": { "shirt": "#2563EB", "hairStyle": "bun" }, "x": 780, "y": 1560,
                "facing": "left", "talk": true, "do": [ { "at": 0, "act": "talk" }, { "at": 1.3, "act": "point", "dir": "up" } ] } ],
  "text": "optional label drawn by the final renderer"
}
```

- `set`: `day`, `sunset`, `night` (stars), `room` (wall + floor), `space`, `plain` (style background). Options:
  `ground` (y of the horizon/floor), `groundColor`, `skyTop`, `skyBottom`, `wall`, `floor`.
- `camera`: each of `zoom`, `x`, `y` is a number or `[from, to]` eased over the scene; `x, y` is the point the camera
  centres on. `shake`: list of `{at, dur, amp}`.
- Draw order: by `z` (default 0), then by `y` (further back first).

## Actors

| Key | Meaning |
|---|---|
| `look` | `skin`, `hair`, `hairStyle` (`short`, `long`, `bun`, `curly`, `spiky`, `none`), `shirt`, `pants`, `shoes`, `hat` (`shako`, `cap`), `hatColor` |
| `x`, `y`, `scale`, `facing` | position (feet), size, `left` or `right` |
| `talk` | `true`: the mouth opens with the loudness of `audio/voice.wav` (the narrator) |
| `mood` | `happy` (default), `sad`, `surprised`, `angry` |
| `repeat`, `spacing`, `stagger` | draw a group: `repeat` copies `spacing` px apart; `stagger` 0 = everyone in step, 0.3-0.5 = out of step |
| `do` | timeline of steps, each `{ "at": seconds, "act": ..., options }`; an act lasts until the next step |

Acts: `idle`, `talk` (gesturing), `wave`, `point` (`dir`: `up`, `down`, or straight ahead), `walk` (`to`: x,
`dur`: seconds, `then`: act when arrived), `march` (in place), `jump`, `cheer`, `shrug`, `think`, `scared`, `sit`.
Step options: `mood`, `facing`, `y` (move to a new ground line), `fall: true` (drops out of frame).

Characters always breathe, blink and bob, so nobody is ever frozen. Give every main character its own colours and
keep them the same across scenes so viewers recognise them.

## Props

`bridge` (suspension bridge; `width`, `sag`), `water` (animated waves; `width`, `depth`), `ground` (a strip of near
ground drawn in front, e.g. a riverbank that hides things falling into the water; `depth`), `tree`, `bush`, `house`
(`color`, `roof`), `sun`, `moon`, `cloud`, `hill` (`width`), `sign` (`text`, `size`, `textColor`), `arrow` (`angle`),
`bolt`, `box`, `star`, `coin`, `flag`, `splash` (droplets burst at `at`), and `image` (`src`: any PNG with
transparency, e.g. from a free asset pack). Every prop takes `x`, `y`, `scale`, `angle`, `color`, `flip`, `z`.

`anim` (one, or a list): `swing` (`amp` degrees), `grow-swing` (swing that builds up, `amp`, `max`), `bob`, `sway`,
`drift` (moves sideways), `spin`, `shake` (`at`, `dur`, `amp`), `pop` (scales in at `at`), `drop` (falls in from
above at `at`), `fall` (falls away at `at`), `slide` (`dx`, `dy`, `dur`, `at`). All accept `speed`.

Unknown prop types draw as a red placeholder box with their name, so a typo is visible instead of silently missing.

## Free ways to go further

| Want | Free option | Licence (check each item) |
|---|---|---|
| hand-drawn people as still poses | [Open Peeps](https://www.openpeeps.com) PNG/SVG → `image` props with `pop`, `bob`, `slide` | CC0 |
| game-style 2D characters and objects | [Kenney](https://kenney.nl/assets) packs → `image` props | CC0 |
| animated vector clips | Lottie files (e.g. LottieFiles free animations) with `@remotion/lottie` in Remotion, or HyperFrames' Lottie support | per animation, read it |
| real 3D characters | rigged models from Quaternius or Kenney packs, animations from Mixamo (free with an Adobe account), rendered with `@remotion/three` in Remotion or in Blender (`engine-blender.md`) | Quaternius/Kenney packs say CC0 on their pages; Mixamo has its own terms |
| a specific look from an image generator | generate consistent poses of one original character and use them as `image` props | follow the generator's terms |

Characters must be the user's own designs or from free libraries whose licence allows the use. Never draw existing
cartoon, game, film or brand characters, even "inspired by" versions that are clearly recognisable.
