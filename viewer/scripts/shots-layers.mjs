// Brief 81: screenshots of the information layers and the pin-limit measurement. Env: TOWN (default brasov), OUT (folder for the PNG files).
import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer, viewerDir } from './lib.mjs';

const town = process.env.TOWN ?? 'brasov';
const out = process.env.OUT ?? join(viewerDir, 'shots');
mkdirSync(out, { recursive: true });
const L = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'layers.json'), 'utf8')).layers;
const all = L.flatMap((l) => l.features.map((f) => ({ ...f, layer: l.id })));
const { server, url } = await startServer(5197);
const browser = await launch();
const home = `#t=${town}&b=30&p=50&z=1&c=0,0`;
const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const ready = (page) => page.waitForFunction(() => window.__town.layers.layers.length > 0, null, { timeout: 60000 });
try {
  for (const l of L) {
    const { context, page } = await openView(browser, url, `${home}&l=${l.id}`);
    await ready(page); await settle(page);
    await page.screenshot({ path: join(out, `home-${l.id}.png`) });
    await context.close();
  }
  {
    const { context, page } = await openView(browser, url, `${home}&l=${L.map((l) => l.id).join(',')}`);
    await ready(page); await settle(page);
    await page.screenshot({ path: join(out, 'home-all.png') });
    await page.click('#btn-layers');
    await page.screenshot({ path: join(out, 'menu.png') });
    // cost of the pin limit: choose the pins again, and frames while the view turns
    const t = await page.evaluate(() => { const a = performance.now(); for (let i = 0; i < 100; i++) window.__town.layers.refresh(); return (performance.now() - a) / 100; });
    const fps = async () => { const f0 = await page.evaluate(() => window.__town.info().frames); const t0 = Date.now(); for (let i = 0; i < 40; i++) { await page.keyboard.press('e'); await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))); } return { frames: (await page.evaluate(() => window.__town.info().frames)) - f0, ms: Date.now() - t0 }; };
    const on = await fps();
    await page.evaluate((ids) => ids.forEach((id) => window.__town.layers.set(id, false)), L.map((l) => l.id));
    await settle(page);
    const off = await fps();
    console.log(JSON.stringify({ refreshMs: +t.toFixed(3), framesLayersOn: on, framesLayersOff: off }));
    await context.close();
  }
  const pick = (pred) => all.find(pred);
  const approx = pick((f) => f.layer === 'lmi' && !f.fid && f.coord_quality === 'approx' && Math.hypot(f.xz[0], f.xz[1]) < 250);
  const joined = pick((f) => f.layer === 'lmi' && f.fid !== undefined && Math.hypot(f.xz[0], f.xz[1]) < 300);
  const fountain = pick((f) => f.layer === 'osm-water' && Math.hypot(f.xz[0], f.xz[1]) < 400);
  for (const [name, f, opts] of [['pin-approx-monument', approx, {}], ['building-joined-monument', joined, {}], ['pin-fountain', fountain, {}], ['phone-pin-approx', approx, phone]]) {
    const { context, page } = await openView(browser, url, `#t=${town}&b=30&p=50&z=2.5&c=${f.xz[0]},${f.xz[1]}&l=${L.map((l) => l.id).join(',')}`, opts);
    await ready(page); await settle(page);
    const pos = await page.evaluate((id) => window.__town.layers.screenOfPin(id), f.id);
    if (opts.hasTouch) await page.touchscreen.tap(pos[0], pos[1]); else await page.mouse.click(pos[0], pos[1]);
    await settle(page);
    await page.screenshot({ path: join(out, `${name}.png`) });
    console.log(name, f.id, f.title);
    await context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
