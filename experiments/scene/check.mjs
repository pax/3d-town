// node check.mjs [out dir for pictures]: walks through all projects in one page and checks that nothing reloads, fails or asks another host. Needs viewer/node_modules.
import { fileURLToPath } from 'url'; import { createRequire } from 'module'; import { readFileSync, existsSync } from 'fs';
import { serve } from './serve.mjs'; import { MONUMENTS, INDEX } from './site/scenes.js';
const at = (p) => fileURLToPath(new URL(p, import.meta.url)), { chromium } = createRequire(at('../../viewer/package.json'))('playwright'), out = process.argv[2];
const s = await serve(), b = await chromium.launch({ args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }); let bad = 0, n = 0;
const check = (name, ok, more = '') => { n++; if (!ok) { bad++; console.log('FAIL', name, more); } };
const start = async (hash, w = 1300, h = 850, o = {}) => {
  const p = await b.newPage({ viewport: { width: w, height: h }, ...o });
  p.on('console', (m) => m.type() == 'error' && check('console', false, m.text() + ' ' + m.location().url)); p.on('pageerror', (e) => check('page error', false, e.stack));
  p.on('request', (q) => { if (!q.url().startsWith(s.url) && !/^(data|blob):/.test(q.url())) check('other host', false, q.url()); });
  await p.goto(s.url + 'scene/' + hash); await ready(p); await p.evaluate(() => { window.once = 1; }); return p;
};
const ready = (p) => p.waitForFunction(() => window.ready && !window.app.flying, null, { timeout: 60000 }), pic = async (p, name) => { await p.waitForTimeout(550); if (out) await p.screenshot({ path: `${out}/${name}.png` }); };
const same = async (p, what) => check(what + ': the page did not reload', await p.evaluate(() => window.once === 1));
const ink = (p, box) => p.evaluate((box) => { app.frame(); const v = document.getElementById('view'), c = document.createElement('canvas'); c.width = c.height = 48; const x = c.getContext('2d'); x.drawImage(v, box[0] * v.width, box[1] * v.height, box[2] * v.width, box[3] * v.height, 0, 0, 48, 48); const d = x.getImageData(0, 0, 48, 48).data, k = new Set(); for (let i = 0; i < d.length; i += 4) k.add((d[i] >> 4) << 8 | (d[i + 1] >> 4) << 4 | d[i + 2] >> 4); return k.size; }, box);

