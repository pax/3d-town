import { readFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { launch, openView, settle } from './lib.mjs';
// The two shots of each card (clay and colour) at the camera of `src/atlas.ts`, for scripts/atlas-pack.py. Usage: OUT=<folder> URL=<dev server> node scripts/atlas-pics.mjs [id ...]. It stops after 80 s: run it again until "left 0".
const W = fileURLToPath(new URL('..', import.meta.url));
const src = readFileSync(W + '/src/atlas.ts', 'utf8'); const PLAN = new Map([...src.matchAll(/\['([a-z0-9:-]+)', '([wtb]?)'\]/g)].map((m) => [m[1], m[2]])); const CAM = Object.fromEntries([...src.matchAll(/^  '([a-z-]+)': '([^']+)'/gm)].map((m) => [m[1], m[2]]));
const O = process.env.OUT; mkdirSync(O, { recursive: true }); const url = process.env.URL ?? 'http://127.0.0.1:5173/';
const SH = { b: [1120, 700], w: [1120, 350], t: [560, 700], '': [560, 350] };
const DL = {'petromidia': '', 'constanta-port': 'bike,relief:0', 'mamaia': ''}; // default layers without the photo
const only = process.argv.slice(2); const q = [];
for (const id of Object.keys(CAM)) for (const look of ['col', 'clay']) q.push([id, look]); for (const k of PLAN.keys()) if (k.startsWith('m:')) for (const look of ['col', 'clay']) q.push([k, look]);
const todo = q.filter(([id, l]) => (only.length ? only.includes(id) : true) && !existsSync(`${O}/${id.replace(':', '-')}~${l}.png`)); const n0 = todo.length; const b = await launch(); const end = Date.now() + 80000;
const work = async () => { for (let j; Date.now() < end && (j = todo.shift());) { const [id, look] = j; const [w, h] = SH[PLAN.get(id) ?? '']; const f = `${O}/${id.replace(':', '-')}~${look}.png`; try {
  if (id.startsWith('m:')) { const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1.5 }); const p = await c.newPage(); await p.addInitScript(() => addEventListener('DOMContentLoaded', () => { const st = document.createElement('style'); st.textContent = 'header,footer,#panes,#text,#labels,#street-names,#wait,#last,#poster{display:none!important}'; document.head.append(st); })); await p.goto(`${url}scene/#${id.slice(2)}${look === 'clay' ? '&m=clay' : ''}`); await p.waitForFunction((c) => window.ready && (!c || window.lined), look === 'clay', { timeout: 60000 }); await p.waitForTimeout(1200); await p.screenshot({ path: f }); await c.close(); }
  else { const { context, page } = await openView(b, url, `#t=${id}&${CAM[id]}${look === 'clay' ? '&m=clay&l=' + (DL[id] ?? '') : ''}`, { viewport: { width: w, height: h }, deviceScaleFactor: 1.5 });
    if (look === 'col') await page.waitForFunction(() => !window.__town.look().ortho || (window.__town.look().orthoLoaded && !document.documentElement.classList.contains("photo-wait")), null, { timeout: 30000 }).catch(() => {}); await page.waitForTimeout(2500);
    await page.addStyleTag({ content: '#title,#controls,#credit-line,#legend,#card,#toast,#ui-pick,#sheet,#labels,#street-names,.pill,.join-pill{display:none !important}' }); await settle(page); await page.screenshot({ path: f }); await context.close(); }
} catch (e) { console.log('FAIL', id, look, String(e).slice(0, 160)); } } };
await Promise.all([work(), work(), work()]); await b.close(); console.log('left', todo.length, 'of', n0);
