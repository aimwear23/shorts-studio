#!/usr/bin/env python3
"""Voice-over for SCRIPT.md with free voices -> audio/voice.wav + audio/words.json (word timings for captions).

Engines (pick with --engine):
  kokoro      local, free, Apache-2.0 model, very natural (default)   pip install kokoro-onnx soundfile
  piper       local, free, GPL tool, check each voice's licence       pip install piper-tts
  edge        Microsoft Edge online voices via edge-tts, unofficial   pip install edge-tts
  elevenlabs  ElevenLabs API with YOUR key (free plan: 10k credits a month, non-commercial, attribution)

Examples:
  python3 voiceover.py SCRIPT.md --list-voices                         # kokoro voices
  python3 voiceover.py SCRIPT.md --voice af_heart --line 1 --out /tmp/hook.wav   # audition the hook
  python3 voiceover.py SCRIPT.md --voice am_michael                    # whole narration
  python3 voiceover.py SCRIPT.md --engine elevenlabs --voice-id <id>   # needs ELEVENLABS_API_KEY in .env
  python3 voiceover.py SCRIPT.md --engine edge --voice en-US-AriaNeural

Word timings: elevenlabs and edge return exact word times. kokoro and piper are voiced line by line, so line starts
are exact and words inside a line are estimated by length; run word_timings.py afterwards for exact times if
faster-whisper is installed.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
KOKORO_LANG = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "h": "hi", "i": "it", "j": "ja", "p": "pt-br",
               "z": "cmn"}


# ---------------------------------------------------------------- script and timing helpers
def narration(path):
    lines, inside = [], False
    for raw in open(path, encoding="utf-8").read().splitlines():
        line = raw.strip()
        if line.startswith("## "):
            inside = line[3:].strip().lower().startswith("narration")
            continue
        if inside and line and not line.startswith("<!--"):
            spoken = line.split(" | ")[0].strip()
            if spoken:
                lines.append(spoken)
    return lines


def spread(words, t0, t1):
    """estimate word times inside one spoken line by word length (and a pause after punctuation)."""
    if not words:
        return []
    weights = [max(2, len(re.sub(r"[^\w']", "", w))) + (2 if w[-1:] in ",;:" else 0) for w in words]
    total, t, out = sum(weights), t0, []
    for w, wt in zip(words, weights):
        d = (t1 - t0) * wt / total
        out.append({"word": w, "start": round(t, 3), "end": round(t + d * 0.92, 3)})
        t += d
    return out


def trimmed_bounds(samples, sr, thresh=0.01):
    """first and last sample louder than thresh (Kokoro/Piper add a little silence around each line)."""
    import numpy as np
    loud = np.nonzero(np.abs(samples) > thresh)[0]
    if not len(loud):
        return 0.0, len(samples) / sr
    return loud[0] / sr, loud[-1] / sr


def write_outputs(samples, sr, words, out, words_out, method):
    import numpy as np
    import soundfile as sf
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    sf.write(out, np.asarray(samples, dtype=np.float32), sr)
    dur = len(samples) / sr
    if words_out:
        os.makedirs(os.path.dirname(words_out) or ".", exist_ok=True)
        json.dump({"words": words, "duration": round(dur, 3), "method": method}, open(words_out, "w", encoding="utf-8"),
                  indent=1, ensure_ascii=False)
    print(f"wrote {out} ({dur:.2f} s)" + (f" and {words_out} ({len(words)} words, {method})" if words_out else ""))


def line_by_line(lines, synth, gap):
    """voice each line, join with a short gap, and keep exact line start/end times."""
    import numpy as np
    parts, words, t, sr = [], [], 0.0, None
    for i, line in enumerate(lines):
        samples, sr = synth(line)
        samples = np.asarray(samples, dtype=np.float32).reshape(-1)
        a, b = trimmed_bounds(samples, sr)
        words += spread(line.split(), t + a, t + b)
        parts.append(samples)
        t += len(samples) / sr
        if i < len(lines) - 1:
            parts.append(np.zeros(int(gap * sr), dtype=np.float32))
            t += gap
    return np.concatenate(parts), sr, words


def need(mod, pip_name):
    try:
        return __import__(mod)
    except ImportError:
        sys.exit(f"{mod} is not installed. Run: pip install {pip_name}")


# ---------------------------------------------------------------- engines
def kokoro_engine(a, lines):
    need("soundfile", "soundfile")
    kok = need("kokoro_onnx", "kokoro-onnx soundfile")
    d = os.path.expanduser(a.model_dir)
    missing = [f for f in KOKORO_FILES if not os.path.exists(os.path.join(d, f))]
    if missing:
        if not a.download:
            sys.exit(f"Kokoro model files are missing in {d} (about 350 MB from the kokoro-onnx GitHub releases).\n"
                     f"Run again with --download, or fetch them yourself:\n" +
                     "\n".join(f"  {KOKORO_FILES[f]}" for f in missing))
        os.makedirs(d, exist_ok=True)
        for f in missing:
            print("downloading", KOKORO_FILES[f])
            urllib.request.urlretrieve(KOKORO_FILES[f], os.path.join(d, f + ".part"))
            os.replace(os.path.join(d, f + ".part"), os.path.join(d, f))
    k = kok.Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
    if a.list_voices:
        print("\n".join(sorted(k.get_voices())))
        sys.exit(0)
    lang = a.lang or KOKORO_LANG.get(a.voice[:1], "en-us")
    return line_by_line(lines, lambda s: k.create(s, voice=a.voice, speed=a.speed, lang=lang), a.gap) + ("lines+estimate",)


def piper_engine(a, lines):
    sf = need("soundfile", "soundfile")
    need("piper", "piper-tts")

    def synth(text):
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, "line.wav")
            cmd = [sys.executable, "-m", "piper", "-m", a.voice, "-f", wav]
            if a.model_dir:
                cmd += ["--data-dir", os.path.expanduser(a.model_dir)]
            subprocess.run(cmd + ["--", text], check=True, capture_output=True)
            data, sr = sf.read(wav, dtype="float32")
            return (data if data.ndim == 1 else data.mean(axis=1)), sr
    return line_by_line(lines, synth, a.gap) + ("lines+estimate",)


def edge_engine(a, lines):
    import asyncio
    sf = need("soundfile", "soundfile")
    edge_tts = need("edge_tts", "edge-tts")
    text = " ".join(lines)

    async def run(mp3):
        words = []
        com = edge_tts.Communicate(text, a.voice, rate=f"{int((a.speed - 1) * 100):+d}%", boundary="WordBoundary")
        with open(mp3, "wb") as f:
            async for chunk in com.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    s = chunk["offset"] / 1e7
                    words.append({"word": chunk["text"], "start": round(s, 3), "end": round(s + chunk["duration"] / 1e7, 3)})
        return words

    with tempfile.TemporaryDirectory() as tmp:
        mp3, wav = os.path.join(tmp, "v.mp3"), os.path.join(tmp, "v.wav")
        words = asyncio.run(run(mp3))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", wav], check=True)
        data, sr = sf.read(wav, dtype="float32")
    return data, sr, respell(words, text.split()), "edge word boundaries"


def load_env_key(name, script_path):
    if os.environ.get(name):
        return os.environ[name]
    for folder in (os.path.dirname(os.path.abspath(script_path)), os.getcwd()):
        env = os.path.join(folder, ".env")
        if os.path.exists(env):
            for line in open(env, encoding="utf-8"):
                k, _, v = line.strip().partition("=")
                if k.strip() == name:
                    return v.strip().strip('"').strip("'")
    return None


def elevenlabs_engine(a, lines):
    sf = need("soundfile", "soundfile")
    key = load_env_key("ELEVENLABS_API_KEY", a.script)
    if not key:
        sys.exit("ELEVENLABS_API_KEY not found. Put ELEVENLABS_API_KEY=... in a .env file next to SCRIPT.md "
                 "(never commit it), or set the environment variable.")
    if not a.voice_id:
        sys.exit("--voice-id is needed: copy a voice's ID from the ElevenLabs voice library or your My Voices page")
    text = " ".join(lines)
    body = json.dumps({"text": text, "model_id": a.model, "voice_settings": {"stability": 0.5, "similarity_boost": 0.75,
                                                                               "speed": a.speed}}).encode()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{a.voice_id}/with-timestamps?output_format=mp3_44100_128"
    req = urllib.request.Request(url, data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        res = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs answered {e.code}: {e.read()[:300].decode(errors='replace')}")
    al = res.get("alignment") or res.get("normalized_alignment") or {}
    chars, starts, ends = al.get("characters", []), al.get("character_start_times_seconds", []), \
        al.get("character_end_times_seconds", [])
    words, cur, ws, we = [], "", None, None
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur:
                words.append({"word": cur, "start": round(ws, 3), "end": round(we, 3)})
            cur, ws = "", None
            continue
        cur += ch
        ws = s if ws is None else ws
        we = e
    if cur:
        words.append({"word": cur, "start": round(ws, 3), "end": round(we, 3)})
    with tempfile.TemporaryDirectory() as tmp:
        mp3, wav = os.path.join(tmp, "v.mp3"), os.path.join(tmp, "v.wav")
        open(mp3, "wb").write(base64.b64decode(res["audio_base64"]))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", wav], check=True)
        data, sr = sf.read(wav, dtype="float32")
    print(f"used about {len(text)} ElevenLabs credits (1 per character on most models)")
    return data, sr, words, "elevenlabs alignment"


def respell(timed, script):
    """keep the script's spelling (names, numbers) where the engine's words line up with it."""
    if len(timed) == len(script):
        for t, w in zip(timed, script):
            t["word"] = w
    return timed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script")
    ap.add_argument("--engine", default="kokoro", choices=["kokoro", "piper", "edge", "elevenlabs"])
    ap.add_argument("--voice", default=None, help="kokoro: af_heart; piper: en_US-lessac-medium; edge: en-US-AriaNeural")
    ap.add_argument("--voice-id", default=None, help="elevenlabs voice ID")
    ap.add_argument("--model", default="eleven_multilingual_v2", help="elevenlabs model")
    ap.add_argument("--lang", default=None, help="kokoro language, e.g. en-us, en-gb, hi (default from the voice)")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--gap", type=float, default=0.22, help="pause between lines, seconds (kokoro, piper)")
    ap.add_argument("--line", type=int, default=None, help="only this narration line (1-based), to audition voices")
    ap.add_argument("--model-dir", default="~/.cache/shorts-studio/kokoro", help="where model files live")
    ap.add_argument("--download", action="store_true", help="kokoro: download the model files if missing (~350 MB)")
    ap.add_argument("--list-voices", action="store_true")
    ap.add_argument("--out", default=None, help="default: audio/voice.wav next to SCRIPT.md")
    ap.add_argument("--words", default=None, help="default: audio/words.json next to SCRIPT.md (skipped with --line)")
    a = ap.parse_args()
    a.voice = a.voice or {"kokoro": "af_heart", "piper": "en_US-lessac-medium", "edge": "en-US-AriaNeural"}.get(a.engine)
    if a.engine == "piper" and a.model_dir == ap.get_default("model_dir"):
        a.model_dir = None

    if a.list_voices and a.engine == "kokoro":
        kokoro_engine(a, [])
    lines = narration(a.script)
    if not lines:
        sys.exit("no lines under '## Narration' in " + a.script)
    if a.line:
        lines = [lines[a.line - 1]]
    base = os.path.dirname(os.path.abspath(a.script))
    out = a.out or os.path.join(base, "audio", "voice.wav")
    words_out = None if a.line else (a.words or os.path.join(base, "audio", "words.json"))
    engine = {"kokoro": kokoro_engine, "piper": piper_engine, "edge": edge_engine, "elevenlabs": elevenlabs_engine}[a.engine]
    samples, sr, words, method = engine(a, lines)
    write_outputs(samples, sr, words, out, words_out, method)


if __name__ == "__main__":
    main()
