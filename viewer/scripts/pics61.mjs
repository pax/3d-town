// Brief 61: same camera, fixed target. Env: TOWN, C="x,z", OUT, NAME; PROD=1 uses dist/ (the baseline copy), else the dev server on public/.
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN, out = process.env.OUT, name = process.env.NAME ?? town;
mkdirSync(out, { recursive: true });
const { server, url } = await startServer();
const browser = await launch();
try {
  const { context, page } = await openView(browser, url, `#t=${town}&b=${process.env.B ?? 30}&p=${process.env.P ?? 50}&z=${process.env.Z ?? 8}&c=${process.env.C}`);
  await page.evaluate(() => window.__town.tilesIdle());
  await settle(page);
  await page.screenshot({ path: join(out, `${name}.png`) });
  await context.close();
} finally {
  await browser.close();
  await server.close();
}
