#!/usr/bin/env python3
"""Check a rendered short and write a contact sheet to look at.

  python3 qa_video.py out/short.mp4 --plan plan.json

Checks: 1080x1920, fps, H.264 + AAC, duration vs plan, loudness (-16 to -12 LUFS), true peak, a first frame that
isn't black, long silences. Writes out/contact.jpg (one frame every ~1.5 s) next to the video.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def run(args):
    return subprocess.run(args, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--plan", default=None)
    a = ap.parse_args()
    errors, warns = [], []

    info = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", a.video]).stdout or "{}")
    if not info.get("streams"):
        sys.exit(f"ffprobe could not read {a.video}")
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    num, den = (v["r_frame_rate"].split("/") + ["1"])[:2]
    fps = float(num) / float(den)
    print(f"{v['width']}x{v['height']}  {fps:.2f} fps  {v['codec_name']}/{au['codec_name'] if au else 'no audio'}  {dur:.2f} s")

    if (v["width"], v["height"]) != (1080, 1920):
        warns.append(f"size {v['width']}x{v['height']} (expected 1080x1920)")
    if v["codec_name"] != "h264":
        warns.append(f"video codec {v['codec_name']} (h264 uploads everywhere)")
    if v.get("pix_fmt") != "yuv420p":
        warns.append(f"pixel format {v.get('pix_fmt')} (yuv420p plays everywhere)")
    if not au:
        errors.append("no audio track")
    elif au["codec_name"] != "aac":
        warns.append(f"audio codec {au['codec_name']} (aac expected)")

    if a.plan:
        plan = json.load(open(a.plan, encoding="utf-8"))
        want = float(plan["scenes"][-1]["end"])
        if abs(dur - want) > 0.2:
            errors.append(f"duration {dur:.2f} s but the plan is {want:.2f} s")
        if abs(fps - plan["format"]["fps"]) > 0.01:
            errors.append(f"fps {fps:.2f} but the plan says {plan['format']['fps']}")

    if au:
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-af", "ebur128=peak=true", "-f", "null", "-"])
        summary = r.stderr.split("Summary:")[-1]
        m = re.search(r"I:\s+(-?[\d.]+) LUFS", summary)
        p = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)
        if m:
            lufs = float(m.group(1))
            print(f"loudness {lufs:.1f} LUFS" + (f", true peak {float(p.group(1)):.1f} dBFS" if p else ""))
            if not -16.5 <= lufs <= -11.5:
                warns.append(f"loudness {lufs:.1f} LUFS (aim for about -14; re-run mix_audio.py)")
            if p and float(p.group(1)) > -0.5:
                warns.append(f"true peak {float(p.group(1)):.1f} dBFS may clip after upload")
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-af", "silencedetect=n=-45dB:d=1.2", "-f", "null", "-"])
        for s, e in re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)", r.stderr):
            warns.append(f"silence from {float(s):.1f} s to {float(e):.1f} s")

    r = run(["ffmpeg", "-hide_banner", "-i", a.video, "-frames:v", "1", "-vf", "signalstats,metadata=print", "-f", "null", "-"])
    m = re.search(r"lavfi.signalstats.YAVG=([\d.]+)", r.stderr)
    if m and float(m.group(1)) < 12:
        warns.append("the first frame is almost black; the first frame is the thumbnail in many feeds")

    sheet = os.path.join(os.path.dirname(os.path.abspath(a.video)), "contact.jpg")
    step = max(1.0, dur / 12)
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.video, "-vf",
             f"fps=1/{step:.3f},scale=270:-1,tile=6x2:padding=6:color=white", "-frames:v", "1", sheet])
    if r.returncode == 0:
        print(f"contact sheet: {sheet} (one frame every {step:.1f} s) - look at it")

    for e in errors:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    print("OK" if not errors and not warns else f"{len(errors)} error(s), {len(warns)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
