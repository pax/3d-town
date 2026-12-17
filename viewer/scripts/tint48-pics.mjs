// Brief 48 pictures (yard tint): same camera, before (releases of the main checkout, via route) and after (this worktree). Env: OUT, PORT.
import { mkdirSync, readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';
const MAIN = '/Users/pax/xdev/l/3d-town/viewer/public/towns';
const out = process.env.OUT; mkdirSync(out, { recursive: true });
const spots = [['brasov-yards', 'brasov', 'b=30&p=55&z=6&c=-150,310'], ['brasov-yards-far', 'brasov', 'b=30&p=50&z=4&c=-150,310'], ['brasov-hill', 'brasov', 'b=60&p=55&z=5&c=450,110'],
  ['cluj-yards', 'cluj', 'b=30&p=55&z=6&c=-30,-310'], ['sibiu-hall', 'sibiu', 'b=30&p=55&z=6&c=228,207'], ['cluj-seam', 'cluj', 'b=30&p=55&z=6&c=250,-250']];
const types = { '.json': 'application/json', '.glb': 'model/gltf-binary' };
const { server, url } = await startServer(Number(process.env.PORT ?? 5391));
const browser = await launch();
try {
  for (const [name, town, hash] of spots) for (const which of ['before', 'after']) {
    const { context, page, errors } = await openView(browser, url, `#t=${town}&${hash}`, {}, (pg) => {
      if (which === 'before') pg.route(new RegExp(`/towns/${town}/`), (r) => {
        const p = join(MAIN, new URL(r.request().url()).pathname.split('/towns/')[1]);
        existsSync(p) ? r.fulfill({ body: readFileSync(p), contentType: types[extname(p)] ?? 'application/octet-stream' }) : r.fulfill({ status: 404 });
      });
    });
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    await page.screenshot({ path: join(out, `${name}-${which}.png`) });
    console.log(name, which, errors.length ? errors : 'ok');
    await context.close();
  }
} finally { await browser.close(); await server.close(); }
