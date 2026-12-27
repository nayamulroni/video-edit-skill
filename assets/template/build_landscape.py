#!/usr/bin/env python3
"""Landscape look v3, "keyword" style (16:9 full frame). One accent colour. A giant coloured keyword with a small plain
line, words and shapes BEHIND the speaker (cutout), clean light pages with 2D illustrations while the speaker lists
things (the speaker stays in a small picture-in-picture card), small tags, and a short map contact page at the end.
Built for Kabbo's English Point, Cadet Viva Course.

Every time below is a SOURCE time (seconds in the original clip); C() turns it into the time in the cut.

PY build.py            writes index.html
PY build.py --safe     same + a 60px title-safe guide (snapshots only, never render with it)
"""
import json
import math
import re
import shutil
import subprocess
import sys

SAFE = '--safe' in sys.argv
AROLL = float(subprocess.run([shutil.which('ffprobe') or 'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                              'stream=duration', '-of', 'csv=p=0', 'assets/aroll.mp4'],
                             capture_output=True, encoding='utf-8', errors='replace').stdout.strip().split(',')[0])
HOLD = 2.0                       # the contact card stays after the last word
DUR = AROLL + HOLD
with open('segments.json', encoding='utf-8') as _f:
    SEGS = json.load(_f)
SEG = {s['id']: s for s in SEGS}
END_SRC = SEGS[-1]['src_out']


def C(t):
    """source time -> time in the cut. A time inside removed dead air lands on the next shot's first frame (2ms early,
    so a tl.set fires ON that frame)."""
    for s in SEGS:
        if t < s['src_in'] + 1e-6:
            return max(s['frame'] / 30 - .002, 0)
        if t < s['src_out'] - 1e-6:
            return s['frame'] / 30 + (t - s['src_in'])
    return AROLL


T = {k: C(s['src_in']) for k, s in SEG.items()}
CUTS = [T[s['id']] for s in SEGS[1:]]

# ---------------------------------------------------------------- brand: one accent, ink, white
RED, REDV, INK, PALE = '#E1252B', '#FF3D42', '#131418', '#FDECEC'      # REDV = the accent on video (a little brighter)
BRAND = {'logo': 'assets/logo.png', 'logo_white': 'assets/logo-white.png', 'phone': '01792-495683', 'site': 'kabbosenglishpoint.com'}
# branch pins from real positions (lat, lng): Sadar Girls School on Bogura Road, Bottola, Rupatoli Housing
BRANCHES = [('Bogura Road', 22.7045, 90.3668, 'r'), ('Bottola', 22.7018, 90.3652, 'l'), ('Rupatoli', 22.6775, 90.3494, 'r')]
MAP_BOX = (22.7125, 22.6690, 90.3400, 90.3800)                          # north, south, west, east shown on the map

W, H = 1920, 1080
PAGE_A, PAGE_B = C(27.30), C(46.567)                 # light pages over the listing shot
PIP = (.2083, 96, 742)                               # speaker card on a page: scale, x, y  (400x225)
END_T = C(59.85)                                     # "in Barishal": contact page
LOGO_COLOUR = [(C(5.30), C(8.567)), (C(46.567), END_T)]    # bright walls behind the logo: use the colour logo there

BN = re.compile('[\u0980-\u09ff]')


def bn(txt):
    return ' bn' if BN.search(txt) else ''


def pop(sel, t, dur=.24, y=18):
    return (f"tl.fromTo('{sel}',{{autoAlpha:0,y:{y},scale:.96}},{{autoAlpha:1,y:0,scale:1,duration:{dur},ease:'power3.out',immediateRender:false}},{t:.3f});")


def spring(sel, t, dur=.5, frm='scale:.3'):
    return f"tl.fromTo('{sel}',{{autoAlpha:0,{frm}}},{{autoAlpha:1,scale:1,rotation:0,x:0,y:0,duration:{dur},ease:'back.out(1.9)',immediateRender:false}},{t:.3f});"


def out(sel, t, d=.16):
    return [f"tl.to('{sel}',{{autoAlpha:0,y:-14,duration:{d},ease:'power2.in'}},{t - d:.3f});", f"tl.set('{sel}',{{autoAlpha:0}},{t:.3f});"]


def kill(sel, t):
    return f"tl.set('{sel}',{{autoAlpha:0}},{t:.3f});"


# ---------------------------------------------------------------- lower-third captions: small plain line + big keyword
# (start, end, side L|R|C = the empty side of that shot, small [(t, text)], big [(t, text, class)])
# class r = accent, pill = white pill with ink text
CAPS = [
    (0.50, 2.30, 'R', [(0.50, 'Good morning!')], []),
    (2.32, 3.62, 'R', [(2.34, 'Welcome to')], [(2.90, 'Cadet Viva', 'r')]),
    (3.66, 4.84, 'R', [(3.72, 'Tell me something')], [(4.38, 'about yourself', '')]),
    (6.40, 10.40, 'L', [(6.40, 'ভাইভা বোর্ডে')], [(7.20, 'নার্ভাস?', 'r')]),
    (13.433, 16.733, 'L', [(13.47, 'আপনিও কি'), (14.33, 'আপনার সন্তানের'), (14.85, 'ক্যাডেট ভাইভা নিয়ে')], [(15.53, 'অনেক বেশি', ''), (16.11, 'চিন্তিত?', 'r')]),
    (18.00, 20.633, 'L', [(18.08, 'We can give you'), (18.82, 'the best solution')], [(19.70, 'in Barishal', 'r')]),
    (22.95, 23.60, 'C', [], [(23.10, 'COURSE', 'pill')]),
    (23.60, 26.867, 'L', [(23.66, 'ক্যাডেট ভাইভার জন্য'), (24.74, 'প্রতিটি স্টুডেন্ট হবে')], [(25.62, 'পারফেক্টলি', ''), (26.10, 'রেডি', 'r')]),
    (26.867, 27.28, 'L', [(26.90, 'কারণ')], []),
    (46.567, 50.36, 'L', [(46.66, 'আমাদের এই'), (47.17, 'অসাধারণ'), (47.75, 'কোর্সটির মূল্য')], [(48.57, '৪,০০০ টাকা', 'strike')]),
    (50.38, 52.18, 'L', [(50.41, 'কিন্তু প্রতি ব্যাচের')], [(51.25, 'প্রথম ২০ জন', '')]),
    (52.20, 55.30, 'L', [(52.23, 'কোর্সটি পাচ্ছে'), (53.41, 'মাত্র')], [(54.20, '২,৫০০ টাকায়', 'r hero')]),
    (55.30, 58.06, 'L', [(55.52, 'তাই আর দেরি না করে')], [(56.92, "Kabbo's English Point-এ", '')]),
    (58.08, 59.84, 'L', [(58.10, 'and get the best')], [(59.00, 'viva preparation', 'r')]),
]
STRIKE_T = 49.76


def caps():
    html, tw = [], ["gsap.set(['#gradL','#gradR','#gradB'],{autoAlpha:0});"]
    for g, (a0, b0, side, small, big) in enumerate(CAPS):
        a, b = C(a0), C(b0)
        s_html = ' '.join(f'<span id="k{g}s{k}" class="w{bn(x)}">{x}</span>' for k, (t, x) in enumerate(small))
        b_html = ' '.join(f'<span id="k{g}b{k}" class="w {c}{bn(x)}"><em>{x}</em>' + ('<i class="stk"></i>' if 'strike' in c else '') + '</span>'
                          for k, (t, x, c) in enumerate(big))
        html.append(f'<div id="kg{g}" class="kg {side}">' + (f'<div class="ks">{s_html}</div>' if small else '') + (f'<div class="kb">{b_html}</div>' if big else '') + '</div>')
        for k, (t, x) in enumerate(small):
            tw += [f"gsap.set('#k{g}s{k}',{{autoAlpha:0}});", pop(f'#k{g}s{k}', max(a, C(t) - .04), .2, 12)]
        for k, (t, x, c) in enumerate(big):
            wid, tt = f'#k{g}b{k}', max(a, C(t) - .04)
            tw.append(f"gsap.set('{wid}',{{autoAlpha:0}});")
            if 'hero' in c:
                tw.append(f"tl.fromTo('{wid}',{{autoAlpha:0,scale:1.9}},{{autoAlpha:1,scale:1,duration:.4,ease:'back.out(2)',immediateRender:false}},{tt:.3f});")
            else:
                tw.append(f"tl.fromTo('{wid}',{{autoAlpha:0,y:34,scale:.9}},{{autoAlpha:1,y:0,scale:1,duration:.32,ease:'back.out(1.8)',immediateRender:false}},{tt:.3f});")
            if 'strike' in c:
                tw += [f"gsap.set('{wid} .stk',{{scaleX:0}});",
                       f"tl.to('{wid} .stk',{{scaleX:1,duration:.26,ease:'power3.out'}},{C(STRIKE_T):.3f});",
                       f"tl.to('{wid} em',{{opacity:.5,duration:.26}},{C(STRIKE_T):.3f});"]
        tw += out(f'#kg{g}', b)
        gid = {'L': '#gradL', 'R': '#gradR', 'C': '#gradB'}[side]
        nxt = CAPS[g + 1] if g + 1 < len(CAPS) else None
        tw.append(f"tl.to('{gid}',{{autoAlpha:1,duration:.3,ease:'power2.out'}},{a:.3f});")
        if not (nxt and nxt[2] == side and C(nxt[0]) - b < .15):
            tw += [f"tl.to('{gid}',{{autoAlpha:0,duration:.2}},{b - .2:.3f});", kill(gid, b)]
    return html, tw


# ---------------------------------------------------------------- skit: tag, meter with a face, doodles
QMARK = [(6.30, 740, 70, -14), (6.85, 1420, 210, 12), (7.40, 1500, 480, 20)]
METER_STEPS = [(6.0, .78), (7.3, .55), (8.7, .38), (10.0, .2), (11.6, .07)]
FACE = ('<svg viewBox="0 0 100 100" width="92" height="92"><circle cx="50" cy="50" r="44" fill="#FFD23F" stroke="#131418" stroke-width="6"/>'
        '<circle cx="35" cy="42" r="6" fill="#131418"/><circle cx="65" cy="42" r="6" fill="#131418"/>{mouth}</svg>')
MOUTHS = ['<path d="M30 60 Q50 80 70 60" fill="none" stroke="#131418" stroke-width="6" stroke-linecap="round"/>',
          '<path d="M32 66 H68" fill="none" stroke="#131418" stroke-width="6" stroke-linecap="round"/>',
          '<path d="M30 72 Q50 54 70 72" fill="none" stroke="#131418" stroke-width="6" stroke-linecap="round"/><path d="M80 30 q8 12 0 18 q-8 -6 0 -18z" fill="#6EC6FF" stroke="#131418" stroke-width="4"/>']


def skit():
    html, tw = [], []
    # a tag hangs from the top and swings: what this scene is
    html.append('<div id="tag"><i class="str"></i><div class="tg"><b></b><span class="bn">ক্যাডেট ভাইভা বোর্ড</span></div></div>')
    tw += ["gsap.set('#tag',{autoAlpha:0});",
           "tl.fromTo('#tag',{autoAlpha:0,y:-260,rotation:16},{autoAlpha:1,y:0,rotation:0,duration:1.1,ease:'elastic.out(1,.45)',immediateRender:false},0.1);",
           "tl.to('#tag',{rotation:-2.5,duration:1.1,repeat:2,yoyo:true,ease:'sine.inOut'},1.3);",
           f"tl.to('#tag',{{y:-300,duration:.3,ease:'power2.in'}},{C(4.60):.3f});", kill('#tag', C(4.92))]
    for k, (t, x, y, r) in enumerate(QMARK):
        html.append(f'<div id="qm{k}" class="qm" style="left:{x}px;top:{y}px">?</div>')
        tw += [f"gsap.set('#qm{k}',{{autoAlpha:0}});",
               f"tl.fromTo('#qm{k}',{{autoAlpha:0,scale:.1,rotation:{r - 40}}},{{autoAlpha:1,scale:1,rotation:{r},duration:.45,ease:'back.out(2.6)',immediateRender:false}},{C(t):.3f});",
               f"tl.to('#qm{k}',{{y:-14,rotation:{r + 6},duration:.5,repeat:3,yoyo:true,ease:'sine.inOut'}},{C(t) + .45:.3f});",
               kill(f'#qm{k}', C(8.567))]
    html.append('<div id="dots"><i></i><i></i><i></i></div>')
    tw += ["gsap.set('#dots',{autoAlpha:0});", spring('#dots', C(11.25), .4),
           f"tl.to('#dots i',{{y:-14,duration:.28,repeat:7,yoyo:true,ease:'sine.inOut',stagger:.12}},{C(11.3):.3f});", kill('#dots', C(13.433))]
    # confidence meter: the face drops with the bar
    a, b = C(5.75), C(13.433)
    faces = ''.join(f'<i id="fc{k}" class="fc">{FACE.format(mouth=m)}</i>' for k, m in enumerate(MOUTHS))
    html.append(f'<div id="meter"><div class="fcs">{faces}</div><div class="mb"><div class="ml"><span>CONFIDENCE</span><b id="mlow">LOW</b></div><div class="mt"><div id="mfill"></div></div></div></div>')
    tw += ["gsap.set(['#meter','#mlow','#fc1','#fc2'],{autoAlpha:0});", "gsap.set('#mfill',{scaleX:.92});",
           f"tl.fromTo('#meter',{{autoAlpha:0,x:120}},{{autoAlpha:1,x:0,duration:.45,ease:'back.out(1.5)',immediateRender:false}},{a:.3f});", *out('#meter', b)]
    for t, v in METER_STEPS:
        tw.append(f"tl.to('#mfill',{{scaleX:{v},duration:.5,ease:'power2.inOut'}},{C(t):.3f});")
    t1, t2 = C(8.7), C(11.6) + .3
    tw += [f"tl.set('#fc0',{{autoAlpha:0}},{t1:.3f});", f"tl.fromTo('#fc1',{{autoAlpha:0,scale:.6}},{{autoAlpha:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false}},{t1:.3f});",
           f"tl.set('#fc1',{{autoAlpha:0}},{t2:.3f});", f"tl.fromTo('#fc2',{{autoAlpha:0,scale:.6}},{{autoAlpha:1,scale:1,duration:.3,ease:'back.out(2)',immediateRender:false}},{t2:.3f});",
           f"tl.set('#mlow',{{autoAlpha:1}},{t2:.3f});",
           f"tl.fromTo('#meter',{{x:-10}},{{x:0,duration:.5,ease:'elastic.out(1.4,.25)',immediateRender:false}},{t2:.3f});"]
    return html, tw


# ---------------------------------------------------------------- BEHIND the speaker (under the cutout layer) + small front pieces
PIN = ('<svg viewBox="0 0 60 80" width="{w}" height="{h}"><path d="M30 3C15 3 4 14.4 4 28.6 4 47.5 30 77 30 77s26-29.5 26-48.4C56 14.4 45 3 30 3z" fill="{c}" stroke="#fff" stroke-width="5"/>'
       '<circle cx="30" cy="28.5" r="9.5" fill="#fff"/></svg>')
PERSON = '<svg viewBox="0 0 40 48" width="56" height="67"><circle cx="20" cy="12" r="10"/><path d="M3 46c0-12 7-20 17-20s17 8 17 20z"/></svg>'


def star_points(n=20, r1=98, r2=80):
    return ' '.join(f'{(r1 if i % 2 == 0 else r2) * math.cos(math.pi * i / n):.1f},{(r1 if i % 2 == 0 else r2) * math.sin(math.pi * i / n):.1f}' for i in range(2 * n))


def giant(wid, txt, t, t_out, cls=''):
    """a giant keyword behind the speaker: rises from below with a soft settle"""
    return (f'<div id="{wid}" class="gw {cls}{bn(txt)}">{txt}</div>',
            [f"gsap.set('#{wid}',{{autoAlpha:0}});",
             f"tl.fromTo('#{wid}',{{autoAlpha:0,y:90,scale:1.12}},{{autoAlpha:1,y:0,scale:1,duration:.42,ease:'power4.out',immediateRender:false}},{C(t) - .04:.3f});",
             kill(f'#{wid}', C(t_out))])


def behind():
    back, front, tw = [], [], ["gsap.set('#gradT',{autoAlpha:0});"]

    def topgrad(a, b):
        tw.extend([f"tl.to('#gradT',{{autoAlpha:1,duration:.3}},{C(a):.3f});", f"tl.to('#gradT',{{autoAlpha:0,duration:.2}},{C(b) - .2:.3f});"])

    # worry: a big question mark rises behind her
    h, t = giant('gq', '?', 14.85, 16.733, 'q r')
    back.append(h); tw.extend(t)
    tw.append(f"tl.to('#gq',{{rotation:8,duration:.9,repeat:1,yoyo:true,ease:'sine.inOut'}},{C(14.85) + .4:.3f});")
    # solve: NO WORRIES! behind her head, then a pin drops on Barishal
    h, t = giant('gnw', 'NO WORRIES!', 17.16, 20.633)
    back.append(h); tw.extend(t); topgrad(17.10, 20.633)
    tw.append(f"tl.to('#gnw',{{opacity:.34,duration:.3}},{C(18.80):.3f});")
    front.append(f'<div id="pin1">{PIN.format(w=84, h=112, c=REDV)}<i></i></div>')
    tw += ["gsap.set('#pin1',{autoAlpha:0});",
           f"tl.fromTo('#pin1',{{autoAlpha:0,y:-300}},{{autoAlpha:1,y:0,duration:.55,ease:'bounce.out',immediateRender:false}},{C(19.70):.3f});",
           f"tl.fromTo('#pin1 i',{{scale:.2,opacity:.9}},{{scale:2.6,opacity:0,duration:.7,ease:'power2.out',immediateRender:false}},{C(19.70) + .32:.3f});",
           kill('#pin1', C(20.633))]
    # title: small plain line on top, CADET VIVA behind her
    back.append('<div id="tline" class="tl1">Kabbo\'s English Point <b>presents</b></div>')
    tw += ["gsap.set('#tline',{autoAlpha:0});", pop('#tline', C(21.22), .3, -16), kill('#tline', C(23.60))]
    h, t = giant('gcv', 'CADET VIVA', 22.50, 23.60, 'r cv')
    back.append(h); tw.extend(t); topgrad(20.967, 23.60)
    # ready: a ring draws round him and a tick lands
    back.append('<svg id="ring" viewBox="0 0 700 700" width="700" height="700"><circle cx="350" cy="350" r="318" fill="rgba(225,37,43,.9)"/>'
                '<circle id="ringc" cx="350" cy="350" r="338" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" pathLength="1" transform="rotate(-90 350 350)"/></svg>')
    front.append('<div id="okb"><svg viewBox="0 0 24 24" width="84" height="84"><path id="okp" pathLength="1" d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="#fff" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/></svg></div>')
    tw += ["gsap.set(['#ring','#okb'],{autoAlpha:0});", "gsap.set(['#ringc','#okp'],{strokeDashoffset:1});",
           f"tl.fromTo('#ring',{{autoAlpha:0,scale:.4}},{{autoAlpha:1,scale:1,duration:.5,ease:'back.out(1.6)',immediateRender:false}},{C(25.62) - .04:.3f});",
           f"tl.to('#ringc',{{strokeDashoffset:0,duration:.7,ease:'power2.inOut'}},{C(25.62):.3f});",
           spring('#okb', C(26.10) - .04, .45), f"tl.to('#okp',{{strokeDashoffset:0,duration:.3,ease:'power2.out'}},{C(26.10) + .12:.3f});",
           kill('#ring', C(26.867)), kill('#okb', C(26.867))]
    # price: twenty seats fill, then a burst behind her and a hanging tag with the saving
    front.append('<div id="twenty"><b class="bn">প্রথম ২০ জন</b>' + ''.join(f'<i>{PERSON}</i>' for _ in range(20)) + '</div>')
    tw += ["gsap.set('#twenty',{autoAlpha:0});",
           f"tl.fromTo('#twenty',{{autoAlpha:0,x:120}},{{autoAlpha:1,x:0,duration:.4,ease:'back.out(1.4)',immediateRender:false}},{C(50.75):.3f});",
           f"tl.to('#twenty i',{{color:'{RED}',scale:1.14,duration:.14,stagger:.05,ease:'power2.out'}},{C(51.25):.3f});",
           f"tl.to('#twenty i',{{scale:1,duration:.2}},{C(51.25) + 1.2:.3f});", *out('#twenty', C(53.40))]
    back.append(f'<svg id="burst" viewBox="-100 -100 200 200" width="760" height="760"><polygon fill="{REDV}" points="{star_points()}"/></svg>')
    front.append('<div id="save"><i class="str"></i><div class="tg"><b></b><span class="bn">১,৫০০ টাকা সাশ্রয়</span></div></div>')
    tw += ["gsap.set(['#burst','#save'],{autoAlpha:0});",
           f"tl.fromTo('#burst',{{autoAlpha:0,scale:.2,rotation:-60}},{{autoAlpha:1,scale:1,rotation:0,duration:.5,ease:'back.out(1.8)',immediateRender:false}},{C(54.20) - .04:.3f});",
           f"tl.to('#burst',{{rotation:22,duration:{C(55.30) - C(54.20):.3f},ease:'none'}},{C(54.20) + .46:.3f});",
           f"tl.fromTo('#save',{{autoAlpha:0,y:-320,rotation:-18}},{{autoAlpha:1,y:0,rotation:0,duration:1.0,ease:'elastic.out(1,.5)',immediateRender:false}},{C(54.45):.3f});",
           kill('#burst', C(55.30)), kill('#save', C(55.30))]
    # cta: চলে আসুন behind him
    h, t = giant('gca', 'চলে আসুন', 56.40, 59.85, 'r')
    back.append(h); tw.extend(t); topgrad(56.30, 59.85)
    return back, front, tw


# ---------------------------------------------------------------- light pages while he lists the course (speaker stays as a small card)
ICON = {  # 24x24 line icons
    'speak': '<path d="M4 5h16v10H10l-5 4v-4H4z"/>', 'phon': '<path d="M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4"/>',
    'vocab': '<path d="M12 7v12M12 7c-2-2-5-2-8-2v12c3 0 6 0 8 2M12 7c2-2 5-2 8-2v12c-3 0-6 0-8 2"/>',
    'idiom': '<path d="M5 17c0-5 2-8 5-9M13 17c0-5 2-8 5-9"/><circle cx="6" cy="17" r="1.6"/><circle cx="14" cy="17" r="1.6"/>',
    'gk': '<circle cx="12" cy="12" r="8"/><path d="M4 12h16M12 4c3 3 3 13 0 16M12 4c-3 3-3 13 0 16"/>',
    'pres': '<path d="M3 5h18v10H3zM12 15v4M8 20h8"/>',
    'bolt': '<path d="M13.5 2L4 13.5h6.5L9.5 22 20 9.5h-6.8z"/>', 'mic': '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3M8 21h8"/>',
}


def ico(name, size=40, stroke='#fff', fill='none', sw=2.2):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICON[name]}</svg>')


