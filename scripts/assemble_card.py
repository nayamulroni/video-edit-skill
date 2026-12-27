#!/usr/bin/env python3
"""Landscape look: cut landscape (or any non-vertical) footage into <project>/assets/aroll.mp4 at the given size, colour corrected.

Usage:  PY assemble_card.py <project_dir> [--size 1920x1080] [--look natural|graded] [--no-grade]
Needs <project>/sources.json (from ingest.py) and <project>/edl.json, one entry per SHOT:
  [{"id": "skit", "clip": "c1", "in": 0.0, "out": 8.567, "cx": 0.53, "cy": 0.5, "sat": 1.0, "line": "..."}, ...]
  cx, cy   centre of the crop as fractions of the source frame (keep the speaker inside the card, per shot)
  zoom     optional extra punch-in (1 = the largest crop that fills the card)
  sat      optional saturation multiplier for one shot (0.9 for a shot that is already colourful)
Writes segments.json (first frame + frame count per shot), like assemble.py.

Differences from assemble.py (vertical talking head):
- the output keeps the footage shape (default 1920x1080) for assets/template/build_landscape.py; any --size crops to that aspect
- a colour correction is baked in (washed-out phone footage: contrast, saturation, warmer, soft highlights)
- shots that follow each other in the same clip keep their audio untouched (no fade at the join), so a clip that was
  already cut by someone else plays through without ticks; the voice gets a high-pass, light denoise and a limiter
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skillenv  # noqa: E402

FF, FP = skillenv.tool('ffmpeg'), skillenv.tool('ffprobe')
GRADE = ("eq=contrast=1.10:saturation={sat:.3f}:gamma=0.93,colorbalance=rm=0.03:bm=-0.04:rh=0.02:bh=-0.03,"
         "curves=all='0/0 0.25/0.22 0.75/0.76 1/0.97',unsharp=5:5:0.5")
BASE_SAT = 1.22
# iPhone HDR (HLG / PQ, bt2020): graded as if it were SDR it looks grey and washed out, and the file stays tagged HDR so
# every player shows it differently. Convert to SDR bt709 first. npl sets how bright the result is: 100 matches what the
# phone and QuickTime show for the same clip, 203 is the textbook value and comes out a stop darker.
HDR_TO_SDR = ('zscale=t=linear:npl={npl},format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,'
              'zscale=t=bt709:m=bt709:r=tv,format=yuv420p')
# --look natural (default): the footage as shot, same brightness as the original, true colours, a touch of lift
# --look graded: darker and stylised (more contrast, teal shadows, warm skin). A client sent this one back as
#                "dimmed out, faded, not normal": use it only when a look is asked for.
HDR_LOOKS = {
    'natural': (100, 'eq=gamma=1.07:saturation={sat:.3f},unsharp=5:5:0.4', 1.07),
    'graded': (203, "eq=contrast=1.13:saturation={sat:.3f}:gamma=1.05,colorbalance=rs=-0.04:bs=0.06:rm=0.03:bm=-0.03:rh=0.03:bh=-0.035,"
                    "curves=all='0/0 0.22/0.18 0.5/0.5 0.78/0.83 1/1',unsharp=5:5:0.5", 1.24),
}
SDR_TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


def is_hdr(f):
    trc = subprocess.run([FP, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_transfer', '-of', 'csv=p=0', f],
                         **skillenv.TEXT).stdout.strip()
    return trc in ('arib-std-b67', 'smpte2084')
# room noise: high-pass, two denoise passes, a soft downward expander for the gaps between words, then a limiter
VOICE = ('highpass=f=90,afftdn=nr=14:nf=-38:tn=1,afftdn=nr=8:nf=-44,'
         'agate=threshold=0.018:ratio=1.8:range=0.35:attack=4:release=140,alimiter=limit=0.84:level=disabled')


def size(f):
    w, h = subprocess.run([FP, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f],
                          **skillenv.TEXT).stdout.strip().split(',')[:2]
    return int(w), int(h)


def src_fps(f):
    a, b = subprocess.run([FP, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate', '-of', 'csv=p=0', f],
                          **skillenv.TEXT).stdout.strip().split(',')[0].split('/')
    return float(a) / float(b)


def frames(f):
    return int(subprocess.run([FP, '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames',
                               '-of', 'csv=p=0', f], **skillenv.TEXT).stdout.strip().split(',')[0])


def crop(s, sw, sh, cw, ch):
    """largest crop with the card's aspect, divided by zoom, centred on (cx, cy) and kept inside the frame"""
    z = max(s.get('zoom', 1), 1)
    w = min(sw, sh * cw / ch) / z
    h = w * ch / cw
    w, h = int(w / 2) * 2, int(h / 2) * 2
    x = min(max(round(s.get('cx', .5) * sw - w / 2), 0), sw - w)
    y = min(max(round(s.get('cy', .5) * sh - h / 2), 0), sh - h)
    return f'crop={w}:{h}:{x}:{y}'


