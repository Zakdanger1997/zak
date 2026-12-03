---
name: yt-dlp
description: Download videos or audio, pull transcripts, cut clips, and grab reference videos from YouTube and 1800+ other sites (TikTok, Instagram, X, Vimeo, Facebook ...) with yt-dlp. Use when the user pastes a video link and wants it downloaded, converted to MP3, transcribed or summarized, wants subtitles or a transcript, wants a section cut out (optionally vertical 9:16 for Shorts/Reels), or wants to study or remake a reference video with the make-ai-video skill.
---

# yt-dlp: download, transcribe, clip, reference

The plugin ships `tools/ytgrab.py`, a wrapper around yt-dlp that picks sensible formats,
cleans transcripts, and explains errors in plain words. The plugin root is the folder that
contains this `skills/` directory; call the tool with `python3 <plugin root>/tools/ytgrab.py`.
Every command prints the paths it wrote on stdout (progress goes to stderr).

## 0. Setup check (once per session)

```bash
python3 -m yt_dlp --version || pip install -U yt-dlp
ffmpeg -version | head -1
```

If yt-dlp is older than about two months, update it first (`pip install -U yt-dlp`):
sites change often and most "Unable to extract" / 403 errors are fixed by an update.

## 1. Pick the command from what the user asked

| The user wants | Command |
|---|---|
| "what is this video?", length, chapters, which subtitle languages exist | `ytgrab.py info URL` |
| the video file | `ytgrab.py download URL [--quality 1080\|720\|480\|best]` |
| the audio / MP3 / podcast | `ytgrab.py download URL --audio mp3` (also `m4a`, `wav`, `opus`, `flac`) |
| a whole playlist or channel | add `--playlist` (confirm the count with `info` first if it is large) |
| transcript, subtitles, summary, notes, quotes, "what does he say" | `ytgrab.py transcript URL [--lang ar]` |
| a section cut out | `ytgrab.py clip URL_or_FILE --start 1:05 --end 1:40 [--vertical] [--mute]` |
| a reference to remake as an AI video | `ytgrab.py reference URL --dir <video project folder>` |

Common flags: `--out DIR` (default `./downloads`), `--cookies-from-browser chrome`
(or `firefox`, `edge`, `safari`, `brave`), `--cookies cookies.txt`.

Ask only for what is missing and matters: for a download, MP4 or MP3 (default MP4 1080p);
for a clip, the start and end times, and whether it is for Shorts/Reels (then `--vertical`).
Times accept `75`, `1:15` or `0:01:15`.

## 2. Transcripts

`transcript` prefers human subtitles, then the video's original-language auto captions,
and removes the rolling duplicates auto captions are full of. It writes:

- `<title> [id].txt`: one clean paragraph, ready to read, summarize or quote.
- `<title> [id].md`: the same text in paragraphs stamped every 30 s (`--every 60` to change), for "where does he say X".
- `<title> [id].<lang>.vtt`: the raw subtitle file.

Without `--lang` it uses the video's own language. If no subtitles exist at all, the `.txt`
holds the title and description and says so; tell the user rather than inventing content.
When summarizing, cite the timestamps from the `.md`.

## 3. Clips

- From a URL, only the requested range is downloaded (`--download-sections`, cut on exact frames).
- From a local file, ffmpeg re-encodes the range exactly.
- `--vertical` center-crops to 1080×1920 for Shorts, Reels and TikTok; `--mute` drops the sound.
- Output: H.264/AAC MP4 named `<title> <start>-<end>[ 9x16].mp4`.

## 4. Feeding the video studio (make-ai-video)

**Reference video to mirror.** Run
`ytgrab.py reference URL --dir <project folder>`. It writes `<project>/reference/`:
`reference.json` (title, length, aspect, chapters, description, words per minute) and the
transcript `.txt` / `.md`. Read them, write the beat sheet (hook, promise, analogy,
mechanism steps, numbers, misconception, recap, kicker), and match the reference's length,
aspect and pace in the new `project.json`. Mirror the structure only, never the words or pictures.

**Real footage in a scene.** A `freevid` scene can use a video clip instead of an AI picture:

```json
{ "title": "On the line", "text": "…narration…", "video": "clips/line.mp4", "video_start": 3 }
```

The path is relative to `project.json`. The clip is cover-cropped to the video's aspect,
looped if shorter than the narration line, trimmed to it, and muted (the narration is the
soundtrack). Cut it first with `ytgrab.py clip … --out <project>/clips`.
Use only footage the user owns or has the right to reuse (their own uploads, their
company's videos, Creative Commons or stock with a licence). Do not put other creators'
footage into a video meant for publishing; say so if asked to.

**Music bed.** `ytgrab.py download URL --audio mp3 --out <project>` then set
`"music": "<file>.mp3"` in `project.json`, again only for audio the user has rights to.

## 5. When it fails

The tool prints a hint under the yt-dlp error. Act on it:

- **"Sign in to confirm you're not a bot"**, age or members-only, private videos: retry with
  `--cookies-from-browser <browser>` on the user's own computer, where they are logged in.
- **HTTP 403 on the media download, while `info`/`transcript` work**: update yt-dlp. YouTube
  also blocks media downloads from cloud/datacenter machines (such as Claude Code cloud
  sessions); transcripts and info still work there, but downloads and clips need the user's
  own computer. Say this plainly instead of retrying in a loop.
- **429 / rate limited**: wait a few minutes and retry once.
- **"Unsupported URL"**: the site is not supported; for a direct `.mp4` link, `download` still works through the generic extractor.

## 6. Ground rules

- Downloading is for personal use, research, the user's own content, or content they have
  rights to. Do not help get around DRM or paywalls (yt-dlp does not support DRM anyway).
- Do not download a large playlist or channel without stating the item count and getting a yes.
- Report the files written (full paths) and their size or duration when done.