SUBJECTS = [(29.72, 'English Speaking', 'speak'), (30.66, 'Phonics', 'phon'), (31.56, 'Vocabulary', 'vocab'), (32.38, 'Idioms', 'idiom'),
            (32.86, 'General Knowledge', 'gk'), (33.90, 'Presentation', 'pres')]
P2, P3, P4, P5 = C(29.45), C(34.86), C(37.56), C(42.05)
HEADS = [  # page headings: (start, end, small [(t, text)], big [(t, text)])   start/end in cut time
    (PAGE_A + .25, P2, [(27.70, 'এই কোর্সে')], [(27.75, '২৫টি ক্লাস')]),
    (P2, P3, [(28.22, 'আপনার সন্তান')], [(28.84, 'পেয়ে যাচ্ছে')]),
    (P3, P4, [(34.88, 'এছাড়াও')], [(35.66, '২টি স্পেশাল'), (37.22, 'ক্লাস')]),
    (P4, P5, [(37.58, 'আরও থাকছে'), (38.68, 'একটি নয়,'), (39.43, 'দুটি নয়,')], [(40.55, '৩টি'), (41.43, 'ডেমো ভাইভা')]),
    (P5, PAGE_B, [(42.07, 'যা আপনার সন্তানের')], [(43.49, 'কনফিডেন্স'), (43.93, 'লেভেল')]),
]


