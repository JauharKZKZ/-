// Renders the infographic overlay as a transparent PNG sequence.
// usage: node render_overlay.js <overlay.html> <outdir> <duration_s> [fps]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const [html, outDir, dur, fpsArg] = process.argv.slice(2);
  const fps = Number(fpsArg || 30);
  const n = Math.ceil(Number(dur) * fps);
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 520 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(html));
  await page.evaluate(() => document.fonts.ready);
  for (let i = 0; i < n; i++) {
    await page.evaluate(t => window.render(t), i / fps);
    await page.screenshot({ path: path.join(outDir, `f${String(i).padStart(5, '0')}.png`), omitBackground: true });
  }
  await browser.close();
})();
