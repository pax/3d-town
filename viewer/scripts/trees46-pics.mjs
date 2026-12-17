// Brief 46 pictures: same camera, before (releases of the main checkout, via route) and after (this worktree). Env: OUT, PORT.
import { mkdirSync, readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';
const MAIN = '/Users/pax/xdev/l/3d-town/viewer/public/towns';
const out = process.env.OUT; mkdirSync(out, { recursive: true });
const spots = [['sibiu-hall', 'sibiu', 'b=30&p=55&z=6&c=228,207'], ['brasov-pitch', 'brasov', 'b=30&p=55&z=5&c=170,370'],
  ['timisoara-park', 'timisoara', 'b=30&p=55&z=4&c=260,320'], ['cluj-block', 'cluj', 'b=30&p=55&z=4&c=300,400']];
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