def pages():
    html, tw = ['<div id="band"></div>'], []
    sc, px, py = PIP
    tw += ["gsap.set(['#page','#cpage','#bugc'],{autoAlpha:0});",
           f"tl.set('#page',{{autoAlpha:1}},{PAGE_A - .02:.3f});", kill('#page', PAGE_B),
           f"tl.to('#cardwrap',{{scale:{sc},x:{px},y:{py},duration:.6,ease:'power4.inOut'}},{PAGE_A:.3f});",
           f"tl.to('#card',{{borderRadius:'150px',duration:.6,ease:'power4.inOut'}},{PAGE_A:.3f});",
           f"tl.set('#cardwrap',{{scale:1,x:0,y:0}},{PAGE_B:.3f});", f"tl.set('#card',{{borderRadius:'0px'}},{PAGE_B:.3f});",
           f"tl.set('#bugw',{{autoAlpha:0}},{PAGE_A + .3:.3f});", f"tl.set('#bugc',{{autoAlpha:1}},{PAGE_A + .3:.3f});",
           f"tl.set('#bugw',{{autoAlpha:1}},{PAGE_B:.3f});", kill('#bugc', PAGE_B),
           f"tl.fromTo('#band',{{scaleX:0}},{{scaleX:1,duration:.6,ease:'power3.out',immediateRender:false}},{PAGE_A + .2:.3f});"]
    # headings
    for g, (a, b, small, big) in enumerate(HEADS):
        s_html = ' '.join(f'<span id="h{g}s{k}" class="w bn">{x}</span>' for k, (t, x) in enumerate(small))
        b_html = ' '.join(f'<span id="h{g}b{k}" class="w bn">{x}</span>' for k, (t, x) in enumerate(big))
        html.append(f'<div id="hg{g}" class="hg"><div class="hs">{s_html}</div><div class="hb">{b_html}</div></div>')
        for k, (t, x) in enumerate(small):
            tw += [f"gsap.set('#h{g}s{k}',{{autoAlpha:0}});", pop(f'#h{g}s{k}', max(a, C(t) - .04), .22, 14)]
        for k, (t, x) in enumerate(big):
            tw += [f"gsap.set('#h{g}b{k}',{{autoAlpha:0}});",
                   f"tl.fromTo('#h{g}b{k}',{{autoAlpha:0,y:40,scale:.9}},{{autoAlpha:1,y:0,scale:1,duration:.34,ease:'back.out(1.8)',immediateRender:false}},{max(a, C(t) - .04):.3f});"]
        tw += out(f'#hg{g}', b) if g < len(HEADS) - 1 else [kill(f'#hg{g}', b)]

    def ill(k, inner, a, b):
        html.append(f'<div id="il{k}" class="il">{inner}</div>')
        tw.extend([f"gsap.set('#il{k}',{{autoAlpha:0}});",
                   f"tl.fromTo('#il{k}',{{autoAlpha:0,x:90}},{{autoAlpha:1,x:0,duration:.4,ease:'power3.out',immediateRender:false}},{a:.3f});"])
        tw.extend(out(f'#il{k}', b) if b < PAGE_B - .01 else [kill(f'#il{k}', b)])

    # 1: twenty-five classes, a calendar that fills
    ill(0, '<div class="cal">' + ''.join(f'<i id="cd{n}"><b>{n + 1}</b></i>' for n in range(25)) + '</div>', PAGE_A + .35, P2)
    tw.append(f"tl.to('.cal i',{{backgroundColor:'{RED}',color:'#fff',scale:1.08,duration:.14,stagger:.045,ease:'power2.out'}},{C(27.75):.3f});")
    tw.append(f"tl.to('.cal i',{{scale:1,duration:.2,stagger:.045}},{C(27.75) + .14:.3f});")
    # 2: the six subjects, one row per spoken word
    ill(1, '<div class="rows">' + ''.join(
        f'<div id="rw{k}" class="rw"><b>{ico(i, 44)}</b><span>{x}</span><em>{k + 1}</em></div>' for k, (t, x, i) in enumerate(SUBJECTS)) + '</div>', P2, P3)
    tw.append("gsap.set('.rw',{autoAlpha:0});")
    for k, (t, x, i) in enumerate(SUBJECTS):
        tw += [f"tl.fromTo('#rw{k}',{{autoAlpha:0,x:80}},{{autoAlpha:1,x:0,duration:.36,ease:'back.out(1.5)',immediateRender:false}},{C(t) - .04:.3f});",
               f"tl.fromTo('#rw{k} b',{{scale:0,rotation:-90}},{{scale:1,rotation:0,duration:.36,ease:'back.out(2.2)',immediateRender:false}},{C(t) + .06:.3f});"]
    # 3: two confidence boosting classes
    ill(2, '<div class="duo">' + ''.join(
        f'<div id="du{k}" class="du"><b>{ico("bolt", 96, "none", "#fff", 0)}</b><strong>Confidence<br/>Boosting</strong><span class="bn">ক্লাস {n}</span></div>'
        for k, n in enumerate(('১', '২'))) + '</div>', P3, P4)
    tw += ["gsap.set('.du',{autoAlpha:0});", spring('#du0', C(35.66) - .04, .45, 'scale:.5,rotation:-8'), spring('#du1', C(36.46) - .04, .45, 'scale:.5,rotation:8')]
    # 4: one, two, three demo vivas
    ill(3, '<div class="trio">' + ''.join(
        f'<div id="tr{k}" class="tr"><b>{ico("mic", 84, "currentColor")}</b><strong class="bn">{n}</strong><span class="bn">ডেমো ভাইভা</span></div>'
        for k, n in enumerate(('১', '২', '৩'))) + '</div>', P4, P5)
    tw.append("gsap.set('.tr',{autoAlpha:0});")
    for k, t in enumerate((38.68, 39.43, 40.55)):
        tw.append(spring(f'#tr{k}', C(t) - .04, .42, 'scale:.5,y:60'))
    tw += [f"tl.to('.tr',{{backgroundColor:'{RED}',color:'#fff',y:-16,duration:.26,stagger:.09,ease:'power2.out'}},{C(41.05):.3f});",
           f"tl.to('.tr',{{y:0,duration:.3,stagger:.09,ease:'bounce.out'}},{C(41.05) + .26:.3f});"]
    # 5: the confidence level climbs
    bars = ''.join(f'<i id="cb{k}" style="height:{h}px"></i>' for k, h in enumerate((90, 150, 220, 300, 390)))
    ill(4, f'<div class="chart"><div class="bars">{bars}</div><svg viewBox="0 0 760 460" width="760" height="460">'
           '<path id="cline" pathLength="1" d="M40 400 C 200 380, 300 300, 400 250 S 600 110, 700 50" fill="none" stroke="#131418" stroke-width="10" stroke-linecap="round"/>'
           '<path id="chead" pathLength="1" d="M640 44 L706 46 L692 110" fill="none" stroke="#131418" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></svg>'
           '<div id="more" class="bn">আরও বেশি</div></div>', P5, PAGE_B)
    tw += ["gsap.set('.bars i',{scaleY:0});", "gsap.set(['#cline','#chead'],{strokeDashoffset:1});", "gsap.set('#more',{autoAlpha:0});",
           f"tl.to('.bars i',{{scaleY:1,duration:.6,ease:'power3.out',stagger:.2}},{C(43.49):.3f});",
           f"tl.to('#cline',{{strokeDashoffset:0,duration:1.1,ease:'power2.inOut'}},{C(44.37):.3f});",
           f"tl.to('#chead',{{strokeDashoffset:0,duration:.25,ease:'power2.out'}},{C(44.37) + 1.0:.3f});",
           spring('#more', C(44.37), .45, 'scale:.4,rotation:-10')]
    return html, tw


