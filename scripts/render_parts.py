#!/usr/bin/env python3
"""Fallback render: the reel in short parts, joined without a visible seam, with the sound mixed once at the end.

Usage (from the project folder, after `PY build.py`):
  PY render_parts.py <project_dir> renders/<slug>-v1.mp4 [--part 3] [--quality high]

Use it when `HF render` stops with "capture stalled: no frame progress". That happens on machines without a GPU
(cloud workspaces, small Linux servers), where Chrome chokes on the transparent cutout after ~100-150 frames.
Each part is its own short composition: media is offset, and the real timeline is driven from the part's start time.
Finished parts are kept in work/parts/, so running the same command again continues where it stopped.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skillenv  # noqa: E402

FPS = 30
REG = 'window.__timelines["main"] = tl;'


def attr(tag, name, default=None):
    m = re.search(rf'\b{name}="([^"]*)"', tag)
    return m.group(1) if m else default


def put(tag, name, value):
    if attr(tag, name) is None:
        return re.sub(r'^<(\w+)', rf'<\1 {name}="{value}"', tag)
    return re.sub(rf'\b{name}="[^"]*"', f'{name}="{value}"', tag)


def part_html(html, a, b):
    """The composition for seconds a..b of the full one (silent)."""
    html = re.sub(r'<audio\b[^>]*>\s*</audio>', '', html)

    def video(m):
        tag = m.group(1)
        s, d, ms = (float(attr(tag, k, 0)) for k in ('data-start', 'data-duration', 'data-media-start'))
        s2, e2 = max(s, a), min(s + d, b)
        if e2 - s2 < 1e-3:
            return ''
        tag = put(put(put(tag, 'data-start', f'{s2 - a:.4f}'), 'data-duration', f'{e2 - s2:.4f}'), 'data-media-start', f'{ms + s2 - s:.4f}')
        return tag + '</video>'
    html = re.sub(r'(<video\b[^>]*>)\s*</video>', video, html)
    html = re.sub(r'<div id="root"[^>]*>', lambda m: put(m.group(0), 'data-duration', f'{b - a:.4f}'), html)
    if REG not in html:
        sys.exit(f'index.html has no line `{REG}`: build it with the template build.py')
    return html.replace(REG, 'const part = gsap.timeline({ paused: true });\n'
                        f"part.fromTo(tl, {{ time: {a:.5f} }}, {{ time: {b:.5f}, duration: {b - a:.5f}, ease: 'none' }}, 0);\n"
                        'window.__timelines["main"] = part;')


def mix_audio(ff, html, dur, out):
    ins, flt, names = [], [], []
    for k, tag in enumerate(re.findall(r'<audio\b[^>]*>', html)):
        s, d, ms, vol = (float(attr(tag, n, v)) for n, v in (('data-start', 0), ('data-duration', dur), ('data-media-start', 0), ('data-volume', 1)))
        ins += ['-i', attr(tag, 'src')]
        flt.append(f'[{k}:a]atrim={ms:.4f}:{ms + d:.4f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,'
                   f'volume={vol:.4f},adelay={round(s * 1000)}:all=1[a{k}]')
        names.append(f'[a{k}]')
    flt.append(f"{''.join(names)}amix=inputs={len(names)}:normalize=0:duration=longest,alimiter=limit=0.95:level=0,apad,atrim=0:{dur:.4f}[out]")
    subprocess.run([ff, '-loglevel', 'error', '-y', *ins, '-filter_complex', ';'.join(flt), '-map', '[out]', '-c:a', 'pcm_s16le', out], check=True)


def main():
    skillenv.utf8_stdio()
    args = sys.argv[1:]
    opt = {'--part': '3', '--quality': 'high'}
    for k in opt:
        if k in args:
            i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
    os.chdir(skillenv.path_arg(args[0]))
    out, ff, fp = args[1], skillenv.tool('ffmpeg'), skillenv.tool('ffprobe')
    with open('index.html', encoding='utf-8') as fh:
        html = fh.read()
    if 'rgba(255,0,0,.28)' in html:
        sys.exit('index.html still has the red safe-zone guide: run build.py without --safe first')
    dur = float(attr(re.search(r'<div id="root"[^>]*>', html).group(0), 'data-duration'))
    total, step = round(dur * FPS), max(1, round(float(opt['--part']) * FPS))
    aroll = os.stat(os.path.join('assets', 'aroll.mp4'))
    parts, n = [], (total + step - 1) // step
    for k, f0 in enumerate(range(0, total, step)):
        f1 = min(f0 + step, total)
        body = part_html(html, f0 / FPS, f1 / FPS)
        tag = hashlib.sha1(f"{body}{opt['--quality']}{aroll.st_mtime_ns}{aroll.st_size}".encode()).hexdigest()[:10]
        folder = os.path.join('work', 'parts', f'p{k:02d}_{tag}')
        mp4 = os.path.join(folder, 'part.mp4')
        if not os.path.isfile(mp4):
            os.makedirs(folder, exist_ok=True)
            for name in ('hyperframes.json', 'package.json'):
                shutil.copyfile(name, os.path.join(folder, name))
            for name in ('assets', 'agents'):
                if os.path.isdir(name) and not os.path.isdir(os.path.join(folder, name)):
                    shutil.copytree(name, os.path.join(folder, name), copy_function=link)
            with open(os.path.join(folder, 'index.html'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(body)
            hf = os.path.join(skillenv.SKILL_DIR, 'scripts', 'hf.py')
            r = subprocess.run([sys.executable, hf, 'render', '-o', 'tmp.mp4', '--quality', opt['--quality'], '--workers', '1'],
                               cwd=folder, **skillenv.TEXT)
            tmp = os.path.join(folder, 'tmp.mp4')
            if r.returncode or not os.path.isfile(tmp):
                print((r.stdout + r.stderr)[-1500:])
                sys.exit(f'part {k + 1}/{n} failed. Run the same command again to continue, or use a smaller --part')
            os.replace(tmp, mp4)
        print(f'part {k + 1}/{n} done ({f1}/{total} frames)', flush=True)
        parts.append(mp4)
    listing = os.path.join('work', 'parts', 'list.txt')
    with open(listing, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(''.join(f"file '{os.path.basename(os.path.dirname(p))}/part.mp4'\n" for p in parts))
    wav = os.path.join('work', 'parts', 'mix.wav')
    mix_audio(ff, html, dur, wav)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    subprocess.run([ff, '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', listing, '-i', wav, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    got = int(subprocess.run([fp, '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                              '-of', 'csv=p=0', out], **skillenv.TEXT).stdout.strip().split(',')[0])
    print(f'{out}: {got} frames, expected {total}' + ('' if got == total else '  << MISMATCH, investigate'))


def link(src, dst):
    """hard link when the disk allows it, copy otherwise (the parts share the same media)"""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


if __name__ == '__main__':
    main()
