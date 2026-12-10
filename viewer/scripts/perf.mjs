// Performance probe. Env: TOWN=<id>, HASH=<view hash without #t=>, OUT=<json file>.
// Reports load time, draw calls, triangles, pick time and the frame time of a scripted orbit.
// Headless Chromium uses software GL (SwiftShader): the absolute frame times are far slower than a GPU.
// Use them to compare releases, not as a phone estimate.
import { writeFileSync } from 'node:fs';
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN ?? 'fixture';
const view = process.env.HASH ?? 'b=30&p=50&z=1&c=0,0';
const { server, url } = await startServer();
const browser = await launch();
const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
try {
  const { context, page, errors, wallMs } = await openView(browser, url, `#t=${town}&${view}`);
  const info = await page.evaluate(() => ({ ...window.__town.info(), firstFrame: window.__town.firstFrame, glbBytes: window.__town.glbBytes, sceneTriangles: window.__town.sceneTriangles }));
  // First view: what the viewer holds right after the loading screen: overview, buildings.json and the centre tile.
  const first = await page.evaluate(() => ({ tiles: window.__town.tiles?.() ?? null, calls: window.__town.info().calls }));
  // Then wait for every tile near the view, so that the pick and orbit numbers describe a settled scene.
  await page.evaluate(() => window.__town.tilesIdle?.());
  const picks = await page.evaluate(() => {
    const out = [];
    for (const [x, y] of [[640, 400], [500, 300], [800, 500], [300, 650]]) out.push(...window.__town.timePicks(x, y, 10));
    return out;
  });
  // Orbit: 72 steps of 5 degrees through one turn. Every step sets the hash, then waits for the next frame.
  const orbit = await page.evaluate(async () => {
    const h = new URLSearchParams(location.hash.slice(1));
    const times = [];
    for (let i = 0; i < 72; i++) {
      h.set('b', String((30 + i * 5) % 360));
      const t = performance.now();
      location.hash = h.toString();
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      times.push(performance.now() - t);
    }
    return times;
  });
  await settle(page);
  const result = {
    town,
    view,
    wallMs,
    loadMs: info.loadMs,
    calls: info.firstFrame.calls,
    firstFrameTriangles: info.firstFrame.triangles,
    sceneTriangles: info.sceneTriangles,
    glbBytes: info.glbBytes,
    firstView: first,
    settledTriangles: await page.evaluate(() => window.__town.sceneTriangles),
    pickMs: { median: median(picks), max: Math.max(...picks) },
    orbitMs: { median: median(orbit), p95: [...orbit].sort((a, b) => a - b)[Math.floor(orbit.length * 0.95)], max: Math.max(...orbit) },
    errors,
  };
  console.log(JSON.stringify(result));
  if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(result, null, 1));
  await context.close();
} finally {
  await browser.close();
  await server.close();
}
