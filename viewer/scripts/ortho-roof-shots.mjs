// Brief 103: as trails-shots.mjs, plus LEAN="x,z" (metres of roof shift for each metre of height; the layer roofs). Pictures of an area scene. Env: TOWN (default poiana-brasov), OUT (folder), PORT, VIEWS="name=hash;..." (hash without t=), W/H (size), CLICK=selector to click before the picture; CLICKLINE=line id (or a comma list: the first that is on screen) to click (a route is then selected by a click); HOVER=fraction (0 to 1) to hover over the elevation profile before the picture.
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN ?? 'poiana-brasov';
const out = process.env.OUT ?? 'shots';
mkdirSync(out, { recursive: true });
const views = (process.env.VIEWS ?? 'home=').split(';').map((v) => v.trim()).filter(Boolean).map((v) => [v.slice(0, v.indexOf('=')), v.slice(v.indexOf('=') + 1)]);
const size = { width: Number(process.env.W ?? 1280), height: Number(process.env.H ?? 800) };
const { server, url } = await startServer(Number(process.env.PORT ?? 5183));
const browser = await launch();
try {
  for (const [name, hash] of views) {
    const { context, page, errors } = await openView(browser, url, `#t=${town}${hash ? `&${hash}` : ''}`, { viewport: size });
    await page.evaluate(() => window.__town.tilesIdle());
    if (process.env.LEAN) { const [lx, lz] = process.env.LEAN.split(',').map(Number); await page.evaluate(([x, z]) => window.__town.setLean(x, z), [lx, lz]); }
    await settle(page);
    if (process.env.CLICK) {
      await page.click(process.env.CLICK);
      await settle(page);
    }
    if (process.env.CLICKLINE) {
      const pos = await page.evaluate((ids) => { for (const id of ids) { const p = window.__town.trails.screenOfLine(id); if (p && p[0] < window.innerWidth - 70 && p[0] > 360 - 360 + 5) return p; } return null; }, process.env.CLICKLINE.split(',').map(Number));
      if (pos) await page.mouse.click(pos[0], pos[1]);
      else console.log('line not on screen');
      await settle(page);
      await page.waitForTimeout(700);      // the framing animation
      await settle(page);
    }
    if (process.env.HOVER) {
      const box = await page.locator('#route-profile-svg').boundingBox();
      if (box) await page.mouse.move(box.x + box.width * (44 + Number(process.env.HOVER) * 248) / 300, box.y + box.height / 2);
      await settle(page);
    }
    await page.screenshot({ path: join(out, `${name}.png`) });
    const info = await page.evaluate(() => window.__town.info());
    console.log(name, `calls ${info.calls} triangles ${info.triangles}`, errors.length ? `ERRORS ${errors.join(' | ')}` : '');
    await context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
