// Saves screenshots to viewer/shots/. Env: TOWN=<id> (default fixture), FID=<fid to select; default: the building closest to the origin>.
// The "selected" shots centre on the centroid of that building.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chooseBuilding, launch, openView, settle, startServer, viewerDir } from './lib.mjs';

const town = process.env.TOWN ?? 'fixture';
const { fid, centroid } = chooseBuilding(town);
const at = `${centroid[0].toFixed(1)},${centroid[1].toFixed(1)}`;
const out = join(viewerDir, 'shots');
mkdirSync(out, { recursive: true });

const { server, url } = await startServer();
const browser = await launch();
const metrics = {};
let failed = 0;

async function shot(name, hash, opts = {}, after) {
  const { context, page, errors, wallMs } = await openView(browser, url, hash, opts);
  if (after) await after(page);
  await settle(page);
  await page.screenshot({ path: join(out, `${name}.png`) });
  metrics[name] = { wallMs, ...(await page.evaluate(() => ({ ...window.__town.info(), firstFrame: window.__town.firstFrame, state: window.__town.state(), glbBytes: window.__town.glbBytes, sceneTriangles: window.__town.sceneTriangles }))) };
  if (errors.length) {
    failed++;
    console.error(`${name}: console errors`, errors);
  }
  await context.close();
  console.log('saved', `${name}.png`);
}

try {
  for (const b of [0, 30, 120, 210, 300]) await shot(`bearing-${b}`, `#t=${town}&b=${b}&p=50&z=1&c=0,0`);
  const select = async (page) => {
    const pos = await page.evaluate((f) => window.__town.screenOf(f), fid);
    if (!pos) throw new Error(`building ${fid} not found`);
    await page.mouse.click(pos[0], pos[1]);
  };
  await shot('selected', `#t=${town}&b=30&p=50&z=2.2&c=${at}`, {}, select);
  await shot('low-tilt', `#t=${town}&b=30&p=20&z=2&c=${at}`); // surfaces against the terrain at a grazing angle
  await shot('overlay', `#t=${town}&b=30&p=50&z=1&c=0,0&o=method`);
  await shot('phone', `#t=${town}&b=30&p=50&z=1&c=0,0`, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await shot('phone-selected', `#t=${town}&b=30&p=50&z=2.2&c=${at}`, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, async (page) => {
    const pos = await page.evaluate((f) => window.__town.screenOf(f), fid);
    if (!pos) throw new Error(`building ${fid} not found`);
    await page.touchscreen.tap(pos[0], pos[1]);
  });
  await shot('phone-menu', `#t=${town}&b=30&p=50&z=1&c=0,0`, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, (page) => page.tap('#town-btn'));
  writeFileSync(join(out, 'metrics.json'), JSON.stringify(metrics, null, 1));
  console.log(JSON.stringify(metrics['bearing-30']));
} finally {
  await browser.close();
  await server.close();
}
process.exit(failed ? 1 : 0);
