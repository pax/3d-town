import { readFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { launch, openView, settle } from './lib.mjs';
// The pictures of the link previews (public/og/<town>.jpg, m-<monument>.jpg, landing.jpg), 1200 x 630, at the camera of the cards (src/atlas.ts).
// Usage: OUT=<folder> URL=<dev server> node scripts/og-pics.mjs [id ...]. It stops after 80 s: run it again until "left 0". Then: scripts/og-pack.py <folder>.
const at = (p) => fileURLToPath(new URL(p, import.meta.url)), read = (p) => JSON.parse(readFileSync(at(p), 'utf8'));
const CAM = Object.fromEntries([...readFileSync(at('../src/atlas.ts'), 'utf8').matchAll(/^  '([a-z-]+)': '([^']+)'/gm)].map((m) => [m[1], m[2]]));
const O = process.env.OUT, url = process.env.URL ?? 'http://127.0.0.1:5173/', only = process.argv.slice(2);
mkdirSync(O, { recursive: true });
const all = ['landing', ...read('../public/towns/index.json').filter((t) => !t.draft).map((t) => t.id), ...read('../../experiments/scene/site/index.json').map((p) => `m-${p.id}`)];
const todo = all.filter((id) => (!only.length || only.includes(id)) && !existsSync(`${O}/${id}.png`)), n0 = todo.length, b = await launch(), end = Date.now() + 80000;
const size = { viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1.5 };
const HIDE = '#title,#controls,#credit-line,#legend,#card,#toast,#scene-links,#look-names,#labels,#street-names,.pill,.join-pill,header,footer,#panes,#text,#wait,#last,#poster{display:none !important}';
const work = async () => { for (let id; Date.now() < end && (id = todo.shift());) try {
  const f = `${O}/${id}.png`;
  if (id === 'landing' || id.startsWith('m-')) {
    const c = await b.newContext(size), p = await c.newPage();
    await p.goto(id === 'landing' ? url : `${url}scene/#${id.slice(2)}`);
    if (id !== 'landing') { await p.waitForFunction(() => window.ready, null, { timeout: 60000 }); await p.addStyleTag({ content: HIDE }); }
    await p.waitForTimeout(id === 'landing' ? 5000 : 1500); await p.screenshot({ path: f }); await c.close();
  } else {
    const { context, page } = await openView(b, url, `#t=${id}&${CAM[id] ?? ''}`, size);
    await page.waitForFunction(() => !window.__town.look().ortho || (window.__town.look().orthoLoaded && !document.documentElement.classList.contains('photo-wait')), null, { timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(3000); await page.addStyleTag({ content: HIDE }); await settle(page); await page.screenshot({ path: f }); await context.close();
  }
} catch (e) { console.log('FAIL', id, String(e).slice(0, 160)); } };
await Promise.all([work(), work(), work()]); await b.close(); console.log('left', todo.length, 'of', n0);
