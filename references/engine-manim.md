# Renderer: Manim (Community Edition)

The maths-animation engine. Best for explainers with equations, graphs, geometry and diagrams that build step by
step. **Licence:** MIT. **Install:** `pip install manim` (see the Manim docs for the system packages it needs).

There is no ready plan renderer for Manim in this skill: Manim's strength is hand-written animation. Use the plan as
the timing sheet.

## Map the plan to a Manim scene

1. One `Scene` class for the whole short. Set the frame vertical:
   ```python
   from manim import *
   config.pixel_width, config.pixel_height, config.frame_rate = 1080, 1920, 30
   config.frame_height = 16; config.frame_width = 9
   ```
2. For each scene in `plan.json`, play animations whose run times add up exactly to `end - start`
   (`self.play(..., run_time=x)` then `self.wait(rest)`). Keep a running clock and assert it matches the plan.
3. Keep text inside the safe zone: in a 9 x 16 frame that is roughly x -3.96..3.24, y -4.48..6.4 (from the
   centre).
4. Render silent: `manim -qh scene.py Short` (or `-ql` for drafts).
5. Add the mix and (optional) captions in one pass:
   ```bash
   ffmpeg -i media/videos/scene/1920p30/Short.mp4 -i audio/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -shortest out/short.mp4
   ```
   For burned-in captions, render the plan's captions in Manim (`Text` at y = -2.9) or overlay the Remotion
   `CaptionsOnly` clip.
