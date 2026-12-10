// Screenshots of named views. Env: TOWN=<id>, OUT=<folder>, VIEWS="name=b..&p..&z..&c.. ; name2=..." (hash without #t=).
// Every shot waits until the tiles of a tiled release have loaded (schema 2).
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN ?? 'fixture';
const out = process.env.OUT ?? 'shots';
mkdirSync(out, { recursive: true });
const views = (process.env.VIEWS ?? '').split(';').map((v) => v.trim()).filter(Boolean).map((v) => {
  const i = v.indexOf('=');
  return [v.slice(0, i), v.slice(i + 1)];
});
const { server, url } = await startServer();
const browser = await launch();
try {
  for (const [name, hash] of views) {
    const { context, page, errors } = await openView(browser, url, `#t=${town}&${hash}`);
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    await page.screenshot({ path: join(out, `${name}.png`) });
    const info = await page.evaluate(() => ({ ...window.__town.info(), triangles: window.__town.sceneTriangles, bytes: window.__town.glbBytes }));
    console.log(name, JSON.stringify({ calls: info.calls, drawnTriangles: info.triangles, sceneTriangles: info.triangles, errors }));
    await context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