# ---------------------------------------------------------------- the end: a short contact page with a map
def mapxy(lat, lng, w, h):
    n, s, we, ea = MAP_BOX
    return (lng - we) / (ea - we) * w, (n - lat) / (n - s) * h


def contact():
    mw, mh = 820, 800
    riv = ('M 742 -10 C 700 110, 760 190, 772 250 S 700 430, 610 520 S 430 690, 470 810 L 830 810 L 830 -10 Z')
    roads = ('<path d="M 300 -10 C 330 150, 380 250, 360 380 S 200 600, 150 660 S 100 760, 90 810"/>'           # the highway past Rupatoli
             '<path d="M -10 180 C 200 170, 420 150, 560 130 S 700 200, 760 250"/>'                            # Bogura Road to the river port
             '<path d="M 520 -10 C 540 80, 520 160, 528 190 S 560 330, 600 500"/>'
             '<path d="M -10 420 C 150 400, 280 390, 360 380 S 520 330, 640 290"/>'
             '<path d="M 150 660 C 260 650, 380 640, 520 600"/>')
    svg = (f'<svg viewBox="0 0 {mw} {mh}" width="{mw}" height="{mh}"><rect width="{mw}" height="{mh}" fill="#F1F3F5"/>'
           f'<path d="{riv}" fill="#CBE6FA"/>'
           '<ellipse cx="430" cy="270" rx="70" ry="40" fill="#D9EEDB"/><ellipse cx="230" cy="520" rx="80" ry="44" fill="#D9EEDB"/><ellipse cx="130" cy="110" rx="60" ry="34" fill="#D9EEDB"/>'
           f'<g fill="none" stroke="#DDE2E7" stroke-width="26" stroke-linecap="round">{roads}</g><g fill="none" stroke="#fff" stroke-width="18" stroke-linecap="round">{roads}</g>'
           '<text x="700" y="640" font-family="Bricolage Grotesque" font-weight="600" font-size="22" fill="#7FB4DA" letter-spacing="4" transform="rotate(-58 700 640)">KIRTANKHOLA</text>'
           '<text x="124" y="760" font-family="Bricolage Grotesque" font-weight="700" font-size="24" fill="#A3ABB5" letter-spacing="8">BARISHAL</text>'
           '<g transform="translate(66 738)"><circle r="30" fill="#fff"/><path d="M0 -18 L8 8 L0 3 L-8 8 Z" fill="#131418"/><text y="-36" text-anchor="middle" font-family="Bricolage Grotesque" font-weight="700" font-size="18" fill="#131418">N</text></g></svg>')
    pins = ''
    for k, (n, lat, lng, side) in enumerate(BRANCHES):
        x, y = mapxy(lat, lng, mw, mh)
        lab = f'left:{x + 36:.0f}px' if side == 'r' else f'right:{mw - x + 36:.0f}px'
        pins += (f'<div id="mp{k}" class="mp" style="left:{x - 33:.0f}px;top:{y - 86:.0f}px">{PIN.format(w=66, h=88, c=RED)}<i></i></div>'
                 f'<div id="ml{k}" class="mlab" style="{lab};top:{y - 78:.0f}px">{n}</div>')
    html = [f'<div id="cpage"><div class="cl"><img src="{BRAND["logo"]}" alt="" /><div class="cad bn">ভর্তি চলছে</div>'
            f'<div class="cph"><b>{ico("mic", 1)}</b><svg viewBox="0 0 24 24" width="52" height="52"><path d="M6.6 10.8c1.4 2.8 3.8 5.1 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.6 21 3 13.4 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z" fill="#fff"/></svg>'
            f'<span>{BRAND["phone"]}</span></div><div class="cst">{BRAND["site"]}</div></div>'
            f'<div id="mapc"><div class="mh"><span class="bn">বরিশালে ৩টি ব্রাঞ্চ</span></div>{svg}{pins}</div></div>']
    sc, px, py = PIP
    tw = ["gsap.set(['.mp','.mlab','#cpage .cl > *','#mapc'],{autoAlpha:0});",
          f"tl.set('#cpage',{{autoAlpha:1}},{END_T - .02:.3f});",
          f"tl.set('#bugw',{{autoAlpha:0}},{END_T + .01:.3f});", f"tl.set('#bugc',{{autoAlpha:0}},{END_T + .01:.3f});",
          f"tl.to('#cardwrap',{{scale:{sc},x:{px},y:{py},duration:.5,ease:'power4.inOut'}},{END_T:.3f});",
          f"tl.to('#card',{{borderRadius:'150px',duration:.5,ease:'power4.inOut'}},{END_T:.3f});",
          f"tl.fromTo('#cpage .cl > *',{{autoAlpha:0,y:30}},{{autoAlpha:1,y:0,duration:.36,ease:'power3.out',stagger:.07,immediateRender:false}},{END_T + .18:.3f});",
          f"tl.fromTo('#mapc',{{autoAlpha:0,x:160,rotation:2}},{{autoAlpha:1,x:0,rotation:0,duration:.5,ease:'power3.out',immediateRender:false}},{END_T + .12:.3f});",
          f"tl.to('#cardwrap',{{autoAlpha:0,duration:.3}},{AROLL - .32:.3f});",
          f"tl.fromTo('#cpage .cph',{{scale:1}},{{scale:1.06,duration:.3,ease:'power2.out',yoyo:true,repeat:3,immediateRender:false}},{AROLL - .1:.3f});"]
    for k in range(len(BRANCHES)):
        t = END_T + .5 + k * .16
        tw += [f"tl.fromTo('#mp{k}',{{autoAlpha:0,y:-190}},{{autoAlpha:1,y:0,duration:.45,ease:'bounce.out',immediateRender:false}},{t:.3f});",
               f"tl.fromTo('#mp{k} i',{{scale:.2,opacity:.9}},{{scale:2.4,opacity:0,duration:.7,ease:'power2.out',repeat:1,repeatDelay:.5,immediateRender:false}},{t + .28:.3f});",
               f"tl.fromTo('#ml{k}',{{autoAlpha:0,scale:.7}},{{autoAlpha:1,scale:1,duration:.26,ease:'back.out(2)',immediateRender:false}},{t + .26:.3f});"]
    return html, tw


