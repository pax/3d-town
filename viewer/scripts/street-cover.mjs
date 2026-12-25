// Brief 146: street names over drawn objects. For each place 12 views (four bearings, three tilts, two zooms) with the names on:
// the names, those with more than 5 % of the letter box over an object, those whose band of letters passes the limits, and the time of the choice.
// Env: TOWNS (comma list), OUT (json file), PICS (folder for a picture of each view), PORT, GL=metal.
import { mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright';
import { launch, openView, settle, startServer } from './lib.mjs';

const towns = (process.env.TOWNS ?? 'brasov,sighisoara,cluj,constanta,iasi,yogyakarta').split(',');
const { server, url } = await startServer(Number(process.env.PORT ?? 5196));
const browser = process.env.GL === 'metal' ? await chromium.launch({ headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }) : await launch();
const BEARINGS = [0, 90, 180, 270], TILTS = [25, 45, 60], ZOOMS = [1.3, 0.65];
const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)] ?? 0;
const out = {};
for (const town of towns) {
  const { context, page, errors } = await openView(browser, url, `#t=${town}&l=streets`);
  const home = await page.evaluate(() => window.__town.state());
  const rows = [], times = [];
  let i = 0;
  for (const [k, tilt] of TILTS.entries()) {
    for (const [j, bearing] of BEARINGS.entries()) {
      // yogyakarta is an area scene: its zoom 1 shows much more ground
      const zoom = ZOOMS[(j + k) % 2] * (town === 'yogyakarta' ? 7 : 1);
      await page.evaluate((h) => (location.hash = h), `t=${town}&b=${bearing}&p=${tilt}&z=${zoom}&c=${home.cx.toFixed(1)},${home.cz.toFixed(1)}&l=streets`);
      await page.waitForTimeout(400);
      await settle(page);
      await page.waitForTimeout(600);
      await settle(page);
      const { list, ms } = await page.evaluate(() => {
        window.__town.streets.choose();
        const ms = [window.__town.streets.stats.chooseMs];
        for (let n = 0; n < 4; n++) (window.__town.streets.choose(), ms.push(window.__town.streets.stats.chooseMs));
        return { list: window.__town.streets.cover(), ms: ms.sort((a, b) => a - b)[2] };
      });
      times.push(ms);
      rows.push(...list.map((r) => ({ ...r, bearing, tilt, zoom })));
      if (process.env.PICS) {
        mkdirSync(process.env.PICS, { recursive: true });
        await page.screenshot({ path: `${process.env.PICS}/${town}-${String(i).padStart(2, '0')}-b${bearing}-p${tilt}.png` });
      }
      i++;
    }
  }
  const count = (f) => rows.filter(f).length;
  // the first rule: more than 5 % of the whole box; the second: the band of the letters over the limits, a building under the middle of a word
  const r = { names: rows.length, box5: count((x) => x.box > 0.05), band: count((x) => !x.fits), roofMid: count((x) => x.mid), small: count((x) => x.px < 12), chooseMs: { median: median(times), max: Math.max(...times) } };
  out[town] = { ...r, errors, rows };
  console.log(town, JSON.stringify(r), errors.length ? errors : '');
  await context.close();
}
const sum = (k) => Object.values(out).reduce((a, t) => a + t[k], 0);
console.log('ALL', JSON.stringify(Object.fromEntries(['names', 'box5', 'band', 'roofMid', 'small'].map((k) => [k, sum(k)]))));
if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(out, null, 1));
await browser.close();
await server.close();
