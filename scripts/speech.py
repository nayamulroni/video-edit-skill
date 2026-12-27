#!/usr/bin/env python3
"""Speech to words with times, for Bangla (default) and English. Used by ingest.py and transcribe_cut.py.

Why Bangla has its own path: stock Whisper (small, large-v3-turbo) is close to unusable in Bangla. The model below is
trained on Bangla, but it needs three things or it drops first letters and invents words after the speech ends:
  1. no timestamp tokens (it was trained without them; word times still come from the audio alignment)
  2. short chunks cut at real pauses, padded with real silence up to 30s
  3. every word that starts after the speech of its chunk has ended is thrown away
"""
import difflib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skillenv  # noqa: E402

LANGS = ('bn', 'en')
BN_MODEL = ('OmiKhan/bangla-asr-whisper-medium-ct2', '4dec732bf32206b26fa72f13600e1c11e1ec2ad0')   # Apache-2.0
EN_MODEL = {'fast': 'small.en', 'best': 'medium.en'}
SR, CHUNK = 16000, 20.0


def pop_lang(args):
    """(language, remaining args): --lang wins, then config.json "language", then Bangla."""
    args = list(args)
    lang = None
    if '--lang' in args:
        i = args.index('--lang'); lang = args[i + 1]; del args[i:i + 2]
    if not lang:
        try:
            with open(os.path.join(skillenv.SKILL_DIR, 'config.json'), encoding='utf-8') as fh:
                lang = json.load(fh).get('language')
        except (OSError, ValueError):
            pass
    lang = lang or 'bn'
    if lang not in LANGS:
        sys.exit(f'--lang must be one of {", ".join(LANGS)}, got {lang}')
    return lang, args


def load(lang, quality='best'):
    from faster_whisper import WhisperModel
    # device='cpu': 'auto' picks CUDA on any PC with an NVIDIA card and dies when the CUDA toolkit is not installed
    if lang == 'bn':
        return WhisperModel(BN_MODEL[0], revision=BN_MODEL[1], device='cpu', compute_type='int8')
    return WhisperModel(EN_MODEL[quality], device='cpu', compute_type='int8')


def chunks(regions, limit=CHUNK):
    """Group speech regions [(start, end)] into chunks no longer than `limit` seconds, split only at pauses."""
    out = []
    for a, b in regions:
        if out and b - out[-1][0][0] <= limit:
            out[-1].append((a, b))
        else:
            out.append([(a, b)])
    return out


def clean_words(words, regions):
    """Drop words that start after the speech ended; move a start that sits in a pause to where speech resumes."""
    end, res = regions[-1][1], []
    for w in words:
        if w['start'] >= end - .02 or w['end'] > end + .5:   # invented tail
            break
        for a, b in regions:
            if w['start'] < a < w['end']:
                prev = [r for r in regions if r[1] <= a]
                if not prev or w['start'] >= prev[-1][1] - .05:
                    w['start'] = a
                break
        w['end'] = min(w['end'], end)
        if w['end'] - w['start'] >= .02:
            res.append(w)
    return res


def transcribe(model, wav, lang, prompt=None):
    """[(start, end, text, [{'text','start','end'}])] in seconds of the file"""
    if lang == 'en':
        segs, _ = model.transcribe(wav, word_timestamps=True, vad_filter=False, initial_prompt=prompt)
        return [(s.start, s.end, s.text.strip(),
                 [{'text': w.word.strip(), 'start': round(w.start, 3), 'end': round(w.end, 3)} for w in s.words]) for s in segs]
    import numpy as np
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    au = decode_audio(wav, sampling_rate=SR)
    vad = get_speech_timestamps(au, VadOptions(min_silence_duration_ms=250, speech_pad_ms=60, max_speech_duration_s=CHUNK))
    out = []
    for group in chunks([(r['start'] / SR, r['end'] / SR) for r in vad]):
        off = max(0.0, group[0][0] - .1)
        part = au[int(off * SR):int((group[-1][1] + .1) * SR)]
        part = np.pad(part, (0, max(0, 30 * SR - len(part))))
        segs, _ = model.transcribe(part, language='bn', word_timestamps=True, without_timestamps=True, vad_filter=False,
                                   condition_on_previous_text=False, beam_size=5, temperature=0.0)
        ws = [{'text': w.word.strip(), 'start': float(w.start) + off, 'end': float(w.end) + off}
              for s in segs for w in s.words if w.word.strip()]
        ws = clean_words(ws, group)
        for w in ws:
            w['start'], w['end'] = round(w['start'], 3), round(w['end'], 3)
        if ws:
            out.append((ws[0]['start'], ws[-1]['end'], ' '.join(w['text'] for w in ws), ws))
    return out


# ------------------------------------------------------------------ written script -> spoken times
def key(s):
    s = unicodedata.normalize('NFC', s).lower()
    return re.sub(r'[^\w\u0980-\u09ff]|[\u0964\u0965]', '', s)


def align(script, heard):
    """Put the heard word times on the words of the written script (right spelling, English words kept in English).
    Returns [{'text','start','end','check'}]; check=True when the match is weak or the time is a guess."""
    S = [w for w in script.split() if key(w)]
    n, m = len(S), len(heard)
    if not m:
        return []
    ks, kh = [key(w) for w in S], [key(w['text']) for w in heard]
    memo = {}

    def sim(a, b):
        if (a, b) not in memo:
            memo[a, b] = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
        return memo[a, b]
    INF = 1e9
    D = [[INF] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    D[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            for di, dj in ((1, 1), (1, 0), (0, 1), (1, 2), (2, 1)):
                if i < di or j < dj or D[i - di][j - dj] >= INF:
                    continue
                if di and dj:
                    r = sim(''.join(ks[i - di:i]), ''.join(kh[j - dj:j]))
                    if di + dj > 2 and r < .75:   # joined / split words only when they really read the same
                        continue
                    c = .7 * (1 - r) + (.05 if di + dj > 2 else 0)
                else:
                    c = .5
                if D[i - di][j - dj] + c < D[i][j]:
                    D[i][j], back[i][j] = D[i - di][j - dj] + c, (di, dj)
    out, i, j = [None] * n, n, m
    while i or j:
        di, dj = back[i][j]
        if di and dj:
            a, b = heard[j - dj]['start'], heard[j - 1]['end']
            weak = sim(''.join(ks[i - di:i]), ''.join(kh[j - dj:j])) < .5
            total = sum(len(k) for k in ks[i - di:i])
            t = a
            for q in range(i - di, i):
                e = t + (b - a) * len(ks[q]) / total
                out[q] = {'text': S[q], 'start': round(t, 3), 'end': round(e, 3), 'check': weak}
                t = e
        i, j = i - di, j - dj
    q = 0
    while q < n:   # script words nobody matched: share the gap between their neighbours
        if out[q]:
            q += 1; continue
        r = q
        while r < n and not out[r]:
            r += 1
        a = out[q - 1]['end'] if q else heard[0]['start']
        b = out[r]['start'] if r < n else heard[-1]['end']
        step = max(b - a, 0) / (r - q)
        for k in range(q, r):
            out[k] = {'text': S[k], 'start': round(a + step * (k - q), 3), 'end': round(a + step * (k - q + 1), 3), 'check': True}
        q = r
    return out
