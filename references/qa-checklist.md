# QA checklist (before calling a short done)

Run `scripts/qa_video.py out/short.mp4 --plan plan.json` first, then look at `out/contact.jpg` and the video itself.

## Technical
- [ ] 1080x1920, the plan's fps, H.264 yuv420p + AAC (qa_video.py)
- [ ] Duration matches the plan; nothing cut at the end (qa_video.py)
- [ ] Loudness about -14 LUFS, true peak under -1 dBFS (qa_video.py)
- [ ] First frame is not black and already shows the hook

## Picture
- [ ] Every text and face inside the safe zone; nothing under the right-hand buttons
- [ ] Captions never cover a face or the object being talked about
- [ ] The picture changes at least every 3.5 s; no frozen holds
- [ ] Text is big enough to read on a phone at arm's length (title 90 px+, captions 70 px+ at 1080 wide)
- [ ] No spelling mistakes in on-screen text (names and numbers checked against `SCRIPT.md`)

## Sound
- [ ] Voice clear over music everywhere; music never louder than the voice
- [ ] Sound effects land on their picture change, not before
- [ ] No clicks at cuts; no long silences

## Story
- [ ] The hook is said in the first 2.5 s and shown in the first frame
- [ ] Every sentence has a matching picture
- [ ] The payoff is clear; the short stops right after it
- [ ] Sound-off test: muted, the captions and pictures still tell the story

## Rights
- [ ] Every asset is in `assets/CREDITS.md` with a licence that allows this use
- [ ] Every fact in the narration has a source in `SCRIPT.md`

Report to the user which items you checked by looking and which a script checked.
