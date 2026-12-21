// Frame time of an area scene (brief T07), the method of frame47.mjs: the camera turns by 0.5 degree in every animation frame for 4 s, after the tiles are ready.
// Env: TOWNS="id,id" (releases to compare), HASH (extra hash, e.g. l=contours), OUT (json), PORT, RUNS (default 2), W/H. Headless Chromium uses software GL: compare releases, not phones.
import { writeFileSync } from 'node:fs';
import { launch, openView, settle, startServer } from './lib.mjs';

const VIEWS = { home: '', close: 'b=179.3&p=20&z=1.17&c=57.9,-507.1' };
const pct = (a, q) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * q))];
const { server, url } = await startServer(Number(process.env.PORT ?? 5183));
const browser = await launch();
const result = [];
try {
  for (let run = 0; run < Number(process.env.RUNS ?? 2); run++) for (const town of (process.env.TOWNS ?? 'poiana-brasov').split(',')) for (const [vname, hash] of Object.entries(VIEWS)) {
    const { context, page, errors } = await openView(browser, url, `#t=${town}${hash ? `&${hash}` : ''}${process.env.HASH ? `&${process.env.HASH}` : ''}`, { viewport: { width: Number(process.env.W ?? 1600), height: Number(process.env.H ?? 1000) } });
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    const stat = await page.evaluate(() => window.__town.info());
    const deltas = await page.evaluate(() => new Promise((resolve) => {
      const h = new URLSearchParams(location.hash.slice(1));
      let b = Number(h.get('b') ?? 180);
      const out = [];
      let last = performance.now();
      const t0 = last;
      const step = (now) => {
        out.push(now - last); last = now;
        if (now - t0 > 4000) return resolve(out);
        b = (b + 0.5) % 360; h.set('b', String(b)); location.hash = h.toString();
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }));
    deltas.shift();
    const r = { run, town, view: vname, frames: deltas.length, medianMs: +pct(deltas, 0.5).toFixed(1), p95Ms: +pct(deltas, 0.95).toFixed(1), calls: stat.calls, triangles: stat.triangles, errors };
    console.log(JSON.stringify(r));
    result.push(r);
    await context.close();
  }
  if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(result, null, 1));
} finally { await browser.close(); await server.close(); }
