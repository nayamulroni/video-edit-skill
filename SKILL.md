---
name: "roni-video-edit-skill"
description: "Edits raw vertical Bangla (or English) talking-head clips into a finished 9:16 reel: best takes, dead air cut, accurate Bangla captions, words behind the head, three looks (bold, cool girl, cool dude), motion graphics and sound. Also edits landscape client footage into a 16:9 full-frame promo with in-picture captions and split-screen graphics. Use for 'edit these clips', 'make a Bangla reel', 'ei clip gula edit koro', 'রিল বানাও' or /roni-video-edit-skill. Prefer it over video-edit when the speech is Bangla. Not for podcasts or long YouTube edits."
---

# /roni-video-edit-skill

Raw clips in, finished reel out. The user never opens an editor: they review a phone copy and give notes; every
round is a ~2 minute re-render.

Bangla is the default language. **Read `references/bangla.md` first for any Bangla reel.**

Read before building: `references/looks.md` (the three looks, exact values), `references/layout.md` (safe zone,
placement, behind-head formula), `references/gotchas.md` (every trap already hit once). Read
`references/overlays.md` when the script calls for an animated insert.

Works on macOS, Linux and Windows. setup.py detects the machine at the start of every run and every command below
comes from that record, so never guess paths or shells: see "This machine" right after Step 0.

## Step 0: First-time setup (runs once)

`SK` is this skill's folder (the one holding this SKILL.md), as a full path. Usually `~/.claude/skills/roni-video-edit-skill`;
on Windows that is `C:/Users/<name>/.claude/skills/roni-video-edit-skill`.

Look for `SK/config.json`.

**If it exists:** load it (name, instagram handle, default look, folders), run the setup script exactly as in
step 3 below (a few seconds: it only checks, and repairs the environment after an update), read "This machine",
and go to Step 1 once it prints READY.

**If it does not exist:**
1. Say: "Welcome to /roni-video-edit-skill! Let's get you set up. This takes about 2 minutes and only happens once."
2. Ask, in one message:
   - Your name (used on your Instagram profile insert; suggest "Nayamul Roni")
   - Your Instagram handle (for your profile insert and to pull your reels for the orbit effect)
   - Language you speak in the clips (default Bangla, `bn`; English is `en`)
   - Default look: **bold** (kinetic words behind your head), **cool girl** (warm, yellow serif italic, your reels
     orbiting you) or **cool dude** (dark editorial, tracked caps + serif). Offer bold if they are unsure.
   - Where your raw clips usually land (default `~/Downloads`) and where projects should live (default `~/reel-edits`)
3. Run the setup script with whichever Python the machine has. Try these in order until one prints STATUS lines:
   `python3 "SK/scripts/setup.py"`, then `python "SK/scripts/setup.py"`, then `py -3 "SK/scripts/setup.py"`.
   (On Windows `python3` is often a Microsoft Store stub that prints "Python was not found": just try the next one.)
   None of them runs: Python is missing. Give the fix for their system and stop (Windows:
   `winget install --id Python.Python.3.12 -e`, Mac: `brew install python`, Linux: `sudo apt install python3 python3-venv`).
   Then read the STATUS lines:
   - ffmpeg / node / python venv MISSING: the line ends with the exact fix for THIS machine (winget on Windows,
     brew on Mac, apt on Linux). Give it to the user and stop until the script prints READY.
   - Windows: the user pastes the winget lines into their own PowerShell window (winget asks them to agree to its
     terms the first time), then quits Claude Code completely and reopens it, or the new programs are not found.
   - The script downloads the 6 sound effects itself. If it still reports them MISSING (offline), that is optional:
     the reel just has no SFX until they are added.
4. Optional, Apify (pulls reels and profile stats automatically): try a simple Apify MCP call. If it is not
   connected, say it is optional and how to add it:
   1. Create a free account at https://apify.com and copy the API token from Settings > API & Integrations.
   2. In a terminal, paste this one line with the token in place of YOUR_TOKEN:
      `claude mcp add apify -e APIFY_TOKEN=YOUR_TOKEN -- npx -y @apify/actors-mcp-server`
      (heads up: Claude Code stores the token in plain text in `~/.claude.json`; keep that file private).
   3. Reopen Claude and run /roni-video-edit-skill again.
   Without Apify, the skill asks them to drop their reel files into the project instead.
5. Save `SK/config.json` (no secrets, ever):
   ```json
   {"name": "Nayamul Roni", "language": "bn", "instagram": "handle-without-@", "defaultLook": "bold", "clipsDir": "~/Downloads",
    "projectsDir": "~/reel-edits", "setupComplete": true, "setupDate": "YYYY-MM-DD"}
   ```
6. Say: "Setup complete! Running /roni-video-edit-skill now..." and continue.

