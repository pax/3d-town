// Brief 58 pictures: the aerial switches of the display menu. Env: OUT, PORT, ONLY (regexp on the picture name), TOWNS (comma list).
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';
const out = process.env.OUT; mkdirSync(out, { recursive: true });
const spots = { sighisoara: ['citadel', 'b=200&p=45&z=3&c=0,0'], constanta: ['old', 'b=30&p=55&z=3&c=0,0'] };
const variants = [['all-on', ''], ['roof-palette', '&x=roof'], ['trees-off', '&x=trees'], ['green-off', '&x=green'], ['colour-source', '&o=colour']];
const only = process.env.ONLY ? new RegExp(process.env.ONLY) : null;
const towns = (process.env.TOWNS ?? 'sighisoara,constanta').split(',');
const { server, url } = await startServer(Number(process.env.PORT ?? 5458));
const browser = await launch();
try {
  for (const town of towns) {
    const [spot, hash] = spots[town];
    for (const [v, extra] of variants) {
      const name = `${town}-${spot}-${v}`;
      if (only && !only.test(name)) continue;
      const { context, page, errors } = await openView(browser, url, `#t=${town}&${hash}${extra}`);
      await page.evaluate(() => window.__town.tilesIdle());
      await settle(page);
      await page.screenshot({ path: join(out, `${name}.png`) });
      console.log(name, errors.length ? errors : 'ok');
      await context.close();
    }
  }
  // phone size once: Sighisoara citadel, roofs from the palette, with the menu open
  if (!only || only.test('phone')) {
    const { context, page, errors } = await openView(browser, url, `#t=sighisoara&${spots.sighisoara[1]}&o=colour`, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, hasTouch: true });
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    await page.tap('#btn-display');
    await page.screenshot({ path: join(out, 'phone-sighisoara-menu-colour-source.png') });
    console.log('phone', errors.length ? errors : 'ok');
    await context.close();
  }
} finally { await browser.close(); await server.close(); }
