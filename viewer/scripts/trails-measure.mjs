// Measurements of an area scene for brief T04. Env: TOWN, PORT, OUT (json file).
// Frame cost: draw calls and triangles with all layers on and all layers off. Hidden lines: share of the line length on screen
// that the terrain hides, by the distance to the occluder (trails.ts visibilityStats), with the depth bias of the viewer and with 6 m.
import { writeFileSync } from 'node:fs';
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN ?? 'poiana-brasov';
const views = {
  home: '',
  massif: 'z=0.171&p=45&b=180&c=0,0',
  'massif-low': 'z=0.171&p=25&b=180&c=0,0',
  slopes: 'z=1.3&p=40&b=180&c=-500,-50',
  'slopes-low': 'z=1.3&p=22&b=90&c=-500,-50',
  ridge: 'z=0.6&p=20&b=0&c=300,-200',
};
const { server, url } = await startServer(Number(process.env.PORT ?? 5183));
const browser = await launch();
const out = {};
try {
  for (const [name, hash] of Object.entries(views)) {
    const { context, page } = await openView(browser, url, `#t=${town}${hash ? `&${hash}` : ''}`);
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    const on = await page.evaluate(() => window.__town.info());
    const rows = { on: { calls: on.calls, triangles: on.triangles } };
    if (await page.evaluate(() => !!window.__town.trails)) {
      rows.bias = await page.evaluate(() => window.__town.trails.visibility(40));
      rows.bias6 = await page.evaluate(() => window.__town.trails.visibility(40, 6));
      await context.close();
      const o = await openView(browser, url, `#t=${town}${hash ? `&${hash}` : ''}&l=hiking,piste,lift`);
      await o.page.evaluate(() => window.__town.tilesIdle());
      await settle(o.page);
      const off = await o.page.evaluate(() => window.__town.info());
      rows.off = { calls: off.calls, triangles: off.triangles };
      await o.context.close();
      out[name] = rows;
      console.log(name, JSON.stringify(rows));
      continue;
    }
    out[name] = rows;
    console.log(name, JSON.stringify(rows));
    await context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(out, null, 1));
