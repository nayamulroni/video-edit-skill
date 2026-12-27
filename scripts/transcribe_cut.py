#!/usr/bin/env python3
"""Word timings for the assembled cut -> <project>/words.json (these drive every caption).

Usage:  PY transcribe_cut.py <project_dir> [--script script.txt] [--lang bn|en] ["prompt with names" (English only)]

--script  the written script of the final cut, in spoken order. Captions then use the script's own spelling (and keep
          English words in English) with the times heard in the audio. Always use it in Bangla: write script.txt from
          edl.json, corrected against what was actually said, or from the user's own script.
Words printed with a ? are weak matches or guessed times: listen or look before using them.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skillenv  # noqa: E402
import speech  # noqa: E402


def main():
    skillenv.utf8_stdio()
    proj = skillenv.path_arg(sys.argv[1])
    lang, args = speech.pop_lang(sys.argv[2:])
    script = None
    if '--script' in args:
        i = args.index('--script'); p = skillenv.path_arg(args[i + 1]); del args[i:i + 2]
        with open(p if os.path.isfile(p) else os.path.join(proj, p), encoding='utf-8-sig') as fh:
            script = fh.read()
    wav = os.path.join(proj, 'work', 'aroll.wav')
    os.makedirs(os.path.join(proj, 'work'), exist_ok=True)
    subprocess.run([skillenv.tool('ffmpeg'), '-loglevel', 'error', '-y', '-i', os.path.join(proj, 'assets', 'aroll.mp4'),
                    '-vn', '-ac', '1', '-ar', '16000', wav], check=True)
    segs = speech.transcribe(speech.load(lang), wav, lang, args[0] if args else None)
    ws = [w for s in segs for w in s[3]]
    if script:
        print('heard: ' + ' '.join(w['text'] for w in ws) + '\n')
        ws = speech.align(script, ws)
    with open(os.path.join(proj, 'words.json'), 'w', encoding='utf-8') as fh:
        json.dump(ws, fh, indent=1, ensure_ascii=False)
    print(' '.join(f"{w['text']}@{w['start']:.2f}" + ('?' if w.get('check') else '') for w in ws))


if __name__ == '__main__':
    main()
