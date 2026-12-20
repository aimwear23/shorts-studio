#!/usr/bin/env python3
"""Check plan.json before rendering. Prints ERROR / WARN lines; exit code 1 when there is any ERROR.

  python3 check_plan.py plan.json
"""
import json
import os
import subprocess
import sys

LAYOUTS = {
    "title": ["text"],
    "image": ["src"],
    "video": ["src"],
    "stat": ["value", "label"],
    "list": ["heading", "items"],
    "quote": ["text"],
    "stage": [],
}
MOTIONS = {"none", "zoom-in", "zoom-out", "pan-left", "pan-right"}


def duration_of(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True, check=True).stdout.strip()
        return float(out)
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    path = sys.argv[1]
    root = os.path.dirname(os.path.abspath(path))
    plan = json.load(open(path, encoding="utf-8"))
    errors, warns = [], []
    E, W = errors.append, warns.append

    def exists(rel, what):
        if rel and not os.path.exists(os.path.join(root, rel)):
            E(f"{what}: file not found: {rel}")

    for key in ("version", "title", "format", "audio", "scenes"):
        if key not in plan:
            E(f"missing top-level key '{key}'")
    if errors:
        return report(errors, warns)

    fmt = plan["format"]
    if (fmt.get("width"), fmt.get("height")) != (1080, 1920):
        W(f"format is {fmt.get('width')}x{fmt.get('height')}; Shorts/Reels/TikTok expect 1080x1920")
    if fmt.get("fps") not in (24, 25, 30, 60):
        W(f"unusual fps {fmt.get('fps')}")

    voice = plan["audio"].get("voice")
    exists(voice, "audio.voice")
    music = plan["audio"].get("music")
    if music:
        exists(music.get("file"), "audio.music")
    voice_len = duration_of(os.path.join(root, voice)) if voice and os.path.exists(os.path.join(root, voice)) else None

    style = plan.get("style", {})
    if style.get("fontFile"):
        exists(style["fontFile"], "style.fontFile")

    cap = plan.get("captions")
    if cap and cap.get("file") and not os.path.exists(os.path.join(root, cap["file"])):
        W(f"captions file {cap['file']} not made yet (run make_captions.py)")

    scenes = plan["scenes"]
    if not scenes:
        E("no scenes")
        return report(errors, warns)
    prev_end, ids = 0.0, set()
    for i, s in enumerate(scenes):
        name = s.get("id") or f"#{i + 1}"
        if name in ids:
            E(f"{name}: duplicate scene id")
        ids.add(name)
        lay = s.get("layout")
        if lay not in LAYOUTS:
            E(f"{name}: unknown layout '{lay}' (known: {', '.join(LAYOUTS)})")
        else:
            for k in LAYOUTS[lay]:
                if not s.get(k):
                    E(f"{name}: layout '{lay}' needs '{k}'")
        if s.get("motion", "none") not in MOTIONS:
            E(f"{name}: unknown motion '{s.get('motion')}'")
        try:
            start, end = float(s["start"]), float(s["end"])
        except (KeyError, TypeError, ValueError):
            E(f"{name}: needs numeric start and end")
            continue
        if abs(start - prev_end) > 0.001:
            E(f"{name}: starts at {start} but the previous scene ends at {prev_end} (gap or overlap)")
        d = end - start
        if d < 0.8:
            E(f"{name}: only {d:.2f} s long (minimum 0.8 s)")
        elif d > 4.0:
            W(f"{name}: holds {d:.1f} s; change the picture every 1.5-3.5 s")
        prev_end = end

        if lay in ("image", "video"):
            exists(s.get("src"), name)
        if lay == "stage":
            if not s.get("actors") and not s.get("props"):
                E(f"{name}: a stage scene needs actors or props")
            clip = s.get("clip") or f"assets/stage/{name}.mp4"
            if not os.path.exists(os.path.join(root, clip)):
                W(f"{name}: {clip} not drawn yet (run render_stage.py)")
            for pr in s.get("props", []):
                if pr.get("type") == "image":
                    exists(pr.get("src"), f"{name} prop image")
        for fx in s.get("sfx", []):
            exists(fx.get("file"), f"{name} sfx")
            if fx.get("at", 0) > d:
                W(f"{name}: sfx at {fx.get('at')} s is after the scene ends")
        words = lambda t: len(str(t or "").split())
        if lay == "title" and words(s.get("text")) > 8:
            W(f"{name}: title has {words(s.get('text'))} words (8 max reads well)")
        if lay == "quote" and words(s.get("text")) > 14:
            W(f"{name}: quote has {words(s.get('text'))} words (14 max)")
        if lay == "list":
            items = s.get("items") or []
            if not 2 <= len(items) <= 4:
                W(f"{name}: list has {len(items)} items (2-4 read well)")
            for it in items:
                if words(it) > 4:
                    W(f"{name}: list item '{it}' is over 4 words")
        if lay == "stat" and len(str(s.get("value", ""))) > 6:
            W(f"{name}: stat value '{s.get('value')}' is over 6 characters")

    if scenes and float(scenes[0].get("start", 0)) != 0:
        E("the first scene must start at 0")
    total = prev_end
    if voice_len is not None:
        if total < voice_len - 0.01:
            E(f"scenes end at {total:.2f} s but the voice runs {voice_len:.2f} s")
        elif total > voice_len + 1.5:
            W(f"scenes run {total - voice_len:.1f} s past the voice; trim the last scene")
    if total > 180:
        E(f"total {total:.1f} s is over YouTube Shorts' 3-minute limit")
    elif total > 60:
        W(f"total {total:.1f} s: over 60 s works on Shorts, but retention usually drops")
    print(f"scenes: {len(scenes)}  length: {total:.2f} s" + (f"  voice: {voice_len:.2f} s" if voice_len else ""))
    return report(errors, warns)


def report(errors, warns):
    for e in errors:
        print("ERROR", e)
    for w in warns:
        print("WARN ", w)
    print("OK" if not errors and not warns else f"{len(errors)} error(s), {len(warns)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
