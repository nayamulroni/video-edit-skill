#!/usr/bin/env python3
"""An original corporate-style music bed (no downloads, no licence to clear): muted plucks, piano chords, a soft
four-on-the-floor pulse and a light clap. Positive and steady, made to sit low under a voice.

Usage:  python3 music_bed.py <out.wav> <seconds> [--bpm 108] [--lift 15.0]
  --lift   the second where the full groove comes in (before it: plucks and a soft pulse only, for a hook or a skit)
Needs numpy (system python3 has it; the skill's venv may not). Play it at MUSIC_VOL 0.2-0.26 in the build.
If the user sends their own track, use that instead and drop this.
"""
import sys
import wave

import numpy as np

SR = 44100
out, dur = sys.argv[1], float(sys.argv[2])
bpm = float(sys.argv[sys.argv.index('--bpm') + 1]) if '--bpm' in sys.argv else 108.0
lift = float(sys.argv[sys.argv.index('--lift') + 1]) if '--lift' in sys.argv else 0.0
beat = 60 / bpm
n = int(dur * SR)
L, R = np.zeros(n + SR * 4, np.float32), np.zeros(n + SR * 4, np.float32)
rng = np.random.default_rng(11)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def add(t, s, pan=0.0):
    i = int(t * SR)
    if i < 0 or i >= n:
        return
    L[i:i + len(s)] += s * (1 - pan) ; R[i:i + len(s)] += s * (1 + pan)


def pluck(t, m, vel=1.0, pan=0.0):
    """palm-muted guitar-ish pluck: a few fast-decaying partials"""
    k = int(.22 * SR) ; x = np.arange(k, dtype=np.float32) / SR ; f = hz(m)
    s = sum(np.sin(2 * np.pi * f * h * x) * np.exp(-x * (16 + 9 * h)) / h for h in (1, 2, 3, 4))
    add(t, (s * np.minimum(x / .003, 1) * vel * .085).astype(np.float32), pan)


def piano(t, m, vel=1.0, length=1.8, pan=0.0):
    k = int(length * SR) ; x = np.arange(k, dtype=np.float32) / SR ; f = hz(m)
    s = (np.sin(2 * np.pi * f * x) + .4 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x * 4) + .15 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x * 7))
    add(t, (s * np.minimum(x / .005, 1) * np.exp(-x * 2.2) * vel * .075).astype(np.float32), pan)


def bass(t, m, length):
    k = int(length * SR) ; x = np.arange(k, dtype=np.float32) / SR
    env = np.minimum(x / .008, 1) * np.clip((length - x) / .04, 0, 1) * np.exp(-x * 2.5)
    add(t, ((np.sin(2 * np.pi * hz(m) * x) + .25 * np.sin(4 * np.pi * hz(m) * x)) * env * .16).astype(np.float32))


def kick(t, vel=1.0):
    k = int(.2 * SR) ; x = np.arange(k, dtype=np.float32) / SR
    add(t, (np.sin(2 * np.pi * (50 * x + 1.1 * (1 - np.exp(-x * 34)))) * np.exp(-x * 18) * .26 * vel).astype(np.float32))


def clap(t, vel=1.0):
    k = int(.12 * SR) ; x = np.arange(k, dtype=np.float32) / SR
    s = np.diff(rng.standard_normal(k).astype(np.float32), prepend=0)
    env = (np.exp(-x * 40) + .6 * np.exp(-np.abs(x - .012) * 300) + .5 * np.exp(-np.abs(x - .024) * 300))
    add(t, (s * env * .03 * vel).astype(np.float32), .15)


def shaker(t, vel=1.0):
    k = int(.045 * SR)
    s = np.diff(rng.standard_normal(k).astype(np.float32), prepend=0) * np.exp(-np.arange(k) / SR * 95) * .018 * vel
    add(t, s.astype(np.float32), -.25)


# C - G - A minor - F: the plain, confident progression of every explainer video
CH = [([60, 64, 67], 36), ([59, 62, 67], 43), ([60, 64, 69], 45), ([60, 65, 69], 41)]
bar, t, b = beat * 4, 0.0, 0
while t < dur:
    notes, root = CH[b % 4]
    full = t >= lift - .01
    pat = [0, 1, 2, 1, 0, 1, 2, 1]
    for e in range(8):                                   # muted eighth-note plucks, the engine of the track
        pluck(t + e * beat / 2, notes[pat[e]] + (12 if full and e % 4 == 3 else 0), (.9 if e % 2 == 0 else .6) * (1 if full else .75), .3 if e % 2 else -.3)
    if full:
        for j, m in enumerate(notes):
            piano(t + j * .01, m, .9, 2.0, (-.25, 0, .25)[j])
        piano(t + beat * 2.5, notes[2] + 12, .5, 1.2, .2)
        bass(t, root, beat * 1.4) ; bass(t + beat * 1.5, root, beat * .45) ; bass(t + beat * 2, root, beat * 1.4) ; bass(t + beat * 3.5, root + 7 if root < 44 else root - 5, beat * .45)
        for q in range(4):
            kick(t + q * beat, 1.0 if q % 2 == 0 else .8)
        clap(t + beat) ; clap(t + beat * 3)
        for e in range(8):
            shaker(t + e * beat / 2, 1.0 if e % 2 else .5)
    else:
        kick(t, .55) ; kick(t + beat * 2, .45)
    t += bar ; b += 1

x = np.stack([L[:n], R[:n]], 1)
a = np.exp(-2 * np.pi * 6500 / SR)                        # gentle low-pass: it never fights the consonants of the voice
y = np.empty_like(x) ; z = np.zeros(2, np.float32)
for i in range(n):
    z = a * z + (1 - a) * x[i] ; y[i] = z
fade = np.ones(n, np.float32)
fi, fo = int(.4 * SR), int(1.4 * SR)
fade[:fi] = np.linspace(0, 1, fi) ; fade[-fo:] = np.linspace(1, 0, fo)
y *= fade[:, None]
y = np.tanh(y / max(np.abs(y).max(), 1e-6) * 1.3) * .7
with wave.open(out, 'wb') as w:
    w.setnchannels(2) ; w.setsampwidth(2) ; w.setframerate(SR)
    w.writeframes((y * 32767).astype('<i2').tobytes())
print(f'wrote {out}  {dur:.2f}s  {bpm:g} bpm  groove from {lift:g}s')
