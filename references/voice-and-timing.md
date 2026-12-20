# Voice-over and word timings

One script does every engine: `scripts/voiceover.py SCRIPT.md --engine <engine>` writes `audio/voice.wav` and
`audio/words.json` (the word timings captions and lip-sync use).

## Options (checked December 2026; terms change, so check again before publishing)

| Engine | Cost | Can you monetise the video? | Quality | Word timings | Notes |
|---|---|---|---|---|---|
| **Own voice** | free | yes | best for retention | `word_timings.py` | record a line at a time, see below |
| **`kokoro`** (default) | free, runs on your computer | yes: model Apache-2.0, runner MIT | very natural, 50+ voices in 9 languages | line starts exact, words estimated (exact with `word_timings.py`) | `pip install kokoro-onnx soundfile`; one-time ~350 MB model download from the kokoro-onnx GitHub releases |
| **`piper`** | free, local | the tool is GPL (doesn't affect your audio); **each voice has its own licence, some are non-commercial** | clear, a bit flatter | as Kokoro | `pip install piper-tts`, voices download from Hugging Face |
| **`edge`** | free, online | unclear: it uses Microsoft Edge's read-aloud service through an unofficial library (`edge-tts`, LGPL/MIT); Microsoft doesn't license that service for other apps, and it can stop working | natural, many languages | exact | `pip install edge-tts`; fine for practice and personal videos, not recommended for a monetised channel |
| **`elevenlabs`** | free plan: 10,000 credits a month (about 10 minutes of speech; 1 credit per character on most models) | **free plan: non-commercial only, and ElevenLabs must be credited**; a paid plan (Starter and up) adds a commercial licence | most expressive | exact | needs the user's own API key in `.env` |

Ask before downloading a model (Kokoro ~350 MB) or installing packages on the user's computer.

## Kokoro (default)

```bash
pip install kokoro-onnx soundfile
python3 scripts/voiceover.py SCRIPT.md --download --list-voices         # first run downloads the model, lists voices
python3 scripts/voiceover.py SCRIPT.md --voice af_heart --line 1 --out out/try-af_heart.wav   # audition the hook
python3 scripts/voiceover.py SCRIPT.md --voice af_heart                 # the whole narration
```
Voice names start with language and gender: `a` American English, `b` British English, `h` Hindi, `e` Spanish,
`f` French, `i` Italian, `j` Japanese, `p` Brazilian Portuguese, `z` Mandarin; then `f`/`m`. Popular English voices:
`af_heart`, `af_bella`, `am_michael`, `am_fenrir`, `bf_emma`, `bm_george`. Let the user pick from 2-3 auditions.
`--speed 1.1` for a faster read; `--gap` sets the pause between lines.

## ElevenLabs free plan

1. The user makes a free account at elevenlabs.io and creates an API key in their profile (the key is theirs; never
   ask them to paste it in chat, and never put it in the plan, a commit or a log).
2. They put it in a `.env` file next to `SCRIPT.md`: `ELEVENLABS_API_KEY=...` (`.env` is in `.gitignore`).
3. Pick a voice in the ElevenLabs voice library and copy its voice ID.
4. `python3 scripts/voiceover.py SCRIPT.md --engine elevenlabs --voice-id <id>`
   (`--model eleven_flash_v2_5` is cheaper and faster; `eleven_multilingual_v2` is the default).
5. On the free plan, add "Voice: ElevenLabs" to the video description and don't monetise it. Say this to the user.

A 40 s short is about 600 characters, so the free plan covers roughly 15 shorts a month.

## Piper and Edge

```bash
pip install piper-tts && python3 -m piper.download_voices en_US-lessac-medium
python3 scripts/voiceover.py SCRIPT.md --engine piper --voice en_US-lessac-medium

pip install edge-tts && edge-tts --list-voices
python3 scripts/voiceover.py SCRIPT.md --engine edge --voice en-US-AriaNeural
```

## Writing for a synthetic voice

- **Write numbers as words.** Text-to-speech reads "1831" as "one thousand eight hundred thirty-one". Write
  "eighteen thirty-one", "seventy-four", "three point five". `check_script.py` warns about digits.
- Spell unusual names the way they sound if the voice gets them wrong ("Broughton" -> "Brawton"), and keep the real
  spelling for on-screen text.
- Short sentences sound more natural than long ones; a comma gives a small pause, a full stop a longer one.

## Recording your own voice

- Read from `SCRIPT.md`, one line at a time, with a short pause between lines. Mistakes: pause, re-read the line.
- Clean it once: `ffmpeg -i raw.wav -af "highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3,loudnorm" audio/voice.wav`
- Trim silence at the start and end; keep pauses between sentences under 0.4 s.

## Word timings

`voiceover.py` already writes `audio/words.json`. For exact word times with your own voice, Kokoro or Piper:
```bash
pip install faster-whisper                       # MIT, local; first run downloads a model
python3 scripts/word_timings.py audio/voice.wav --script SCRIPT.md --out audio/words.json
```
- `--script` copies the script's spelling onto whisper's words where they line up.
- No whisper possible: `--even` spreads the words over the audio by length (captions drift; say so).
- After timings, cut scenes on line starts: a scene starts on the first word it illustrates.
