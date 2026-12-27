#!/usr/bin/env python3
"""Did the noise cleaning swallow words? Compares a cleaned voice track with the source and lists where speech dropped.

Usage:  python3 voice_dips.py <source.wav> <cleaned.wav> "label" [<cleaned2.wav> "label2" ...]
Both files: mono 48 kHz, the same length (clean the WHOLE source track first, cut it afterwards). Needs numpy.
A good result is a handful of places of about 0.1 s (word edges). Twenty places, or any that sit on a keyword or a
price, means the cleaning is too strong: lower `arnndn` mix and drop the gate.
"""
import numpy as np, wave, sys, subprocess
def rd(p):
    w=wave.open(p); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float32)/32768; return x
def env(x,sr=48000,fr=.03):
    n=int(fr*sr); return np.array([np.sqrt(np.mean(x[i:i+n]**2)) for i in range(0,len(x)-n,n)])
raw=env(rd(sys.argv[1])); rdB=20*np.log10(raw+1e-9)
def report(p,label,show=False):
    c=env(rd(p)); cdB=20*np.log10(c+1e-9); m=min(len(rdB),len(cdB))
    sp=rdB[:m]>-32                      # speech frames in the source
    diff=(cdB[:m]-rdB[:m])
    off=np.median(diff[rdB[:m]>-18])    # gain on loud speech
    dip=sp&(diff<off-9)                 # speech frames pushed 9 dB or more below that
    ts=np.where(dip)[0]*.03
    # group
    groups=[]
    for t in ts:
        if groups and t-groups[-1][1]<.1: groups[-1][1]=t
        else: groups.append([t,t])
    groups=[g for g in groups if g[1]-g[0]>=.06]
    print(f"{label}: gain {off:+.1f} dB, dipped speech {dip.sum()*.03:.2f}s of {sp.sum()*.03:.1f}s, {len(groups)} places")
    if show: print('   '+' '.join(f"{a:.2f}-{b+.03:.2f}" for a,b in groups))
for p,l in [(a,b) for a,b in zip(sys.argv[2::2],sys.argv[3::2])]: report(p,l,True)
