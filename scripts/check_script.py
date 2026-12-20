#!/usr/bin/env python3
"""Count the narration words in SCRIPT.md, estimate the spoken length and flag weak hooks.

Usage: python3 check_script.py SCRIPT.md [--pace 2.6] [--target 40]
"""
import argparse
import re
import sys

WEAK_OPENERS = ("hi", "hey", "hello", "welcome", "in this video", "today", "so ", "did you know",
                "have you ever", "let me", "guys")


def narration_lines(text):
    lines, inside = [], False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            inside = line[3:].strip().lower().startswith("narration")
            continue
        if not inside or not line or line.startswith("<!--"):
            continue
        spoken = line.split(" | ")[0].strip()
        if spoken:
            lines.append(spoken)
    return lines


def words(s):
    return re.findall(r"[A-Za-z0-9\u00C0-\uFFFF']+", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--pace", type=float, default=2.6, help="spoken words per second (English ~2.6)")
    ap.add_argument("--target", type=float, default=None, help="target length in seconds")
    a = ap.parse_args()

    text = open(a.script, encoding="utf-8").read()
    m = re.search(r"Target length:\s*([\d.]+)", text)
    target = a.target or (float(m.group(1)) if m else None)
    lines = narration_lines(text)
    if not lines:
        print("ERROR no lines under '## Narration'")
        return 1

    total = sum(len(words(l)) for l in lines)
    secs = total / a.pace
    print(f"lines: {len(lines)}  words: {total}  est. length: {secs:.1f} s at {a.pace} words/s")
    problems = 0
    if target:
        diff = secs - target
        if abs(diff) > max(3.0, target * 0.12):
            print(f"WARN  {abs(diff):.1f} s {'over' if diff > 0 else 'under'} the {target:.0f} s target "
                  f"(aim for about {int(target * a.pace)} words)")
            problems += 1

    hook = lines[0]
    hook_secs = len(words(hook)) / a.pace
    if hook_secs > 2.5:
        print(f"WARN  hook takes ~{hook_secs:.1f} s; cut it under 2.5 s: \"{hook}\"")
        problems += 1
    if hook.lower().startswith(WEAK_OPENERS):
        print(f"WARN  hook opens with a filler phrase: \"{hook}\"")
        problems += 1
    for i, l in enumerate(lines, 1):
        n = len(words(l))
        if n > 22:
            print(f"WARN  line {i} has {n} words; split it so each line is one picture")
            problems += 1
    for i, l in enumerate(lines, 1):
        nums = re.findall(r"\d[\d,.]*", l)
        if nums:
            print(f"WARN  line {i} has digits {nums}: text-to-speech may misread them (1831 -> 'one thousand eight "
                  f"hundred...'). Write them as spoken words, e.g. 'eighteen thirty-one'")
            problems += 1
    if " | " not in text:
        print("WARN  no visuals written after ' | ' - every line should say what the viewer sees")
        problems += 1
    print("OK" if problems == 0 else f"{problems} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
