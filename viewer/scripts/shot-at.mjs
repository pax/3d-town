// Screenshot with a building at the centre of the screen. Env: TOWN, FID (or OSM=way/..), VIEWS="name=b=..&p=..&z=.." (without c), OUT.
// The camera target lies on the ground at the view height, so a building high above it appears off centre: this script moves
// the target until the building's centre is at the screen centre (up to 8 steps), then saves the picture.
import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer, viewerDir } from './lib.mjs';

const town = process.env.TOWN ?? 'fixture';
const out = process.env.OUT ?? 'shots';
mkdirSync(out, { recursive: true });
const file = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json'), 'utf8')).buildings;
const fid = process.env.FID ?? Object.entries(file).find(([, b]) => b.osm === process.env.OSM)?.[0];
if (!fid) throw new Error('no building');
const [cx0, cz0] = file[fid].centroid;
const views = (process.env.VIEWS ?? '').split(';').map((v) => v.trim()).filter(Boolean).map((v) => [v.slice(0, v.indexOf('=')), v.slice(v.indexOf('=') + 1)]);
const { server, url } = await startServer();
const browser = await launch();
try {
  for (const [name, hash] of views) {
    let cx = cx0, cz = cz0;
    for (let step = 0; step < 8; step++) {
      const { context, page } = await openView(browser, url, `#t=${town}&${hash}&c=${cx.toFixed(1)},${cz.toFixed(1)}`);
      await page.evaluate(() => window.__town.tilesIdle());
      await settle(page);
      const pos = await page.evaluate((f) => window.__town.screenOf(Number(f)), fid);
      const st = await page.evaluate(() => window.__town.state());
      const mpp = await page.evaluate(() => window.__town.info().mpp ?? null);
      const dx = pos ? pos[0] - 640 : 0, dy = pos ? pos[1] - 400 : 0;
      const done = pos && Math.hypot(dx, dy) < 25;
      if (done || step === 7) {
        await page.screenshot({ path: join(out, `${name}.png`) });
        console.log(name, 'c', cx.toFixed(1), cz.toFixed(1), 'screen offset', dx.toFixed(0), dy.toFixed(0), 'steps', step);
        await context.close();
        break;
      }
      // move the target by the offset: screen up = ahead along the bearing, screen right = to the right of it (mpp unknown: estimate 1 / zoom)
      const b = (st.bearing * Math.PI) / 180;
      const m = (page && mpp) || 500 / st.zoom / 640 * 1.2;
      const ahead = -dy * m * 0.9, right = dx * m * 0.9;
      cx += Math.sin(b) * ahead + Math.cos(b) * right;
      cz += -Math.cos(b) * ahead + Math.sin(b) * right;
      await context.close();
    }
  }
} finally {
  await browser.close();
  await server.close();
}
