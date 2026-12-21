// Renders overlay UI + frosted-glass mask as transparent PNG sequences and dumps sound cues.
// usage: node render_overlay2.js <overlay.html> <outdir> <duration_s> [fps] [t1,t2,... preview times | ''] [face.json]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const [html, outDir, dur, fpsArg, only, faceJson] = process.argv.slice(2);
  const fps = Number(fpsArg || 30);
  const times = only && only.length ? only.split(',').map(Number)
    : Array.from({ length: Math.ceil(Number(dur) * fps) }, (_, i) => i / fps);
  for (const d of ['ui', 'mask']) fs.mkdirSync(path.join(outDir, d), { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(html));
  if (faceJson) await page.evaluate(f => { window.FACE = f; }, JSON.parse(fs.readFileSync(faceJson, 'utf8')));
  await page.evaluate(async () => { await document.fonts.ready; window.render(10, false); window.render(30, false); await document.fonts.ready; });
  fs.writeFileSync(path.join(outDir, 'sounds.json'), JSON.stringify(await page.evaluate(() => window.SOUNDS)));
  for (let i = 0; i < times.length; i++) {
    const name = `f${String(i).padStart(5, '0')}.png`;
    for (const mask of [false, true]) {
      await page.evaluate(([t, m]) => window.render(t, m), [times[i], mask]);
      await page.screenshot({ path: path.join(outDir, mask ? 'mask' : 'ui', name), omitBackground: true });
    }
  }
  await browser.close();
})();
