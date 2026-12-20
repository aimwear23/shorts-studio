#!/usr/bin/env python3
"""Turn plan.json into a HyperFrames project (HTML + GSAP), then render it with the HyperFrames CLI.

  python3 plan_to_hyperframes.py plan.json            # writes <short>/hyperframes/index.html + media/
  cd <short>/hyperframes
  npx hyperframes lint                                # check the composition
  npx hyperframes snapshot --at 1,4,8                 # look at frames
  npx hyperframes render -o ../out/short.mp4          # final render (Node 22.19+, FFmpeg)
  npx hyperframes render -q draft --end 6 -o ../out/draft.mp4

Media files are copied into hyperframes/media/ so the project folder is self-contained. Re-run after any plan change.
The generated index.html is a starting point: hand-edit it for effects the six layouts don't cover.
"""
import argparse
import html
import json
import os
import shutil
import sys

SAFE = {"top": 0.10, "bottom": 0.22, "left": 0.06, "right": 0.14}
CAPTION_Y = 0.68
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"


def esc(s):
    return html.escape(str(s), quote=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--out-dir", default=None, help="default: <short>/hyperframes")
    a = ap.parse_args()

    root = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan, encoding="utf-8"))
    out = a.out_dir or os.path.join(root, "hyperframes")
    media = os.path.join(out, "media")
    os.makedirs(media, exist_ok=True)

    def copy(rel):
        src = rel if os.path.isabs(rel) else os.path.join(root, rel)
        if not os.path.exists(src):
            sys.exit(f"missing file: {rel}")
        name = rel.replace("\\", "/").replace("/", "__")
        shutil.copy2(src, os.path.join(media, name))
        return "media/" + name

    W, H, fps = plan["format"]["width"], plan["format"]["height"], plan["format"]["fps"]
    total = float(plan["scenes"][-1]["end"])
    st = plan.get("style", {})
    bg, fg, accent = st.get("background", "#11151C"), st.get("text", "#FFFFFF"), st.get("accent", "#FFD23F")
    font_face, family = "", f"\"{st['font']}\", " if st.get("font") else ""
    if st.get("fontFile"):
        font_face = f"@font-face {{ font-family: PlanFont; src: url({copy(st['fontFile'])}); }}"
        family = "PlanFont, " + family
    family += '"Inter", "Arial Black", Arial, sans-serif'

    box_l, box_w = W * SAFE["left"], W * (1 - SAFE["left"] - SAFE["right"])
    nodes, tweens = [], []

    def box(content, cy, cls="card"):
        return (f'<div class="box" style="top:{H * cy:.0f}px"><div class="{cls}">{content}</div></div>')

    for i, s in enumerate(plan["scenes"]):
        sid = esc(s.get("id") or f"s{i + 1}")
        t0, t1 = float(s["start"]), float(s["end"])
        d = t1 - t0
        timing = f'data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="0"'
        lay, motion = s.get("layout"), s.get("motion", "none")
        media_motion = {
            "zoom-in": ("{scale:1.04}", "{scale:1.16"),
            "zoom-out": ("{scale:1.16}", "{scale:1.04"),
            "pan-left": ("{scale:1.2, xPercent:6}", "{scale:1.2, xPercent:-6"),
            "pan-right": ("{scale:1.2, xPercent:-6}", "{scale:1.2, xPercent:6"),
        }.get(motion, ("{scale:1.04}", "{scale:1.04"))
        overlay = box(f'<span class="label">{esc(s["text"])}</span>', SAFE["top"] + 0.06) if s.get("text") else ""

        if lay == "image":
            nodes.append(f'<div id="{sid}" class="clip scene" {timing}>'
                         f'<img class="media" src="{copy(s["src"])}" alt="">{overlay}</div>')
            tweens.append(f'tl.fromTo("#{sid} .media", {media_motion[0]}, {media_motion[1]}, duration:{d:.3f}, ease:"none"}}, {t0:.3f});')
        elif lay == "stage":
            clip = s.get("clip") or f"assets/stage/{s.get('id')}.mp4"
            nodes.append(f'<video id="{sid}-v" class="clip scene media" {timing} data-media-start="0" '
                         f'src="{copy(clip)}" muted playsinline></video>')
            if overlay:
                nodes.append(f'<div id="{sid}" class="clip scene overlay" {timing}>{overlay}</div>')
        elif lay == "video":
            nodes.append(f'<video id="{sid}-v" class="clip scene media" {timing} data-media-start="{float(s.get("trimStart", 0)):.3f}" '
                         f'src="{copy(s["src"])}" muted playsinline></video>')
            if overlay:
                nodes.append(f'<div id="{sid}" class="clip scene overlay" {timing}>{overlay}</div>')
            tweens.append(f'tl.fromTo("#{sid}-v", {media_motion[0]}, {media_motion[1]}, duration:{d:.3f}, ease:"none"}}, {t0:.3f});')
        elif lay == "stat":
            nodes.append(f'<div id="{sid}" class="clip scene" {timing}>' + box(
                f'<p class="stat">{esc(s["value"])}</p><p class="big" style="font-size:64px">{esc(s["label"])}</p>', 0.40) + "</div>")
        elif lay == "list":
            items = "".join(f'<p class="big item" style="font-size:70px;margin:14px 0">{esc(it)}</p>' for it in s["items"])
            nodes.append(f'<div id="{sid}" class="clip scene" {timing}>' + box(
                f'<p class="big accent" style="font-size:82px;margin-bottom:40px">{esc(s["heading"])}</p>{items}', 0.38) + "</div>")
            step = min(0.6, d * 0.6 / max(1, len(s["items"])))
            tweens.append(f'tl.from("#{sid} .item", {{opacity:0, x:-60, duration:0.3, stagger:{step:.3f}, ease:"power2.out"}}, {t0 + 0.2:.3f});')
        elif lay == "quote":
            by = f'<p class="big accent" style="font-size:52px;margin-top:28px">\u2014 {esc(s["by"])}</p>' if s.get("by") else ""
            nodes.append(f'<div id="{sid}" class="clip scene" {timing}>' + box(
                f'<div class="quote"><p class="big" style="font-size:84px;font-style:italic">\u201c{esc(s["text"])}\u201d</p>{by}</div>', 0.40) + "</div>")
        else:  # title and unknown layouts
            text = s.get("text") or f"[{lay}] {sid}"
            nodes.append(f'<div id="{sid}" class="clip scene" {timing}>' + box(
                f'<p class="big" style="font-size:100px">{esc(text)}</p>', 0.40) + "</div>")

        if lay not in ("image", "video", "stage") or overlay:
            tweens.append(f'tl.from("#{sid} .card", {{opacity:0, y:40, duration:0.3, ease:"power2.out"}}, {t0:.3f});')
            if lay not in ("image", "video", "stage") and motion in ("zoom-in", "zoom-out"):
                a0, a1 = ("1", "1.05") if motion == "zoom-in" else ("1.05", "1")
                tweens.append(f'tl.fromTo("#{sid} .box", {{scale:{a0}}}, {{scale:{a1}, duration:{d:.3f}, ease:"none"}}, {t0:.3f});')

    cap = plan.get("captions") or {}
    cap_file = os.path.join(root, cap.get("file", "")) if cap.get("file") else None
    if cap.get("burnIn", True) and cap_file and os.path.exists(cap_file):
        for j, g in enumerate(json.load(open(cap_file, encoding="utf-8"))["groups"]):
            d = max(0.05, g["end"] - g["start"])
            nodes.append(f'<div id="c{j}" class="clip cap" data-start="{g["start"]:.3f}" data-duration="{d:.3f}" '
                         f'data-track-index="1"><span>{esc(g["text"])}</span></div>')
            tweens.append(f'tl.fromTo("#c{j} span", {{scale:0.85}}, {{scale:1.06, duration:{3 / fps:.3f}, ease:"none"}}, {g["start"]:.3f})'
                          f'.to("#c{j} span", {{scale:1, duration:{2 / fps:.3f}, ease:"none"}});')

    mix = plan["audio"]["mix"]
    if not os.path.exists(os.path.join(root, mix)):
        sys.exit(f"missing {mix}: run mix_audio.py first")
    nodes.append(f'<audio id="mix" data-start="0" data-duration="{total:.3f}" data-track-index="2" src="{copy(mix)}"></audio>')

    page = f"""<!doctype html>
<!-- Generated by shorts-studio/scripts/plan_to_hyperframes.py from plan.json. Re-running it overwrites this file. -->
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="{GSAP}"></script>
    <style>
      {font_face}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: {bg}; }}
      #root {{ position: relative; width: {W}px; height: {H}px; font-family: {family}; color: {fg}; }}
      .scene {{ position: absolute; inset: 0; width: {W}px; height: {H}px; overflow: hidden; z-index: 1; }}
      .overlay {{ z-index: 2; }}
      .media {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      .box {{ position: absolute; left: {box_l:.0f}px; width: {box_w:.0f}px; transform: translateY(-50%);
              display: flex; flex-direction: column; align-items: center; text-align: center; }}
      .card {{ display: flex; flex-direction: column; align-items: center; }}
      .big {{ font-weight: 900; line-height: 1.08; }}
      .accent {{ color: {accent}; }}
      .stat {{ font-weight: 900; line-height: 1; color: {accent}; font-size: {H * 0.16:.0f}px; margin-bottom: 24px; }}
      .label {{ font-weight: 900; font-size: 64px; background: rgba(0,0,0,0.55); padding: 14px 28px; border-radius: 18px; }}
      .quote {{ border-left: 14px solid {accent}; padding-left: 36px; text-align: left; }}
      .cap {{ position: absolute; left: {box_l:.0f}px; width: {box_w:.0f}px; top: {H * CAPTION_Y:.0f}px;
              transform: translateY(-50%); text-align: center; z-index: 5; }}
      .cap span {{ display: inline-block; font-weight: 900; font-size: 76px; line-height: 1.05; color: #fff;
                   -webkit-text-stroke: 12px #000; paint-order: stroke fill; text-shadow: 6px 6px 0 #000; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}" data-fps="{fps}">
      {chr(10).join('      ' + n for n in nodes).lstrip()}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      {chr(10).join('      ' + t for t in tweens).lstrip()}
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {os.path.relpath(os.path.join(out, 'index.html'))} ({len(plan['scenes'])} scenes, {total:.2f} s)\n"
          f"next: cd {os.path.relpath(out)} && npx hyperframes lint && npx hyperframes render -o ../out/short.mp4")


if __name__ == "__main__":
    main()
