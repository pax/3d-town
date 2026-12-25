// Shared helpers for the Playwright scripts: a Vite dev server and a headless Chromium with software GL.
import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { createServer, preview } from 'vite';

export const viewerDir = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Dev server, or the built `dist/` when PROD=1 (run `pnpm build` first). */
export async function startServer(port = 5199) {
  if (process.env.PROD) {
    const server = await preview({ root: viewerDir, preview: { port, strictPort: false, host: '127.0.0.1' }, logLevel: 'error' });
    const addr = server.httpServer.address();
    return { server: { close: () => new Promise((r) => server.httpServer.close(r)) }, url: `http://127.0.0.1:${addr.port}/` };
  }
  const server = await createServer({ root: viewerDir, server: { port, strictPort: false, host: '127.0.0.1' }, logLevel: 'error' });
  await server.listen();
  const url = `http://127.0.0.1:${server.config.server.port}/`;
  return { server, url };
}

export async function launch() {
  return chromium.launch({
    headless: true,
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--enable-precise-memory-info', '--js-flags=--expose-gc'],
  });
}

/** Open the viewer at `hash`, wait until the scene has rendered, and collect console errors. */
export async function openView(browser, url, hash, contextOptions = {}, beforeGoto = () => {}) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...contextOptions });
  const page = await context.newPage();
  const errors = [];
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  page.on('pageerror', (e) => errors.push(String(e)));
  const t0 = Date.now();
  beforeGoto(page);
  await page.goto(`${url}${hash}`);
  await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
  const wallMs = Date.now() - t0; // navigation start to first rendered frame
  await settle(page);
  return { context, page, errors, wallMs };
}

/** True when the viewer has nothing pending: no frame, hash write, tile settle or load, or camera animation. */
export const waitQuiet = (page, timeout = 120000) => page.waitForFunction(() => window.__town.quiet(), null, { timeout, polling: 25 });

/** Wait until the viewer is quiet, then for two animation frames, then quiet again (a condition, not a fixed time). */
export async function settle(page) {
  await waitQuiet(page);
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  await waitQuiet(page);
}

export const ISOLATION_M = 10;
export const SHADOW_M = 30;

/** A building to click in a release: env FID, else the building closest to the origin that has a centroid and no neighbour
 *  within ISOLATION_M of its centroid (brief 24: Timisoara failed on two adjoining houses). Falls back to the closest one. */
export function chooseBuilding(town) {
  const file = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json'), 'utf8'));
  const entries = Object.entries(file.buildings).filter(([, b]) => b.centroid);
  const want = process.env.FID;
  if (want !== undefined) {
    const b = file.buildings[want];
    if (!b?.centroid) throw new Error(`FID ${want} has no centroid in ${town}`);
    return { fid: Number(want), centroid: b.centroid };
  }
  const buildings = entries.filter(([, b]) => b.kind === 'building' && !b.parent);   // a piece of a group has its own checks (brief 28)
  const pool = buildings.some(([, b]) => b.osm) ? buildings.filter(([, b]) => b.osm) : buildings;   // the OSM link checks need an OSM reference
  // nearest to the point that the scene opens on (brief 136: in a wide scene the origin can be far off the screen)
  const [tx, tz] = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'manifest.json'), 'utf8')).home_camera?.target ?? [0, 0];
  const d = ([, b]) => Math.hypot(b.centroid[0] - tx, b.centroid[1] - tz);
  pool.sort((a, b) => d(a) - d(b));
  // a stable click: no other building (of any kind) within ISOLATION_M of the centroid, and no taller one within SHADOW_M that could
  // stand in front of it (Sibiu failed on a 19 m building in the line of sight of a lower one 25 m away)
  const clear = ([k, b]) => !entries.some(([k2, b2]) => k2 !== k && (Math.hypot(b2.centroid[0] - b.centroid[0], b2.centroid[1] - b.centroid[1]) < ISOLATION_M
    || (b2.height_m > b.height_m && Math.hypot(b2.centroid[0] - b.centroid[0], b2.centroid[1] - b.centroid[1]) < SHADOW_M)));
  const alone = pool.find(clear);
  const [k, b] = alone ?? pool[0] ?? entries[0];
  return { fid: Number(k), centroid: b.centroid };
}

/** The first-view budget of the contract: compressed transfer in bytes (brief 37). */
export const FIRST_VIEW_BUDGET = 3_000_000;

/**
 * Count the bytes of every response of a page as a web server would send them with gzip (zlib level 6; the
 * Vite server itself sends them raw). Call before `goto`. `entries` grows while the page loads.
 * Entry: { url, path, t (ms since the call), raw, wire }.
 */
export function trackTransfer(page) {
  const entries = [];
  const t0 = Date.now();
  const pending = [];
  page.on('response', (res) => {
    const url = res.url();
    if (url.startsWith('data:')) return;
    pending.push(
      res.body().then((buf) => {
        entries.push({ url, path: new URL(url).pathname, t: Date.now() - t0, raw: buf.length, wire: gzipSync(buf, { level: 6 }).length });
      }, () => {}),
    );
  });
  return { entries, done: () => Promise.all(pending) };
}

/** Sum of `wire` for the entries under `/towns/<town>/` (the data of the release) or all entries. */
export const wireSum = (entries, filter = () => true) => entries.filter(filter).reduce((a, e) => a + e.wire, 0);
