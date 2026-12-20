#!/usr/bin/env python3
"""Word timings for a narration file -> audio/words.json.

Default: faster-whisper (MIT), runs locally. Install once with:  pip install faster-whisper
  python3 word_timings.py audio/voice.wav --script SCRIPT.md --out audio/words.json
With --script, the script's own spelling replaces whisper's where the words line up (names, numbers).

Fallback without whisper (captions will drift, say so to the user):
  python3 word_timings.py audio/voice.wav --script SCRIPT.md --even --out audio/words.json
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys


def duration_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def script_words(path):
    lines, inside = [], False
    for raw in open(path, encoding="utf-8").read().splitlines():
        line = raw.strip()
        if line.startswith("## "):
            inside = line[3:].strip().lower().startswith("narration")
            continue
        if inside and line and not line.startswith("<!--"):
            lines.append(line.split(" | ")[0].strip())
    return " ".join(lines).split()


def norm(w):
    return re.sub(r"[^\w']", "", w.lower())


def even_timings(words, total):
    # weight each word by its letters so long words get more time; leave 0.15 s at both ends
    weights = [max(2, len(norm(w))) + (3 if w[-1:] in ".!?" else 1 if w[-1:] in ",;:" else 0) for w in words]
    usable = max(0.1, total - 0.3)
    t, out = 0.15, []
    for w, wt in zip(words, weights):
        d = usable * wt / sum(weights)
        out.append({"word": w, "start": round(t, 3), "end": round(t + d * 0.92, 3)})
        t += d
    return out


def whisper_timings(audio, model_name, language):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed. Run: pip install faster-whisper  (or use --even)")
    model = WhisperModel(model_name, device="auto", compute_type="auto",
                         download_root=os.environ.get("HF_CACHE_DIR"))
    segments, _ = model.transcribe(audio, word_timestamps=True, language=language, vad_filter=True)
    out = []
    for seg in segments:
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                out.append({"word": text, "start": round(w.start, 3), "end": round(w.end, 3)})
    return out


def respell(timed, script):
    """Copy the script's spelling onto whisper's timings where the word sequences line up."""
    a = [norm(t["word"]) for t in timed]
    b = [norm(w) for w in script]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                timed[i1 + k]["word"] = script[j1 + k]
    return timed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--script", help="SCRIPT.md, to fix spelling (and required for --even)")
    ap.add_argument("--out", default="audio/words.json")
    ap.add_argument("--model", default="small", help="whisper model: tiny, base, small, medium, large-v3")
    ap.add_argument("--language", default=None, help="e.g. en, hi, ta; default: detect")
    ap.add_argument("--even", action="store_true", help="no whisper: spread script words over the audio")
    a = ap.parse_args()

    total = duration_of(a.audio)
    if a.even:
        if not a.script:
            sys.exit("--even needs --script")
        words = even_timings(script_words(a.script), total)
    else:
        words = whisper_timings(a.audio, a.model, a.language)
        if a.script:
            words = respell(words, script_words(a.script))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"words": words, "duration": round(total, 3), "method": "even" if a.even else "whisper"},
                  f, indent=1, ensure_ascii=False)
    print(f"wrote {a.out}: {len(words)} words over {total:.2f} s ({'even split' if a.even else 'whisper'})")


if __name__ == "__main__":
    main()
