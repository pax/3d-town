// Detail-level measurements (brief 13). Env: TOWN=<id> (a tiled release), OUT=<json file>.
// For a far view, the home view and a pan across the town and back: triangles, draw calls, tiles in memory, bytes
// loaded (gzip, from the manifest), orbit frame time, renderer geometries and JS heap. Software GL: compare, do not trust absolutes.
import { readFileSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { join } from 'node:path';
import { launch, openView, startServer, viewerDir } from './lib.mjs';

const town = process.env.TOWN ?? 'brasov';
const { server, url } = await startServer(5197);
const browser = await launch();
const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
const mf = await (await fetch(`${url}towns/${town}/manifest.json`)).json();
const gz = Object.fromEntries(mf.tiles.list.map((t) => [t.id, t.gzip_bytes]));
const bj = gzipSync(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json')), { level: 6 }).length;
const fixedGzip = mf.files.overview.gzip_bytes + bj; // overview + buildings.json
const hc = mf.home_camera;
const homeHash = `b=${hc.bearing}&p=${hc.tilt}&z=${hc.zoom}&c=0,0`;
const farHash = 'b=30&p=50&z=0.3&c=0,0';

async function snapshot(page) {
  await page.evaluate(() => window.__town.tilesIdle());
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  // One more frame without a shadow pass: the first frame after a tile change also draws the shadow map, which doubles the count.
  await page.evaluate(() => { const h = new URLSearchParams(location.hash.slice(1)); h.set('b', String((Number(h.get('b')) + 1) % 360)); location.hash = h.toString(); });
  await page.evaluate(() => window.__town.tilesIdle());
  await page.waitForTimeout(450); // the older viewer has no `quiet`: let its 180 ms settle timer fire, then wait again
  await page.evaluate(() => window.__town.tilesIdle());
  await page.evaluate(() => window.gc?.());
  return page.evaluate(() => ({ ...window.__town.info(), tiles: window.__town.tiles(), mem: window.__town.memory(), bytes: window.__town.glbBytes, sceneTriangles: window.__town.sceneTriangles }));
}
const ready = (s) => Object.entries(s.tiles).filter(([, v]) => v === 'ready').map(([k]) => k);
const summary = (s) => ({
  drawnTriangles: s.triangles, calls: s.calls, tilesReady: ready(s).length,
  gzipLoadedNow: fixedGzip + ready(s).reduce((a, id) => a + gz[id], 0),
  geometries: s.mem.geometries, heapMB: s.mem.heap === null ? null : +(s.mem.heap / 1e6).toFixed(1),
});
async function orbit(page) {
  return page.evaluate(async () => {
    const h = new URLSearchParams(location.hash.slice(1));
    const times = [];
    for (let i = 0; i < 36; i++) {
      h.set('b', String((30 + i * 10) % 360));
      const t = performance.now();
      location.hash = h.toString();
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      times.push(performance.now() - t);
    }
    return times;
  });
}
const out = { gzipFixed: fixedGzip };
try {
  for (const [name, hash] of [['far', farHash], ['home', homeHash]]) {
    const { context, page, errors } = await openView(browser, url, `#t=${town}&${hash}`);
    const first = await page.evaluate(() => ({ tiles: window.__town.tiles(), calls: window.__town.info().calls, triangles: window.__town.info().triangles }));
    const s = await snapshot(page);
    const o = await orbit(page);
    out[name] = {
      hash,
      firstFrame: { tilesReady: ready(first).length, gzip: fixedGzip + ready(first).reduce((a, id) => a + gz[id], 0), calls: first.calls, triangles: first.triangles },
      settled: summary(s),
      orbitMs: { median: median(o), p95: [...o].sort((a, b) => a - b)[Math.floor(o.length * 0.95)] },
      errors,
    };
    await context.close();
  }
  // pan across the town (a ring round it) and back to the centre
  {
    const { context, page } = await openView(browser, url, `#t=${town}&${homeHash}`);
    const set = async (cx, cz) => {
      await page.evaluate(([x, z]) => { const h = new URLSearchParams(location.hash.slice(1)); h.set('c', `${x},${z}`); location.hash = h.toString(); }, [cx, cz]);
      await page.evaluate(() => window.__town.settle());
      return summary(await snapshot(page));
    };
    const start = summary(await snapshot(page));
    const path = [];
    let peakGeom = 0, peakTiles = 0;
    for (const [x, z] of [[-1000, -1000], [-500, -1000], [0, -1000], [500, -1000], [1000, -1000], [1000, 0], [1000, 1000], [0, 1000], [-1000, 1000], [-1000, 0], [0, 0]]) {
      const r = await set(x, z);
      peakGeom = Math.max(peakGeom, r.geometries);
      peakTiles = Math.max(peakTiles, r.tilesReady);
      path.push({ at: [x, z], tilesReady: r.tilesReady, geometries: r.geometries, heapMB: r.heapMB });
    }
    const end = summary(await snapshot(page));
    out.pan = { start, path, end, peakGeometries: peakGeom, peakTilesReady: peakTiles };
    await context.close();
  }
  console.log(JSON.stringify(out, null, 1));
  if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(out, null, 1));
} finally {
  await browser.close();
  await server.close();
}
