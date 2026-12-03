// Renders carousel.html -> slides/0N.png (1080x1350) and the-3-details-carousel.pdf (LinkedIn document post)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  await p.goto('file://' + path.resolve(__dirname, 'carousel.html'));
  await p.waitForTimeout(500);
  fs.mkdirSync(path.join(__dirname, 'slides'), { recursive: true });
  const s = await p.$$('section');
  for (let i = 0; i < s.length; i++) await s[i].screenshot({ path: path.join(__dirname, 'slides', `0${i + 1}.png`) });
  await p.addStyleTag({ content: '.s+.s{margin-top:0} body{background:none} .s{page-break-after:always}' });
  await p.pdf({ path: path.join(__dirname, 'the-3-details-carousel.pdf'), width: '1080px', height: '1350px', printBackground: true });
  await b.close();
})();