def cuts():
    tw = []
    for k, s in enumerate(SEGS):
        t, d = T[s['id']], s['frames'] / 30
        if k:
            tw.append(f"tl.fromTo('#stage',{{scale:1.08}},{{scale:1.02,duration:.36,ease:'power3.out',immediateRender:false}},{t:.3f});")
        if d > 1.2:
            tw.append(f"tl.fromTo('#stage',{{scale:1.02}},{{scale:1.07,duration:{d - .4:.3f},ease:'none',immediateRender:false}},{t + (.38 if k else 0):.3f});")
    for t in (17.16, 22.50, 54.20):          # punch in on the big words
        tw.append(f"tl.fromTo('#card',{{scale:1.05}},{{scale:1,duration:.4,ease:'power3.out',immediateRender:false}},{C(t) - .02:.3f});")
    tw += ["tl.fromTo('#bug',{autoAlpha:0,y:-30},{autoAlpha:1,y:0,duration:.5,ease:'power3.out',immediateRender:false},0.05);"]
    # the logo is white on dark shots and the colour version where the wall behind it is bright
    for t0, t1 in LOGO_COLOUR:
        tw += [f"tl.set('#bugw',{{autoAlpha:0}},{t0:.3f});", f"tl.set('#bugc',{{autoAlpha:1}},{t0:.3f});",
               f"tl.set('#bugw',{{autoAlpha:1}},{t1:.3f});", f"tl.set('#bugc',{{autoAlpha:0}},{t1:.3f});"]
    return tw


