# Renderer: Blender

For shorts that need real 3D: characters, products, rooms, physics. **Licence:** Blender is GPL; the images and videos
you render with it belong to you. Slowest of the options and the steepest to learn, but free and unlimited.

No ready plan renderer is included. Two ways to use the plan:

1. **3D scenes + edit elsewhere.** Build each plan scene as a Blender shot (camera, lights, objects), render each shot
   at 1080x1920 for exactly `(end - start) x fps` frames, then use the shots as `video` scenes in `plan.json` and render
   the final short (captions, mix, text cards) with Remotion, HyperFrames or MoviePy. This keeps captions and timing
   in one place.
2. **All in Blender.** Script it with `bpy` and run headless:
   ```bash
   blender -b -P build_short.py -- my-short/plan.json
   ```
   In the script: set `scene.render.resolution_x/y = 1080/1920`, `scene.render.fps = 30`, frame range from the plan,
   add `audio/mix.wav` as a sound strip in the Video Sequencer, output `FFMPEG` / `MPEG4` / `H264` + `AAC`.

Use EEVEE for speed; Cycles only for the shots that need it. Free 3D assets: Kenney (CC0), Poly Haven (CC0 HDRIs,
textures, models). Note every asset in `assets/CREDITS.md`.
