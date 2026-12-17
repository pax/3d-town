// Brief 50 pictures: overview, old-town block, park, before (releases of the main checkout, via route) and after (this worktree). Env: OUT, PORT.
import { mkdirSync, readFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';
const MAIN = '/Users/pax/xdev/l/3d-town/viewer/public/towns';
const out = process.env.OUT; mkdirSync(out, { recursive: true });
const parks = { sighisoara: '-263,-191', iasi: '288,-434', ploiesti: '-356,398', constanta: '-592,265' };
const spots = [];
for (const t of Object.keys(parks)) spots.push([`${t}-overview`, t, 'b=30&p=50&z=0.45&c=0,0'], [`${t}-block`, t, 'b=30&p=55&z=6&c=0,0'], [`${t}-park`, t, `b=30&p=55&z=5&c=${parks[t]}`]);
spots.push(['sighisoara-citadel', 'sighisoara', 'b=200&p=45&z=3&c=0,0']);
const only = process.env.ONLY ? new RegExp(process.env.ONLY) : null;
const types = { '.json': 'application/json', '.glb': 'model/gltf-binary' };
const { server, url } = await startServer(Number(process.env.PORT ?? 5451));
const browser = await launch();
try {
  for (const [name, town, hash] of spots) {
    if (only && !only.test(name)) continue;
    for (const which of ['before', 'after']) {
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
  }
} finally { await browser.close(); await server.close(); }
