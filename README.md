# roni-video-edit-skill

**Raw talking-head clips in, finished reel out.** A Claude skill that edits Bangla (or English) footage into a
ready-to-post 9:16 reel or a 16:9 client promo. You never open an editor: you drop your clips, review a phone copy,
give notes, and every revision is a re-render of about two minutes.

Built and maintained by **[Nayamul Roni](https://nayamulroni.com)**, Software Engineer.

## What it can do

**Vertical reels (9:16)**
- Picks the cleanest take of every line across all your clips and rebuilds the script from them
- Cuts dead air and pauses, frame exact, with a check of every cut in the final render
- Punches in from the 4K original when two shots in a row share an angle
- Accurate Bangla captions, matched to a written script so spelling is right and English words stay in English
- Words behind your head: you are cut out of the background and the big words sit behind you
- Three designed looks:
  - **Bold**: large kinetic words behind the head
  - **Cool girl**: warm grade, yellow serif italic, your own reels orbiting you
  - **Cool dude**: dark editorial, tracked caps with serif
- Animated inserts built in parallel: an app on screen, a file scroll, your Instagram profile follow on the CTA
- Subtle sound design: whoosh on layout changes, soft ticks on list items, one accent on the offer
- Everything kept inside the Instagram Reels safe zone

**Landscape client footage (16:9)**
- Full-frame promo, no canvas and no border
- Converts iPhone HDR to normal colour and keeps the footage looking like the original
- Captions placed beside the speaker on the empty side of each shot
- Words and shapes behind the speaker on key lines, split-screen graphics
- Pulls the client logo, brand colour and contact line from their website
- Closing contact card with real branches on a simple map
- Optional soft original music bed, sitting low under the voice
- Voice cleanup that reduces background noise without swallowing quiet words

**Bangla first**
- Dedicated Bangla speech model with cleanup of invented words (`scripts/speech.py`)
- Bangla fonts and type rules for every look (`references/bangla.md`)
- Mixed Bangla and English clips handled with a second English pass

**Runs anywhere**
- macOS, Linux and Windows. Setup detects the machine and writes the exact commands for it
- Fallback renderer for machines without a GPU (`scripts/render_parts.py`)
- Works in a cloud workspace too, with clips sent as attachments

## Not for
Podcasts or long YouTube edits.

## Install

Clone it into your Claude skills folder:

```bash
git clone https://github.com/nayamulroni/video-edit-skill ~/.claude/skills/roni-video-edit-skill
```

On Windows the folder is `C:/Users/<name>/.claude/skills/roni-video-edit-skill`.

**Requirements:** ffmpeg, Node 22+ and Python 3.10+. The first run checks all three and prints the exact fix for
your machine if something is missing. Six free sound effects are downloaded on first run.

## Use

Run `/roni-video-edit-skill` and point it at your clips, or just say:

- "edit these clips"
- "make a Bangla reel"
- "ei clip gula edit koro"
- "রিল বানাও"

The first run takes about two minutes of setup: your name, Instagram handle, language, default look and where your
clips land. After that the flow is: intake, pick takes, assemble, captions, cutout, inserts, build, render, check,
deliver. You get a 720p phone copy and the full-quality render, and every version is kept.

## What is inside

| Folder | What it holds |
|---|---|
| `SKILL.md` | The full workflow, hard rules and defaults learned from real client feedback |
| `scripts/` | Setup, ingest, assemble, transcription, cutout, head position, render and cut checks |
| `assets/template/` | The reel build, the landscape build and the bundled fonts |
| `assets/overlay-examples/` | Example animated inserts (desktop app, file scroll, Instagram follow) |
| `references/` | Bangla rules, the three looks, layout and safe zone, overlays, known traps |
| `tests/` | `python3 tests/test_platform.py` and `python3 tests/test_speech.py` |

## Credits

- **Bangla edition, landscape mode, cross-platform setup and no-GPU rendering:**
  Nayamul Roni, [nayamulroni.com](https://nayamulroni.com)
- **Inspired by** [video-edit](https://github.com/tenfoldmarc/video-edit-skill) by @tenfoldmarc
- **Speech model:** OmiKhan/bangla-asr-whisper-medium-ct2 (Apache-2.0)
- **Rendering:** HyperFrames
- **Fonts:** SIL Open Font License 1.1, see `assets/template/assets/fonts/OFL.txt`
- **Sound effects:** Pixabay Content License, downloaded at setup and not stored in this repo

These credits live in this repo only. Nothing is added to your videos: no watermark, no "made with" line and no
author credit in any render.

## Contact

Nayamul Roni
Website: [nayamulroni.com](https://nayamulroni.com)
Portfolio: [nayamul.design](https://nayamul.design)