### Running in a cloud workspace (Claude chat, no local computer)
- The skill folder can be read-only and is not kept between chats: copy the whole folder to the working directory and
  use the copy as `SK`. Ask only for what this reel needs (handle, look) and skip the folder questions.
- Clips are the files the user attached. Send the phone copy and the full render back as files.
- No GPU: the cutout takes ~1 s per frame (a 25 s reel is ~12 min) and `HF render` can stall. Use render_parts.py
  (step 7). Say so up front and run long steps in the background with progress checks.

## This machine (read on every run)

Read `SK/.platform.json`, written by setup.py. It records the OS (`os`: macos, linux or windows), the CPU and the
exact commands for this computer:
- `PY` = its `python` value: the skill's own Python (`.venv/bin/python` on Mac and Linux,
  `.venv/Scripts/python.exe` on Windows). Run EVERY Python script of this skill with it, never a bare `python3`.
- `HF` = `PY "SK/scripts/hf.py"`: starts the pinned HyperFrames (`npx --yes hyperframes@0.8.34 ...`) with the
  right Node on any OS. No `nvm use`, no `npx.cmd` trouble.
- `cutout`: `CoreML` (Apple Silicon) or `CPU` (Windows, Linux, Intel Macs: no GPU help, so the cutout step is the
  slow one; say so, run it in the background and keep building).

setup.py rewrites this file on every run (Step 0), so it is always current. File missing, or `PY` no longer
exists: setup did not run or did not reach READY; run it as in Step 0.3 and follow its fix.

One command style that works in zsh, bash, Git Bash and PowerShell:
- Full paths in double quotes with forward slashes (fine on Windows too): `"PY" "SK/scripts/ingest.py" "<project>"`.
- In PowerShell (Windows without Git for Windows, or whenever the PowerShell tool is the one you have) put `&` in
  front: `& "PY" "SK/scripts/ingest.py" "<project>"`.
- One command per call. No `&&`, no `VAR=1 command`, no `~` inside arguments, no `source`, no `zsh`.
- `ffmpeg` and `ffprobe` are on PATH on every OS (setup checks it), so one-off ffmpeg commands are the same everywhere.

## Hard rules
1. Everything inside the Reels safe zone: top 220, bottom 450 (nothing below y 1470), sides 35, right 100 from y 1155.
   (16:9 output: keep text 60px from every edge instead.)
2. Never cover the face with text or cards. Behind-head words show at least ~70% of each letter.
3. Captions say what was actually said, in correct Bangla spelling. In English, fix Whisper's mishearings of names and keywords ("Claude" often comes out
   as "cloud"/"claws", "skill" as "scale"). No em dashes in on-screen text.
4. Sound effects subtle (template `SFX_GAIN = 0.75` of the base volumes), never louder than the voice. "Not too many
   sounds": one whoosh per layout change, one soft tick per list item, one accent on the offer, all at .10-.16.
   Music only when asked, about 20 dB under the voice (`MUSIC_VOL = 0.2` with `scripts/music_bed.py`).
5. Credit other creators on screen (@handle) whenever their reels appear. Real numbers on the user's own profile;
   anything else (commenters, chat history) is a generic placeholder, never a real person, never fabricated proof.
6. Prove cuts from the final render, not from snapshots.
7. Never delete the user's files. Originals are read, never modified.
8. No credit for this skill or its authors in any video output: no watermark, no "made with" or "edited by" line,
   no author handle. Those credits belong in the repo README only.

## Workflow

