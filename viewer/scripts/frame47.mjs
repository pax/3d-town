// Brief 47 question 5: frame time of fixed views, with the release of this worktree and a release built with aerial.trees off.
// Env: OUT (json), PORT, RUNS (default 2). The viewer renders on demand, so the script turns the camera by 0.5 degree in every
// animation frame for 5 s (after the tiles are ready) and records the delta between two animation frames.
// Headless Chromium uses software GL: use the numbers to compare two releases, not as a phone estimate.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, extname } from 'node:path';
import { launch, openView, settle, startServer, viewerDir } from './lib.mjs';

const VIEWS = { default: 'b=30&p=50&z=1&c=0,0', street: 'b=30&p=25&z=6&c=-60,20' };
const types = { '.json': 'application/json', '.glb': 'model/gltf-binary' };
const pct = (a, q) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * q))];
const { server, url } = await startServer(Number(process.env.PORT ?? 5477));
const browser = await launch();
const result = [];
try {
  for (let run = 0; run < Number(process.env.RUNS ?? 2); run++) for (const variant of ['current', 'notrees']) for (const [vname, hash] of Object.entries(VIEWS)) {
    const { context, page, errors } = await openView(browser, url, `#t=brasov&${hash}`, {}, (pg) => {
      if (variant === 'notrees') pg.route(/\/towns\/brasov\//, (r) => {
        const p = join(viewerDir, 'public/towns/brasov-notrees', new URL(r.request().url()).pathname.split('/towns/brasov/')[1]);
        existsSync(p) ? r.fulfill({ body: readFileSync(p), contentType: types[extname(p)] ?? 'application/octet-stream' }) : r.fulfill({ status: 404 });
      });
    });
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    const stat = await page.evaluate(() => ({ ...window.__town.info(), triangles: window.__town.sceneTriangles }));
    const deltas = await page.evaluate(() => new Promise((resolve) => {
      const h = new URLSearchParams(location.hash.slice(1));
      let b = Number(h.get('b') ?? 30);
      const out = [];
      let last = performance.now();
      const t0 = last;
      const step = (now) => {
        out.push(now - last); last = now;
        if (now - t0 > 5000) return resolve(out);
        b = (b + 0.5) % 360; h.set('b', String(b)); location.hash = h.toString();
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }));
    deltas.shift();
    const r = { run, variant, view: vname, frames: deltas.length, medianMs: +pct(deltas, 0.5).toFixed(1), p95Ms: +pct(deltas, 0.95).toFixed(1), calls: stat.calls, drawnTriangles: stat.triangles, errors };
    console.log(JSON.stringify(r));
    result.push(r);
    await context.close();
  }
  if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(result, null, 1));
} finally { await browser.close(); await server.close(); }