def main():
    skillenv.utf8_stdio()
    args = sys.argv[1:]
    grade = '--no-grade' not in args
    look = 'natural'
    if '--look' in args:
        i = args.index('--look')
        look = args[i + 1]
        del args[i:i + 2]
    if look not in HDR_LOOKS:
        sys.exit(f'--look must be one of {", ".join(HDR_LOOKS)}')
    cw, ch = 1920, 1080
    if '--size' in args:
        i = args.index('--size')
        cw, ch = (int(v) for v in args[i + 1].lower().split('x'))
        del args[i:i + 2]
    proj = skillenv.path_arg([a for a in args if not a.startswith('--')][0])
    work, assets = os.path.join(proj, 'work'), os.path.join(proj, 'assets')
    with open(os.path.join(proj, 'sources.json'), encoding='utf-8') as fh:
        src = json.load(fh)
    with open(os.path.join(proj, 'edl.json'), encoding='utf-8') as fh:
        edl = json.load(fh)
    os.makedirs(work, exist_ok=True)
    os.makedirs(assets, exist_ok=True)
    parts, meta = [], []
    for k, s in enumerate(edl):
        f = src[s['clip']]
        sw, sh = size(f)
        # frame-exact: snap both ends to the source frame grid and count frames, or every shot gains a frame and
        # the picture slowly runs behind the voice
        fps = src_fps(f)
        f0, f1 = round(s['in'] * fps), round(s['out'] * fps)
        ss, d = max((f0 - .5) / fps, 0), (f1 - f0) / fps
        n = round(d * 30)
        hdr = is_hdr(f)
        npl, hgrade, hsat = HDR_LOOKS[look]
        vf = [crop(s, sw, sh, cw, ch)] + ([HDR_TO_SDR.format(npl=npl)] if hdr else []) + [f'scale={cw}:{ch}:flags=lanczos']
        if grade:
            vf.append((hgrade if hdr else GRADE).format(sat=(hsat if hdr else BASE_SAT) * s.get('sat', 1)))
        vf.append('fps=30')
        prev, nxt = (edl[k - 1] if k else None), (edl[k + 1] if k + 1 < len(edl) else None)
        af = [f'atrim=0:{d:.5f}']
        if not (prev and prev['clip'] == s['clip'] and abs(prev['out'] - s['in']) < .002):
            af.append('afade=t=in:d=0.02')
        if not (nxt and nxt['clip'] == s['clip'] and abs(nxt['in'] - s['out']) < .002):
            af.append(f'afade=t=out:st={d - 0.03:.3f}:d=0.03')
        out = os.path.join(work, f'seg_{k}.mp4')
        subprocess.run([FF, '-loglevel', 'error', '-y', '-ss', f'{ss:.5f}', '-i', f,
                        '-map', '0:v:0', '-map', '0:a:0', '-vf', ','.join(vf), '-frames:v', str(n), '-af', ','.join(af),
                        '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', *SDR_TAGS,
                        '-c:a', 'pcm_s16le', '-ar', '48000', out], check=True)
        parts.append(out)
        meta.append({**s, 'src_in': s['in'], 'src_out': s['out']})
    concat = os.path.join(work, 'concat.txt')
    with open(concat, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(''.join(skillenv.concat_entry(os.path.basename(p)) for p in parts))
    aroll = os.path.join(assets, 'aroll.mp4')
    subprocess.run([FF, '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', concat,
                    '-vf', 'setpts=N/30/TB', '-r', '30', '-fps_mode', 'cfr', '-af', 'asetpts=PTS-STARTPTS,' + VOICE,
                    '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-g', '30', '-keyint_min', '30', '-pix_fmt', 'yuv420p', *SDR_TAGS,
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', aroll], check=True)
    fr = 0
    for k, m in enumerate(meta):
        n = frames(parts[k])
        m['frame'], m['frames'] = fr, n
        fr += n
    with open(os.path.join(proj, 'segments.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, indent=1)
    for m in meta:
        print(f"frame {m['frame']:4d} ({m['frame'] / 30:6.3f}s) +{m['frames']:3d}f  {m['id']:8s} {m['clip']} {m['in']}-{m['out']}  {m.get('line', '')}")
    total = frames(aroll)
    print(f'card {cw}x{ch}  total frames {fr} (aroll.mp4 has {total})' + ('' if total == fr else '  << MISMATCH, investigate'))


if __name__ == '__main__':
    main()
