// Palette | aerial-1 | tuned, same camera. Env: TOWN, OUT, VIEWS="name=b=..&p=..&z=..&c=x,z;..."; releases TOWN-base, TOWN-a36, TOWN.
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';
const town = process.env.TOWN, out = process.env.OUT;
mkdirSync(out, { recursive: true });
const views = process.env.VIEWS.split(';').map((v) => v.trim()).filter(Boolean).map((v) => [v.slice(0, v.indexOf('=')), v.slice(v.indexOf('=') + 1)]);
const tags = (process.env.TAGS ?? 'base,a36,new').split(',');
const { server, url } = await startServer(5238);
const browser = await launch();
try {
  for (const [name, hash] of views) for (const tag of tags) {
    const id = tag === 'new' ? town : `${town}-${tag}`;
    const { context, page } = await openView(browser, url, `#t=${id}&${hash}`);
    await page.evaluate(() => window.__town.tilesIdle());
    await settle(page);
    await page.screenshot({ path: join(out, `${town}-${name}-${tag}.png`) });
    await context.close();
    console.log('saved', `${town}-${name}-${tag}.png`);
  }
} finally { await browser.close(); await server.close(); }
