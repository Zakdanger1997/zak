// Frame-by-frame recorder: story.html renderAt(t) -> frames -> render/silent.mp4 (1080x1350, 30 fps).
// Usage: node record.js [--still 3,12,22]   (stills go to render/still_<t>.png for QA)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { execFileSync } = require('child_process');
const FPS = 30;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  await p.goto('file://' + path.resolve(__dirname, 'story.html'));
  await p.waitForTimeout(800);
  const out = path.join(__dirname, 'render');
  fs.mkdirSync(path.join(out, 'f'), { recursive: true });
  const si = process.argv.indexOf('--still');
  if (si > 0) {
    for (const t of process.argv[si + 1].split(',').map(Number)) {
      await p.evaluate(t => renderAt(t), t);
      await p.screenshot({ path: path.join(out, `still_${t}.png`) });
    }
    await b.close();
    return;
  }
  const total = await p.evaluate(() => TOTAL);
  const n = Math.round(total * FPS);
  for (let i = 0; i < n; i++) {
    await p.evaluate(t => renderAt(t), i / FPS);
    await p.screenshot({ path: path.join(out, 'f', `${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 92 });
  }
  await b.close();
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(out, 'f', '%04d.jpg'),
    '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', path.join(out, 'silent.mp4')]);
  console.log('frames', n, '->', path.join(out, 'silent.mp4'));
})();
