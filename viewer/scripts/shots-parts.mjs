// Screenshots of a building with parts (brief 28): selected by a click, by a second click (one piece), and by a link.
// Env: TOWN, GROUP=<OSM id of the outline> (default: the largest named group), Z (zoom, default 3), OUT.
import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer, viewerDir } from './lib.mjs';

const town = process.env.TOWN ?? 'timisoara';
const out = process.env.OUT ?? 'shots';
mkdirSync(out, { recursive: true });
const file = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json'), 'utf8'));
const pid = process.env.GROUP ?? Object.entries(file.groups ?? {}).filter(([, g]) => g.name).sort((a, b) => b[1].fids.length - a[1].fids.length)[0]?.[0];
const g = file.groups?.[pid];
if (!g) throw new Error(`no group ${pid} in ${town}`);
const [cx, cz] = file.buildings[g.top].centroid;
const view = `#t=${town}&b=${process.env.B ?? 30}&p=${process.env.P ?? 50}&z=${process.env.Z ?? 3}&c=${cx.toFixed(1)},${cz.toFixed(1)}`;
const { server, url } = await startServer();
const browser = await launch();
try {
  const shot = async (page, name) => {
    await settle(page);
    await page.screenshot({ path: join(out, `${town}-${name}.png`) });
    const s = await page.evaluate(() => ({ st: window.__town.state(), hl: window.__town.highlight() }));
    console.log(name, JSON.stringify({ group: s.st.group, selected: s.st.selected, fids: s.hl.fids?.length, faces: s.hl.faces }), 'card:', (await page.isVisible('#card')) ? (await page.innerText('#card')).replace(/\s+/g, ' ').slice(0, 140) : '-');
  };
  const a = await openView(browser, url, view);
  await a.page.evaluate(() => window.__town.tilesIdle());
  const pos = await a.page.evaluate((f) => window.__town.screenOf(f), g.top);
  console.log(pid, g.name, `${g.fids.length} fids`, 'click at', JSON.stringify(pos));
  await shot(a.page, 'before');
  await a.page.mouse.click(pos[0], pos[1]);
  await shot(a.page, 'click');
  await a.page.mouse.click(pos[0], pos[1]);
  await shot(a.page, 'second-click');
  await a.context.close();
  const b = await openView(browser, url, `${view}&s=${pid}`);
  await b.page.evaluate(() => window.__town.tilesIdle());
  await shot(b.page, 'url');
  await b.context.close();
} finally {
  await browser.close();
  await server.close();
}
