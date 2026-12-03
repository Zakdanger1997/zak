#!/usr/bin/env python3
"""ytgrab - a thin, friendly wrapper around yt-dlp for the ai-video-studio plugin.

    ytgrab.py info       URL                      # title, length, chapters, subtitle languages
    ytgrab.py download   URL [--audio mp3] [--quality 720] [--playlist]
    ytgrab.py transcript URL [--lang en]          # subtitles -> clean .txt + timestamped .md
    ytgrab.py clip       URL|FILE --start 1:05 --end 1:40 [--vertical]
    ytgrab.py reference  URL --dir PROJECT_DIR    # info + transcript into PROJECT_DIR/reference/

Works with YouTube and the ~1800 other sites yt-dlp supports. Outputs go to --out
(default: ./downloads); every command prints the paths it wrote on stdout.
If a site asks you to sign in ("confirm you're not a bot"), pass
--cookies-from-browser chrome (or firefox, edge, safari) or --cookies cookies.txt.
Requires: python3, ffmpeg, `pip install yt-dlp` (keep it updated: pip install -U yt-dlp).
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

TEMPLATE = '%(title).80B [%(id)s].%(ext)s'


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def is_url(s):
    return bool(re.match(r'^[a-z][a-z0-9+.-]*://', s, re.I))


def ytdlp_cmd():
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, '-m', 'yt_dlp']
    except ImportError:
        exe = shutil.which('yt-dlp')
        if exe:
            return [exe]
    sys.exit('yt-dlp is not installed. Run: pip install -U yt-dlp')


def auth_args(a):
    out = []
    if a.cookies_from_browser:
        out += ['--cookies-from-browser', a.cookies_from_browser]
    if a.cookies:
        out += ['--cookies', a.cookies]
    return out


def ytdlp(a, args, capture=False):
    cmd = ytdlp_cmd() + ['--no-warnings'] + auth_args(a) + args
    log('$', ' '.join(cmd)[:300])
    r = subprocess.run(cmd, stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        err = r.stderr or ''
        log(err.strip()[-2000:])
        if re.search(r"not a bot|Sign in to confirm|cookies", err, re.I):
            log('\nThe site wants a signed-in browser. Retry with --cookies-from-browser chrome '
                '(or firefox/edge/safari), or run this on your own computer.')
        elif re.search(r'HTTP Error 403', err):
            log('\nThe site refused the media download (403). Update yt-dlp (pip install -U yt-dlp); YouTube also '
                'blocks downloads from cloud/datacenter servers, so run it on your own computer, or add --cookies-from-browser.')
        elif re.search(r'Unable to extract|Unsupported URL|nsig', err):
            log('\nThis is often fixed by updating yt-dlp: pip install -U yt-dlp')
        sys.exit(r.returncode)
    return r.stdout


def get_info(a, url, playlist=False):
    out = ytdlp(a, ['-J', '--no-playlist' if not playlist else '--flat-playlist', url], capture=True)
    return json.loads(out)


def hms(sec):
    sec = int(sec or 0)
    return f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def to_seconds(t):
    t = str(t).strip()
    parts = [float(x) for x in t.split(':')]
    s = 0.0
    for x in parts:
        s = s * 60 + x
    return s


def outdir(a):
    d = os.path.abspath(a.out)
    os.makedirs(d, exist_ok=True)
    return d


# ---------------------------------------------------------------- info
def cmd_info(a):
    info = get_info(a, a.url)
    subs = sorted((info.get('subtitles') or {}).keys())
    auto = sorted(k for k in (info.get('automatic_captions') or {}) if k.endswith('-orig') or '-' not in k)
    summary = {
        'title': info.get('title'), 'uploader': info.get('uploader') or info.get('channel'),
        'duration': hms(info.get('duration')), 'upload_date': info.get('upload_date'),
        'views': info.get('view_count'), 'language': info.get('language'),
        'resolution': f"{info.get('width')}x{info.get('height')}" if info.get('height') else None,
        'chapters': [f"{hms(c['start_time'])} {c.get('title', '')}" for c in info.get('chapters') or []],
        'subtitles': subs, 'auto_captions': auto[:40],
        'url': info.get('webpage_url') or a.url,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- download
def cmd_download(a):
    d = outdir(a)
    args = ['-P', d, '-o', TEMPLATE, '--print', 'after_move:filepath', '--progress',
            '--yes-playlist' if a.playlist else '--no-playlist']
    if a.audio:
        args += ['-f', 'ba/b', '-x', '--audio-format', a.audio, '--audio-quality', '0']
    else:
        q = '' if a.quality == 'best' else f"res:{a.quality},"
        args += ['-f', 'bv*+ba/b', '-S', f"{q}vcodec:h264,acodec:m4a", '--merge-output-format', 'mp4']
    if a.subs:
        args += ['--write-subs', '--write-auto-subs', '--sub-langs', a.subs, '--embed-subs']
    if a.thumbnail:
        args += ['--write-thumbnail', '--convert-thumbnails', 'jpg']
    out = ytdlp(a, args + [a.url], capture=True)
    for ln in out.splitlines():
        if ln.strip():
            print(ln.strip())


# ---------------------------------------------------------------- transcript
def pick_track(info, lang):
    """Choose the best subtitle key: human subs first, then the original-language auto captions."""
    subs, auto = info.get('subtitles') or {}, info.get('automatic_captions') or {}
    subs = {k: v for k, v in subs.items() if k != 'live_chat'}
    langs = [lang] if lang else [l for l in (info.get('language'), 'en') if l]
    for L in langs:
        for pool, kind in ((subs, 'subtitles'), (auto, 'auto')):
            for key in (L, f"{L}-orig"):
                if key in pool:
                    return key, kind
            for key in sorted(pool):
                if key.split('-')[0] == L.split('-')[0] and (kind == 'subtitles' or key.endswith('-orig') or '-' not in key):
                    return key, kind
    if not lang:  # no preferred language: take any human track, then any original auto track
        if subs:
            return sorted(subs)[0], 'subtitles'
        orig = [k for k in auto if k.endswith('-orig')]
        if orig:
            return orig[0], 'auto'
    return None, None


def vtt_ts(s):
    return to_seconds(s.replace(',', '.'))


def clean_vtt(path):
    """Parse a (possibly rolling, auto-generated) VTT into [(start_seconds, line)] without repeats."""
    lines, seen_recent, start = [], [], None
    for raw in open(path, encoding='utf-8', errors='replace'):
        raw = raw.rstrip('\n')
        m = re.match(r'\s*([\d:.,]+)\s*-->\s*([\d:.,]+)', raw)
        if m:
            start = vtt_ts(m.group(1)); continue
        if start is None or not raw.strip() or raw.startswith(('WEBVTT', 'Kind:', 'Language:', 'NOTE')):
            continue
        txt = re.sub(r'<[^>]+>', '', raw)
        txt = (txt.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
               .replace('&#39;', "'").replace('&quot;', '"'))
        txt = re.sub(r'\s+', ' ', txt).strip()
        if not txt or re.fullmatch(r'\[(music|applause|laughter|موسيقى)\]', txt, re.I):
            continue
        if txt in seen_recent:
            continue
        lines.append((start, txt))
        seen_recent = (seen_recent + [txt])[-3:]
    return lines


def write_transcript(info, vtt, base, every=30):
    lines = clean_vtt(vtt) if vtt else []
    title = info.get('title') or ''
    url = info.get('webpage_url') or ''
    txt_path, md_path = base + '.txt', base + '.md'
    if lines:
        text = ' '.join(t for _, t in lines)
        text = re.sub(r'\s+([,.!?؟،])', r'\1', text)
        open(txt_path, 'w', encoding='utf-8').write(text + '\n')
        md = [f"# {title}", '', f"Source: {url}  ", f"Length: {hms(info.get('duration'))}", '']
        block_t, block = None, []
        for t, s in lines:
            if block_t is None:
                block_t = t
            if t - block_t >= every and block:
                md.append(f"**[{hms(block_t)}]** " + ' '.join(block)); md.append(''); block_t, block = t, []
            block.append(s)
        if block:
            md.append(f"**[{hms(block_t)}]** " + ' '.join(block))
        open(md_path, 'w', encoding='utf-8').write('\n'.join(md) + '\n')
        return txt_path, md_path, len(text.split())
    # fallback: no subtitles anywhere
    desc = info.get('description') or ''
    note = '(No subtitles available for this video; title and description only.)'
    open(txt_path, 'w', encoding='utf-8').write(f"{title}\n\n{note}\n\n{desc}\n")
    open(md_path, 'w', encoding='utf-8').write(f"# {title}\n\nSource: {url}\n\n{note}\n\n{desc}\n")
    return txt_path, md_path, 0


def fetch_transcript(a, url, d, lang=None):
    info = get_info(a, url)
    key, kind = pick_track(info, lang)
    stem = re.sub(r'[\\/:*?"<>|]+', '_', (info.get('title') or info.get('id') or 'video'))[:80].strip()
    base = os.path.join(d, f"{stem} [{info.get('id', '')}]")
    vtt = None
    if key:
        log(f"using {kind} track: {key}")
        with tempfile.TemporaryDirectory() as tmp:
            ytdlp(a, ['--skip-download', '--no-playlist', '--write-subs' if kind == 'subtitles' else '--write-auto-subs',
                      '--sub-langs', key, '--sub-format', 'vtt/best', '--convert-subs', 'vtt',
                      '-P', tmp, '-o', 'sub.%(ext)s', url], capture=True)
            found = [f for f in os.listdir(tmp) if f.endswith('.vtt')]
            if found:
                vtt = base + f".{key}.vtt"
                shutil.move(os.path.join(tmp, found[0]), vtt)
    else:
        log('no subtitle track found; falling back to title and description')
    txt, md, words = write_transcript(info, vtt, base, a.every)
    return info, key, kind, txt, md, vtt, words


def cmd_transcript(a):
    info, key, kind, txt, md, vtt, words = fetch_transcript(a, a.url, outdir(a), a.lang)
    log(f"{words} words" + (f" from {kind} track '{key}'" if key else ''))
    for p in (txt, md, vtt):
        if p:
            print(p)


# ---------------------------------------------------------------- clip
def vertical_filter(w=1080, h=1920):
    return f"crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',scale={w}:{h},setsar=1"


def cmd_clip(a):
    d = outdir(a)
    s, e = to_seconds(a.start), to_seconds(a.end)
    if e <= s:
        sys.exit('--end must be after --start')
    tag = f"{hms(s).replace(':', '.')}-{hms(e).replace(':', '.')}"
    if is_url(a.src):
        with tempfile.TemporaryDirectory() as tmp:
            out = ytdlp(a, ['--no-playlist', '-f', 'bv*+ba/b', '-S', f"res:{a.quality},vcodec:h264,acodec:m4a",
                            '--merge-output-format', 'mp4', '--download-sections', f"*{s}-{e}", '--force-keyframes-at-cuts',
                            '-P', tmp, '-o', '%(title).70B [%(id)s].%(ext)s', '--print', 'after_move:filepath', a.src], capture=True)
            src = [ln.strip() for ln in out.splitlines() if ln.strip()][-1]
            name = os.path.splitext(os.path.basename(src))[0]
            dst = os.path.join(d, f"{name} {tag}{' 9x16' if a.vertical else ''}.mp4")
            if a.vertical or a.mute:
                encode(src, dst, None, None, a)
            else:
                shutil.move(src, dst)
    else:
        if not os.path.exists(a.src):
            sys.exit(f"file not found: {a.src}")
        name = os.path.splitext(os.path.basename(a.src))[0]
        dst = os.path.join(d, f"{name} {tag}{' 9x16' if a.vertical else ''}.mp4")
        encode(a.src, dst, s, e, a)
    print(dst)


def encode(src, dst, s, e, a):
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error']
    if s is not None:
        cmd += ['-ss', f"{s:.3f}", '-to', f"{e:.3f}"]
    cmd += ['-i', src]
    if a.vertical:
        cmd += ['-vf', vertical_filter()]
    cmd += ['-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p']
    cmd += ['-an'] if a.mute else ['-c:a', 'aac', '-b:a', '160k']
    cmd += ['-movflags', '+faststart', dst]
    log('$', ' '.join(cmd)[:300])
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------- reference (feeds make-ai-video)
def cmd_reference(a):
    d = os.path.join(os.path.abspath(a.dir), 'reference')
    os.makedirs(d, exist_ok=True)
    info, key, kind, txt, md, vtt, words = fetch_transcript(a, a.url, d, a.lang)
    meta = {
        'title': info.get('title'), 'uploader': info.get('uploader') or info.get('channel'),
        'url': info.get('webpage_url') or a.url, 'duration_s': info.get('duration'),
        'duration': hms(info.get('duration')), 'language': info.get('language'),
        'aspect': ('9:16' if (info.get('height') or 0) > (info.get('width') or 0) else '16:9') if info.get('width') else None,
        'views': info.get('view_count'), 'upload_date': info.get('upload_date'),
        'chapters': [{'start': hms(c['start_time']), 'title': c.get('title')} for c in info.get('chapters') or []],
        'description': (info.get('description') or '')[:3000],
        'transcript_track': key, 'transcript_kind': kind, 'transcript_words': words,
        'words_per_minute': round(words / (info['duration'] / 60)) if words and info.get('duration') else None,
        'transcript_txt': os.path.basename(txt), 'transcript_md': os.path.basename(md),
    }
    ref = os.path.join(d, 'reference.json')
    json.dump(meta, open(ref, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    log(f"reference: {meta['title']} ({meta['duration']}, {words} words, aspect {meta['aspect']})")
    print(ref); print(txt); print(md)


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--out', default='downloads', help='output folder (default ./downloads)')
    common.add_argument('--cookies-from-browser', metavar='BROWSER', help='chrome, firefox, edge, safari, brave ...')
    common.add_argument('--cookies', metavar='FILE', help='Netscape cookies.txt')

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='command', required=True)

    p = sp.add_parser('info', parents=[common], help='show title, length, chapters and subtitle languages')
    p.add_argument('url'); p.set_defaults(fn=cmd_info)

    p = sp.add_parser('download', parents=[common], help='download a video (mp4) or its audio')
    p.add_argument('url')
    p.add_argument('--audio', choices=['mp3', 'm4a', 'wav', 'opus', 'flac'], help='audio only, in this format')
    p.add_argument('--quality', default='1080', help='max height: 2160, 1440, 1080, 720, 480, 360 or best (default 1080)')
    p.add_argument('--playlist', action='store_true', help='download the whole playlist/channel URL')
    p.add_argument('--subs', metavar='LANGS', help='also embed subtitles, e.g. "en.*,ar"')
    p.add_argument('--thumbnail', action='store_true', help='also save the thumbnail as jpg')
    p.set_defaults(fn=cmd_download)

    p = sp.add_parser('transcript', parents=[common], help='subtitles -> clean text and timestamped markdown')
    p.add_argument('url')
    p.add_argument('--lang', help='language code (en, ar, tr, ...); default: the video\'s own language')
    p.add_argument('--every', type=int, default=30, help='seconds per timestamped paragraph (default 30)')
    p.set_defaults(fn=cmd_transcript)

    p = sp.add_parser('clip', parents=[common], help='cut a time range from a URL or a local file')
    p.add_argument('src', help='URL or local video file')
    p.add_argument('--start', required=True, help='e.g. 75, 1:15 or 0:01:15')
    p.add_argument('--end', required=True)
    p.add_argument('--vertical', action='store_true', help='center-crop to 9:16 (1080x1920) for Shorts/Reels')
    p.add_argument('--mute', action='store_true', help='drop the audio track')
    p.add_argument('--quality', default='1080', help='max height when cutting from a URL (default 1080)')
    p.set_defaults(fn=cmd_clip)

    p = sp.add_parser('reference', parents=[common], help='save info + transcript for make-ai-video')
    p.add_argument('url')
    p.add_argument('--dir', required=True, help='the video project folder (writes DIR/reference/)')
    p.add_argument('--lang')
    p.add_argument('--every', type=int, default=30)
    p.set_defaults(fn=cmd_reference)

    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
