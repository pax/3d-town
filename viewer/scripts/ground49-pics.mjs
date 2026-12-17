// Brief 49 pictures (ground tint): same camera, three variants. main = releases of the main checkout (brief 48), parta = brief 49 part A only
// (builds in PARTA), ground = this worktree. Env: OUT, PARTA, PORT, ONLY (comma list of spot names).
import { mkdirSync, readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';
const ROOT = { main: '/Users/pax/xdev/l/3d-town/viewer/public/towns', parta: process.env.PARTA };
const out = process.env.OUT; mkdirSync(out, { recursive: true });
const spots = [['brasov-yards', 'brasov', 'b=30&p=55&z=6&c=-150,310'], ['brasov-hill', 'brasov', 'b=60&p=55&z=5&c=450,110'],
  ['cluj-paved-a', 'cluj', 'b=30&p=55&z=6&c=108,-528'], ['cluj-paved-b', 'cluj', 'b=30&p=55&z=6&c=-41,249'],
  ['timisoara-a', 'timisoara', 'b=30&p=55&z=6&c=-386,249'], ['timisoara-b', 'timisoara', 'b=30&p=55&z=6&c=48,247'],
  ['timisoara-bare', 'timisoara', 'b=30&p=55&z=6&c=-331,-617'], ['sibiu-hall', 'sibiu', 'b=30&p=55&z=6&c=228,207']];
const only = process.env.ONLY ? process.env.ONLY.split(',') : null;
const types = { '.json': 'application/json', '.glb': 'model/gltf-binary' };
const { server, url } = await startServer(Number(process.env.PORT ?? 5392));
const browser = await launch();
try {
  for (const [name, town, hash] of spots) {
    if (only && !only.includes(name)) continue;
    for (const which of ['main', 'parta', 'ground']) {
      const { context, page, errors } = await openView(browser, url, `#t=${town}&${hash}`, {}, (pg) => {
        if (which !== 'ground') pg.route(new RegExp(`/towns/${town}/`), (r) => {
          const p = join(ROOT[which], new URL(r.request().url()).pathname.split('/towns/')[1]);
          existsSync(p) ? r.fulfill({ body: readFileSync(p), contentType: types[extname(p)] ?? 'application/octet-stream' }) : r.fulfill({ status: 404 });
        });
      });
      await page.evaluate(() => window.__town.tilesIdle());
      await settle(page);
      await page.screenshot({ path: join(out, `${name}-${which}.png`) });
      console.log(name, which, errors.length ? errors : 'ok');
      await context.close();
    }
  }
} finally { await browser.close(); await server.close(); }