### 1. Intake
- Clips: the files the user names, else the newest video files in `clipsDir`. Create `<projectsDir>/<short-slug>/`.
- Several files and some are a style reference: look at a contact sheet of EVERY file before anything else and sort
  them. A finished edit (captions burned in, a "comment X" wrapper, someone else's face) is the reference; the plain
  footage is the raw clip. Say in one line which is which. A reference that sits inside a white presentation frame
  ("Edited by ...", a small copy of the source under it) shows the edit INSIDE that frame: copy the inner edit
  (caption style, cards, split layouts), never the frame around it.
- Output shape follows the raw footage unless the user says otherwise: vertical clips -> 9:16 reel; landscape
  footage -> 16:9 full frame, no canvas, no border (the landscape look in `references/looks.md`). Do not put
  landscape footage in a card on a 9:16 page unless the user asks for a vertical version.
- A client or brand is named (or a site link is given): fetch the site, take the logo, the brand colour
  (`theme-color`, CSS) and the contact line, and use them for accents, a small logo bug and the CTA.
  (`~` in config.json is the user's home folder, `C:/Users/<name>` on Windows. The skill's scripts expand it.)
- Reference links (IG reels, Pinterest pins) for a style: download them and look at frames before designing anything
  (see overlays.md for how to fetch them).

### 2. Ingest
```bash
PY SK/scripts/ingest.py <project> <clips or folder> [--newest 5] [--lang bn|en]
```
Language comes from config.json (Bangla if unset). Look at `work/sheets.jpg` (setups and angles) and read `transcript.txt` (per-clip lines, words with times, speech map).

### 3. Pick takes -> `<project>/edl.json`
- Rebuild the script from the takes: people repeat a line until it lands. Use the LAST complete clean take unless
  the user says otherwise ("the better section starts at 0:47" means one continuous take from there).
- In/out points from the speech map: start ~0.05-0.07s before the first word, end at the silence start after the
  last word. Kill dead air between sections; confirm short pauses with silencedetect before trimming (Whisper can
  invent a leading word at a cut).
- Two segments in a row from the same angle: punch one in (zoom 1.3-1.9 from the 4K original, cx/cy on the chest).
- English clips, unsure words (keyword, CTA trigger): re-transcribe that snippet with medium.en and a prompt containing the names.
- Format: `[{"id": "hook", "clip": "c1", "in": 12.66, "out": 15.72, "zoom": 1.0, "cx": 0.5, "cy": 0.5, "line": "..."}]`
- Post the EDL to the user as a short table (line, clip, look per section) and keep going; do not wait.
- Bangla: write `script.txt` (the final spoken text, corrected spelling), show it to the user and wait for a yes.
  The cutout can run meanwhile.

### 4. Assemble, transcribe, cut out
```bash
PY SK/scripts/assemble.py <project>                 # aroll.mp4 clean 30fps CFR + segments.json with exact frames
PY SK/scripts/transcribe_cut.py <project> --script script.txt    # Bangla: always with the script, see bangla.md
PY SK/scripts/cutout.py <project>                   # run in background; asserts cutout frames == aroll frames
PY SK/scripts/headpos.py <project>                  # after the cutout: head/body position per segment
```
One cutout at a time (about 1.5 GB of RAM). It prints a progress line every 30 seconds.

### 4b. Landscape footage (16:9) or footage that was already cut
```bash
PY SK/scripts/assemble_card.py <project> --size 1920x1080 --look natural     # instead of assemble.py: full frame, original colours
python3 SK/scripts/music_bed.py <project>/work/bed.wav <seconds> --lift <second the groove starts>   # only if music is wanted
```
- One EDL entry per SHOT (find the cuts with ffmpeg `select='gt(scene,0.25)'`; a whip pan is not a cut). It converts
  iPhone HDR to normal colour by itself, keeps the audio untouched across shots and counts frames exactly.
- Captions sit beside the speaker on the empty side of each shot. Words and 2D shapes BEHIND the speaker are part of
  the look: cut out only the shots that need it (extract those frames to `assets/partA.mp4`, run
  `HF remove-background assets/partA.mp4 -o assets/subjectA.webm --quality best`, about 0.65 s a frame on CPU) and
  place each piece with its own `<video>` at that shot's start (`CUTOUTS` in the template). Measure the head from the
  alpha before placing a word. With a cutout on a machine without a GPU, render with `render_parts.py` straight away.
- Trim dead air in edl.json; the template takes every time as a SOURCE time and converts it with `C()`, so nothing is retyped.
- End on a contact card that holds 3-4 s after the last word: the client's real branches, number and site from their
  website (only the branches the user asks for), drawn as a simple map with pins.
- Build from `SK/assets/template/build_landscape.py` (copy it to the project as build.py). Its word times come from
  the transcript; when the footage is used whole, the ingest transcript times are already the cut's times.
- A clip that mixes Bangla and English: run the Bangla model AND a second pass with `small.en` on short chunks
  (4-8 s each, `condition_on_previous_text=False`); each model only gets its own language right.

### 5. Inserts in parallel (as soon as the EDL is locked)
For each animated insert the script calls for (an app on screen, the profile follow on the CTA, a file scroll),
spawn a sub-agent in the background with the brief template in `references/overlays.md`: fixed size, fixed
duration, beats locked to the word times, transparent webm out. Keep building the main edit while they work.

### 6. Build
Copy `SK/assets/template/` into the project (build.py, hyperframes.json, package.json, assets/fonts, assets/sfx),
then adapt build.py. It is the finished build of a real reel: keep the machinery, rewrite the content (its
docstring lists which is which).
- Which look where: `defaultLook` for the whole reel; a line that names a look switches its section.
- Orbit and profile grid use the user's own reels (overlays.md: Apify post scraper with their handle, or files they
  drop into `assets/reels/`).
