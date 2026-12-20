# Renderer: HyperFrames

HeyGen's open-source HTML-to-video framework: a composition is an HTML page with timed elements and a paused GSAP
timeline; the CLI seeks it frame by frame in headless Chrome and encodes with FFmpeg.

**Licence:** Apache-2.0, free for everyone including companies of any size. GSAP (loaded from a CDN) is free for
commercial use under its own no-charge licence. The CLI collects pseudonymous usage data; turn it off with
`npx hyperframes telemetry disable` if the user prefers.

**Needs:** Node 22.19+, FFmpeg.

## Use

```bash
python3 <skill>/scripts/plan_to_hyperframes.py my-short/plan.json   # -> my-short/hyperframes/index.html + media/
cd my-short/hyperframes
npx hyperframes lint                                 # 0 errors needed; "sub-composition" warnings are style advice
npx hyperframes snapshot --at 1,4,8                  # PNG frames to look at
npx hyperframes preview                              # live studio in the browser
npx hyperframes render -q draft --end 6 -o ../out/draft.mp4
npx hyperframes render -o ../out/short.mp4           # final (quality "looks" = CRF 16)
```

Re-run the generator after every plan change; it overwrites `index.html`. For hand-made effects, either edit the
generated file and stop re-generating, or keep custom code in a separate composition mounted with
`data-composition-src` (see `npx hyperframes docs compositions`).

## How it maps the plan

- Each scene becomes a `.clip` element with `data-start`/`data-duration`; video scenes become a timed `<video>` with
  `data-media-start` for `trimStart`.
- Motions and entrances are GSAP tweens on one timeline registered as `window.__timelines["main"]`.
- Captions are timed `.cap` elements with a 5-frame scale pop; `audio/mix.wav` is one timed `<audio>`.
- Every media file is copied into `hyperframes/media/` so the folder renders on its own.

HyperFrames also ships its own agent skills (`npx skills add heygen-com/hyperframes`) and a block registry; they
are optional and not needed for this pipeline.
