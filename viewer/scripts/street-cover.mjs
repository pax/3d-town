// Brief 146: street names over drawn objects. For each place 12 views (four bearings, three tilts, two zooms) with the names on:
// the share of names with more than 5 % of the letter box over an object, by kind; also the time of the choice.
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
  const bad = rows.filter((r) => r.share > 0.05);
  const kinds = {};
  for (const r of rows) for (const [k, v] of Object.entries(r.kinds)) if (v > 0.05) kinds[k] = (kinds[k] ?? 0) + 1;
  out[town] = { names: rows.length, covered: bad.length, kinds, over1: rows.filter((r) => r.share > 0.01).length, chooseMs: { median: median(times), max: Math.max(...times) }, errors, rows };
  console.log(town, 'names', rows.length, 'covered>5%', bad.length, `${((100 * bad.length) / Math.max(1, rows.length)).toFixed(1)}%`, 'byKind', JSON.stringify(kinds), 'choose ms', median(times).toFixed(1), Math.max(...times).toFixed(1), errors.length ? errors : '');
  await context.close();
}
const all = Object.values(out).reduce((a, t) => [a[0] + t.covered, a[1] + t.names], [0, 0]);
console.log('ALL', all[0], 'of', all[1], `${((100 * all[0]) / Math.max(1, all[1])).toFixed(2)}%`);
if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(out, null, 1));
await browser.close();
await server.close();