# sound: low transition whooshes on every layout change, soft ticks on list items and pins, one accent each on the title and the offer
SFX = [('whoosh-short', 0.02, .13), ('pop', C(6.30), .07), ('whoosh-short', T['worry'] - .06, .13), ('pop', C(14.85), .08),
       ('whoosh-short', T['solve'] - .06, .12), ('click-soft', C(19.70) + .3, .14), ('whoosh-short', T['title'] - .06, .12), ('impact-bass-1', C(22.46), .10),
       ('whoosh-short', T['ready'] - .06, .12), ('pop', C(26.10), .08), ('whoosh-short', PAGE_A - .04, .16), ('whoosh-short', P2 - .1, .10),
       ('whoosh-short', P3 - .1, .10), ('whoosh-short', P4 - .1, .10), ('whoosh-short', P5 - .1, .10), ('whoosh-short', PAGE_B - .08, .15),
       ('sparkle', C(54.16), .12), ('whoosh-short', T['cta'] - .06, .12), ('whoosh-short', END_T - .04, .16)] + \
      [('click-soft', C(t) - .04, .14) for t, _, _ in SUBJECTS] + [('click-soft', C(t) - .02, .12) for t in (38.68, 39.43, 40.55)] + \
      [('click-soft', END_T + .5 + k * .16 + .26, .13) for k in range(3)]
SFX_LEN = {'whoosh-short': .57, 'pop': .72, 'sparkle': 1.8, 'click': .3, 'click-soft': .36, 'impact-bass-1': 2.1}
SFX_GAIN = 0.75
MUSIC_VOL = 0.24     # corporate bed, low under the voice


def audio():
    res, lanes = [], []
    for k, (name, t, vol) in enumerate(sorted(SFX, key=lambda x: x[1])):
        d = min(SFX_LEN[name], DUR - t)
        lane = next((i for i, end in enumerate(lanes) if end <= t), None)
        if lane is None:
            lanes.append(0); lane = len(lanes) - 1
        lanes[lane] = t + d
        res.append(f'<audio id="sfx{k}" src="assets/sfx/{name}.mp3" data-start="{t:.3f}" data-duration="{d:.3f}" '
                   f'data-track-index="{10 + lane}" data-volume="{vol * SFX_GAIN:.3f}"></audio>')
    return res


# cutout pieces: (file, first segment id, last segment id). The speaker is cut out only where something sits behind them.
CUTOUTS = [('assets/subjectA.webm', 'worry', 'ready'), ('assets/subjectB.webm', 'price', 'cta')]


def cutouts():
    res = []
    for k, (f, a, b) in enumerate(CUTOUTS):
        t0 = SEG[a]['frame'] / 30
        d = (SEG[b]['frame'] + SEG[b]['frames']) / 30 - t0
        res.append(f'<video id="cut{k}" class="full" src="{f}" muted playsinline data-start="{t0:.3f}" data-media-start="0" '
                   f'data-duration="{d:.3f}" data-track-index="{4 + k}"></video>')
    return res


CSS = f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#fff}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:#fff;font-family:'Bricolage Grotesque','Baloo Da 2'}}
.bn{{letter-spacing:0}}
.full{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}}
#cardwrap{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;transform-origin:0 0;z-index:5}}
#card{{position:absolute;inset:0;overflow:hidden;background:#111;box-shadow:0 60px 140px rgba(19,20,24,.34);transform-origin:50% 45%}}
#stage{{position:absolute;inset:0;transform-origin:50% 40%}}
#gradB{{position:absolute;left:0;right:0;bottom:0;height:460px;pointer-events:none;background:linear-gradient(0deg,rgba(8,8,11,.55) 0%,rgba(8,8,11,.3) 36%,rgba(8,8,11,0) 100%)}}
#gradL,#gradR{{position:absolute;bottom:0;width:1150px;height:640px;pointer-events:none}}
#gradL{{left:0;background:radial-gradient(100% 100% at 0% 100%,rgba(8,8,11,.62) 0%,rgba(8,8,11,.36) 42%,rgba(8,8,11,0) 86%)}}
#gradR{{right:0;background:radial-gradient(100% 100% at 100% 100%,rgba(8,8,11,.62) 0%,rgba(8,8,11,.36) 42%,rgba(8,8,11,0) 86%)}}
#gradT{{position:absolute;left:0;right:0;top:0;height:420px;pointer-events:none;background:linear-gradient(180deg,rgba(8,8,11,.5) 0%,rgba(8,8,11,.26) 45%,rgba(8,8,11,0) 100%)}}
#bug{{position:absolute;left:60px;top:48px;width:200px;height:70px;z-index:20}}
#bug img{{position:absolute;left:0;top:0;display:block;width:200px;height:auto}}
#bugw{{filter:drop-shadow(0 4px 14px rgba(0,0,0,.5)) drop-shadow(0 1px 3px rgba(0,0,0,.45))}}