const walk = async () => { // every monument, version and look
  const p = await start(''); await pic(p, 'list'); check('cards', await p.locator('.cards a').count() == MONUMENTS.length - 1 + MONUMENTS.at(-1).versions.length);
  const frame = () => p.evaluate(() => ['header', 'footer', '#stage'].map((q) => document.querySelector(q).getBoundingClientRect()).map((r) => [r.x, r.y, r.width, r.height].map(Math.round).join()).join(' '));
  let box;
  for (const m of MONUMENTS) for (const v of m.versions) {
    if (v == m.versions[0]) await p.click(`#bar a[href="#${m.id}"]`); else await p.click(`.versions button:text-is("${v.name}")`);
    await ready(p); const id = `${m.id}/${v.id}`; box ??= await frame();
    check(id + ' is shown', await p.evaluate((x) => app.shown[0].v.id == x && document.getElementById('credit').textContent.length > 20, v.id));
    check(id + ': header, stage and footer stay in place', await frame() == box, await frame());
    check(id + ' has a picture', await ink(p, [0, 0, 1, 1]) > 12, String(await ink(p, [0, 0, 1, 1]))); await pic(p, id.replace('/', '-'));
    if (v == m.versions[0] || m.id == 'biertan') for (const k of ['Rețea', 'Lut']) { await p.click(`.looks button:text-is("${k}")`); await ready(p); await p.waitForFunction(() => window.lined, null, { timeout: 60000 }); check(id + ' ' + k, await ink(p, [0, 0, 1, 1]) > 8); await pic(p, id.replace('/', '-') + '-' + k); }
    if (v == m.versions[0] || m.id == 'biertan') { await p.click('.looks button:text-is("Normal")'); await ready(p); }
  }
  await same(p, 'walk'); await p.click('#bar .about'); await ready(p); await p.waitForTimeout(500); await pic(p, 'about'); check('about lists every project', await p.evaluate((l) => l.every((t) => document.getElementById('page').textContent.includes(t)), MONUMENTS.map((m) => m.name)));
  check('about lists the sources of the towns', await p.locator('#town-sources b').count() > 0); await same(p, 'about');
  await p.goBack(); await ready(p); check('back returns to the monument', await p.evaluate(() => app.now.mon?.id) == MONUMENTS.at(-1).id); await same(p, 'back'); await p.close();
};
const views = async () => { // every view, the camera between versions, links
  for (const m of MONUMENTS) { const p = await start('#' + m.id), k = await p.locator('#views button[data-view]').count(); for (let i = k - 1; i >= 0; i--) { await p.click(`#views button[data-view="${i}"]`); check('the camera flies', await p.evaluate(() => app.flying)); await ready(p); check(`${m.id} view ${i}`, await ink(p, [0, 0, 1, 1]) > 6); check('view in the link', i == 0 || p.url().endsWith('&v=' + (i + 1)), p.url()); if (['biertan', 'cetatuia-brasov'].includes(m.id)) await pic(p, `${m.id}-view${i}`); } await same(p, 'views'); await p.close(); }
  const p = await start('#biertan'), cam = () => p.evaluate(() => app.G.C.position.toArray().map((x) => x.toFixed(1)).join()); await p.mouse.move(600, 400); await p.mouse.down(); await p.mouse.move(760, 440, { steps: 6 }); await p.mouse.up(); await p.waitForTimeout(1200); const c = await cam();
  check('the camera is in the link', p.url().includes('&c='), p.url()); await p.click('.versions button:text-is("Desenat")'); await ready(p); check('a version keeps the camera', await cam() == c, c + ' / ' + await cam());
  const q = await start('#' + p.url().split('#')[1]); check('a link opens the same camera', await q.evaluate(() => app.G.C.position.toArray().map((x) => x.toFixed(0)).join()) == c.split(',').map((x) => (+x).toFixed(0)).join(), c); await q.close(); await p.goBack(); await ready(p); check('back returns to the version', await p.evaluate(() => app.shown[0].v.id) == 'model');
  await p.click('#bar a[href="#cazino-constanta"]'); await p.click('#bar a[href="#tampa"]'); await ready(p); check('a second click wins', await p.evaluate(() => app.shown[0].v.title) == 'Tâmpa'); await p.close();
};
const panes = async () => {
  for (const [w, h, tag] of [[1300, 850, 'wide'], [390, 800, 'phone']]) for (const id of ['biertan', 'cetatuia-brasov', 'cazino-constanta', 'scanari']) {
    const p = await start('#' + id, w, h, tag == 'phone' ? { hasTouch: true, isMobile: true, deviceScaleFactor: 2 } : {}); await pic(p, `${tag}-${id}-1`);
    check(`${tag} ${id}: no sideways scroll`, await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    for (const k of [2, 3]) { await p.click(`#split button:nth-child(${k})`); await ready(p); await p.waitForFunction(() => window.lined || !app.now.panes.some((x) => x.look), null, { timeout: 60000 }); check(`${tag} ${id} ${k} panes`, await p.locator('.pane').count() == k);
      for (let i = 0; i < k; i++) check(`${tag} ${id} pane ${i + 1} of ${k}`, await ink(p, tag == 'wide' ? [i / k, 0, 1 / k, 1] : [0, i / k, 1, 1 / k]) > 6); await pic(p, `${tag}-${id}-${k}`); }
    const link = p.url(), q = await start('#' + link.split('#')[1], w, h); check('the panes are in the link', await q.locator('.pane').count() == 3, link); await q.close();
    await p.click('#split button:nth-child(1)'); await ready(p); check('back to one pane', await p.locator('.pane').count() == 1); await same(p, 'panes'); await p.close(); }
};
check('index.json is up to date (node build.mjs)', JSON.stringify(JSON.parse(readFileSync(at('site/index.json')))) == JSON.stringify(INDEX));
for (const m of MONUMENTS) for (const v of m.versions) check(`picture of ${m.id}/${v.id}`, existsSync(at(`site/thumbs/${m.id}-${v.id}.webp`)));
await Promise.all([walk(), views(), panes()].map((x) => x.catch((e) => check('run', false, e.stack))));
console.log(`${n - bad} of ${n} checks passed`); await b.close(); s.close(); process.exit(bad ? 1 : 0);
