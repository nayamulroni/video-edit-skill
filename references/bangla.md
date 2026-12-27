# Bangla reels (read whenever the speaker talks in Bangla)

## Transcription
- Model: `OmiKhan/bangla-asr-whisper-medium-ct2` (Apache-2.0, 1.5 GB, downloaded on first use), wired up in
  `scripts/speech.py`. Never fall back to stock Whisper for Bangla: small and large-v3-turbo got ~100% of the words
  wrong in testing, this one ~13% (about 4% of the letters) on clean read speech. Expect worse with noise, music,
  strong dialect (Barishal, Chittagong, Sylhet) or fast talk.
- Call it only through `speech.transcribe()`. Used directly it drops first letters and invents words after the speech.
- It writes English words in Bangla letters (ফেসবুক, ক্লড) and numbers as words (একশ). The script decides the final form.
- Speed: roughly 2.5-3x the clip length on a 2-core machine, faster on a normal laptop.

## Always caption from a script
1. Got the user's written script? Save it as `<project>/script.txt`. If not, write it yourself from the picked takes.
2. Correct it to what was actually SAID in the cut, in spoken order. Whole script, nothing extra.
3. Bangla: show the user the final script and get a yes before rendering. This is the one place to stop and wait,
   because you cannot hear mistakes and a wrong spelling on screen is the worst error in a Bangla reel.
4. `PY SK/scripts/transcribe_cut.py <project> --script script.txt`. Captions keep the script's spelling, times come
   from the audio. Words marked `?` are weak matches or guessed times (normal for English words and digits): check
   their time against the neighbours and the "heard" line.
- Spelling: standard Bangla as the user writes it. Names, brands and English terms: ask or copy from the script,
  never guess. Pick one digit style per reel (১০০ or 100).
- No em dashes anywhere on screen. Use a comma, a danda (।) or a new line.

## Type (already in the template)
Text with Bangla letters gets the class `bn` automatically. Latin words inside a Bangla line keep the Latin font.

| Look | Small lines | Punch word |
|---|---|---|
| Bold | Anek Bangla 800 | Anek Bangla 800 (`xl` 230px, `big` 200px, `md` 150px) |
| Cool girl | Hind Siliguri 500 | Galada, yellow (170px, 125px in low blocks) |
| Cool dude | Hind Siliguri 500, 44px, no tracking | Noto Serif Bengali 800 (up to 190px) |

- Letter-spacing stays 0: the line on top joins the letters and any tracking breaks it.
- Never split a Bangla word into letters for an animation. Animate whole words (the template does).
- Line height 1.25 or more, or vowel signs and conjuncts collide or get cut. No fake italics.
- Bangla words run wide. Usable width is 1010px, only 880px centred below y 1155. Rough width = visible letters x
  0.46 x font size (ফটোগ্রাফার at 190px is ~870px). Too wide: smaller size or two lines, never squeezed.
- Always look at the snapshots at full size for: broken conjuncts (ক্ষ ষ্ট ন্ত্র), dotted circles, clipped ি ী ৌ ূ.

## Words behind the head
Bangla hangs from its top line, so what must stay visible is the TOP of the word. At font size S (line height 1.25)
the top line sits at `top + 0.35*S` and the baseline at `top + 0.98*S`.
Start with `top = head_top - 0.85*S`. Example: head top 432, S 230 -> top ~ 235.
Vowel signs under the letter (ু ূ ৃ) may go behind the head. If one of them changes the meaning, put the word in front.
