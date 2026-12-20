#!/usr/bin/env python3
"""Build a small demo project (no microphone, no downloads) to test a renderer end to end.

  python3 make_demo.py demo-short                          # placeholder beeping voice, no downloads
  python3 make_demo.py demo-short --voice=kokoro:am_michael  # a real voice via voiceover.py (any engine:voice)

Everything in it is generated here: a beeping placeholder "voice" with exact word timings, six `stage` scenes with
cartoon characters, a bridge, a river and other props, a soft music pad and a boom. Then run the normal stages on it:
render_stage.py, check_plan.py, mix_audio.py, make_captions.py and a renderer.
"""
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import wave

SOLDIER = {"skin": "#E8B98F", "hair": "#4A3222", "shirt": "#B91C1C", "pants": "#F3F4F6", "shoes": "#111827",
           "hat": "shako", "hatColor": "#111827"}
GUIDE = {"skin": "#C68642", "hair": "#2B1B12", "hairStyle": "bun", "shirt": "#2563EB", "pants": "#1F2937"}
GROUND = 1560
SHORE = 1450  # where the river ends and the near bank starts
WATER = {"type": "water", "x": 540, "y": 1040, "depth": SHORE - 1040, "z": -2}


def guide(x=780, facing="left", do=None):
    return {"id": "guide", "look": GUIDE, "x": x, "y": GROUND, "facing": facing, "talk": True, "z": 5,
            "do": do or [{"at": 0, "act": "talk"}]}


def soldiers(x, y, scale, do, repeat=5, spacing=120, stagger=0.0):
    return {"id": "soldiers", "look": SOLDIER, "x": x, "y": y, "scale": scale, "repeat": repeat, "spacing": spacing,
            "stagger": stagger, "do": do}


