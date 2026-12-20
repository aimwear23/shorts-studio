#!/usr/bin/env python3
"""Group word timings into short captions -> captions.json (the same file for every renderer).

  python3 make_captions.py audio/words.json --out captions.json [--max-words 3] [--no-upper]

Rules: 1-3 words per caption; a caption never crosses a sentence end, a comma or a pause in the voice; never ends on a
glue word ("the", "of", "to"...); avoids single-word captions where it can. Each caption shows from its first word and
holds until the next caption, or 0.25 s after its last word when a pause follows.
"""
import argparse
import json
import sys

GLUE = set("""a an the of to in on at by for from with and or but so as is are was were be been it its this that
these those my your our their his her into onto than then if over under about via""".split())
PAUSE = 0.35


def hard_break_after(word):
    return word.rstrip("\"')]").endswith((".", "!", "?", ",", ";", ":"))


def bare(word):
    return word.strip(".,!?;:\"'()[]").lower()


def group_words(words, max_words):
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        pause = nxt is not None and nxt["start"] - w["end"] > PAUSE
        must_break = nxt is None or pause or hard_break_after(w["word"])
        if must_break:
            groups.append(cur)
            cur = []
            continue
        if len(cur) >= max_words:
            # don't end on a glue word: hand it to the next caption
            if bare(cur[-1]["word"]) in GLUE and len(cur) > 1:
                carry = cur.pop()
                groups.append(cur)
                cur = [carry]
            else:
                groups.append(cur)
                cur = []
    if cur:
        groups.append(cur)

    # a lone word after a group of the same sentence: join it if that stays within max_words, otherwise borrow the
    # previous group's last word (only if that doesn't leave the previous group ending on a glue word)
    merged = []
    for g in groups:
        prev = merged[-1] if merged else None
        joinable = (len(g) == 1 and prev and not hard_break_after(prev[-1]["word"])
                    and g[0]["start"] - prev[-1]["end"] <= PAUSE)
        if joinable and len(prev) + 1 <= max_words:
            merged[-1] = prev + g
        elif joinable and len(prev) >= 3 and bare(prev[-2]["word"]) not in GLUE:
            merged[-1] = prev[:-1]
            merged.append([prev[-1]] + g)
        else:
            merged.append(g)
    return merged


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words")
    ap.add_argument("--out", default="captions.json")
    ap.add_argument("--max-words", type=int, default=3)
    ap.add_argument("--no-upper", action="store_true")
    ap.add_argument("--strip-punct", action="store_true", help="drop trailing . , ; : from captions")
    a = ap.parse_args()

    words = json.load(open(a.words, encoding="utf-8"))["words"]
    if not words:
        sys.exit("no words in " + a.words)
    groups = group_words(words, a.max_words)
    out = []
    for i, g in enumerate(groups):
        text = " ".join(w["word"] for w in g)
        if a.strip_punct:
            text = " ".join(t.rstrip(".,;:") for t in text.split())
        if not a.no_upper:
            text = text.upper()
        start = g[0]["start"]
        last_end = g[-1]["end"]
        nxt = groups[i + 1][0]["start"] if i + 1 < len(groups) else None
        end = nxt if nxt is not None and nxt - last_end <= PAUSE else last_end + 0.25
        out.append({"text": text, "start": round(start, 3), "end": round(end, 3)})
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"groups": out}, f, indent=1, ensure_ascii=False)
    print(f"wrote {a.out}: {len(out)} captions from {len(words)} words")


if __name__ == "__main__":
    main()