- Iterate from the project folder: `HF lint` (0 errors), then `PY build.py --safe`, then
  `HF snapshot --at <10-20 moments> --no-end --describe false`. Read the contact sheets, fix layout, readability
  and safe zone. (`HF` picks the right Node by itself, so there is no `nvm use`.)
  A build.py copied from an older version of this skill ignores `--safe`: if the red guide is missing from the
  snapshots, build that project the old way, `SAFE=1 "PY" build.py` (such projects only exist on Mac and Linux).

### 7. Render and QA
```bash
PY build.py           # without --safe
HF render -o renders/<slug>-vN.mp4 --quality high      # ~1.5-2 min for a 25s reel on Apple Silicon
PY SK/scripts/check_cuts.py <project> renders/<slug>-vN.mp4 --phone
```
If `HF render` stops with "capture stalled: no frame progress" (seen on a machine without a GPU, where the transparent
cutout is too heavy), use the fallback. It renders 3 s parts and joins them; if it is interrupted, run it again to continue:
```bash
PY SK/scripts/render_parts.py <project> renders/<slug>-vN.mp4
```
Look at `work/cut_check.jpg`: every after-cut frame shows the new shot cleanly. Check audio peaks (`volumedetect`,
max around -2 to -5 dB) and the silence at section joins.

### 8. Deliver
Send or point to the phone copy (720p) and the full-quality render. Report in plain terms what changed and anything
that needs the user's call. Keep every version in `renders/`; back up `assets/` + `segments.json` to `work/vN/` before
re-assembling.

## Defaults that came out of real feedback (do not re-litigate)
- Change the grade and captions to create a look; do not replace the background with an AI-generated room.
- No film grain. Dark is fine, but keep the subject lit and skin from going red.
- Lead-in captions centred in front of the speaker read better than lines pinned to the left edge.
- Words behind the head are the signature move, but only when readable.
- Landscape client footage stays landscape and full frame. A branded 9:16 page with the video in a card was built
  once and rejected: "16:9, no frames".
- Colour: keep the footage looking like the original. `assemble_card.py --look natural` (the default) converts HDR
  to SDR at the brightness the phone shows and adds only a slight lift. The stylised `--look graded` (darker, teal
  shadows, warm skin) was accepted at first and then sent back as "dimmed out, faded, not normal". Compare a still of
  your result with a plain still of the source before rendering: the mean brightness should be within a few percent.
- Dark shading behind captions also reads as "faded": keep it to the text's own corner and under .6, and lean on a
  text shadow. On bright walls use the colour logo, on dark shots the white one (`LOGO_COLOUR` in the template).
- Changing the grade after a cutout: do not cut out again. Take the alpha of the old cutout and merge it onto the
  newly graded frames (`alphaextract` + `alphamerge`, VP9 `yuva420p`).
- "More interacting / viral": a hook sticker in the first second, doodles on the story beats (question marks, arrow,
  clock, thinking dots), a word or shape behind the speaker on every key line, a counter on list items, a progress
  line on top, a slow drift on every shot and a punch on the big words.
- The logo goes on the picture without a white box: white version with a soft shadow, colour version on light pages.
- "Reduce noise" is about the voice track. FFT denoise alone was sent back twice ("background noise is too much").
  Use the speech model, but not at full strength: get `bd.rnnn` from github.com/GregorR/rnnoise-models and run
  `highpass=f=90,arnndn=m=bd.rnnn:mix=0.65,afftdn=nr=10:nf=-46` on the whole source track, then a fixed gain (not
  loudnorm, which lifts the noise back up) and a limiter. No gate. At `mix=1` with a gate the voice "faded in
  important places": it swallowed quiet words in 23 places, the price among them. Always run
  `python3 SK/scripts/voice_dips.py source.wav cleaned.wav "label"` and read the list before rendering.
  Cut the cleaned track with the same frame-exact segment times and swap it into aroll.mp4 with `-c:v copy`
  (never `-shortest`: it drops the last frames).
- A sound-only fix needs no re-render: remix with `render_parts.mix_audio()` from index.html and mux it onto the
  finished picture with `-c:v copy`.
- A whole edit was rejected as "graphics and fonts need to be more perfect". What fixed it: one accent colour, a new
  font pair, fewer but larger elements, captions on the empty side instead of the middle, giant words that clear the
  logo, light pages with one illustration each instead of a busy split screen, and no progress bar.
- Contact card: short (about 3 s), few lines. Map pins must come from real coordinates; a made-up layout was called wrong.
- Music: "corporate, matching the script, low". `music_bed.py` now makes that; keep it around 0.24.
- The safe-zone guide in snapshots is red: if the user can see your working frames, say it is not part of the video.

---
By Nayamul Roni (nayamulroni.com). Inspired by [video-edit](https://github.com/tenfoldmarc/video-edit-skill) by @tenfoldmarc.
