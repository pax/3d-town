// Colour of the ground at fixed points, seen from the overview (small zoom: no tile loads) and from a loaded tile (large zoom), same tilt and bearing.
// Brief T07 part A item 3. Env: TOWN, PORT, OUT (png folder), HASH (extra hash, e.g. w=1), POINTS="name=x,z;..." (scene metres), ZOOMS="overview,tile".
// Pictures only: `colour-diff.py` (same folder as the shots script run) reads the 9 x 9 pixel patch at the screen centre of each. Trails are off.
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN ?? 'poiana-brasov';
const out = process.env.OUT ?? 'shots/colour';
mkdirSync(out, { recursive: true });
const points = (process.env.POINTS ?? 'forest=-110,-1606;meadow=-550,-2450;piste=-100,-1078;water=-622,-1338;built=-298,-1698').split(';').map((s) => { const [n, c] = s.split('='); return [n, c.split(',').map(Number)]; });
const [zo, zt] = (process.env.ZOOMS ?? '0.45,3.5').split(',').map(Number);
const extra = process.env.HASH ? `&${process.env.HASH}` : '';
const { server, url } = await startServer(Number(process.env.PORT ?? 5183));
const browser = await launch();
try {
  for (const [name, [x, z]] of points) {
    for (const [mode, zoom] of [['overview', zo], ['tile', zt]]) {
      const { context, page } = await openView(browser, url, `#t=${town}&z=${zoom}&p=${process.env.TILT ?? 60}&b=0&c=${x},${z}&l=hiking,piste,lift${extra}`);
      await page.evaluate(() => window.__town.tilesIdle());
      await settle(page);
      await page.screenshot({ path: join(out, `${name}-${mode}.png`) });
      await context.close();
    }
    console.log(name);
  }
} finally {
  await browser.close();
  await server.close();
}
