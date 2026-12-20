#!/usr/bin/env python3
"""Mix voice + music + sound effects from plan.json into audio.mix (48 kHz stereo WAV), loudness about -14 LUFS.

  python3 mix_audio.py plan.json [--lufs -14] [--no-duck]

The voice is kept as recorded. Music is lowered by audio.music.gainDb (default -20 dB) and ducked further while the
voice speaks. Each scene's sfx play at scene.start + sfx.at with their gainDb (default -6 dB). Needs ffmpeg.
"""
import argparse
import json
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--no-duck", action="store_true")
    a = ap.parse_args()

    root = os.path.dirname(os.path.abspath(a.plan))
    plan = json.load(open(a.plan, encoding="utf-8"))
    p = lambda rel: os.path.join(root, rel)
    total = float(plan["scenes"][-1]["end"])
    out = p(plan["audio"]["mix"])
    os.makedirs(os.path.dirname(out), exist_ok=True)

    args = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", p(plan["audio"]["voice"])]
    fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    chains, mix_inputs, idx = [], [], 1
    music = plan["audio"].get("music")
    duck = music and music.get("duck", True) and not a.no_duck
    chains.append(f"[0:a]{fmt},apad[vpad]")
    if duck:
        chains.append("[vpad]asplit=2[voice][vkey]")
    else:
        chains.append("[vpad]anull[voice]")
    mix_inputs.append("[voice]")

    if music:
        args += ["-stream_loop", "-1", "-i", p(music["file"])]
        g = float(music.get("gainDb", -20))
        chains.append(f"[{idx}:a]{fmt},volume={g}dB,afade=t=out:st={max(0, total - 1.2):.3f}:d=1.2[mus]")
        if duck:
            chains.append("[mus][vkey]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[musd]")
            mix_inputs.append("[musd]")
        else:
            mix_inputs.append("[mus]")
        idx += 1

    for s in plan["scenes"]:
        for fx in s.get("sfx", []):
            at_ms = int(round((float(s["start"]) + float(fx.get("at", 0))) * 1000))
            args += ["-i", p(fx["file"])]
            g = float(fx.get("gainDb", -6))
            chains.append(f"[{idx}:a]{fmt},volume={g}dB,adelay={at_ms}|{at_ms}[sfx{idx}]")
            mix_inputs.append(f"[sfx{idx}]")
            idx += 1

    chains.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first,"
                  f"atrim=0:{total:.3f},loudnorm=I={a.lufs}:TP=-1.5:LRA=11,{fmt},"
                  f"asetpts=N/SR/TB,apad=whole_dur={total:.3f},atrim=0:{total:.3f}[out]")
    args += ["-filter_complex", ";".join(chains), "-map", "[out]", "-t", f"{total:.3f}", "-c:a", "pcm_s16le", out]
    r = subprocess.run(args)
    if r.returncode != 0:
        sys.exit("ffmpeg failed; check that every audio file in plan.json plays")
    print(f"wrote {plan['audio']['mix']} ({total:.2f} s, {len(mix_inputs)} tracks, target {a.lufs} LUFS)")


if __name__ == "__main__":
    main()
