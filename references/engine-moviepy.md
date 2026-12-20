# Renderer: MoviePy + FFmpeg

Pure Python, no browser: images, clips and text are composited by MoviePy 2 and encoded by FFmpeg. Good on low-end
machines and for stock-clip edits; simpler motion than the browser renderers.

**Licence:** MoviePy is MIT. FFmpeg is LGPL/GPL depending on the build; using it to encode your video doesn't put
your video under that licence.

## Install

```bash
pip install "moviepy>=2.1"           # pulls Pillow, numpy, imageio-ffmpeg
ffmpeg -version                      # the mix and QA scripts also call ffmpeg/ffprobe directly
```

## Use

```bash
python3 <skill>/scripts/render_moviepy.py my-short/plan.json --draft     # first 6 s, fast -> out/draft.mp4
python3 <skill>/scripts/render_moviepy.py my-short/plan.json             # full -> out/short.mp4
python3 <skill>/scripts/render_moviepy.py my-short/plan.json --start 8 --end 13 --out my-short/out/part.mp4
```
Expect roughly 1-5 frames per second on a laptop CPU (a 40 s short can take 5-15 minutes). Draft before every full render.

## How it maps the plan

- Text is wrapped on word boundaries with the font's real widths (Pillow), then drawn as MoviePy `TextClip`s.
- `image`/`video` fill the frame (cover crop at 1.12x) and move with the scene's motion.
- Captions pop over 5 frames like the other renderers.
- Fonts: `style.fontFile` (.ttf/.otf). Without it the script looks for a system bold font (DejaVu, Arial).

## Pure FFmpeg (no Python at all)

For the simplest slideshow (one image per scene, Ken Burns, burned-in captions) FFmpeg alone is enough: `zoompan` per
image, `concat`, then `subtitles` with an ASS file. Write that filter graph only if the user asks; MoviePy covers the
same ground more readably.