DECK = 1040 - 44 * 0.95  # where feet stand on a bridge at y 1040, scale 0.95
LINES = [
    ("Soldiers broke this bridge by walking.", {
        "layout": "stage", "set": {"name": "day", "ground": SHORE}, "text": "This bridge fell to footsteps",
        "camera": {"zoom": [1.0, 1.08], "y": [960, 990]},
        "props": [{"type": "sun", "x": 880, "y": 380}, {"type": "cloud", "x": 220, "y": 460, "anim": "drift"},
                  WATER, {"type": "bridge", "x": 540, "y": 1040, "scale": 0.95, "anim": {"type": "grow-swing", "at": 0.6, "amp": 2.5, "max": 4}}],
        "actors": [soldiers(250, DECK, 0.42, [{"at": 0, "act": "march"}]),
                   guide(do=[{"at": 0, "act": "talk"}, {"at": 1.3, "act": "point", "dir": "up"}])],
        "sfx": [{"file": "assets/sfx/boom.wav", "at": 0.0, "gainDb": -10}]}),
    ("It was Manchester, eighteen thirty-one.", {
        "layout": "stage", "set": {"name": "day", "ground": 1250},
        "camera": {"zoom": [1.06, 1.0]},
        "props": [{"type": "cloud", "x": 760, "y": 420, "anim": "drift"}, {"type": "sun", "x": 180, "y": 360},
                  {"type": "house", "x": 200, "y": 1250, "scale": 0.9}, {"type": "house", "x": 880, "y": 1250, "scale": 0.8, "color": "#E8D5B5", "roof": "#6B4F3A"},
                  {"type": "tree", "x": 560, "y": 1250, "scale": 0.8, "anim": "sway"},
                  {"type": "sign", "x": 380, "y": 1250, "text": "Manchester 1831", "size": 60, "anim": {"type": "pop", "at": 0.2}, "z": 4}],
        "actors": [guide(x=800, do=[{"at": 0, "act": "point"}])]}),
    ("Seventy-four soldiers marched over in perfect step.", {
        "layout": "stage", "set": {"name": "day", "ground": SHORE}, "text": "74 soldiers, all in step",
        "camera": {"zoom": 1.0},
        "props": [{"type": "cloud", "x": 300, "y": 380, "anim": "drift"}, dict(WATER, y=1330, depth=400),
                  {"type": "bridge", "x": 540, "y": 1330, "scale": 1.7}],
        "actors": [soldiers(-520, 1330 - 44 * 1.7, 0.72, [{"at": 0, "act": "walk", "to": 620, "dur": 3.4, "then": "march"}],
                            repeat=6, spacing=130)]}),
    ("Their steps matched the bridge's own swing.", {
        "layout": "stage", "set": {"name": "day", "ground": SHORE}, "text": "Step... swing... step... swing",
        "camera": {"zoom": [1.0, 1.12], "y": [960, 1000]},
        "props": [WATER, {"type": "bridge", "x": 540, "y": 1040, "scale": 0.95, "anim": {"type": "grow-swing", "at": 0, "amp": 4, "max": 9}},
                  {"type": "arrow", "x": 140, "y": 760, "angle": -90, "scale": 0.8, "anim": "bob"},
                  {"type": "arrow", "x": 940, "y": 760, "angle": 90, "scale": 0.8, "anim": "bob"}],
        "actors": [soldiers(250, DECK, 0.42, [{"at": 0, "act": "march"}])]}),
    ("A bolt snapped and the bridge dropped.", {
        "layout": "stage", "set": {"name": "day", "ground": SHORE},
        "camera": {"zoom": 1.0, "shake": [{"at": 1.1, "dur": 0.9, "amp": 18}]},
        "props": [WATER, {"type": "bridge", "x": 540, "y": 1040, "scale": 0.95, "anim": [{"type": "swing", "amp": 6}, {"type": "fall", "at": 1.1}]},
                  {"type": "bolt", "x": 540, "y": 560, "scale": 1.3, "anim": [{"type": "pop", "at": 0}, {"type": "shake", "at": 0.3, "dur": 0.6, "amp": 12}, {"type": "fall", "at": 0.9, "amp": 90}], "z": 6},
                  {"type": "splash", "x": 540, "y": 1050, "at": 1.5, "z": 7},
                  {"type": "ground", "x": 540, "y": SHORE, "z": 8}],
        "actors": [soldiers(250, DECK, 0.42, [{"at": 0, "act": "scared", "mood": "surprised"}, {"at": 1.1, "act": "scared", "mood": "surprised", "fall": True}])]}),
    ("That's why soldiers still break step on bridges.", {
        "layout": "stage", "set": {"name": "sunset", "ground": SHORE}, "text": "Break step on bridges",
        "camera": {"zoom": [1.04, 1.0]},
        "props": [dict(WATER, color="#3B6FA0"), {"type": "bridge", "x": 540, "y": 1040, "scale": 0.95}, {"type": "flag", "x": 120, "y": 1560, "z": 3}],
        "actors": [soldiers(-300, DECK, 0.42, [{"at": 0, "act": "walk", "to": 640, "dur": 3.6}], stagger=0.37),
                   guide(x=770, do=[{"at": 0, "act": "talk"}, {"at": 2.2, "act": "cheer"}])]}),
]
PACE, GAP, RATE = 2.6, 0.3, 48000


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def scenes_from_words(words, total):
    """one scene per narration line, cut where the line's first word starts."""
    scenes, idx = [], 0
    starts = []
    for line, _ in LINES:
        starts.append(0.0 if idx == 0 else max(0.0, words[idx]["start"] - 0.05))
        idx += len(line.split())
    for i, (line, scene) in enumerate(LINES):
        end = starts[i + 1] if i + 1 < len(LINES) else total
        scenes.append({"id": f"s{i + 1}", "start": round(starts[i], 3), "end": round(end, 3), **scene})
    return scenes


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("-")]
    flags = [x for x in sys.argv[1:] if x.startswith("-")]
    if len(args) != 1 or any(f in ("-h", "--help") for f in flags):
        print(__doc__)
        return 0 if any(f in ("-h", "--help") for f in flags) else 2
    root = args[0]
    voice = next((f.split("=", 1)[1] for f in flags if f.startswith("--voice=")), None)
    for d in ("audio", "assets/music", "assets/sfx", "out"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    with open(os.path.join(root, "SCRIPT.md"), "w", encoding="utf-8") as f:
        f.write("# Demo - the bridge that broke in step\n\n- Language: English\n- Target length: 20 s\n\n## Narration\n")
        f.write("".join(line + "\n" for line, _ in LINES))

    if voice:  # a real voice from voiceover.py (e.g. --voice=kokoro:am_michael)
        engine, _, name = voice.partition(":")
        cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "voiceover.py"),
               os.path.join(root, "SCRIPT.md"), "--engine", engine] + (["--voice", name] if name else []) \
            + (["--download"] if engine == "kokoro" else [])
        subprocess.run(cmd, check=True)
        data = json.load(open(os.path.join(root, "audio/words.json")))
        total = round(data["duration"] + 0.5, 3)
        scenes = scenes_from_words(data["words"], total)
        words = None
    else:
        words, scenes, t = [], [], 0.0
        for i, (line, scene) in enumerate(LINES):
            start = t
            for w in line.split():
                d = max(0.18, (len(w.strip(".,'")) + 2) / (PACE * 6.5))
                words.append({"word": w, "start": round(t, 3), "end": round(t + d * 0.9, 3)})
                t += d
            t += GAP
            end = round(t, 3) if i < len(LINES) - 1 else round(t + 0.4, 3)
            scenes.append({"id": f"s{i + 1}", "start": round(start, 3), "end": end, **scene})
            t = end
    total = scenes[-1]["end"]

    if words is not None:
        # placeholder voice: a soft tone burst per word, silence between
        random.seed(1)
        n = int(total * RATE)
        buf = [0.0] * n
        for w in words:
            f = random.choice([180, 200, 220, 240])
            a, b = int(w["start"] * RATE), int(w["end"] * RATE)
            for k in range(a, min(b, n)):
                env = math.sin(math.pi * (k - a) / max(1, b - a))
                buf[k] = 0.25 * env * math.sin(2 * math.pi * f * k / RATE)
        with wave.open(os.path.join(root, "audio/voice.wav"), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(RATE)
            wf.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32767)) for s in buf))
        json.dump({"words": words, "duration": total, "method": "demo"},
                  open(os.path.join(root, "audio/words.json"), "w"), indent=1)

    ffmpeg("-f", "lavfi", "-i", "sine=f=110:d=40", "-f", "lavfi", "-i", "sine=f=165:d=40", "-f", "lavfi",
           "-i", "sine=f=220:d=40", "-filter_complex", "amix=inputs=3,volume=0.6,tremolo=f=0.5:d=0.4",
           os.path.join(root, "assets/music/demo-pad.wav"))
    ffmpeg("-f", "lavfi", "-i", "sine=f=60:d=1.2", "-af", "afade=t=out:st=0.05:d=1.1,volume=2",
           os.path.join(root, "assets/sfx/boom.wav"))

    font = next((f for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                             "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                             "C:/Windows/Fonts/arialbd.ttf"] if os.path.exists(f)), None)
    if font:  # a local copy, so browser renderers can load it too
        os.makedirs(os.path.join(root, "assets/fonts"), exist_ok=True)
        shutil.copy(font, os.path.join(root, "assets/fonts", os.path.basename(font)))
    plan = {
        "version": 1, "title": "Demo - the bridge that broke in step",
        "format": {"width": 1080, "height": 1920, "fps": 30},
        "audio": {"voice": "audio/voice.wav", "mix": "audio/mix.wav",
                  "music": {"file": "assets/music/demo-pad.wav", "gainDb": -22, "duck": True}},
        "captions": {"file": "captions.json", "burnIn": True, "uppercase": True},
        "style": {"background": "#11151C", "text": "#FFFFFF", "accent": "#FFD23F", "font": "Inter",
                  **({"fontFile": "assets/fonts/" + os.path.basename(font)} if font else {})},
        "scenes": scenes,
    }
    json.dump(plan, open(os.path.join(root, "plan.json"), "w"), indent=2)
    with open(os.path.join(root, "assets/CREDITS.md"), "w") as f:
        f.write("# Credits\n\nEverything in this demo was generated by make_demo.py (no third-party assets).\n")
    print(f"demo project in {root}/ ({total:.1f} s, {len(scenes)} scenes). Next:\n"
          f"  python3 render_stage.py {root}/plan.json\n  python3 check_plan.py {root}/plan.json\n"
          f"  python3 mix_audio.py {root}/plan.json\n"
          f"  python3 make_captions.py {root}/audio/words.json --out {root}/captions.json")


if __name__ == "__main__":
    sys.exit(main())
