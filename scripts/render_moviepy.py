#!/usr/bin/env python3
"""Render plan.json to an MP4 with MoviePy 2.x + FFmpeg (no browser needed).

  pip install "moviepy>=2.1"
  python3 render_moviepy.py plan.json                 # -> out/short.mp4
  python3 render_moviepy.py plan.json --draft         # first 6 s, fast preset -> out/draft.mp4
  python3 render_moviepy.py plan.json --start 4 --end 9 --out out/part.mp4

Run mix_audio.py and make_captions.py first. Fonts: style.fontFile (a .ttf/.otf), else a common system bold font.
"""
import argparse
import json
import os
import sys

try:
    from moviepy import (AudioFileClip, ColorClip, CompositeVideoClip, ImageClip, TextClip, VideoFileClip)
except ImportError:
    AudioFileClip = None  # reported in main(), so --help still works

# safe area for text, as fractions of the frame (Shorts/Reels/TikTok buttons and labels sit outside it)
SAFE = {"top": 0.10, "bottom": 0.22, "left": 0.06, "right": 0.14}
CAPTION_Y = 0.68
FALLBACK_FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Renderer:
    def __init__(self, plan, root):
        self.plan, self.root = plan, root
        f = plan["format"]
        self.W, self.H, self.fps = f["width"], f["height"], f["fps"]
        st = plan.get("style", {})
        self.bg = hex_rgb(st.get("background", "#11151C"))
        self.fg = st.get("text", "#FFFFFF")
        self.accent = st.get("accent", "#FFD23F")
        font = st.get("fontFile")
        font = os.path.join(root, font) if font and not os.path.isabs(font) else font
        self.font = font if font and os.path.exists(font) else next((x for x in FALLBACK_FONTS if os.path.exists(x)), None)
        if not self.font:
            sys.exit("no font found: set style.fontFile in plan.json to a .ttf file")
        self.box_x = int(self.W * SAFE["left"])
        self.box_w = int(self.W * (1 - SAFE["left"] - SAFE["right"]))
        self.box_cx = self.box_x + self.box_w // 2

    def p(self, rel):
        return rel if os.path.isabs(rel) else os.path.join(self.root, rel)

    def wrap(self, s, size, width):
        """break text into lines on word boundaries so each line fits width pixels."""
        from PIL import ImageFont
        f = ImageFont.truetype(self.font, size)
        lines, cur = [], ""
        for word in str(s).split():
            trial = (cur + " " + word).strip()
            if f.getlength(trial) <= width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return "\n".join(lines)

    def text(self, s, size, color=None, width=None, stroke=0, align="center"):
        width = width or self.box_w
        return TextClip(font=self.font, text=self.wrap(s, size, width - 2 * stroke - 20), font_size=size,
                        color=color or self.fg, method="label", text_align=align, stroke_color="black",
                        stroke_width=stroke, margin=(10 + stroke, 16 + stroke), interline=int(size * 0.12))

    def centered(self, clip, y_center):
        return clip.with_position(lambda t, c=clip: (self.box_cx - c.w / 2, y_center - c.h / 2))

    def cover(self, clip, extra=1.0):
        s = max(self.W / clip.w, self.H / clip.h) * extra
        return clip.resized(s)

    def moving(self, clip, motion, d):
        """clip already covers the frame at 1.12x; returns it with the motion applied, positioned in frame."""
        W, H, w0, h0 = self.W, self.H, clip.w, clip.h
        if motion == "zoom-in":
            k = lambda t: 0.9 + 0.1 * t / d
        elif motion == "zoom-out":
            k = lambda t: 1.0 - 0.1 * t / d
        else:
            k = lambda t: 0.95 if motion in ("pan-left", "pan-right") else 0.9
        moving = clip.resized(k) if motion in ("zoom-in", "zoom-out") else clip.resized(k(0))

        def pos(t):
            w, h = w0 * k(t), h0 * k(t)
            if motion == "pan-left":
                return (-(w - W) * (t / d), -(h - H) / 2)
            if motion == "pan-right":
                return (-(w - W) * (1 - t / d), -(h - H) / 2)
            return (-(w - W) / 2, -(h - H) / 2)
        return moving.with_position(pos)

    def scene(self, s):
        d = float(s["end"]) - float(s["start"])
        lay, motion = s.get("layout"), s.get("motion", "none")
        layers = [ColorClip((self.W, self.H), color=self.bg).with_duration(d)]
        H = self.H

        if lay == "stage":
            clip = self.p(s.get("clip") or f"assets/stage/{s['id']}.mp4")
            if not os.path.exists(clip):
                sys.exit(f"{s['id']}: {clip} is missing; run render_stage.py first")
            v = VideoFileClip(clip, audio=False)
            layers.append(self.cover(v.subclipped(0, min(v.duration, d)).with_duration(d)).with_position("center"))
            if s.get("text"):
                label = self.text(s["text"], 64, stroke=5)
                layers.append(self.centered(label, H * (SAFE["top"] + 0.06)).with_duration(d))
        elif lay in ("image", "video"):
            if lay == "image":
                src = ImageClip(self.p(s["src"])).with_duration(d)
            else:
                v = VideoFileClip(self.p(s["src"]), audio=False)
                t0 = float(s.get("trimStart", 0))
                src = v.subclipped(t0, min(v.duration, t0 + d)).with_duration(d)
            layers.append(self.moving(self.cover(src, 1.12), motion, d))
            if s.get("text"):
                label = self.text(s["text"], 64, stroke=5)
                layers.append(self.centered(label, H * (SAFE["top"] + 0.06)).with_duration(d))
        elif lay == "stat":
            v = self.text(str(s["value"]), 300, color=self.accent, stroke=0)
            lab = self.text(s["label"], 64)
            layers += [self.centered(v, H * 0.36).with_duration(d), self.centered(lab, H * 0.36 + v.h / 2 + lab.h / 2 + 20).with_duration(d)]
        elif lay == "list":
            head = self.text(s["heading"], 82, color=self.accent)
            layers.append(self.centered(head, H * 0.22).with_duration(d))
            items = s["items"]
            step = min(0.6, d * 0.6 / max(1, len(items)))
            for i, it in enumerate(items):
                c = self.text(it, 70)
                y = H * 0.33 + i * 150
                layers.append(self.centered(c, y).with_start(i * step).with_duration(d - i * step))
        elif lay == "quote":
            q = self.text("\u201c" + s["text"] + "\u201d", 84, width=self.box_w - 60, align="left")
            layers.append(ColorClip((14, q.h), color=hex_rgb(self.accent)).with_duration(d)
                          .with_position((self.box_x, H * 0.38 - q.h / 2)))
            layers.append(q.with_position((self.box_x + 40, H * 0.38 - q.h / 2)).with_duration(d))
            if s.get("by"):
                by = self.text("\u2014 " + s["by"], 52, color=self.accent, width=self.box_w - 60, align="left")
                layers.append(by.with_position((self.box_x + 40, H * 0.38 + q.h / 2 + 10)).with_duration(d))
        else:  # title, and any unknown layout
            c = self.text(s.get("text") or s.get("id", "?"), 100, stroke=0)
            if motion == "zoom-in":
                c = c.resized(lambda t: 1 + 0.05 * t / d)
            elif motion == "zoom-out":
                c = c.resized(lambda t: 1.05 - 0.05 * t / d)
            layers.append(self.centered(c, H * 0.40).with_duration(d))
        return CompositeVideoClip(layers, size=(self.W, self.H)).with_duration(d).with_start(float(s["start"]))

    def captions(self):
        cap = self.plan.get("captions") or {}
        if not cap.get("burnIn", True) or not cap.get("file") or not os.path.exists(self.p(cap["file"])):
            return []
        out = []
        pop_frames = 5 / self.fps
        for g in json.load(open(self.p(cap["file"]), encoding="utf-8"))["groups"]:
            d = max(0.05, g["end"] - g["start"])
            c = self.text(g["text"], 76, stroke=7)

            def scale(t, pf=pop_frames):
                if t >= pf:
                    return 1.0
                k = t / pf
                return 0.85 + 0.21 * (k / 0.6) if k < 0.6 else 1.06 - 0.06 * ((k - 0.6) / 0.4)
            c = c.resized(scale)
            c = c.with_position(lambda t, cl=c: (self.box_cx - cl.w / 2, self.H * CAPTION_Y - cl.h / 2))
            out.append(c.with_start(g["start"]).with_duration(d))
        return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out", default=None)
    ap.add_argument("--draft", action="store_true", help="first 6 s with a fast preset")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--threads", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if AudioFileClip is None:
        sys.exit('MoviePy 2 is not installed. Run: pip install "moviepy>=2.1"')

    root = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan, encoding="utf-8"))
    r = Renderer(plan, root)
    total = float(plan["scenes"][-1]["end"])
    end = min(total, a.end if a.end else (a.start + 6 if a.draft else total))
    out = a.out or os.path.join(root, "out", "draft.mp4" if a.draft else "short.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    scenes = [r.scene(s) for s in plan["scenes"] if float(s["end"]) > a.start and float(s["start"]) < end]
    video = CompositeVideoClip(scenes + r.captions(), size=(r.W, r.H)).with_duration(total)
    video = video.subclipped(a.start, end)
    mix = r.p(plan["audio"]["mix"])
    if os.path.exists(mix):
        audio = AudioFileClip(mix)
        audio = audio.subclipped(min(a.start, audio.duration), min(end, audio.duration))
        video = video.with_audio(audio)
    else:
        print("WARN no audio/mix.wav yet (run mix_audio.py); rendering silent")
    video.write_videofile(out, fps=r.fps, codec="libx264", audio_codec="aac", audio_bitrate="192k",
                          preset="ultrafast" if a.draft else "medium", threads=a.threads,
                          ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "28" if a.draft else "18",
                                         "-movflags", "+faststart"], logger="bar")
    print("wrote", out)


if __name__ == "__main__":
    main()
