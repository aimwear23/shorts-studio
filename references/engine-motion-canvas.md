# Renderer: Motion Canvas / Revideo

Both are TypeScript libraries where an animation is a generator function (`yield* ...`), drawn on a canvas.
Great for precise vector animation, code walkthroughs and diagrams.

| | Motion Canvas | Revideo |
|---|---|---|
| Licence | MIT | MIT |
| Rendering | from its browser editor (image sequence, or video with the FFmpeg exporter) | headless `renderVideo()` from Node, also on servers |
| Status | community-maintained | fork of Motion Canvas; its team now works mostly on a hosted product, so the open-source repo moves slowly |

No ready plan renderer is included. Use the plan as the timing sheet:

1. Project size 1080x1920, 30 fps.
2. One scene per plan scene, or one long scene with a clock: every `yield*` block for a plan scene must last exactly
   `end - start` (`yield* waitFor(rest)` to pad).
3. Add `audio/mix.wav` as the project audio, so timing can be checked by ear in the editor.
4. Keep text inside the safe zone (`references/safe-zone-and-captions.md`).
5. Captions: draw the groups from `captions.json` with the same style (heavy white text, black outline, 68 % height).
6. Export, then run `scripts/qa_video.py`.

Pick Revideo over Motion Canvas when the render must run without a person clicking Render in the editor.
