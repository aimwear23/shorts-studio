# Renderer: Remotion (default)

React components rendered frame by frame in headless Chrome, encoded with FFmpeg. Best motion graphics of the
ready renderers here, and the easiest to extend if the user knows React.

**Licence:** free for individuals, for-profit organisations with up to 3 employees, non-profits, and for evaluation.
Any other company needs a paid Remotion Company License (see remotion.dev/license). If that applies, tell the user and
offer HyperFrames or MoviePy, which are free for everyone.

## Install once (shared by every short)

```bash
cp -r <skill>/templates/remotion ~/shorts-remotion     # any folder outside the short folders
cd ~/shorts-remotion && npm install                     # Node 18+; first render downloads a headless Chrome
```

The renderer reads a short folder through `--public-dir`, so it never needs copying again. `render.mjs` passes it.

## Use

```bash
cd ~/shorts-remotion
node render.mjs /path/to/my-short --draft      # first 6 s at half size -> my-short/out/draft.mp4
node render.mjs /path/to/my-short              # full render -> my-short/out/short.mp4 (CRF 18)
node render.mjs /path/to/my-short --studio     # live preview in the browser, scrub the timeline
node render.mjs /path/to/my-short --captions   # transparent captions only -> out/captions.mov
```
Extra Remotion CLI flags pass through, e.g. `--concurrency=4`, `--gl=angle`, `--browser-executable=/path/to/chrome`.

Before rendering: `audio/mix.wav` and `captions.json` must exist (stages 6 and 7).

## How it maps the plan

| File | Job |
|---|---|
| `src/Root.tsx` | `calculateMetadata` fetches `plan.json` + `captions.json`; sets size, fps and length from the plan |
| `src/Short.tsx` | one `<Sequence>` per scene, captions on top, `audio/mix.wav` underneath |
| `src/Scene.tsx` | the six layouts and the five motions |
| `src/Captions.tsx` | caption pop and style; `CaptionsOnly` composition for the transparent clip |
| `src/theme.ts` | safe zone, caption height, colours and font stack from `plan.style` |
| `src/font.ts` | loads `style.fontFile` before frames are captured |

To add a layout: a new branch in `Scene.tsx` (and in `check_plan.py`'s `LAYOUTS`). Useful extra packages when the user
wants more: `@remotion/transitions` (cuts and wipes between scenes), `@remotion/three` (3D with three.js),
`@remotion/lottie`, `@remotion/google-fonts`. Pin them to the same version as `remotion`.

## Troubleshooting

- **Browser download fails:** pass a local Chrome/Chromium with `--browser-executable`.
- **Linux:** the downloaded Chrome needs some system libraries (Remotion docs: "Linux dependencies").
- **Black or blank frames in WebGL/3D:** try `--gl=angle` (GPU) or `--gl=swangle` (no GPU, slow).
- **Fonts look wrong:** check `style.fontFile` exists inside the short folder (absolute system paths aren't served).
- **Slow renders:** lower `--concurrency` if memory runs out, raise it on big CPUs; draft with `--scale=0.5`.