/* lower-third captions */
.kg{{position:absolute;bottom:78px;color:#fff;max-width:900px}}
.kg.L{{left:110px;text-align:left}}
.kg.R{{right:110px;text-align:right}}
.kg.C{{left:0;right:0;max-width:none;text-align:center}}
.ks{{font:600 50px 'Bricolage Grotesque','Baloo Da 2';line-height:70px;text-shadow:0 2px 6px rgba(0,0,0,.55),0 4px 26px rgba(0,0,0,.6)}}
.kb{{font:800 118px 'Bricolage Grotesque','Baloo Da 2';line-height:132px;letter-spacing:-.03em;text-shadow:0 3px 8px rgba(0,0,0,.45),0 8px 34px rgba(0,0,0,.55)}}
.kb .bn{{letter-spacing:0}}
.kg .w{{display:inline-block;position:relative;transform-origin:50% 70%;white-space:nowrap}}
.kb .w.bn{{line-height:150px}}
.kb .w em{{font-style:normal;position:relative}}
.kb .r{{color:{REDV}}}
.kb .pill em{{display:inline-block;background:#fff;color:{INK};padding:0 44px;border-radius:26px;line-height:132px;text-shadow:none;letter-spacing:.04em}}
.kb .stk{{position:absolute;left:-14px;right:-14px;top:50%;height:12px;border-radius:12px;background:{REDV};transform-origin:0 50%;transform:rotate(-4deg)}}

/* giant keywords behind the speaker */
.gw{{position:absolute;left:330px;right:330px;text-align:center;white-space:nowrap;font:800 190px 'Bricolage Grotesque','Baloo Da 2';line-height:1;letter-spacing:-.04em;color:#fff;transform-origin:50% 60%;text-shadow:0 8px 40px rgba(0,0,0,.35)}}
.gw.r{{color:{REDV}}}
.gw.bn{{letter-spacing:0;font-size:200px;line-height:1.3}}
#gnw{{top:52px}}
#gcv{{top:118px;font-size:206px}}
#gca{{top:6px;font-size:196px}}
#gq{{top:-110px;left:0;right:0;font-size:880px}}
.tl1{{position:absolute;left:0;right:0;top:44px;text-align:center;font:600 46px 'Bricolage Grotesque';line-height:62px;color:#fff;text-shadow:0 2px 14px rgba(0,0,0,.5)}}
.tl1 b{{font-weight:600;opacity:.8}}
#ring{{position:absolute;left:560px;top:-20px;transform-origin:50% 50%}}
#burst{{position:absolute;left:550px;top:-90px;transform-origin:50% 50%}}
#okb{{position:absolute;left:1210px;top:150px;width:150px;height:150px;border-radius:50%;background:#18B15A;display:flex;align-items:center;justify-content:center;
  border:8px solid #fff;box-shadow:0 14px 36px rgba(0,0,0,.35);transform-origin:50% 50%}}
#pin1{{position:absolute;left:800px;top:846px;width:84px;height:112px}}
#pin1 i,.mp i{{position:absolute;left:50%;bottom:-10px;width:60px;height:24px;margin-left:-30px;border-radius:50%;border:5px solid {RED};transform-origin:50% 50%}}
#pin1 i{{border-color:#fff}}

/* hanging tags */
#tag,#save{{position:absolute;top:0;width:560px;transform-origin:50% 0}}
#tag{{left:1240px}}
#save{{left:1300px;width:520px}}
.str{{display:block;width:4px;height:120px;margin:0 auto;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.4)}}
.tg{{position:relative;height:112px;border-radius:22px;background:{RED};color:#fff;display:flex;align-items:center;justify-content:center;
  font:800 54px 'Baloo Da 2';line-height:1.3;white-space:nowrap;box-shadow:0 18px 44px rgba(0,0,0,.35)}}
.tg span{{padding-top:4px}}
.tg b{{position:absolute;left:50%;top:-9px;width:18px;height:18px;margin-left:-9px;border-radius:50%;background:#fff}}

/* skit pieces */
.qm{{position:absolute;font:800 220px 'Bricolage Grotesque';line-height:1;color:#FFD23F;-webkit-text-stroke:10px {INK};paint-order:stroke fill;text-shadow:0 14px 30px rgba(0,0,0,.35);transform-origin:50% 60%}}
#dots{{position:absolute;left:1010px;top:300px;height:104px;padding:0 34px;border-radius:52px 52px 52px 10px;background:#fff;display:flex;align-items:center;gap:16px;
  box-shadow:0 14px 34px rgba(0,0,0,.28);transform-origin:0 100%}}
#dots i{{width:26px;height:26px;border-radius:50%;background:{INK};display:block}}
#meter{{position:absolute;right:60px;top:52px;width:520px;height:132px;border-radius:66px;background:#fff;display:flex;align-items:center;gap:20px;padding:0 34px 0 20px;
  box-shadow:0 18px 44px rgba(0,0,0,.3)}}
.fcs{{position:relative;flex:none;width:92px;height:92px}}
.fc{{position:absolute;inset:0;display:block;transform-origin:50% 50%}}
.mb{{flex:1}}
.ml{{display:flex;justify-content:space-between;align-items:center;font:700 22px 'Bricolage Grotesque';letter-spacing:.16em;color:{INK};margin-bottom:12px}}
.ml b{{color:{RED}}}
.mt{{height:18px;border-radius:99px;background:#ECEEF1;overflow:hidden}}
#mfill{{height:100%;width:100%;border-radius:99px;background:{RED};transform-origin:0 50%}}
#twenty{{position:absolute;right:70px;top:210px;width:470px;padding:26px 30px 30px;border-radius:38px;background:#fff;display:grid;grid-template-columns:repeat(5,1fr);
  gap:12px 8px;justify-items:center;box-shadow:0 24px 60px rgba(0,0,0,.34)}}
#twenty b{{grid-column:1/-1;font:800 50px 'Baloo Da 2';line-height:1.3;color:{INK};margin-bottom:4px}}
#twenty i{{display:block;color:#E3E6EA;transform-origin:50% 60%}}
#twenty svg{{display:block;fill:currentColor}}

/* light pages */
#page,#cpage{{position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,#fff 0%,#FFF8F7 100%)}}
#band{{position:absolute;left:0;right:0;top:330px;height:420px;background:{PALE};transform-origin:0 50%}}
.hg{{position:absolute;left:100px;top:196px;width:800px;height:500px;display:flex;flex-direction:column;justify-content:center;color:{INK}}}
.hs{{font:600 54px 'Baloo Da 2';line-height:76px}}
.hb{{font:800 132px 'Baloo Da 2';line-height:158px;color:{RED}}}
.hg .w{{display:inline-block;transform-origin:0 70%;white-space:nowrap}}
.il{{position:absolute;left:990px;top:0;width:830px;height:{H}px;display:flex;align-items:center;justify-content:center}}
.cal{{width:660px;padding:40px;border-radius:44px;background:#fff;display:grid;grid-template-columns:repeat(5,1fr);gap:16px;box-shadow:0 30px 80px rgba(19,20,24,.14),0 4px 12px rgba(19,20,24,.06)}}
.cal i{{height:100px;border-radius:22px;background:{PALE};color:#C9A0A2;display:flex;align-items:center;justify-content:center;transform-origin:50% 50%}}
.cal b{{font:700 34px 'Bricolage Grotesque'}}
.rows{{width:800px}}
.rw{{height:112px;margin-bottom:16px;border-radius:28px;background:#fff;display:flex;align-items:center;gap:26px;padding:0 30px 0 22px;
  box-shadow:0 18px 44px rgba(19,20,24,.10),0 2px 8px rgba(19,20,24,.05)}}
.rw b{{flex:none;width:72px;height:72px;border-radius:50%;background:{RED};display:flex;align-items:center;justify-content:center;transform-origin:50% 50%}}
.rw span{{font:600 46px 'Bricolage Grotesque';color:{INK};letter-spacing:-.02em;white-space:nowrap}}
.rw em{{margin-left:auto;font:700 30px 'Bricolage Grotesque';font-style:normal;color:#D5D8DD}}
.duo{{display:flex;gap:30px}}
.du,.tr{{border-radius:40px;background:#fff;display:flex;flex-direction:column;align-items:center;box-shadow:0 30px 80px rgba(19,20,24,.14),0 4px 12px rgba(19,20,24,.06);transform-origin:50% 60%}}
.du{{width:380px;height:500px;padding-top:54px}}
.du b{{width:168px;height:168px;border-radius:50%;background:{RED};display:flex;align-items:center;justify-content:center}}
.du strong{{margin-top:34px;font:800 44px 'Bricolage Grotesque';line-height:1.14;color:{INK};text-align:center;letter-spacing:-.02em}}
.du span{{margin-top:20px;font:800 44px 'Baloo Da 2';line-height:1.3;color:{RED}}}
.trio{{display:flex;gap:24px}}
.tr{{width:256px;height:480px;padding-top:46px;color:{RED}}}
.tr b{{display:block;height:84px}}
.tr strong{{font:800 190px 'Baloo Da 2';line-height:1.2;margin-top:6px}}
.tr span{{font:600 36px 'Baloo Da 2';line-height:1.3;white-space:nowrap}}
.chart{{position:relative;width:800px;height:560px;padding:50px 20px 50px;border-radius:44px;background:#fff;box-shadow:0 30px 80px rgba(19,20,24,.14),0 4px 12px rgba(19,20,24,.06)}}
.chart .bars{{position:absolute;left:60px;right:60px;bottom:56px;height:400px;display:flex;align-items:flex-end;gap:26px;border-bottom:4px solid #E6E9ED}}
.chart .bars i{{flex:1;display:block;border-radius:18px 18px 0 0;background:#F6CACC;transform-origin:50% 100%}}
.chart .bars i:last-child{{background:{RED}}}
.chart svg{{position:absolute;left:20px;top:44px}}
#more{{position:absolute;left:54px;top:46px;padding:8px 30px 2px;border-radius:99px;background:{INK};color:#fff;font:800 46px 'Baloo Da 2';line-height:1.3;transform-origin:50% 50%}}

/* contact page */
#cpage{{z-index:2}}
.cl{{position:absolute;left:110px;top:150px;width:760px}}
.cl img{{display:block;width:540px;height:auto}}
.cad{{display:inline-block;margin-top:40px;padding:10px 34px 2px;border-radius:99px;background:{RED};color:#fff;font:800 52px 'Baloo Da 2';line-height:1.3}}
.cph{{margin-top:34px;display:flex;align-items:center;gap:22px;transform-origin:0 50%}}
.cph b{{display:none}}
.cph svg{{flex:none;width:88px;height:88px;padding:18px;border-radius:50%;background:{RED}}}
.cph span{{font:800 92px 'Bricolage Grotesque';color:{INK};letter-spacing:-.03em;white-space:nowrap}}
.cst{{margin-top:14px;font:600 40px 'Bricolage Grotesque';color:#6A6F78;white-space:nowrap}}
#mapc{{position:absolute;left:1000px;top:110px;width:820px;height:860px;border-radius:44px;overflow:hidden;background:#F1F3F5;
  box-shadow:0 34px 90px rgba(19,20,24,.18),0 6px 16px rgba(19,20,24,.08);transform-origin:50% 50%}}
#mapc svg{{display:block}}
.mh{{position:absolute;left:26px;top:26px;z-index:3}}
.mh span{{display:block;padding:10px 30px 2px;border-radius:99px;background:{INK};color:#fff;font:800 44px 'Baloo Da 2';line-height:1.3;white-space:nowrap}}
.mp{{position:absolute;width:66px;height:88px;z-index:2}}
.mp svg{{position:relative;z-index:1;display:block}}
.mlab{{position:absolute;z-index:2;padding:9px 22px 8px;border-radius:16px;background:#fff;color:{INK};font:700 32px 'Bricolage Grotesque';white-space:nowrap;
  box-shadow:0 8px 22px rgba(19,20,24,.2);transform-origin:50% 50%}}
"""

SAFE_GUIDE = ('<div style="position:absolute;inset:0;z-index:99;pointer-events:none;border:60px solid rgba(255,0,0,.28)"></div>')


def build():
    c_html, c_tw = caps()
    k_html, k_tw = skit()
    b_back, b_front, b_tw = behind()
    p_html, p_tw = pages()
    e_html, e_tw = contact()
    tweens = cuts() + k_tw + b_tw + p_tw + e_tw + c_tw
    nl = '\n'
    return f"""<!doctype html>
<html lang="bn" data-resolution="landscape">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<link rel="stylesheet" href="assets/fonts/fonts.css" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="{W}" data-height="{H}">
  <audio id="voice" src="assets/aroll.mp4" data-start="0" data-media-start="0" data-duration="{AROLL:.3f}" data-track-index="2" data-volume="1"></audio>
  <audio id="bed" src="assets/bed.mp3" data-start="0" data-media-start="0" data-duration="{DUR:.3f}" data-track-index="3" data-volume="{MUSIC_VOL}"></audio>
{nl.join(audio())}
  <div id="page">
{nl.join(p_html)}
  </div>
{nl.join(e_html)}
  <div id="cardwrap"><div id="card">
    <div id="stage">
      <video id="vid" class="full" src="assets/aroll.mp4" muted playsinline data-start="0" data-media-start="0" data-duration="{AROLL:.3f}" data-track-index="0"></video>
      <div id="gradT"></div>
{nl.join(b_back)}
{nl.join(cutouts())}
    </div>
    <div id="gradB"></div><div id="gradL"></div><div id="gradR"></div>
{nl.join(k_html)}
{nl.join(b_front)}
{nl.join(c_html)}
  </div></div>
  <div id="bug"><img id="bugw" src="{BRAND['logo_white']}" alt="" /><img id="bugc" src="{BRAND['logo']}" alt="" /></div>
{SAFE_GUIDE if SAFE else ''}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
gsap.set('#bug',{{autoAlpha:0}});
{nl.join(tweens)}
tl.set({{}}, {{}}, {DUR:.3f});
window.__timelines["main"] = tl;
</script>
</body>
</html>
"""


with open('index.html', 'w', encoding='utf-8', newline='\n') as _f:
    _f.write(build())
print(f'wrote index.html {DUR:.3f}s (voice {AROLL:.3f}s)  cuts {[round(c, 2) for c in CUTS]}  page {PAGE_A:.2f}-{PAGE_B:.2f}  end@{END_T:.2f}')
