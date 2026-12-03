# "The 3 A.M. Call": iMak-Engineer short (4:5, 34 s)

Animated from the existing iMak-Engineer cartoon renders (Higgsfield, Sept 2026); no new generation credits used.

- `story.html`: the whole animation (`renderAt(t)`, scene windows in `S`).
- `record.js`: frame-by-frame capture at 30 fps -> `render/silent.mp4`; `node record.js --still 3,12` for QA stills.
- `soundtrack.py`: synthesised music and effects plus two CC0 ambiences in `audio_src/`. Those come from the Internet Archive item "The Designer's Choice UCS Collection - AMBIENCES" (CC0 1.0), downloaded with yt-dlp.
- Mux: `ffmpeg -i render/silent.mp4 -i render/soundtrack.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 34 -movflags +faststart the-3am-call-4x5.mp4`
