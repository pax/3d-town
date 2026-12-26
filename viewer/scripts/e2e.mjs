// End-to-end checks with Playwright. Env: TOWN=<id> (default fixture), FID=<fid to click>.
import { cpSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { FIRST_VIEW_BUDGET, chooseBuilding, launch, trackTransfer, wireSum, settle, startServer, viewerDir, waitQuiet } from './lib.mjs';
import { openView as openRaw } from './lib.mjs';

const town = process.env.TOWN ?? 'fixture';
const { fid } = chooseBuilding(town);
const buildingsFile = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json'), 'utf8')).buildings;
const manifest = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'manifest.json'), 'utf8'));
const isArea = manifest.kind === 'area'; // an area scene has its own home view and zoom floor (scene contract v2.31)
// The temporary scenes carry the process id: two runs in one folder do not delete each other's files (audit item 3).
const [NEAR, FAR, MISSING] = ['near', 'far', 'missing'].map((k) => `rel-${k}-${process.pid}`);
// brief 136: the wider scenes that hold this one (a nested join). The general checks run without them: the camera would pass the edge
// and the lowest zoom, and the page would change. Section 117 opens with them.
const boxOfTown = (id) => {
  const m = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', id, 'manifest.json'), 'utf8'));
  const [w, d] = [].concat(m.size_m, m.size_m);
  const [dx, dz] = [(m.origin?.east ?? 0) - (manifest.origin?.east ?? 0), (manifest.origin?.north ?? 0) - (m.origin?.north ?? 0)];
  return [dx - w / 2, dz - d / 2, dx + w / 2, dz + d / 2];
};
const holds = (a, b) => a[0] <= b[0] && a[1] <= b[1] && a[2] >= b[2] && a[3] >= b[3];
const townList = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', 'index.json'), 'utf8'));
const linked = townList.filter((t) => t.id !== town && !t.draft && ((townList.find((x) => x.id === town)?.joins ?? []).includes(t.id) || (t.joins ?? []).includes(town))).map((t) => t.id);
const outer = linked.filter((id) => holds(boxOfTown(id), boxOfTown(town)));
const openView = (browser, url, hash, options, before = () => {}) => openRaw(browser, url, hash, options, (page) => {
  for (const id of outer) void page.route(`**/towns/${id}/manifest.json*`, (r) => r.fulfill({ json: {} }));
  before(page);
});
/** An area scene is empty at the origin: views that need buildings centre on the middle of the buildings (the median of the centroids). */
const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
const centres = Object.values(buildingsFile).filter((b) => b.centroid).map((b) => b.centroid);
const middle = [median(centres.map((c) => c[0])), median(centres.map((c) => c[1]))];
const nearest = centres.reduce((a, c) => (Math.hypot(c[0] - middle[0], c[1] - middle[1]) < Math.hypot(a[0] - middle[0], a[1] - middle[1]) ? c : a), centres[0] ?? [0, 0]); // the middle itself can be water (Mamaia: the lake)
const buildingCentre = isArea ? `${nearest[0].toFixed(1)},${nearest[1].toFixed(1)}` : '0,0';
const { server, url } = await startServer(Number(process.env.PORT ?? 5198));
const frames = (page) => page.evaluate(() => window.__town.info().frames);
/** Wait for `n` animation-frame callbacks of the page (not a fixed time: a slow frame stretches the wait). */
const rafs = (page, n) => page.evaluate((k) => new Promise((r) => { let i = 0; const t = () => (++i >= k ? r() : requestAnimationFrame(t)); requestAnimationFrame(t); }), n);
/** Drag from (x0, y) to (x1, y) in 8 steps, 12 ms apart. The mouse events carry their own time stamps (CDP), so the
 *  release speed does not depend on how long the page takes to draw a frame. */
async function flick(page, x0, x1, y = 400) {
  const cdp = await page.context().newCDPSession(page);
  const t0 = Date.now() / 1000;
  const send = (type, x, i, buttons) => cdp.send('Input.dispatchMouseEvent', { type, x, y, button: buttons || type === 'mouseReleased' ? 'left' : 'none', buttons, clickCount: type === 'mouseMoved' ? 0 : 1, timestamp: t0 + i * 0.012 });
  await send('mouseMoved', x0, 0, 0);
  await send('mousePressed', x0, 1, 1);
  const n = 8;
  for (let i = 1; i <= n; i++) await send('mouseMoved', x0 + ((x1 - x0) * i) / n, 1 + i, 1);
  await send('mouseReleased', x1, n + 2, 0);
  await cdp.detach();
}
const browser = await launch();
let failures = 0;
const check = (name, ok, detail = '') => {
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` ${detail}` : ''}`);
  if (!ok) failures++;
};
const near = (a, b, tol) => Math.abs(a - b) <= tol;
const state = (page) => page.evaluate(() => window.__town.state());

try {
  // 0. The ground photo is on at opening, at 66 % and saturation 66 % (owner, 2026-12-24). It waits for the map. A link with an empty `l=` opens without it. The settings go along to the next page.
  if (manifest.files?.ortho) {
    const { context, page } = await openView(browser, url, `#t=${town}`);
    await page.waitForFunction(() => window.__town.look().ortho === 0.66, null, { timeout: 60000 });
    const [asked, ready, bw] = await page.evaluate(() => [performance.getEntriesByType('resource').find((e) => e.name.includes('/ortho.webp'))?.startTime, window.__town.info().loadMs, window.__town.look().orthoBw]);
    check('photo at opening: asked for after the map is ready', asked > ready, `${Math.round(asked)} ms, map ${Math.round(ready)} ms`);
    check('look at opening: mesh', (await page.getAttribute('#btn-look', 'aria-label')) === 'Aspect: rețea' && /&m=mesh/.test(page.url()));
    check('photo at opening: saturation 66 %', near(bw, 0.34, 1e-6), String(bw));
    await page.waitForFunction(() => location.hash.includes('ortho:66,orthosat:66'), null, { timeout: 5000 }).catch(() => {});
    check('photo at opening: the link names the photo', page.url().includes('ortho:66,orthosat:66'), page.url());
    const menu = isArea ? '#layers' : '#display';
    await page.click(isArea ? '#btn-layers' : '#btn-display');
    await page.fill(`${menu} [data-fx="ortho"] input`, '40');
    await page.click('#btn-look'); // the maps open in mesh (owner, 2026-12-24): the next look is clay
    await settle(page);
    const next = await context.newPage();
    await next.goto(`${url}#t=${town}`);
    await next.waitForFunction(() => window.__town?.look().ortho === 0.4, null, { timeout: 60000 }).catch(() => {});
    const kept = await next.evaluate(() => ({ ortho: window.__town.look().ortho, look: document.getElementById('btn-look').getAttribute('aria-label') }));
    check('settings: strength and look go along to the next page', kept.ortho === 0.4 && kept.look === 'Aspect: lut', JSON.stringify(kept));
    const shared = await context.newPage();
    await shared.goto(`${url}#t=${town}&l=`);
    await shared.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 60000 });
    await settle(shared);
    check('settings: a complete link wins over them', await shared.evaluate(() => !window.__town.look().orthoLoaded && document.getElementById('btn-look').getAttribute('aria-label') === 'Aspect: normal') && /&l=(&|$)/.test(shared.url()), shared.url());
    await context.close();
  }

  // 1. Link round trip: set a view by real input, select a building, turn on the overlay, reload.
  {
    // A town that opens on a landmark away from the centre (home_camera.target, Hunedoara) starts this check at the centre, or at the chosen building when it lies more than 250 m away.
    // A large area scene (the three massifs, brief T09) shows no tile at its home view, and the chosen building lies off screen: the check starts at the building.
    const target = manifest.home_camera.target ?? [0, 0];
    const at = buildingsFile[fid].centroid;
    const wide = isArea && (Math.max(...[].concat(manifest.size_m)) > 12000 || Math.hypot(at[0] - target[0], at[1] - target[1]) > 1000);
    const offHome = wide ? `&b=${manifest.home_camera.bearing}&p=50&z=1.4&c=${buildingsFile[fid].centroid.map((v) => v.toFixed(1)).join(',')}` : !isArea && manifest.home_camera.target ? `&b=30&p=50&z=1&c=${Math.hypot(...at) > 250 ? at.map((v) => v.toFixed(1)).join(',') : '0,0'}` : '';
    const { context, page, errors } = await openView(browser, url, `#t=${town}${offHome}`);
    await page.mouse.move(640, 400);
    await page.mouse.wheel(0, -500); // zoom in
    await page.keyboard.press('e');
    await page.keyboard.press('e');
    await page.keyboard.press('e'); // +15 deg
    await page.keyboard.press('PageUp');
    await page.keyboard.press('ArrowRight');
    await settle(page);
    const pos = await page.evaluate((f) => window.__town.screenOf(f), fid);
    check('building is on screen', !!pos && pos[0] > 0 && pos[0] < 1280 && pos[1] > 0 && pos[1] < 800, JSON.stringify(pos));
    if (pos) await page.mouse.click(pos[0], pos[1]);
    await page.click('#btn-overlay');
    await settle(page);
    const before = await state(page);
    const href = page.url();
    check('hash holds the state, the building as OSM reference', /s=(way|node|relation)\/\d+/.test(href) && /o=method/.test(href), href);
    check('selection is the clicked building', before.selected === fid, `selected=${before.selected}`);
    check('bearing changed by keys', near(before.bearing, (manifest.home_camera.bearing + 15) % 360, 0.5), `bearing=${before.bearing}`);

    await page.reload();
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
    await settle(page);
    const after = await state(page);
    const same = near(after.bearing, before.bearing, 0.06) && near(after.tilt, before.tilt, 0.06) && near(after.zoom, before.zoom, 0.002) && near(after.cx, before.cx, 0.06) && near(after.cz, before.cz, 0.06) && after.selected === before.selected && after.overlay === before.overlay;
    check('reload restores camera, selection, overlay', same, `${JSON.stringify(before)} -> ${JSON.stringify(after)}`);
    check('card visible after reload', await page.isVisible('#card'));
    check('legend visible after reload', await page.isVisible('#legend'));
    check('card shows a height', /^≈ \d/.test((await page.textContent('#card-height')) ?? ''), await page.textContent('#card-height'));

    // A shared link opens in a fresh browser context with the same state.
    const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const p2 = await ctx2.newPage();
    await p2.goto(href);
    await p2.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
    await settle(p2);
    const shared = await state(p2);
    check('shared link opens in a new context with the same selection', shared.selected === before.selected && near(shared.bearing, before.bearing, 0.06), JSON.stringify(shared));
    await ctx2.close();
    check('no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
  }

  // 2. Limits: tilt, zoom, pan, bearing wrap.
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=350&p=50&z=1&c=0,0`);
    for (let i = 0; i < 40; i++) await page.keyboard.press('PageUp');
    check('tilt capped at 80', (await state(page)).tilt === 80);
    for (let i = 0; i < 60; i++) await page.keyboard.press('PageDown');
    check('tilt floor at 20', (await state(page)).tilt === 20);
    for (let i = 0; i < 80; i++) await page.keyboard.press('+');
    check('zoom capped at 8', (await state(page)).zoom === 8);
    for (let i = 0; i < 120; i++) await page.keyboard.press('-');
    const mf0 = await (await page.request.get(`${url}towns/${town}/manifest.json`)).json();
    const [w0, d0] = [].concat(mf0.size_m, mf0.size_m); // a number is a square, a pair is [width, depth] (v2.38)
    const zoomFloor = mf0.tiles ? ((mf0.kind === 'area' ? 1.2 : 0.7) * mf0.tiles.tile_m) / Math.max(d0, w0 / 1.6) : 0.5; // a tiled scene zooms out to show all of it
    check(`zoom floor at ${zoomFloor}`, near((await state(page)).zoom, zoomFloor, 1e-6));
    for (let i = 0; i < 80; i++) await page.keyboard.press('ArrowRight');
    const s = await state(page);
    const mf = await (await page.request.get(`${url}towns/${town}/manifest.json`)).json();
    const [mw, md] = [].concat(mf.size_m, mf.size_m);
    const limit = (mw + mf.buffer_m) / 2, limitZ = (md + mf.buffer_m) / 2;
    check('pan limited to the scene', Math.abs(s.cx) <= limit + 0.01 && Math.abs(s.cz) <= limitZ + 0.01, `c=${s.cx},${s.cz}, limit ${limit}, ${limitZ}`);
    for (let i = 0; i < 5; i++) await page.keyboard.press('e'); // 350 + 25 -> wraps
    const w = (await state(page)).bearing;
    check('bearing wraps through 360', w >= 0 && w < 360 && near(w, 15, 0.5), `bearing=${w}`);
    await page.click('#btn-compass');
    await settle(page); // the animation ends, the frame is drawn
    check('compass resets north', near((await state(page)).bearing % 360, 0, 0.5) || near((await state(page)).bearing, 360, 0.5));
    await context.close();
  }

  // 3. Drag pans, shift-drag rotates, Escape clears selection, buttons have accessible names.
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=0&p=50&z=2&c=0,0`, { reducedMotion: 'reduce' }); // no glide: the checks read exact positions
    const s0 = await state(page);
    await page.mouse.move(600, 400);
    await page.mouse.down();
    await page.mouse.move(500, 400, { steps: 5 });
    await page.mouse.up();
    const s1 = await state(page);
    check('drag left moves the view centre east', s1.cx > s0.cx + 5 && near(s1.bearing, s0.bearing, 0.01), `cx ${s0.cx} -> ${s1.cx}`);
    await page.keyboard.down('Shift');
    await page.mouse.move(600, 400);
    await page.mouse.down();
    await page.mouse.move(700, 400, { steps: 5 });
    await page.mouse.up();
    await page.keyboard.up('Shift');
    check('shift-drag rotates', Math.abs((await state(page)).bearing - s1.bearing) > 5);
    const names = await page.$$eval('#controls button', (bs) => bs.map((b) => b.getAttribute('aria-label')));
    check('all buttons have an accessible name', names.length === 14 && names.every((n) => n && n.length > 2), names.join(', '));
    await page.click('#btn-share', { force: true });
    await page.waitForSelector('#toast:not([hidden])', { timeout: 3000 }).catch(() => {});
    check('share shows a confirmation', /Linkul a fost copiat|Nu am putut copia/.test((await page.textContent('#toast')) ?? ''), await page.textContent('#toast'));
    await context.close();
  }

  // 3a. Looks (contract v2.51): the button goes normal, mesh, clay, normal; the link keeps the look; picking still works.
  {
    const { context, page, errors } = await openView(browser, url, `#t=${town}&m=mesh`);
    await page.evaluate(() => window.__town.tilesIdle());
    const look = () => page.evaluate(() => ({ ...window.__town.look3d(), hash: location.hash }));
    const a = await look();
    check('a link opens the mesh look', a.look === 'mesh' && a.edges > 100 && /&m=mesh/.test(a.hash), JSON.stringify(a));
    await page.click('#btn-look');
    await settle(page);
    const b = await look();
    const fid = await page.evaluate(() => window.__town.pickSides().length);
    check('the button goes on to clay, without new lines', b.look === 'clay' && b.edges >= a.edges && /&m=clay/.test(b.hash) && fid > 0, JSON.stringify(b));
    await page.click('#btn-look');
    await settle(page);
    const c = await look();
    check('the names of the looks show beside the button', await (async () => {
      const name = page.locator('#look-names [data-look=normal][aria-pressed=true]');
      if (await name.isVisible()) return true;
      await page.mouse.move(400, 400); // the names go after a while: on a busy machine the pointer must come in again
      await page.hover('#btn-look');
      return name.waitFor({ state: 'visible', timeout: 5000 }).then(() => true, () => false);
    })());
    check('and back to normal', c.look === 'normal' && !/&m=/.test(c.hash) && errors.length === 0, JSON.stringify(c) + errors.join(' '));
    await context.close();
  }

  // 3b. Touch: one finger pans, two fingers rotate and zoom (CDP touch events).
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=0&p=50&z=1&c=0,0`, { hasTouch: true });
    const cdp = await context.newCDPSession(page);
    const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
    const s0 = await state(page);
    await touch('touchStart', [[600, 400]]);
    for (let i = 1; i <= 6; i++) await touch('touchMove', [[600 - i * 15, 400]]);
    await touch('touchEnd', []);
    await settle(page);
    const s1 = await state(page);
    check('one finger pans', Math.hypot(s1.cx - s0.cx, s1.cz - s0.cz) > 5 && near(s1.bearing, 0, 0.01) && near(s1.zoom, 1, 0.001) && s1.selected === null, `c=${s1.cx},${s1.cz}`);
    // two fingers: spread (zoom in) and twist 30 degrees clockwise (bearing decreases)
    await touch('touchStart', [[540, 400], [740, 400]]);
    for (let i = 1; i <= 6; i++) {
      const a = (i * 5 * Math.PI) / 180;
      const r = 100 + i * 15;
      await touch('touchMove', [[640 - r * Math.cos(a), 400 - r * Math.sin(a)], [640 + r * Math.cos(a), 400 + r * Math.sin(a)]]);
    }
    await touch('touchEnd', []);
    await settle(page);
    const s2 = await state(page);
    check('two fingers zoom', s2.zoom > 1.5, `zoom=${s2.zoom}`);
    check('two fingers rotate', near(s2.bearing, 360 - 30, 3), `bearing=${s2.bearing}`);
    await context.close();
  }

  // 3b2. Picking cost: one pick (raycast and id lookup) must stay under 8 ms. Over that, add a BVH (brief 06, task 6).
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=30&p=50&z=1&c=0,0`);
    const hitPos = (await page.evaluate((f) => window.__town.screenOf(f), fid)) ?? [640, 400];
    const empty = await page.evaluate(([x, y]) => window.__town.timePicks(x, y, 1), [5, 5]); // warm up on a miss
    const hit = await page.evaluate(([x, y]) => window.__town.timePicks(x, y, 30), hitPos);
    const miss = await page.evaluate(() => window.__town.timePicks(5, 5, 30)); // a corner: mostly terrain-free sky
    const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
    const worst = Math.max(...hit, ...miss);
    check('one pick takes under 8 ms', worst < 8, `hit median ${median(hit).toFixed(2)} ms, max ${Math.max(...hit).toFixed(2)}; miss median ${median(miss).toFixed(2)} ms, max ${Math.max(...miss).toFixed(2)}; first ${empty[0].toFixed(2)}`);
    await context.close();
  }

  // 3c. Inertia: the view glides after a flick, then the render loop stops. Reduced motion turns the glide off.
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=0&p=50&z=2&c=0,0`);
    const s0 = await state(page);
    // The page records the view at the release, so a glide that ends before the script reads the state still counts.
    await page.evaluate(() => window.addEventListener('pointerup', () => { window.__atRelease = window.__town.state(); }, { capture: true, once: true }));
    await flick(page, 600, 760);
    await waitQuiet(page); // the glide has ended
    const s1 = await page.evaluate(() => window.__atRelease);
    const s2 = await state(page);
    check('view glides on after the flick', !!s1 && Math.hypot(s2.cx - s1.cx, s2.cz - s1.cz) > 0.5, `c ${s1?.cx},${s1?.cz} -> ${s2.cx},${s2.cz}`);
    const f1 = await frames(page);
    await rafs(page, 12);
    const f2 = await frames(page);
    check('render loop stops after the glide (frame counter is flat)', f1 === f2, `frames ${f1} -> ${f2}`);
    const s3 = await state(page);
    check('glide moved the view west of the start (drag right)', s3.cx < s0.cx - 5, `cx ${s0.cx} -> ${s3.cx}`);
    await context.close();
    const rm = await openView(browser, url, `#t=${town}&b=0&p=50&z=2&c=0,0`, { reducedMotion: 'reduce' });
    await flick(rm.page, 600, 760);
    const r1 = await state(rm.page);
    await settle(rm.page);
    const r2 = await state(rm.page);
    check('reduced motion: no glide', r1.cx === r2.cx && r1.cz === r2.cz, `c ${r1.cx} -> ${r2.cx}`);
    await rm.context.close();
  }

  // 3d. Town menu: lists the towns of towns/index.json, switches town, resets the camera to home_camera.
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=100&p=30&z=3&c=20,20`);
    const index = await (await page.request.get(`${url}towns/index.json`)).json();
    check('towns/index.json lists {id, name}', Array.isArray(index) && index.length >= 2 && index.every((t) => t.id && t.name), JSON.stringify(index));
    await page.click('#town-btn');
    check('picker: focus is inside, the map is covered', await page.evaluate(() => document.getElementById('town-menu').contains(document.activeElement) && document.elementFromPoint(innerWidth - 4, innerHeight / 2).closest('#town-menu, #town-shade') !== null));
    await page.keyboard.press('Escape');
    check('picker: Escape closes it and the focus returns', await page.evaluate(() => document.getElementById('town-menu').hidden && document.activeElement.id === 'town-btn'));
    await page.click('#town-btn');
    check('picker: it fills the screen', await page.evaluate(() => { const r = document.getElementById('town-menu').getBoundingClientRect(); return r.left <= 1 && r.top <= 1 && r.right >= document.documentElement.clientWidth - 1 && r.bottom >= innerHeight - 1; }));
    await page.waitForSelector('#town-menu .atlas a.card[data-town]');
    const items = await page.$$eval('#town-menu .atlas a.card[data-town]', (bs) => bs.map((b) => b.dataset.town));
    const parts0 = await page.$$eval('#town-menu .atlas a[data-parts]', (as) => as.flatMap((a) => a.dataset.parts.split(' ')).filter((x) => !x.startsWith('m:')));
    check('picker: the open town has the mark', (await page.$$eval('#town-menu .atlas a.card[aria-current]', (as, here) => as.map((a) => [a.dataset.town, ...(a.dataset.parts ?? '').split(' ')].includes(here)).join(), town).catch(() => '')) === (index.some((t) => t.id === town) ? 'true' : ''));      // a test scene is not in the list
    check('menu shows every town (a draft only when it is open)', [...items, ...parts0].sort().join() === index.filter((t) => !t.draft || t.id === town).map((t) => t.id).sort().join(), `${items.join()} parts ${parts0.join()}`);
    const ok = [];
    const bad = [];
    for (const t of index) {
      if (t.id === town || !items.includes(t.id)) continue; // a part has no card: the links under the title open it
      // The dev server answers a missing file with index.html (HTTP 200), so test for real JSON.
      const json = await (await page.request.get(`${url}towns/${t.id}/manifest.json`)).json().catch(() => null);
      (json?.schema === 1 || json?.schema === 2 ? ok : bad).push(t.id);
    }
    if (ok.length) {
      const other = ok[0];
      const home = (await (await page.request.get(`${url}towns/${other}/manifest.json`)).json()).home_camera;
      const want = Object.fromEntries(new URLSearchParams((await page.getAttribute(`#town-menu .atlas a[data-town="${other}"]`, 'href')).slice(1)));
      const near0 = await page.getAttribute(`#town-menu .atlas a[data-town="${other}"]`, 'data-mark');
      const cam0 = want.b === undefined ? { ...home, x: home.target?.[0] ?? 0, z: home.target?.[1] ?? 0 } : { bearing: +want.b, tilt: +want.p, zoom: +want.z, x: +want.c.split(',')[0], z: +want.c.split(',')[1] };
      await Promise.all([page.waitForNavigation(), page.click(`#town-menu .atlas a[data-town="${other}"]`)]);
      await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
      await settle(page);
      const s = await state(page);
      check('town switch loads the other town at the view of its card', s.town === other && (near0 !== null || (near(s.bearing, cam0.bearing, 0.1) && near(s.tilt, cam0.tilt, 0.1) && near(s.zoom, cam0.zoom, 0.01) && near(s.cx, cam0.x, 0.6) && near(s.cz, cam0.z, 0.6))), JSON.stringify(s)); // a neighbour keeps the place that is on the screen
    } else check('town switch (needs a second release)', true, 'skipped: no other town is built');
    if (bad.length) {
      // The menu is still open here when no town was switched (a switch reloads the page): a second click on the button would close it.
      if (!(await page.isVisible('#town-menu'))) await page.click('#town-btn');
      await page.click(`#town-menu .atlas a[data-town="${bad[0]}"]`);
      await page.waitForSelector('#message:not([hidden])', { timeout: 60000 });
      check('menu entry of a missing town shows the error message', /încărca/.test((await page.textContent('#message-title')) ?? ''), await page.textContent('#message-text'));
      check('menu stays usable on the error screen', await page.isVisible('#town-btn'));
    }
    await context.close();
  }

  // 4. Failures give a readable message.
  {
    // Not openView: a missing town never sets window.__town, so openView waited its full 120 s here.
    const context = await browser.newContext();
    const page = await context.newPage();
    await page.goto(`${url}#t=nu-exista`);
    await page.waitForSelector('#message:not([hidden])', { timeout: 60000 });
    check('missing town shows a message', /încărca/.test((await page.textContent('#message-title')) ?? ''), await page.textContent('#message-text'));
    check('missing town: short text, no JSON error, no path', (await page.textContent('#message-text')) === 'Orașul nu este disponibil încă.', await page.textContent('#message-text'));
    check('missing town: a link back to the index', (await page.getAttribute('#message-back', 'href')) === '#');
    await context.close();
    const ctx = await browser.newContext();
    await ctx.addInitScript(() => {
      HTMLCanvasElement.prototype.getContext = () => null;
    });
    const p = await ctx.newPage();
    await p.goto(`${url}#t=${town}`);
    await p.waitForSelector('#message:not([hidden])', { timeout: 60000 });
    check('no WebGL shows a message', /WebGL/.test((await p.textContent('#message-text')) ?? ''), await p.textContent('#message-text'));
    await ctx.close();
  }

  // 5. Links by OSM reference (brief 08, task 1).
  {
    const osm = buildingsFile[fid].osm;
    const a = await openView(browser, url, `#t=${town}&b=30&p=50&z=2&c=0,0&s=${osm}`);
    const sa = await state(a.page);
    check('link with an OSM reference selects the building', sa.selected === fid && (await a.page.isVisible('#card')), `selected=${sa.selected}, want ${fid} (${osm})`);
    check('the link keeps the OSM reference after load', decodeURIComponent(a.page.url()).includes(`s=${osm}`), a.page.url());
    await a.context.close();
    const b = await openView(browser, url, `#t=${town}&b=30&p=50&z=2&c=0,0&s=${fid}`);
    check('old link with a fid still selects', (await state(b.page)).selected === fid);
    await b.context.close();
    const c = await openView(browser, url, `#t=${town}&b=30&p=50&z=2&c=0,0&s=way/1`);
    const sc = await state(c.page);
    // wait for the notice text, as the other toast checks do: under load the toast can come after the view settles
    await c.page.waitForFunction(() => /nu există/.test(document.getElementById('toast')?.textContent ?? ''), null, { timeout: 15000 }).catch(() => {});
    // The notice shows for 4.5 s from the first frame. A large area scene settles later than that, so read the text, not the visibility.
    const toastText = await c.page.textContent('#toast');
    check('unknown OSM reference: view loads, no selection, short notice', sc.selected === null && !(await c.page.isVisible('#card')) && /nu există/.test(toastText ?? '') && c.errors.length === 0, `selected=${sc.selected} toast=${toastText} errors=${c.errors.join('|')}`);
    await c.context.close();
    const d = await openView(browser, url, `#t=${town}&b=30&p=50&z=2&c=0,0&s=987654321`);
    check('unknown fid: no selection, notice', (await state(d.page)).selected === null && /nu există/.test((await d.page.textContent('#toast')) ?? ''));
    await d.context.close();
    // The mapping of shifted fids (a rebuild) needs a second GLB, so the unit test in tests/features.test.ts covers it.
  }

  // 6. Building card text (tasks 2, 3, 9): no path, no English value, no raw key, for each kind of source.
  {
    const { context, page, errors } = await openView(browser, url, `#t=${town}&b=30&p=50&z=1&c=0,0`);
    // Look at the building first: `select` takes only a building with loaded geometry, and the overview has no small buildings.
    const cardText = async (id) => {
      const at = buildingsFile[id].centroid;
      if (at) await page.evaluate((h) => { location.hash = h; }, `#t=${town}&b=30&p=50&z=2.5&c=${at.join(',')}`);
      await settle(page);
      await page.evaluate(() => window.__town.tilesIdle());
      return page.evaluate((f) => {
        window.__town.select(f);
        return document.getElementById('card').innerText;
      }, id);
    };
    const seen = new Set();
    const picks = [];
    for (const [k, b] of Object.entries(buildingsFile)) {
      const key = `${b.kind}|${b.height_method}|${b.height_source?.dataset}|${b.roof_pitch_deg !== undefined}|${b.floor_m !== undefined}`;
      if (seen.has(key)) continue;
      seen.add(key);
      picks.push(Number(k));
    }
    const bad = [];
    for (const f of picks) {
      const text = await cardText(f);
      if (/docs\/|towns\/|\.md\b|local type|Interval\b|_[a-z]|height tag/.test(text)) bad.push(`${f}: ${text.replace(/\n/g, ' | ')}`);
    }
    check('card shows no path, English value or raw key', bad.length === 0, `${picks.length} kinds checked. ${bad.join(' || ')}`);
    const withInterval = Object.entries(buildingsFile).find(([, b]) => b.height_source?.interval_m);
    if (withInterval) {
      const text = await cardText(Number(withInterval[0]));
      check('interval is "Dispersia modelului" with an explanation', /Dispersia modelului/.test(text) && /Nu este eroarea înălțimii/.test(text), text.replace(/\n/g, ' | '));
    }
    const withNew = Object.entries(buildingsFile).find(([, b]) => b.roof_pitch_deg !== undefined);
    if (withNew) {
      const text = await cardText(Number(withNew[0]));
      const b = withNew[1];
      check('card shows the roof pitch', text.includes(`≈ ${Math.round(b.roof_pitch_deg)}°`), text.replace(/\n/g, ' | '));
      if (b.floor_m > 0.5) check('card shows the plinth', /Soclu\s+≈ \d/.test(text), text.replace(/\n/g, ' | '));
    } else console.log('SKIP new fields on the card: this release has no roof_pitch_deg');
    const low = Object.entries(buildingsFile).find(([, b]) => b.floor_m !== undefined && b.floor_m <= 0.5);
    if (low) {
      const text = await cardText(Number(low[0]));
      check('plinth of 0.5 m or less is not shown', !/Soclu/.test(text), text.replace(/\n/g, ' | '));
    }
    check('no console errors while selecting', errors.length === 0, errors.join(' | '));
    await context.close();
  }

  // 7. Credit line and credits panel (tasks 4, 5).
  for (const [label, opts] of [['desktop', {}], ['phone', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }]]) {
    const { context, page } = await openView(browser, url, `#t=${town}`, opts);
    const mf = await (await page.request.get(`${url}towns/${town}/manifest.json`)).json();
    const line = await page.evaluate(() => {
      const el = document.getElementById('credit-text');
      return { text: el.innerText, fits: el.scrollWidth <= el.clientWidth + 1, overflow: getComputedStyle(document.getElementById('credit-line')).textOverflow };
    });
    const flat = line.text.replace(/\s+/g, ' ').trim();
    check(`${label}: credit line lists every source, short, ends with Detalii`, flat.endsWith('· Detalii') && flat.startsWith('© OpenStreetMap') && mf.sources.filter((s) => !s.name.startsWith('Fotografii istorice')).filter((s) => !s.release?.startsWith('GISint ')).every((s) => s.name.startsWith('OpenStreetMap') || flat.includes(s.name.split(' ')[0])), flat);
    check(`${label}: credit line is not cut`, line.fits && line.overflow !== 'ellipsis', JSON.stringify(line));
    const osmHref = await page.getAttribute('#credit-text a', 'href');
    check(`${label}: "© OpenStreetMap" links to the copyright page`, osmHref === 'https://www.openstreetmap.org/copyright', osmHref);
    await page.click('#credit-more');
    check(`${label}: "Detalii" opens the panel`, await page.isVisible('#panel'));
    const panelText = await page.innerText('#panel');
    if (mf.licence) {
      check(`${label}: panel states the release licence with a link`, /Conține date .* disponibile sub /.test(panelText) && (await page.$$eval('#panel-licence a', (a) => a.length)) === 1, panelText.slice(0, 300));
    } else console.log(`SKIP release licence sentence: ${town} manifest has no licence`);
    const withUrl = mf.sources.filter((s) => !s.name.startsWith('Fotografii istorice')).filter((s) => s.licence_url);
    check(`${label}: each source with licence_url has a licence link`, await page.$$eval('#panel-sources a', (as, urls) => urls.every((u) => as.some((a) => a.href === u)), withUrl.map((s) => s.licence_url)), String(withUrl.length));
    const withChanges = mf.sources.filter((s) => !s.name.startsWith('Fotografii istorice')).filter((s) => s.changes);
    check(`${label}: changes text shown`, withChanges.every((s) => panelText.includes(s.changes.replace(/[.\s]+$/, ''))), String(withChanges.length));
    check(`${label}: panel shows no file name outside the folded details`, !/\.(tif|parquet|pbf)\b/.test(await page.evaluate(() => [...document.querySelectorAll('#panel-sources, #panel-licence')].map((e) => e.innerText).join(' '))));
    await page.keyboard.press('Escape');
    check(`${label}: Escape closes the panel`, !(await page.isVisible('#panel')));
    await context.close();
  }

  // 8. Back-face culling on the building layers (task 6).
  {
    const { context, page } = await openView(browser, url, `#t=${town}`);
    const sides = await page.evaluate(() => window.__town.pickSides());
    check('building layers use FrontSide', sides.length > 0 && sides.every((v) => v === 0), JSON.stringify(sides));
    await context.close();
  }

  // 9. Phone: the bottom card must not cover the selected building (task 7).
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=30&p=50&z=2.5&c=${buildingCentre}`, { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    // The building lowest on the screen that still has its centre on screen: the card will cover that place.
    const cand = await page.evaluate((ids) => {
      let best = null;
      for (const id of ids) {
        const p = window.__town.screenOf(id);
        if (p && p[0] > 40 && p[0] < 350 && p[1] < 780 && (!best || p[1] > best.y)) best = { id, x: p[0], y: p[1] };
      }
      return best;
    }, Object.entries(buildingsFile).filter(([, b]) => b.kind === 'building').map(([k]) => Number(k)));
    if (!cand) check('phone: a building low on the screen exists', false);
    else {
      await page.touchscreen.tap(cand.x, cand.y);
      await page.waitForFunction(() => window.__town.state().selected !== null, null, { timeout: 30000 }).catch(() => {});
      await settle(page); // the view glides above the card
      const r = await page.evaluate((id) => ({ pos: window.__town.screenOf(id), top: document.getElementById('card').getBoundingClientRect().top, sel: window.__town.state().selected }), cand.id);
      check('phone: the tap selected a building', r.sel !== null, `selected=${r.sel}`);
      check('phone: the tapped building was in the card area, and is above the card after it opens', cand.y > r.top - 10 && !!r.pos && r.pos[1] < r.top - 10 && r.pos[1] > 40, `was y=${cand.y.toFixed(0)}, now y=${r.pos?.[1]?.toFixed(0)}, card top=${r.top.toFixed(0)}`);
    }
    await context.close();
  }

  // 10. Detail levels (schema 2): from afar no tile loads; zoomed in the tiles of the view load; zoomed out they unload
  //     and free their geometry; the tile of a linked building loads even from afar.
  {
    const mf = await (await fetch(`${url}towns/${town}/manifest.json`)).json();
    const farZoom = mf.tiles ? (0.7 * mf.tiles.tile_m) / Math.max(...[].concat(mf.size_m)) : 1;
    const farMpp = mf.tiles ? (1.2 * mf.tiles.tile_m) / farZoom / 800 : 0; // metres for one pixel on the 1280 x 800 screen
    if (!mf.tiles || farMpp <= 1.6) console.log(`SKIP detail levels: ${town} ${mf.tiles ? `shows detail even at its lowest zoom (${farMpp.toFixed(2)} m per pixel)` : 'is a single file'}`);
    else {
      const ready = (page) => page.evaluate(() => Object.entries(window.__town.tiles()).filter(([, v]) => v === 'ready').map(([k]) => k));
      const { context, page, errors } = await openView(browser, url, `#t=${town}&b=30&p=50&z=${farZoom}&c=0,0`);
      check('far view: no tile is loaded, the overview shows the town', (await ready(page)).length === 0, JSON.stringify(await ready(page)));
      // a joined scene (brief 117) loads its neighbours after the first view: their geometry is part of the far view
      if (await page.evaluate(() => window.__town.join?.info().others.length > 0 || false) || JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', 'index.json'), 'utf8')).some((t) => t.joins?.includes(town) || (t.id === town && t.joins))) {
        await page.waitForTimeout(3500);
        await settle(page);
      }
      const farGeom = await page.evaluate(() => window.__town.memory().geometries);
      const farTris = await page.evaluate(() => window.__town.sceneTriangles);
      await page.mouse.move(640, 400);
      for (let i = 0; i < 12; i++) await page.mouse.wheel(0, -300); // zoom in on the centre
      await settle(page);
      const zin = await state(page);
      const near = await ready(page);
      check('zoomed in: the tile under the view centre is loaded', near.length >= 1 && near.length <= 12, `zoom ${zin.zoom.toFixed(2)}, ready ${near.join(',')}`);
      check('zoomed in: more triangles than from afar', (await page.evaluate(() => window.__town.sceneTriangles)) > farTris);
      for (let i = 0; i < 12; i++) await page.mouse.wheel(0, 300);
      await settle(page);
      const out = await state(page);
      check('zoomed out again: every tile is unloaded and its geometry freed', (await ready(page)).length === 0 && (await page.evaluate(() => window.__town.memory().geometries)) <= farGeom, `zoom ${out.zoom.toFixed(3)}, ready ${(await ready(page)).join(',')}, geometries ${await page.evaluate(() => window.__town.memory().geometries)} (far ${farGeom})`);
      check('zoomed out again: the triangle count is back', (await page.evaluate(() => window.__town.sceneTriangles)) === farTris);
      check('no console errors across the zoom', errors.length === 0, errors.join(' | '));
      await context.close();
      // a link with a building, from afar: its tile loads and stays, the others do not
      const b = buildingsFile[fid];
      const link = await openView(browser, url, `#t=${town}&b=30&p=50&z=${farZoom}&c=0,0&s=${b.osm}`);
      const only = await ready(link.page);
      check('link from afar: only the tile of the selected building is loaded', only.length === 1 && only[0] === b.tile, `ready ${only.join(',')}, want ${b.tile}`);
      await link.page.evaluate(() => window.__town.select(null));
      await settle(link.page);
      check('selection cleared: that tile unloads', (await ready(link.page)).length === 0);
      await link.context.close();
    }
  }

  // 11. Tile streaming and the overview swap (schema 2), M2 of the review of 2026-12-11. Zoomed in on the centre tile,
  //     so the detail rule loads it on any scene: the checks are about the swap, not about the far-zoom rule.
  const mfAll = await (await fetch(`${url}towns/${town}/manifest.json`)).json();
  if (manifest.files.ortho?.tiles) {
    // brief 105: a loaded tile takes its own photo; ?orthotiles=0 and the switch off keep it away
    const files = manifest.files.ortho.tiles.files;
    const [ti, tj] = manifest.tiles.grid.map((n) => (n - 1) / 2);
    const tile = manifest.tiles.list.filter((t) => files[t.id]).sort((p, q) => Math.hypot(p.i - ti, p.j - tj) - Math.hypot(q.i - ti, q.j - tj))[0];
    const [bx0, bz0, bx1, bz1] = tile.bounds;
    const close = `#t=${town}&b=0&p=60&z=3&c=${(bx0 + bx1) / 2},${(bz0 + bz1) / 2}&l=ortho`;
    const tctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const tp = await tctx.newPage();
    await tp.goto(`${url}${close}`);
    await tp.waitForFunction((id) => window.__town?.tilePhotos?.().some((p) => p.id === id), tile.id, { timeout: 60000 }).catch(() => {});
    const got = (await tp.evaluate(() => window.__town.tilePhotos())).find((p) => p.id === tile.id);
    check('tile photo: a loaded tile takes its own photo at the pixel size of the manifest', got?.width === manifest.tiles.tile_m / manifest.files.ortho.tiles.px_m, JSON.stringify(got));
    if (await tp.isHidden('#layers')) await tp.click('#btn-layers');
    await tp.uncheck('#layers [data-key="ortho"] input');
    await settle(tp);
    check('tile photo: the layer off drops the tile photos', (await tp.evaluate(() => window.__town.tilePhotos())).length === 0);
    await tctx.close();
  }
  if (!mfAll.tiles) console.log(`SKIP tile streaming: ${town} is a single file`);
  else {
    const tileOf = (b) => b.tile;
    // A wide area scene (brief T09) has no building in the middle tile: the test tile is the tile of the chosen building.
    const wideScene = isArea && Math.max(...[].concat(manifest.size_m)) > 12000;
    const centreTile = wideScene ? buildingsFile[fid].tile : mfAll.tiles.list.find((t) => t.bounds[0] <= 0 && t.bounds[2] > 0 && t.bounds[1] <= 0 && t.bounds[3] > 0).id;
    const centreAt = wideScene ? buildingsFile[fid].centroid.map((v) => v.toFixed(1)).join(',') : '0,0';
    const { context, page, errors } = await openView(browser, url, `#t=${town}&b=30&p=50&z=3&c=${centreAt}`);
    await page.evaluate(() => window.__town.settle());
    await page.waitForFunction((id) => window.__town.tiles()[id] === 'ready', centreTile, { timeout: 60000 });
    await settle(page);
    check('streaming: the centre tile is ready', (await page.evaluate(() => window.__town.tiles()))[centreTile] === 'ready');
    check('streaming: the overview of a ready tile is hidden', (await page.evaluate((id) => window.__town.overviewShown(id), centreTile)) === false);
    const layers = await page.evaluate(() => window.__town.pickLayers());
    check('streaming: picking moves to the tile (walls and roofs, no overview volumes of that tile)',
      layers.includes('walls') && !layers.includes(`ov_${centreTile}`) && !layers.includes(`ovl_${centreTile}`), JSON.stringify([...new Set(layers)]));
    // a tile that is not ready keeps its overview
    const others = Object.entries(await page.evaluate(() => window.__town.tiles())).filter(([, v]) => v !== 'ready').map(([k]) => k);
    if (others.length) check('streaming: a tile that is not ready keeps its overview', (await page.evaluate((id) => window.__town.overviewShown(id), others[0])) === true, others[0]);
    check('streaming: no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
    // a link to a building in another tile: that tile loads first, the building is selected, its overview is hidden
    const far = Object.entries(buildingsFile).filter(([, b]) => b.kind === 'building' && b.tile && b.tile !== centreTile && b.osm).sort((a, b) => Math.hypot(...b[1].centroid) - Math.hypot(...a[1].centroid))[0];
    if (!far) console.log('SKIP streaming: no building with an OSM reference outside the centre tile');
    else {
      const rec = far[1];
      const link = await openView(browser, url, `#t=${town}&b=30&p=50&z=1&c=0,0&s=${rec.osm}`);
      await link.page.waitForFunction((id) => window.__town.tiles()[id] === 'ready', tileOf(rec), { timeout: 60000 });
      await settle(link.page);
      const st = await link.page.evaluate(() => window.__town.state());
      check('streaming: a link to a building in another tile selects it after the tile has loaded', st.selected === Number(far[0]), `selected ${st.selected}, want ${far[0]} in tile ${tileOf(rec)}`);
      check('streaming: the overview of that tile is hidden', (await link.page.evaluate((id) => window.__town.overviewShown(id), tileOf(rec))) === false);
      check('streaming: no console errors on the link', link.errors.length === 0, link.errors.join(' | '));
      await link.context.close();
    }
  }

  // 12. A building with parts is one group (brief 28): a click selects all pieces, a second click one piece, a link names the outline.
  {
    const file = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json'), 'utf8'));
    const entries = Object.entries(file.buildings);
    const ISO = 12;
    // a group of three or more pieces with a name, whose tallest piece stands clear of other buildings (a stable click)
    const clear = (g, top) => !entries.some(([k, b]) => !g.fids.includes(Number(k)) && b.centroid && (Math.hypot(b.centroid[0] - top.centroid[0], b.centroid[1] - top.centroid[1]) < ISO
      || (b.height_m > top.height_m && Math.hypot(b.centroid[0] - top.centroid[0], b.centroid[1] - top.centroid[1]) < 30)));
    const cands = Object.entries(file.groups ?? {}).filter(([, g]) => g.fids.length >= 3 && g.name)
      .map(([id, g]) => [id, g, file.buildings[g.top]]).filter(([, g, t]) => t.centroid && clear(g, t))
      .sort((a, b) => Math.hypot(...a[2].centroid) - Math.hypot(...b[2].centroid));
    if (!cands.length) console.log(`SKIP parts: ${town} has no named group of three or more pieces that stands clear`);
    else {
      const [pid, g, top] = cands[0];
      const view = `#t=${town}&b=30&p=50&z=3&c=${top.centroid[0].toFixed(1)},${top.centroid[1].toFixed(1)}`;
      const a = await openView(browser, url, view);
      await a.page.evaluate(() => window.__town.tilesIdle());
      const pos = await a.page.evaluate((f) => window.__town.screenOf(f), g.top);
      check('parts: the tallest piece is on screen', !!pos && pos[0] > 0 && pos[0] < 1280 && pos[1] > 0 && pos[1] < 800, JSON.stringify(pos));
      if (pos) await a.page.mouse.click(pos[0], pos[1]);
      await settle(a.page);
      const s1 = await state(a.page);
      const h1 = await a.page.evaluate(() => window.__town.highlight());
      check('parts: a click selects the group', s1.group === pid, `group ${s1.group}, want ${pid}`);
      check('parts: every piece is highlighted', h1.fids?.length === g.fids.length && h1.faces > 0 && h1.faces === h1.expected, JSON.stringify(h1));
      const card1 = await a.page.innerText('#card');
      check('parts: the card shows the name and the count of parts', card1.includes(g.name) && /\d+ (de )?părți/.test(card1), card1.replace(/\s+/g, ' ').slice(0, 160));
      check('parts: the link holds the outline id', decodeURIComponent(a.page.url()).includes(`s=${pid}`), a.page.url());
      // a second click on a piece of the group selects that piece alone
      if (pos) await a.page.mouse.click(pos[0], pos[1]);
      await settle(a.page);
      const s2 = await state(a.page);
      const h2 = await a.page.evaluate(() => window.__town.highlight());
      check('parts: a second click selects one piece', s2.group === null && s2.selected === g.top && h2.fids?.length === 1 && h2.faces > 0 && h2.faces === h2.expected, JSON.stringify({ s2: s2.group, sel: s2.selected, h2 }));
      const card2 = await a.page.innerText('#card');
      check('parts: the card of a piece still shows the name', card2.includes(g.name) && !/părți/.test(card2), card2.replace(/\s+/g, ' ').slice(0, 160));
      // brief 29: the card of a piece has a way back to the group
      check('parts: the card of a piece has a link back to the group', await a.page.isVisible('#card-back'), card2.replace(/\s+/g, ' ').slice(0, 160));
      await a.page.click('#card-back');
      await settle(a.page);
      const s3 = await state(a.page);
      check('parts: the link in the card selects the group again', s3.group === pid, `group ${s3.group}, want ${pid}`);
      // the main number is the height of the largest piece; "vârf" shows only when the top is higher
      const wantPeak = g.main_height_m !== undefined && g.height_m - g.main_height_m >= 1.5;      // clearly higher: the rounded labels differ
      const peakText = (await a.page.isVisible('#card-peak')) ? await a.page.innerText('#card-peak') : '';
      check('parts: the second height line shows when the top is higher than the main piece', wantPeak ? /^vârf ≈ \d/.test(peakText) : true, `main ${g.main_height_m} top ${g.height_m} peak "${peakText}"`);
      check('parts: no console errors', a.errors.length === 0, a.errors.join(' | '));
      await a.context.close();
      // the link of the outline selects the group; a reload keeps it
      const b = await openView(browser, url, `${view}&s=${pid}`);
      await b.page.evaluate(() => window.__town.tilesIdle());
      const sb = await state(b.page);
      const hb = await b.page.evaluate(() => window.__town.highlight());
      check('parts: a link with the outline id selects the group', sb.group === pid && (await b.page.isVisible('#card')) && hb.fids?.length === g.fids.length && hb.faces === hb.expected, JSON.stringify({ sb: sb.group, hb }));
      await b.page.reload();
      await b.page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
      await settle(b.page);
      check('parts: a reload keeps the group', (await state(b.page)).group === pid && decodeURIComponent(b.page.url()).includes(`s=${pid}`));
      await b.context.close();
    }
  }

  // 13. First-view budget (brief 37): from the load to the first idle, the town data is at most 3 MB compressed (gzip level 6 of each
  //     response body), the shell included. The dev server serves a larger shell than the built one, so the shell counts as 190 KB
  //     there; PROD=1 counts every response. A link with `s=` still selects its building, and its tile counts in the budget.
  //     Applies to every release (a schema 1 release is the file and `buildings.json`).
  {
    const SHELL = 190_000;
    const spent = (tr) => (process.env.PROD ? wireSum(tr.entries) : SHELL + wireSum(tr.entries, (e) => e.path.includes(`/towns/${town}/`)));
    let tr;
    const { context, page, errors } = await openView(browser, url, `#t=${town}`, {}, (p) => { tr = trackTransfer(p); });
    await tr.done();
    // The photo is on at opening, and it starts after the map stands. The budget is for the files asked for before it; the later ones came after the idle wait before, too.
    const before = manifest.files?.ortho ? await page.evaluate(() => { const es = performance.getEntriesByType('resource'); const at = es.find((e) => e.name.includes('/ortho.webp'))?.startTime ?? Infinity; return es.filter((e) => e.startTime < at).map((e) => new URL(e.name).pathname); }) : null;
    if (before) check('first view: the photo starts after the map files', before.some((f) => f.endsWith('/overview.glb') || f.endsWith('/scene.glb')) && !before.some((f) => f.endsWith('/ortho.webp')));
    const used = spent({ entries: before ? tr.entries.filter((e) => !e.path.includes(`/towns/${town}/`) || before.includes(e.path)) : tr.entries });
    // A wide area scene (brief T09) has a larger first view: the cover texture alone is 2.6 to 3.4 MB (measured 4.8 to 6.2 MB gzip, report T09).
    const budget = isArea && Math.max(...[].concat(manifest.size_m)) > 12000 ? 8_000_000
      : Object.keys(buildingsFile).length > 50_000 ? 4_500_000 : FIRST_VIEW_BUDGET; // Yogyakarta (brief 135): 92,760 buildings, 3.95 MB; a lighter overview leaves the far view empty
    check(`first view: at most ${budget / 1e6} MB compressed`, used <= budget, `${(used / 1e6).toFixed(2)} MB`);
    const byFile = tr.entries.filter((e) => e.path.includes(`/towns/${town}/`)).map((e) => `${e.path.split(`/towns/${town}/`)[1]} ${(e.wire / 1e3).toFixed(0)}k`);
    console.log(`     first view files: ${byFile.join(', ')}`);
    check('first view: no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
    const far13 = Object.entries(buildingsFile).filter(([, b]) => b.kind === 'building' && b.tile && b.osm).sort((a, b) => Math.hypot(...b[1].centroid) - Math.hypot(...a[1].centroid))[0];
    if (!far13) console.log('SKIP first view link: no building with an OSM reference and a tile');
    else {
      let tl;
      const link = await openView(browser, url, `#t=${town}&s=${far13[1].osm}`, {}, (p) => { tl = trackTransfer(p); });
      await link.page.waitForFunction((f) => window.__town.state().selected === f, Number(far13[0]), { timeout: 60000 });
      await settle(link.page);
      await tl.done();
      const st = await state(link.page);
      const tiles = await link.page.evaluate(() => window.__town.tiles());
      check('first view link: s= selects a building whose tile is not at home', st.selected === Number(far13[0]) && (!tiles || tiles[far13[1].tile] === 'ready'), `selected ${st.selected}, tile ${far13[1].tile} ${tiles?.[far13[1].tile]}`);
      check('first view link: no console errors', link.errors.length === 0, link.errors.join(' | '));
      await link.context.close();
    }
  }

  // 14. Windows under the source overlay (brief 37): the window pattern is on by default, off while the overlay is on, on again after.
  {
    const { context, page } = await openView(browser, url, `#t=${town}`);
    const fx = () => page.evaluate(() => window.__town.fxWindows());
    check('windows: on by default', (await fx()) === 1);
    await page.click('#btn-overlay');
    check('windows: off under the source overlay', (await fx()) === 0);
    await page.click('#btn-overlay');
    check('windows: on again when the overlay goes off', (await fx()) === 1);
    await context.close();
    const o = await openView(browser, url, `#t=${town}&o=method`);
    check('windows: off when the link opens with the overlay', (await o.page.evaluate(() => window.__town.fxWindows())) === 0);
    await o.context.close();
  }

  // 15. Landing (brief 57): an address without t= lists the towns of index.json, loads no GLB and no scene code, a card opens its
  // town, the menu and the browser back button return to the index.
  {
    const index = (await (await fetch(`${url}towns/index.json`)).json()).filter((t) => !t.draft);      // the landing lists no draft scene
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await context.newPage();
    const errors = [];
    page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
    page.on('pageerror', (e) => errors.push(String(e)));
    const tl = trackTransfer(page);
    await page.goto(url);
    await page.waitForSelector('#landing .atlas a[data-town]');
    await page.waitForLoadState('networkidle');
    await tl.done();
    const ids = await page.$$eval('#landing .atlas a[data-town]', (as) => as.map((a) => a.dataset.town));
    const parts = await page.$$eval('#landing .atlas a[data-parts]', (as) => as.flatMap((a) => a.dataset.parts.split(' ')).filter((x) => !x.startsWith('m:')));
    check('landing has each town of index.json once, as a card or as a part of one', [...ids, ...parts].sort().join() === index.map((t) => t.id).sort().join(), ids.join());
    check('landing has no "Scenă de probă"', !(await page.textContent('#landing')).includes('probă') && !index.some((t) => t.id.startsWith('fixture')));
    const names = await page.$$eval('#landing .atlas a[data-town] b', (ns) => ns.map((n) => n.textContent));
    check('landing cards show the town names', names.length === ids.length && names.every((n, k) => n && index.find((t) => t.id === ids[k]).name.startsWith(n)), names.join());
    check('landing: the monuments stand among the towns', await page.$$eval('#landing .atlas a.card', (as) => as.filter((a) => a.dataset.project).length > 1 && as.findIndex((a) => a.dataset.project) < as.length / 2 && as.filter((a) => a.dataset.project).every((a) => a.href.includes('scene/#'))));
    for (const w of [600, 1024, 1440, 1920, 1280]) {
      await page.setViewportSize({ width: w, height: 800 });
      await page.waitForTimeout(150);
      const holes = await page.evaluate(() => { const x = document.querySelector('.atlas'), g = 3, sum = [...x.children].reduce((k, c) => k + (c.offsetWidth + g) * (c.offsetHeight + g), 0); return 1 - sum / ((x.clientWidth + g) * (x.clientHeight + g)); });
      check(`landing: no gap between the cards at ${w} px`, Math.abs(holes) < 0.01, holes.toFixed(3));
    }
    check('landing requests no .glb', !tl.entries.some((e) => /\.glb(\?|$)/.test(e.url)), tl.entries.filter((e) => /\.glb/.test(e.url)).map((e) => e.path).join());
    check('landing loads no scene code (main chunk)', !tl.entries.some((e) => /\/(main-[^/]*\.js|src\/main\.ts)/.test(e.path)), tl.entries.map((e) => e.path).join(' '));
    const far = ids.at(-1);
    check('landing: a card far below the screen loads nothing yet', ids.length < 13 || !tl.entries.some((e) => e.path.includes(`/${far}/`)), far);
    await page.locator(`#landing .atlas a[data-town="${far}"]`).scrollIntoViewIfNeeded();
    await page.waitForFunction((id) => document.querySelector(`#landing .atlas a[data-town="${id}"] img`)?.src !== '', far, { timeout: 5000 }).catch(() => {});
    check('landing: a card near the screen loads its picture', await page.$eval(`#landing .atlas a[data-town="${far}"]`, (a) => { const i = a.querySelector('img'); return !i || /(atlas\/[\w-]+\.avif|thumb\.webp)$/.test(i.src); }), far);
    check('landing: no console errors', errors.length === 0, errors.join(' | '));
    console.log(`landing transfer: ${tl.entries.length} requests, ${wireSum(tl.entries)} bytes gzip, ${tl.entries.reduce((a, e) => a + e.raw, 0)} bytes raw`);
    const first = ids[0];
    // the country map: every place has a pin (its own, or in the list of a shared one); the colour comes on hover
    const pins = await page.$$eval('.country .pin', (ps) => ps.flatMap((p) => (p.dataset.pins ?? p.dataset.pin).split(' ')));
    const abroad = ['yogyakarta']; // a card, no pin: the map shows Romania
    check('country map: each place has one pin', ids.filter((id) => !abroad.includes(id)).every((id) => pins.filter((p) => p === id).length === 1), ids.filter((id) => !pins.includes(id)).join());
    const cardsNow = () => page.$$eval('#landing .atlas .card:not([hidden])', (as) => as.map((a) => a.dataset.town ?? a.dataset.project));
    const allCards = (await cardsNow()).length;
    await page.fill('#landing .find', 'brasov');
    check('place filter: a name without diacritics leaves its card, and other pins go dim', (await cardsNow()).includes('brasov') && (await cardsNow()).length < allCards && (await page.locator('.country .pin.dim').count()) > 0, (await cardsNow()).join());
    await page.focus('#landing .find');
    await page.keyboard.press('Escape');
    check('place filter: Escape brings all cards back', (await cardsNow()).length === allCards && (await page.locator('.country .pin.dim').count()) === 0);
    check('country map: the pins stand inside the map', await page.evaluate(() => { const c = document.querySelector('.country').getBoundingClientRect(); return [...document.querySelectorAll('.pin')].every((p) => { const r = p.getBoundingClientRect(); return r.left >= c.left - 1 && r.right <= c.right + 1 && r.top >= c.top - 1 && r.bottom <= c.bottom + 1; }); }));
    check('landing: no colour picture before a hover', !tl.entries.some((e) => /-c\.avif/.test(e.path)), tl.entries.filter((e) => /-c\.avif/.test(e.path)).map((e) => e.path).join());
    await page.evaluate(() => scrollTo(0, 0));
    await page.hover('.country .pin >> nth=0');
    check('country map: a hover brings the colour', await page.waitForSelector('.country .pin .col.in', { timeout: 5000 }).then(() => true, () => false));
    const group = await page.$('.country .pin[data-pins]');
    if (group) {
      const want = (await group.getAttribute('data-pins')).split(' ');
      await group.click();
      const shown = await page.$$eval('.pin-list a', (as) => as.map((a) => a.dataset.pin));
      check('country map: a shared pin opens the list of its places', shown.join() === want.join() && (await page.isVisible('.pin-list')), shown.join());
      await page.keyboard.press('Escape');
      check('country map: Escape closes the list', !(await page.isVisible('.pin-list')));
    }
    check('landing card links to #t=<id>', (await page.getAttribute(`#landing .atlas a[data-town="${first}"]`, 'href')).startsWith(`#t=${first}`));
    // a card opens its town
    await page.click(`#landing .atlas a[data-town="${first}"]`);
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    check('a card opens its town', (await state(page)).town === first && !(await page.isVisible('#landing')));
    // the menu returns to the index; back returns to the town; forward to the index
    await page.click('#town-btn');
    await page.keyboard.press('Escape');
    await page.goBack();      // the picker holds the same cards, so it has no entry for the index
    await page.waitForSelector('#landing .atlas a[data-town]');
    check('browser back returns to the index', (await page.isVisible('#landing')) && !page.url().includes('t='), page.url());
    await page.goForward();
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    check('browser forward returns to the town', (await state(page)).town === first && !(await page.isVisible('#landing')));
    await page.goBack();
    await page.waitForSelector('#landing .atlas a[data-town]');
    check('browser back returns to the index again', await page.isVisible('#landing'));
    // phone: one column, tap targets of at least 44 px
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForFunction(() => document.querySelector('.atlas').hasAttribute('data-one'), null, { timeout: 5000 }).catch(() => {});      // the cards follow the window after a frame
    const boxes = await page.$$eval('#landing .atlas a[data-town]', (as) => as.map((a) => { const r = a.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width), Math.round(r.height)]; }));
    check('phone: cards in one column, at least 44 px high', boxes.every((b) => b[0] === boxes[0][0]) && boxes.every((b) => b[2] >= 44), JSON.stringify(boxes[0]));
    check('phone: no sideways scroll', await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await context.close();
    // a shared link with camera values opens the town as before
    const link = await openView(browser, url, `#t=${town}&b=100&p=30&z=3&c=20,20`);
    const ls = await state(link.page);
    check('shared link opens the town with its camera', ls.town === town && near(ls.bearing, 100, 0.1) && near(ls.zoom, 3, 0.01), JSON.stringify(ls));
    await link.context.close();
  }
  // 16. Aerial switches (brief 58): the roof switch recolours the roofs, the link keeps it, the overlay "sursa culorii" and the other switches follow the data.
  {
    const withPalette = Object.entries(buildingsFile).filter(([, b]) => b.roof_colour && b.roof_palette && b.roof_colour !== b.roof_palette && b.centroid);
    if (!withPalette.length) {
      const o = await openView(browser, url, `#t=${town}`);
      check('aerial: a town without aerial data has no display menu button', await o.page.$eval('#btn-display', (e) => e.hidden));
      await o.context.close();
    } else {
      const [afid, ab] = withPalette.sort((x, y) => Math.hypot(...x[1].centroid) - Math.hypot(...y[1].centroid))[0];
      const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 3 - 1), 16));
      const has = (list, hex) => list.some((c) => rgb(c).every((v, i) => Math.abs(v - rgb(hex)[i]) <= 3));
      const colours = (page) => page.evaluate((f) => window.__town.vertexColours(f), Number(afid));
      const at = `&b=30&p=50&z=2.5&c=${ab.centroid.join(',')}`; // look at the building, so that its tile is loaded (a home view can show the overview only)
      const { context, page, errors } = await openView(browser, url, `#t=${town}${at}`);
      await page.evaluate(() => window.__town.tilesIdle());
      check('aerial: the display menu button shows', !(await page.$eval('#btn-display', (e) => e.hidden)));
      check('aerial: roofs start with the photo colour', has(await colours(page), ab.roof_colour) && !has(await colours(page), ab.roof_palette));
      await page.click('#btn-display');
      await page.uncheck('#display [data-key="roof"] input');
      await settle(page);
      const c1 = await colours(page);
      check('aerial: roof switch off gives the palette colour', has(c1, ab.roof_palette) && (!has(c1, ab.roof_colour) || has([ab.roof_palette], ab.roof_colour) /* two greys that read the same */), `${c1.join(',')} want ${ab.roof_palette} not ${ab.roof_colour}`);
      check('aerial: the link carries x=roof', (await page.evaluate(() => location.hash)).includes('x=roof'));
      await page.check('#display [data-key="roof"] input');
      await settle(page);
      check('aerial: roof switch on again gives the photo colour', has(await colours(page), ab.roof_colour) && !(await page.evaluate(() => location.hash)).includes('x='));
      await page.check('#display [data-key="source"] input');
      await settle(page);
      check('aerial: the colour-source overlay paints by source and is in the link', (await colours(page)).length === 1 && (await page.evaluate(() => location.hash)).includes('o=colour') && !(await page.$eval('#legend', (e) => e.hidden)));
      await page.uncheck('#display [data-key="source"] input');
      await context.close();
      const r = await openView(browser, url, `#t=${town}${at}&x=roof,trees,green`);
      await r.page.evaluate(() => window.__town.tilesIdle());
      check('aerial: a link with x=roof opens with the palette colour', has(await colours(r.page), ab.roof_palette) && (await r.page.evaluate(() => window.__town.state().off)).includes('roof'));
      await r.page.reload();
      await r.page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
      await settle(r.page);
      await r.page.evaluate(() => window.__town.tilesIdle());
      const tg = manifest.stats?.aerial?.trees_green; // the viewer keeps only the switches that the data has (roof is there: this block needs it)
      const want = 1 + (tg?.trees_kept ? 1 : 0) + (tg?.tint_png_bytes ? 1 : 0);
      check('aerial: a reload keeps the switches', has(await colours(r.page), ab.roof_palette) && (await r.page.evaluate(() => window.__town.state().off)).length === want, `want ${want} switches off`);
      check('aerial: no console errors', errors.length === 0 && r.errors.length === 0, [...errors, ...r.errors].join(' | '));
      await r.context.close();
    }
  }

  // 17. Area scene, routes (brief T04): lines, picking and stepping, the card, layers, winter, labels, links.
  // The checks start from a hiking line with one route; a scene with only cycle lines and lifts (Mamaia) skips them.
  const routesFile = manifest.files?.routes ? JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'routes.json'), 'utf8')) : null;
  const hasHiking = routesFile && Object.values(routesFile.lines).some((l) => l.kind === 'hiking' && l.routes.length === 1 && l.len_m > 100);
  if (routesFile && !hasHiking) console.log(`SKIP route checks: ${town} has no hiking line with one route (the checks start from one)`);
  if (hasHiking) {
    const routes = routesFile;
    const places = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'places.json'), 'utf8')).places;
    const lineList = Object.entries(routes.lines).map(([id, l]) => ({ id: Number(id), ...l }));
    const single = lineList.find((l) => l.kind === 'hiking' && l.routes.length === 1 && l.len_m > 100);
    const shared = lineList.find((l) => l.kind === 'hiking' && l.routes.length >= 2 && l.len_m > 100);
    const lift = lineList.find((l) => l.kind === 'lift');
    const mid = (l) => { const i = Math.floor(l.xyz.length / 6) * 3; return [l.xyz[i], l.xyz[i + 2]]; };
    const zoom = isArea && Math.max(...[].concat(manifest.size_m)) > 1000 ? 0.9 : 1.4;
    const viewAt = (l, extra = '') => `#t=${town}&b=${manifest.home_camera.bearing}&p=55&z=${zoom}&c=${mid(l).map((v) => v.toFixed(1)).join(',')}${extra}`;
    const hash = (page) => page.evaluate(() => location.hash);
    const tr = (page, fn, arg) => page.evaluate(([f, a]) => window.__town.trails[f](a), [fn, arg]);
    const view = await openView(browser, url, viewAt(single));
    const { page, errors } = view;
    check('trails: the route layers are loaded', (await tr(page, 'layers')).hiking === true);
    const names = (await tr(page, 'batches')).map((b) => b.name);
    check('trails: one batch for each layer, not one object for each line', names.includes('hiking') && names.includes('hiking_casing') && (names.includes('piste') || !(manifest.stats?.routes?.line_km_by_kind?.piste > 0)) && names.includes('lift') && names.length < 12, names.join());
    check('trails: the layer button shows', !(await page.$eval('#btn-layers', (e) => e.hidden)));
    // picking
    let pos = await tr(page, 'screenOfLine', single.id);
    check('trails: a line is on screen', !!pos, JSON.stringify(pos));
    await page.mouse.click(pos[0], pos[1]);
    await settle(page);
    check('trails: a click selects the route of the line', (await tr(page, 'route')) === single.routes[0], `${await tr(page, 'route')} want ${single.routes[0]}`);
    check('trails: the route card shows', await page.isVisible('#route-card') && !(await page.isVisible('#card')));
    const r0 = routes.routes[single.routes[0]];
    check('trails: the card shows the name, the symbol, the length and the OSM link', (await page.textContent('#route-title')).length > 0 && (r0.name ? (await page.textContent('#route-title')) === r0.name : true)
      && (await page.$('#route-mark svg')) !== null && /Lungime/.test(await page.textContent('#route-rows')) && /Punctul cel mai înalt/.test(await page.textContent('#route-rows'))
      && (await page.getAttribute('#route-osm', 'href')) === `https://www.openstreetmap.org/${single.routes[0]}`, await page.textContent('#route-rows'));
    check('trails: the link holds the route', (await hash(page)).includes(`s=${single.routes[0]}`), await hash(page));
    // elevation profile (brief T05 item 4): only for a route with a chain; the hover marks the point on the route
    const hasChain = Array.isArray(r0.chain) && r0.chain.length > 0;
    check('trails: the profile shows for a route with a chain and not without', (await page.isVisible('#route-profile')) === hasChain, `chain ${hasChain}`);
    if (hasChain) {
      const svg = await page.locator('#route-profile-svg').boundingBox();
      await page.mouse.move(svg.x + svg.width * 0.6, svg.y + svg.height / 2);
      await settle(page);
      check('trails: a hover on the profile marks a point on the route', (await page.getAttribute('#route-profile-dot', 'visibility')) === 'visible' && (await tr(page, 'batches')).find((b) => b.name === 'route_probe')?.visible === true);
      await page.mouse.move(5, 5);
      await settle(page);
      check('trails: the mark goes away when the pointer leaves the profile', (await page.getAttribute('#route-profile-dot', 'visibility')) === 'hidden');
    }
    check('trails: the routes in the view include the selected line', (await tr(page, 'onScreen')).includes(single.routes[0]), (await tr(page, 'onScreen')).join());
    // stepping on a shared line
    if (shared) {
      await page.evaluate(() => window.__town.state()); // keep the page alive
      const v2 = await openView(browser, url, viewAt(shared));
      const sp = await tr(v2.page, 'screenOfLine', shared.id);
      await v2.page.mouse.click(sp[0], sp[1]);
      await settle(v2.page);
      const first = await tr(v2.page, 'route');
      const sp2 = await tr(v2.page, 'screenOfLine', shared.id); // the first click may have framed the route
      await v2.page.mouse.click(sp2[0], sp2[1]);
      await settle(v2.page);
      const second = await tr(v2.page, 'route');
      check('trails: the first click takes the first route of a shared line, the second steps to the next', first === shared.routes[0] && second === shared.routes[1], `${first} ${second} want ${shared.routes.slice(0, 2)}`);
      await v2.context.close();
    }
    // layer switch
    await page.click('#btn-layers');
    await page.uncheck('#layers [data-layer="hiking"] input');
    await settle(page);
    const b1 = await tr(page, 'batches');
    check('trails: the layer switch hides the hiking lines and clears their selection', b1.filter((b) => b.name.startsWith('hiking')).every((b) => !b.visible) && b1.find((b) => b.name === 'lift')?.visible !== false && (await tr(page, 'route')) === null);
    check('trails: the link lists the layer that is off', (await hash(page)).includes('l=hiking'), await hash(page));
    if (!(await page.isHidden('#layers'))) await page.click('#btn-layers'); // the menu has grown with the sliders and may cover the line: close it first
    pos = await tr(page, 'screenOfLine', single.id); // the first click may have framed the route: the view moved
    await page.mouse.click(pos[0], pos[1]);
    await settle(page);
    check('trails: a hidden line cannot be picked', (await tr(page, 'route')) === null);
    if (await page.isHidden('#layers')) await page.click('#btn-layers'); // a click on the map closes the menu (the click may land on the menu itself, which has grown with the sliders)
    await page.check('#layers [data-layer="hiking"] input');
    await page.check('#layers [data-key="winter"] input');
    await settle(page);
    check('trails: the winter switch sets w=1 and the winter class', (await hash(page)).includes('w=1') && (await page.evaluate(() => document.documentElement.classList.contains('winter'))) && (await tr(page, 'winter')) === true);
    // far view (brief T07): the land cover texture on the overview, the layer "Curbe de nivel" and its link token
    check('far view: the overview terrain carries the land cover texture', !manifest.stats?.overview_cover || (await page.evaluate(() => window.__town.look())).cover === true);
    check('far view: the menu has "Curbe de nivel", off by default', !(await page.$eval('#layers [data-key="contours"]', (e) => e.hidden)) && !(await page.isChecked('#layers [data-key="contours"] input')) && (await page.evaluate(() => window.__town.look())).contours === 0);
    check('far view: the sliders are hidden while their layers are off, and the relief is on at 100 %', (await page.$eval('#layers [data-fx="contours"]', (e) => e.hidden)) && !(await page.$eval('#layers [data-fx="relief"]', (e) => e.hidden)) && (await page.isChecked('#layers [data-key="relief"] input')) && Math.abs((await page.evaluate(() => window.__town.look())).hill - 0.18) < 1e-6);
    await page.check('#layers [data-key="contours"] input');
    await settle(page);
    check('far view: the switch turns the contour lines on and writes the token contours to l=', (await page.evaluate(() => window.__town.look())).contours === 1 && /l=[^&]*contours/.test(await hash(page)), await hash(page));
    await page.uncheck('#layers [data-key="contours"] input');
    await settle(page);
    check('far view: the switch turns them off again and the token goes', (await page.evaluate(() => window.__town.look())).contours === 0 && !(await hash(page)).includes('contours'), await hash(page));
    await page.check('#layers [data-key="contours"] input');
    await settle(page);
    // sliders (brief T07 part E): the slider moves the uniform and the link carries the value; the keyboard works; the sliders have a label
    await page.fill('#layers [data-fx="contours"] input', '60');
    await page.fill('#layers [data-fx="relief"] input', '150');
    await settle(page);
    const lk = await page.evaluate(() => window.__town.look());
    check('far view: the contour slider moves the uniform (60 % -> 0.6)', Math.abs(lk.contours - 0.6) < 1e-6 && !(await page.$eval('#layers [data-fx="contours"]', (e) => e.hidden)), JSON.stringify(lk));
    check('far view: the relief slider moves the hill shading (150 % -> 1.5 times)', Math.abs(lk.hill - 0.27) < 1e-6, JSON.stringify(lk));
    check('far view: the link carries the values: contours:60 and relief:150', /l=[^&]*contours:60/.test(await hash(page)) && /l=[^&]*relief:150/.test(await hash(page)), await hash(page));
    await page.focus('#layers [data-fx="contours"] input');
    await page.keyboard.press('ArrowRight');
    await settle(page);
    check('far view: the keyboard moves the slider by one step (65 %)', Math.abs((await page.evaluate(() => window.__town.look())).contours - 0.65) < 1e-6 && /contours:65/.test(await hash(page)), await hash(page));
    check('far view: each slider has an accessible label', (await page.$$eval('#layers .fx input[type="range"]', (els) => els.every((e) => (e.getAttribute('aria-label') ?? '').length > 3))) === true);
    await page.uncheck('#layers [data-key="relief"] input');
    await settle(page);
    check('far view: the relief switch off removes the hill shading and the link says relief:0', (await page.evaluate(() => window.__town.look())).hill === 0 && /relief:0/.test(await hash(page)), await hash(page));
    await page.check('#layers [data-key="relief"] input');
    await page.fill('#layers [data-fx="relief"] input', '100');
    await page.fill('#layers [data-fx="contours"] input', '60');
    await settle(page);
    check('far view: relief back at 100 % leaves no token', !(await hash(page)).includes('relief'), await hash(page));
    if (manifest.files?.ortho) {
      await page.check('#layers [data-key="ortho"] input');
      await page.waitForFunction(() => window.__town.look().orthoLoaded && window.__town.look().ortho > 0, null, { timeout: 60000 });
      await page.fill('#layers [data-fx="ortho"] input', '60');
      await page.fill('#layers [data-fx="orthosat"] input', '100');
      await settle(page);
      check('far view: the saturation slider shows with the photo, at 100 %, and the link has no token', (await page.isVisible('#layers [data-fx="orthosat"]')) && (await page.evaluate(() => window.__town.look().orthoBw)) === 0 && !(await hash(page)).includes('orthosat'), await hash(page));
      for (const [v, bw] of [[50, 0.5], [0, 1], [100, 0]]) {
        await page.fill('#layers [data-fx="orthosat"] input', String(v));
        await settle(page);
        const lv = await page.evaluate(() => window.__town.look());
        check(`far view: saturation ${v} % sets the grey mix to ${bw}, the link and the output follow`, near(lv.orthoBw, bw, 1e-6) && near(lv.ortho, 0.6, 1e-6) && (v === 100 ? !(await hash(page)).includes('orthosat') : (await hash(page)).includes(`orthosat:${v}`)) && (await page.textContent('#layers [data-fx="orthosat"] output')) === `${v}%`, JSON.stringify(lv) + (await hash(page)));
      }
      await page.fill('#layers [data-fx="orthosat"] input', '0');
      await settle(page);
      {
        const lo = await page.evaluate(() => window.__town.look());
        check('far view: the photo slider mixes the photo (60 %) and saturation 0 sets the grey tones', Math.abs(lo.ortho - 0.6) < 1e-6 && lo.orthoBw === 1 && /ortho:60,orthosat:0/.test(await hash(page)), JSON.stringify(lo) + (await hash(page)));
        // a reload restores the value; an old link with orthobw opens grey
        const here = new URL(page.url());
        for (const [label, frag] of [['reload', here.hash], ['old orthobw link', '#t=' + new URLSearchParams(here.hash.slice(1)).get('t') + '&l=ortho:60,orthobw']]) {
          const rc = await browser.newContext({ viewport: { width: 1280, height: 800 } });
          const rp = await rc.newPage();
          await rp.goto(here.origin + here.pathname + here.search + frag);
          await rp.waitForFunction(() => window.__town?.look?.().ortho > 0, null, { timeout: 60000 });
          await settle(rp);
          if (await rp.isHidden('#layers')) await rp.click('#btn-layers');
          check(`far view: ${label}: the photo opens at saturation 0 (grey), the slider shows 0`, (await rp.evaluate(() => window.__town.look().orthoBw)) === 1 && (await rp.inputValue('#layers [data-fx="orthosat"] input')) === '0', await hash(rp));
          if (label === 'old orthobw link') check('far view: the old link is rewritten with orthosat:0', /orthosat:0/.test(await hash(rp)) && !/orthobw/.test(await hash(rp)), await hash(rp));
          await rc.close();
        }
      }
      // brief 103 is parked: no roof takes the photo and the switch is hidden, unless the address has ?orthoroof=1
      check('far view: roofs keep their colour and the roof switch is hidden (parked)', (await page.evaluate(() => window.__town.look())).orthoRoof === 0 && (await page.isHidden('#layers [data-fx="orthoroof"]')) && !(await hash(page)).includes('orthoroof'), await hash(page));
      {
        const rctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
        const rp = await rctx.newPage();
        const trial = new URL(page.url());
        trial.searchParams.set('orthoroof', '1');
        await rp.goto(trial.href);
        await rp.waitForFunction(() => window.__town?.look?.().ortho > 0, null, { timeout: 60000 });
        if (await rp.isHidden('#layers')) await rp.click('#btn-layers');
        check('far view: with ?orthoroof=1 the roofs take the photo and the switch shows', (await rp.evaluate(() => window.__town.look())).orthoRoof === 1 && (await rp.isVisible('#layers [data-fx="orthoroof"]')), await hash(rp));
        await rp.uncheck('#layers [data-fx="orthoroof"] input');
        await settle(rp);
        check('far view: with ?orthoroof=1 the switch off sets the uniform to 0 and the link says orthoroof:0', (await rp.evaluate(() => window.__town.look())).orthoRoof === 0 && /orthoroof:0/.test(await hash(rp)), await hash(rp));
        await rctx.close();
      }
      await page.uncheck('#layers [data-key="ortho"] input');
      await settle(page);
      check('far view: the photo switch off: no mix, no token', (await page.evaluate(() => window.__town.look())).ortho === 0 && !(await hash(page)).includes('ortho'), await hash(page));
    }
    if (!(await page.isHidden('#layers'))) await page.click('#btn-layers');
    pos = await tr(page, 'screenOfLine', single.id);
    await page.mouse.click(pos[0], pos[1]);
    await settle(page);
    // the link restores the selection, the layers and the winter look
    const href = page.url();
    const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const p2 = await ctx2.newPage();
    await p2.goto(href.replace(/&l=[^&]*/, '') + (lift ? '&l=lift,contours:60,relief:150' : '&l=contours:60,relief:150'));
    await p2.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    await settle(p2);
    check('far view: the link restores the contour lines', Math.abs((await p2.evaluate(() => window.__town.look())).contours - 0.6) < 1e-6 && Math.abs((await p2.evaluate(() => window.__town.look())).hill - 0.27) < 1e-6);
    check('trails: the link restores the selection, the layers and the winter look', (await tr(p2, 'route')) === single.routes[0] && (await tr(p2, 'winter')) === true && (!lift || (await tr(p2, 'layers')).lift === false), `${await tr(p2, 'route')} ${await tr(p2, 'winter')}`);
    check('trails: the restored card shows', await p2.isVisible('#route-card'));
    await p2.reload();
    await p2.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    await settle(p2);
    check('trails: a reload keeps them', (await tr(p2, 'route')) === single.routes[0] && (await tr(p2, 'winter')) === true);
    await ctx2.close();
    // labels
    const peak = places.find((p) => p.kind === 'peak' && p.ele_m) ?? places[0];
    if (peak) {
      const lv = await openView(browser, url, `#t=${town}&b=${manifest.home_camera.bearing}&p=45&z=${zoom}&c=${peak.xyz[0]},${peak.xyz[2]}`);
      const shown = await tr(lv.page, 'labels');
      check('trails: the label of a peak shows near it, at most 24 labels', shown.includes(peak.osm) && shown.length <= 24, `${shown.length} labels`);
      const txt = await lv.page.$$eval('.place-peak', (els) => els.filter((e) => !e.hidden).map((e) => e.textContent));
      check('trails: a peak label carries the elevation', !peak.ele_m || txt.some((t) => t.includes(`${peak.ele_m} m`)), txt.join('|'));
      check('trails: a piste layer click does not break the view', lv.errors.length === 0, lv.errors.join(' | '));
      await lv.context.close();
    }
    // a building click still works and clears a route
    check('trails: no console errors', errors.length === 0, errors.join(' | '));
    await view.context.close();
  }

  // 18. Area scene, own tracks (brief T06): a private release only. A public release has no layer "Urmele mele".
  if (manifest.files?.routes) {
    const hash = (page) => page.evaluate(() => location.hash);
    const tk = (page, fn) => page.evaluate((f) => window.__town.tracks[f](), fn);
    const v = await openView(browser, url, `#t=${town}&b=${manifest.home_camera.bearing}&p=40&z=0.22&c=0,0`);
    if (!manifest.files.tracks) {
      check('tracks: a release without tracks has no layer, no row and no hook', (await v.page.evaluate(() => window.__town.tracks)) === null && (await v.page.$eval('#layers [data-key="tracks"]', (e) => e.hidden)));
    } else {
      const file = await (await v.page.request.get(`${url}towns/${town}/${manifest.files.tracks.path}`)).json();
      check('tracks: the manifest marks the file private', manifest.files.tracks.private === true && manifest.private === true);
      check('tracks: the file holds only kind, year and the line of each piece', file.private === true && file.tracks.length > 0 && file.tracks.every((t) => Object.keys(t).sort().join() === 'kind,xyz,year'), Object.keys(file).join());
      check('tracks: the layer is off by default and has no draw call', (await tk(v.page, 'on')) === false);
      check('tracks: the row shows in the menu', !(await v.page.$eval('#layers [data-key="tracks"]', (e) => e.hidden)));
      await v.page.click('#btn-layers');
      await v.page.check('#layers [data-key="tracks"] input');
      await settle(v.page);
      check('tracks: the switch turns the layer on and sets k=1; all tracks are one batch (one draw call)', (await tk(v.page, 'on')) === true && (await hash(v.page)).includes('k=1') && (await tk(v.page, 'objects')) === 1, `${await tk(v.page, 'objects')} objects, ${await hash(v.page)}`);
      const segs = await tk(v.page, 'segments');
      const kinds = new Set(file.tracks.map((t) => t.kind));
      check('tracks: a kind filter shows when the file has more than one kind', (await tk(v.page, 'kindRows')) === (kinds.size > 1 ? kinds.size : 0) || kinds.size === 1, `${await tk(v.page, 'kindRows')} rows, ${kinds.size} kinds`);
      if (kinds.size > 1) {
        await v.page.click('#track-kinds label:first-child input'); // the first kind off
        await settle(v.page);
        const segs2 = await tk(v.page, 'segments');
        check('tracks: a kind off takes its segments out of the batch', segs2 < segs && segs2 > 0 && (await tk(v.page, 'kinds')).length === kinds.size - 1, `${segs} -> ${segs2}`);
      }
      const w = await openView(browser, url, `#t=${town}&b=${manifest.home_camera.bearing}&p=40&z=0.22&c=0,0&k=1&w=1`);
      check('tracks: a link with k=1 restores the layer, with the winter look', (await tk(w.page, 'on')) === true && (await w.page.evaluate(() => window.__town.trails.winter())) === true && (await hash(w.page)).includes('k=1'), await hash(w.page));
      check('tracks: no console errors', v.errors.length === 0 && w.errors.length === 0, [...v.errors, ...w.errors].join(' | '));
      await w.context.close();
    }
    await v.context.close();
  }

  // 15. Brief 68: a linked building is visible, the card has its own Share, a failed tile loads again (Brasov only).
  if (town !== 'brasov') console.log(`SKIP brief 68 checks: they use Brasov links and tile 2_2 (TOWN=${town})`);
  else {
    /** The free map area, from the DOM (the same rule as the viewer), and the roof point of the selection. */
    const reach = (page) => page.evaluate(() => {
      const r = (id) => document.getElementById(id).getBoundingClientRect();
      const card = r('card');
      const phone = innerWidth <= 600;
      const f = { left: phone ? 0 : card.right + 8, right: r('controls').left - 8, top: r('town-btn').bottom + 4, bottom: phone ? card.top : r('credit-line').top };
      const pos = window.__town.screenOf(window.__town.state().selected);
      const sh = document.getElementById('card-share').getBoundingClientRect();
      const hit = document.elementFromPoint(sh.left + sh.width / 2, sh.top + sh.height / 2);
      return { f, pos, inside: !!pos && pos[0] >= f.left && pos[0] <= f.right && pos[1] >= f.top && pos[1] <= f.bottom, shareHit: hit?.id === 'card-share' };
    });
    for (const [name, width, height, ref] of [['1000x750', 1000, 750, 'way/272864769'], ['390x844', 390, 844, 'way/272883913'], ['844x390', 844, 390, 'way/272864769']]) {
      const { context, page, errors } = await openView(browser, url, `#t=brasov&s=${ref}`, { viewport: { width, height } });
      const r = await reach(page);
      check(`reach ${name}: the roof is inside the free map area`, r.inside, JSON.stringify(r));
      check(`reach ${name}: the Share button of the card is hit-testable`, r.shareHit);
      check(`reach ${name}: no "Arată clădirea" action while the roof is in view`, await page.$eval('#card-locate', (e) => e.hidden));
      await page.click('#card-share');
      await page.waitForSelector('#toast:not([hidden])', { timeout: 5000 }).catch(() => {});
      check(`reach ${name}: the card Share copies the link`, /copiat/.test((await page.textContent('#toast')) ?? ''), await page.textContent('#toast'));
      check(`reach ${name}: no console errors`, errors.length === 0, errors.join(' | '));
      await context.close();
    }
    {
      // A link with a camera keeps it. The card then offers to show the building.
      const { context, page } = await openView(browser, url, '#t=brasov&b=30&p=45&z=1&c=0,0&s=way/272864769', { viewport: { width: 1000, height: 750 } });
      const st = await state(page);
      check('reach: a link with a camera keeps the camera', near(st.cx, 0, 0.06) && near(st.cz, 0, 0.06) && near(st.zoom, 1, 0.002), JSON.stringify(st));
      const r = await reach(page);
      check('reach: the roof is outside the free area for that link', !r.inside, JSON.stringify(r.pos));
      check('reach: the card offers "Arată clădirea"', await page.isVisible('#card-locate'));
      await page.click('#card-locate');
      await settle(page);
      const r2 = await reach(page);
      check('reach: "Arată clădirea" brings the roof into the free area and hides itself', r2.inside && (await page.$eval('#card-locate', (e) => e.hidden)), JSON.stringify(r2.pos));
      await context.close();
    }

    // Tile retry. Tile 2_2 is the centre tile of the home view.
    const tileState = (page) => page.evaluate(() => window.__town.tiles()['2_2']);
    {
      let calls = 0;
      const { context, page } = await openView(browser, url, '#t=brasov', {}, (p) => p.route('**/tiles/2_2.glb*', (route) => (++calls === 1 ? route.abort() : route.continue())));
      await page.waitForFunction(() => window.__town.tiles()['2_2'] === 'ready', null, { timeout: 60000 });
      check('retry: the first request fails, the second succeeds, the tile is ready without user action', calls === 2 && (await tileState(page)) === 'ready' && (await page.evaluate(() => window.__town.overviewShown('2_2'))) === false, `requests ${calls}`);
      await context.close();
    }
    {
      let calls = 0;
      let failing = true;
      const { context, page, errors } = await openView(browser, url, '#t=brasov', {}, (p) => p.route('**/tiles/2_2.glb*', (route) => (failing ? (calls++, route.abort()) : route.continue())));
      await page.waitForFunction(() => window.__town.tiles()['2_2'] === 'failed', null, { timeout: 60000 });
      check('retry: every request fails: four attempts, then the tile is failed', calls === 4 && (await tileState(page)) === 'failed', `requests ${calls}`);
      check('retry: the overview stays', (await page.evaluate(() => window.__town.overviewShown('2_2'))) === true);
      check('retry: the toast shows the Reîncearcă action', (await page.isVisible('#toast')) && (await page.textContent('#toast-action')) === 'Reîncearcă');
      const b0 = (await state(page)).bearing;
      await page.keyboard.press('e');
      await settle(page);
      check('retry: the view keeps working', (await state(page)).bearing !== b0);
      failing = false;
      await page.click('#toast-action');
      await page.waitForFunction(() => window.__town.tiles()['2_2'] === 'ready', null, { timeout: 60000 });
      check('retry: "Reîncearcă" loads the tile', (await tileState(page)) === 'ready' && (await page.$eval('#toast', (e) => e.hidden)));
      check('retry: only the aborted requests are console errors of the network', errors.every((e) => /2_2|Failed to load resource|ERR_FAILED/.test(e)), errors.join(' | '));
      await context.close();
    }
  }
  // 18. Brief 72: every control is reachable on a phone, card closed and open (Brasov only: the card needs a known link).
  // Every child of the controls column is hit-tested, and two extra buttons are added first (briefs 81 and 82 add buttons).
  if (town !== 'brasov') console.log(`SKIP brief 72 reach checks: they use Brasov links (TOWN=${town})`);
  else {
    for (const [name, width, height] of [['390x844', 390, 844], ['844x390', 844, 390]]) {
      for (const open of [false, true]) {
        const { context, page, errors } = await openView(browser, url, `#t=brasov${open ? '&s=way/272883913' : ''}`, { viewport: { width, height }, isMobile: true, hasTouch: true });
        await settle(page);
        await page.evaluate(() => {
          for (let i = 0; i < 2; i++) {
            const b = document.createElement('button');
            b.id = `extra-${i}`;
            b.type = 'button';
            document.getElementById('controls').append(b);
          }
        });
        const res = await page.evaluate(() => [...document.getElementById('controls').children].filter((b) => !b.hidden).map((b) => {
          const r = b.getBoundingClientRect();
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { id: b.id, ok: hit === b || b.contains(hit), y1: r.bottom, x0: r.left };
        }));
        const bad = res.filter((r) => !r.ok).map((r) => r.id);
        check(`controls ${name} card ${open ? 'open' : 'closed'}: every child is hit-testable (${res.length}, 2 extra)`, res.length >= 11 && !bad.length, bad.join(','));
        if (open) {
          const c = await page.$eval('#card', (e) => { const r = e.getBoundingClientRect(); return { top: r.top, right: r.right }; });
          const under = res.filter((r) => r.y1 > c.top && r.x0 < c.right).map((r) => r.id);
          check(`controls ${name} card open: no control lies under the card`, !under.length, under.join(','));
        }
        check(`controls ${name} card ${open ? 'open' : 'closed'}: no console errors`, errors.length === 0, errors.join(' | '));
        await context.close();
      }
    }
  }
  // 19. Brief 72, contract v2.24: named views in the town menu (the manifest is patched in the route, so no rebuild is needed).
  if (town === 'fixture-py') console.log('SKIP views');
  else {
    const view = { id: 'test', name: 'Vedere de probă', bearing: 100, tilt: 35, zoom: 2, cx: 40, cz: -30 };
    const { context, page, errors } = await openView(browser, url, `#t=${town}`, {}, (p) => p.route(`**/towns/${town}/manifest.json*`, async (route) => {
      const res = await route.fetch();
      const j = await res.json();
      j.views = [view];
      await route.fulfill({ response: res, json: j });
    }));
    await settle(page);
    await page.waitForFunction(() => document.getElementById('town-btn').classList.contains('has-menu'), null, { timeout: 5000 }).catch(() => {});
    if (!(await page.$eval('#town-btn', (e) => e.classList.contains('has-menu')))) console.log('SKIP views: no town menu (one town in the index)');
    else {
      await page.click('#town-btn');
      const head = await page.textContent('#town-views .menu-head');
      const order = await page.evaluate(() => { const m = document.getElementById('town-menu'); return !!m.querySelector('#town-views ~ #town-list [data-town]'); });
      check('views: the page holds the views (not shown in the picker, owner 2026-12-24)', head === 'Vederi' && order, `${head} ${order}`);
      await page.$eval('[data-view="test"]', (b) => b.click());
      await settle(page);
      const st = await state(page);
      check('views: a choice moves the camera to the view', near(st.bearing, 100, 0.06) && near(st.tilt, 35, 0.06) && near(st.zoom, 2, 0.002) && near(st.cx, 40, 0.06) && near(st.cz, -30, 0.06), JSON.stringify(st));
      await page.waitForFunction(() => /b=100/.test(location.hash) && /c=40,-30/.test(location.hash), null, { timeout: 10000 }).catch(() => {}); // the hash is written after a short delay
      const hash = await page.evaluate(() => location.hash);
      check('views: the link carries the view', /b=100/.test(hash) && /c=40,-30/.test(hash), hash);
      check('views: the menu closes and there are no console errors', (await page.$eval('#town-menu', (e) => e.hidden)) && errors.length === 0, errors.join(' | '));
    }
    await context.close();
  }
  // 17. Addresses and OSM details (brief 80, contract v2.21): a building with an address shows it under the title, loaded after the first view.
  {
    let info = null;
    try { info = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'info.json'), 'utf8')).info; } catch { /* a release without info.json */ }
    const fidA = info && Object.keys(info).find((k) => info[k].addr?.[0]?.from === 'building' && buildingsFile[k]?.osm && !buildingsFile[k].parent);
    if (!fidA) console.log('SKIP info card: no info.json or no building with an address');
    else {
      const a = info[fidA].addr[0];
      const { context, page, errors } = await openView(browser, url, `#t=${town}&s=${buildingsFile[fidA].osm}`);
      await settle(page);
      await page.waitForFunction(() => document.getElementById('card-addr') && !document.getElementById('card-addr').hidden, null, { timeout: 8000 }).catch(() => {});
      const text = await page.evaluate(() => document.getElementById('card-addr')?.textContent ?? '');
      check('info: the card shows the address under the title', text.startsWith(`${a.street} ${a.housenumber}`), text);
      const hasLink = await page.evaluate(() => [...document.querySelectorAll('#card-osm a')].some((x) => x.href.startsWith('https://www.openstreetmap.org/')));
      check('info: the Date OSM section links to OpenStreetMap', hasLink);
      check('info: no console errors', errors.length === 0, errors.join(' | '));
      check('address: an OSM address has no source note', !text.includes('adresă din') && !text.startsWith('lângă'), text);
      await context.close();
    }
    // Brief 92, contract v2.31: the address line has a source when it is not the building's own address.
    let LL = [];
    try { LL = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'layers.json'), 'utf8')).layers; } catch { /* no layers */ }
    const plain = (k) => buildingsFile[k]?.osm && !buildingsFile[k].parent && buildingsFile[k].kind !== 'context';
    const layerHit = LL.flatMap((l) => l.features.map((f) => ({ l, f }))).find(({ f }) => f.fid !== undefined && f.join !== 'within' && plain(String(f.fid))
      && !info?.[f.fid]?.addr && /\p{L}{3}.*\s\d+[A-Za-z]?$/u.test((f.fields['Adresă'] ?? '').split(',')[0]));
    if (!layerHit) console.log('SKIP address from a layer: no building with a layer address and no OSM address');
    else {
      const { context, page, errors } = await openView(browser, url, `#t=${town}&s=${buildingsFile[layerHit.f.fid].osm}`);
      await settle(page);
      await page.waitForFunction(() => /adresă din/.test(document.getElementById('card-addr')?.textContent ?? ''), null, { timeout: 8000 }).catch(() => {});
      const text = await page.evaluate(() => document.getElementById('card-addr')?.textContent ?? '');
      check('address: a layer address shows with its source', text.includes('adresă din') && text.startsWith(layerHit.f.fields['Adresă'].replace(/["„”“]/g, '').trim().slice(0, 8)), text);
      check('address: the layer address needs no switch', (await page.evaluate(() => window.__town.layers.on())).length === 0);
      check('address: no console errors', errors.length === 0, errors.join(' | '));
      await context.close();
    }
    const streetFid = info && Object.keys(info).find((k) => info[k].near_street && plain(k) && !LL.some((l) => l.features.some((f) => String(f.fid) === k)));
    if (!streetFid) console.log('SKIP address from a street: no building with near_street');
    else {
      const { context, page, errors } = await openView(browser, url, `#t=${town}&s=${buildingsFile[streetFid].osm}`);
      await settle(page);
      await page.waitForFunction(() => /^lângă /.test(document.getElementById('card-addr')?.textContent ?? ''), null, { timeout: 8000 }).catch(() => {});
      const text = await page.evaluate(() => document.getElementById('card-addr')?.textContent ?? '');
      check('address: the nearest street shows as "lângă ..."', text === `lângă ${info[streetFid].near_street}`, text);
      check('address: no console errors', errors.length === 0, errors.join(' | '));
      await context.close();
    }
  }
  // 18. Information layers (brief 81, contract v2.23): menu, link key, free pin and pin card, joined feature on the building card, pin limit.
  {
    let L = null;
    try { L = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'layers.json'), 'utf8')).layers; } catch { /* a release without layers.json */ }
    if (!L) console.log('SKIP layers: no layers.json');
    else {
      const all = L.map((l) => l.id).join(',');
      const free = L.flatMap((l) => l.features).find((f) => f.fid === undefined && f.coord_quality === 'approx' && f.id.startsWith('BV-'));
      const joined = L.flatMap((l) => l.features).find((f) => f.fid !== undefined && f.join !== 'within');
      const view = (f) => `&c=${f.xz[0]},${f.xz[1]}&z=2`;
      const { context, page, errors } = await openView(browser, url, `#t=${town}&l=${all}${free ? view(free) : ''}`);
      await page.waitForFunction(() => window.__town.layers.layers.length > 0, null, { timeout: 15000 });
      await settle(page);
      check('layers: the menu button shows', await page.evaluate(() => !document.getElementById('btn-layers').hidden));
      check('layers: the link turns every layer on', (await page.evaluate(() => window.__town.layers.on())).length === L.length);
      check('layers: the link keeps l=', page.url().includes(`l=${all}`), page.url());
      await page.click('#btn-layers');
      const listed = L.filter((l) => l.count > 0 || (l.around && l.around.length));      // brief 93: a layer with nothing in the town has no row
      check('layers: the menu has one switch for each layer that holds something', (await page.$$('#info-layers input[type=checkbox]')).length === listed.length);
      const stops = L.find((l) => l.id === 'stops'), permits = L.find((l) => l.id === 'permits'), schools = L.find((l) => l.id === 'schools');
      if (stops) check('layers: a stop is never joined (contract v2.33)', stops.features.every((f) => f.fid === undefined));
      for (const l of [permits, schools]) if (l) check(`layers: ${l.id} joins only by within (contract v2.33)`, l.features.every((f) => f.fid === undefined || f.join === 'within'), JSON.stringify(l.features.filter((f) => f.fid !== undefined && f.join !== 'within').slice(0, 2)));
      await page.click('#btn-layers');
      for (const l of L.filter((x) => x.geometry !== 'polygon')) {
        const shown = await page.evaluate((id) => window.__town.layers.shown(id), l.id);
        const drawn = isArea ? l.features.length : l.features.filter((f) => f.fid === undefined).length;      // contract v2.30: a joined feature has no circle, except in an area scene
        check(`layers: ${l.id} draws at most 200 pins, ${isArea ? 'joined features too (area)' : 'none for a joined feature'}`, shown <= 200 && shown === Math.min(drawn, 200), `${shown} of ${l.features.length} (${drawn} free)`);
      }
      if (free) {
        const pos = await page.evaluate((id) => window.__town.layers.screenOfPin(id), free.id);
        await page.mouse.click(pos[0], pos[1]);
        await settle(page);
        const card = await page.evaluate(() => ({ hidden: document.getElementById('pincard').hidden, text: document.getElementById('pincard').textContent, links: [...document.querySelectorAll('#pincard a')].map((a) => a.href) }));
        check('layers: a click on a free pin opens its card', !card.hidden && card.text.includes('poziție'), card.text.slice(0, 80));
        check('layers: the pin card links only http(s)', card.links.every((h) => /^https?:/.test(h)));
        check('layers: the building card is closed', (await state(page)).selected === null);
        // the click can hit a neighbour pin of the same layer: test the rule, not one label
        const labels = new Set(L.flatMap((l) => l.features.map((f) => f.kind_label).filter(Boolean)));
        const slugs = new Set(L.flatMap((l) => l.features.map((f) => f.kind)).filter((k) => !labels.has(k)));
        check('layers: the pin card shows a Romanian label, never a kind slug', [...labels].some((x) => card.text.includes(` · ${x}`)) && ![...slugs].some((k) => card.text.includes(` · ${k}`)), card.text.slice(0, 120));
      }
      if (joined) {      // v2.30: a joined feature has no pin; the card of its building lists it
        await page.goto(`${url}#t=${town}&l=${all}${view(joined)}`);
        await page.reload();
        await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden && window.__town.layers.layers.length > 0, null, { timeout: 60000 });
        await settle(page);
        if (isArea) check('layers: a joined feature keeps its pin in an area scene', await page.evaluate((id) => window.__town.layers.pinShown(id), joined.id));
        else check('layers: a joined feature has no pin on screen', await page.evaluate((id) => !window.__town.layers.pinShown(id), joined.id));
        check('layers: a joined feature keeps xz = centroid and src_xz in the file', Math.hypot(joined.xz[0] - buildingsFile[joined.fid].centroid[0], joined.xz[1] - buildingsFile[joined.fid].centroid[1]) < 0.02 && !!joined.src_xz);
        await page.goto(`${url}#t=${town}&l=${all}&s=${joined.fid}`);
        await page.reload();
        await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden && window.__town.layers.layers.length > 0, null, { timeout: 60000 });
        await settle(page);
        const txt = await page.evaluate(() => document.getElementById('card-layers')?.textContent ?? '');
        check('layers: the building card lists the joined feature', txt.includes(joined.title), txt.slice(0, 80));
      }
      // Brief 91, contract v2.30: the `within` rows of the building card.
      const perFid = new Map();
      for (const l of L) for (const f of l.features) if (f.join === 'within') perFid.set(f.fid, (perFid.get(f.fid) ?? 0) + 1);
      const [wFid, wN] = [...perFid.entries()].sort((a, b) => b[1] - a[1])[0] ?? [];
      if (wFid !== undefined) {
        await page.goto(`${url}#t=${town}&l=${all}&s=${wFid}`);
        await page.reload();
        await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden && window.__town.layers.layers.length > 0, null, { timeout: 60000 });
        await settle(page);
        const rows = () => page.evaluate(() => ({ head: document.querySelector('#card-within h3')?.textContent ?? '', n: document.querySelectorAll('#card-within .within-row').length, more: document.querySelector('#card-within .within-more')?.textContent ?? '' }));
        let r = await rows();
        check('layers: the building card has the within part', r.head === 'În această clădire (poziție aproximativă)' && r.n === Math.min(wN, 8), JSON.stringify(r));
        check('layers: more than 8 within rows give "Arată toate (n)"', wN <= 8 ? r.more === '' : r.more === `Arată toate (${wN})`, JSON.stringify(r));
        if (wN > 8) {
          await page.click('#card-within .within-more');
          r = await rows();
          check('layers: "Arată toate" shows every row', r.n === wN && r.more === '', JSON.stringify(r));
        }
        await page.click('#card-within .within-row');
        check('layers: a within row opens the feature body', await page.evaluate(() => !!document.querySelector('#card-within .feat dl, #card-within .feat p')));
        const off = L.find((l) => l.features.some((f) => f.fid === wFid && f.join === 'within'));
        const offN = off.features.filter((f) => f.fid === wFid && f.join === 'within').length;
        await page.evaluate((id) => window.__town.layers.set(id, false), off.id);
        await settle(page);
        const left = await page.evaluate(() => document.querySelectorAll('#card-within .within-row').length);
        const want = wN > 8 ? wN - offN : Math.min(wN - offN, 8);      // brief 93: after "Arată toate" the card keeps every row
        check('layers: a layer that is off shows no rows', left === want || wN === offN, `rows left ${left}, expected ${want}`);
      }
      check('layers: no console errors', errors.length === 0, errors.join(' | '));
      await context.close();
      // Polygon layers (brief 84, contract v2.27): lines, text tags, the card of a tag, the `around` line in the menu.
      const polys = L.filter((l) => l.geometry === 'polygon');
      if (polys.length) {
        const tagged = polys.flatMap((l) => l.features.filter((f) => f.label).map((f) => ({ l, f })))[0];
        const around = polys.find((l) => l.around?.length);
        const { context: c2, page: p2, errors: e2 } = await openView(browser, url, `#t=${town}&l=${polys.map((l) => l.id).join(',')}${tagged ? `&c=${tagged.f.label[0]},${tagged.f.label[2]}&z=2` : ''}`);
        await p2.waitForFunction(() => window.__town.layers.layers.length > 0, null, { timeout: 15000 });
        await settle(p2);
        for (const l of polys) {
          const want = l.features.reduce((a, f) => a + f.lines.reduce((b, ln) => b + (ln.length - 1), 0), 0);
          check(`layers: ${l.id} draws ${want} line segments`, (await p2.evaluate((id) => window.__town.layers.lineSegmentCount(id), l.id)) === want);
        }
        check('layers: polygon features have no point and no fid', polys.every((l) => l.features.every((f) => f.lines.length > 0 && f.fid === undefined && f.coord_quality === undefined)));
        if (around) {
          await p2.click('#btn-layers');
          const txt = await p2.evaluate(() => document.getElementById('layers').textContent);
          check('layers: the switch shows the "în:" line of around', txt.includes(`în: ${around.around[0].title}`), txt.slice(0, 120));
          await p2.click('#btn-layers');
        }
        if (tagged) {
          const pos = await p2.evaluate((id) => window.__town.layers.screenOfPin(id), tagged.f.id);
          await p2.mouse.click(pos[0], pos[1]);
          await settle(p2);
          const card = await p2.evaluate(() => ({ hidden: document.getElementById('pincard').hidden, text: document.getElementById('pincard').textContent }));
          check('layers: a click on a text tag opens the card', !card.hidden && card.text.includes(tagged.f.title) && card.text.includes(tagged.l.credit) && !card.text.includes('poziție'), card.text.slice(0, 100));
          check('layers: the card of a polygon shows its Romanian kind label', !tagged.f.kind_label || card.text.includes(`${tagged.l.title} · ${tagged.f.kind_label}`), card.text.slice(0, 100));
        }
        check('layers: polygon layers add no console errors', e2.length === 0, e2.join(' | '));
        await c2.close();
      }
    }
  }
  // 19. Search (brief 82): a button and the key `/`, an address and a name find a building, a miss says so, Escape closes.
  {
    let info = {};
    try { info = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'info.json'), 'utf8')).info; } catch { /* no info.json: names only */ }
    const fold = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const fidA = Object.keys(info).find((k) => info[k].addr?.[0]?.from === 'building' && buildingsFile[k] && !buildingsFile[k].parent && /^\d+$/.test(info[k].addr[0].housenumber));
    const named = Object.entries(buildingsFile).find(([, b]) => b.name && !b.parent && b.centroid);
    const { context, page, errors } = await openView(browser, url, `#t=${town}`);
    const list = () => page.evaluate(() => [...document.querySelectorAll('#search-list li')].map((li) => li.textContent));
    await page.keyboard.press('/');
    check('search: the key / opens the field', await page.evaluate(() => !document.getElementById('search').hidden && document.activeElement?.id === 'search-input'));
    check('search: the placeholder is Romanian', (await page.getAttribute('#search-input', 'placeholder')) === 'Caută o adresă sau un nume');
    await page.keyboard.type('qqzzxx');
    check('search: a miss says "Nimic găsit"', (await list()).join('|') === 'Nimic găsit', (await list()).join('|'));
    await page.keyboard.press('Escape');
    check('search: Escape closes the field', await page.evaluate(() => document.getElementById('search').hidden));
    if (!fidA) console.log('SKIP search by address: no info.json or no building with an address');
    else {
      const a = info[fidA].addr[0];
      await page.click('#btn-search');
      await page.fill('#search-input', fold(`${a.street} ${a.housenumber}`));
      await page.waitForFunction(() => document.querySelectorAll('#search-list li[role=option]').length > 0, null, { timeout: 15000 });
      const items = await list();
      check('search: the address is found (results are at most 8)', items.length >= 1 && items.length <= 8 && items[0].startsWith(a.street), items.join(' | '));
      await page.keyboard.press('Enter');
      await settle(page);
      const st = await state(page);
      const rec = info[st.selected];
      check('search: Enter selects a building with that address and closes the list', !!rec && rec.addr.some((x) => x.street === a.street && x.housenumber === a.housenumber)
        && (await page.evaluate(() => document.getElementById('search').hidden && !document.getElementById('card').hidden)), `selected=${st.selected}`);
      if (info[fidA]) {
        const pos = await page.evaluate((f) => window.__town.screenOf(f), st.selected);
        check('search: the found building is on screen', !!pos && pos[0] > 0 && pos[0] < 1280 && pos[1] > 0 && pos[1] < 800, JSON.stringify(pos));
      }
    }
    if (named) {
      const [nf, nb] = named;
      await page.keyboard.press('/');
      await page.fill('#search-input', fold(nb.name));
      await page.waitForFunction(() => document.querySelectorAll('#search-list li[role=option]').length > 0);
      check('search: a name is found, the exact name first', fold((await list())[0]).startsWith(fold(nb.name)), (await list()).join(' | '));
      await page.keyboard.press('Enter');
      await settle(page);
      check('search: a name selects a building', (await state(page)).selected !== null, `want ${nf}`);
    }
    check('search: no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
  }
  // 18b. A small building is not in the overview: the first search must select it, before and after its tile loads (audit 2026-12-24, item 1).
  if (manifest.tiles) {
    const fold = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const { context, page, errors } = await openView(browser, url, `#t=${town}&l=`);
    await settle(page);
    const names = Object.entries(buildingsFile).filter(([, b]) => b.name && b.tile && !b.parent && b.kind === 'building').map(([k, b]) => [Number(k), b.name]);
    const count = new Map();
    for (const [, n] of names) count.set(fold(n), (count.get(fold(n)) ?? 0) + 1);
    const absent = await page.evaluate((list) => list.filter(([id]) => window.__town.screenOf(id) === null).slice(0, 40), names.filter(([, n]) => count.get(fold(n)) === 1));
    if (absent.length < 2) console.log('SKIP search for a building without faces: every named building is drawn at the home view');
    else {
      const go = async (name) => {
        await page.keyboard.press('/');
        await page.fill('#search-input', name);
        await page.waitForFunction(() => document.querySelectorAll('#search-list li[role=option]').length > 0);
        await page.keyboard.press('Enter');
      };
      const [[a, an], [b, bn]] = [absent[0], absent[absent.length - 1]];
      await go(an);
      check('search, tile not loaded: the first search opens the card at once', (await state(page)).selected === a && (await page.textContent('#card-title')) === an, an);
      await go(bn); // the next one while the first may still load
      await settle(page);
      const h = await page.evaluate(() => window.__town.highlight());
      check('search, tile not loaded: the last search wins and gets its highlight', (await state(page)).selected === b && h.faces > 0 && h.faces === h.expected, `${bn} ${JSON.stringify(h)}`);
      const link = page.url();
      check('search, tile not loaded: the link names the building', /[#&]s=/.test(link), link);
      await page.reload();
      await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
      await settle(page);
      check('search, tile not loaded: a reload restores the selection', (await state(page)).selected === b && (await page.isVisible('#card')));
      await go(an);
      await page.click('#card-close');
      await settle(page);
      check('search, tile not loaded: a card closed while the tile loads stays closed', (await state(page)).selected === null && !(await page.isVisible('#card')));
    }
    check('search, tile not loaded: no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
  }
  // 19. Historical photos (brief P02, contract v2.34): menu row, switch, link keys, markers, cards, cones, building card.
  {
    const hasPhotos = !!manifest.files.photos;
    if (hasPhotos) {      // hidden for visitors (owner, 2026-12-24)
      const { context, page } = await openView(browser, url, `#t=${town}&l=photos`);
      check('photos: hidden without ?photos=1', await page.evaluate(() => !window.__town.photos.has && document.getElementById('photo-layer').hidden && document.querySelectorAll('.pm').length === 0));
      await context.close();
    }
    if (!hasPhotos) {
      const { context, page, errors } = await openView(browser, `${url}?photos=1`, `#t=${town}&l=photos&f=P01_CAM_BEARING`);
      check('photos: a release without photos.json has no hook data, no row and no marker', (await page.evaluate(() => !window.__town.photos.has && document.getElementById('photo-layer').hidden && document.querySelectorAll('.pm').length === 0 && document.getElementById('photocard').hidden)));
      check('photos: no console errors (release without photos)', errors.length === 0, errors.join(' | '));
      await context.close();
    } else {
      const P = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'photos.json'), 'utf8'));
      const ph = (id) => P.photos.find((p) => p.id === id);
      const house = P.places.find((p) => p.fid !== undefined && p.photos.length >= 2 && !p.lost);
      const lost = P.places.find((p) => p.lost && p.xz);
      const camPhoto = P.photos.find((p) => p.camera && p.camera.bearing !== undefined && p.camera.bearing_from === 'catalogue');
      const at = (xz, z = 2) => `&c=${xz[0]},${xz[1]}&z=${z}&b=0&p=50`;
      const { context, page, errors } = await openView(browser, `${url}?photos=1`, `#t=${town}${at(house.xz)}`);
      await page.waitForFunction(() => window.__town.photos.has, null, { timeout: 15000 });
      check('photos: off by default (no marker, no l=photos in the link)', await page.evaluate(() => !window.__town.photos.on() && [...document.querySelectorAll('.pm')].every((e) => e.hidden)) && !new URL(page.url()).hash.includes('photos'));
      await page.click('#btn-layers');
      await page.waitForFunction(() => window.__town.photos.data, null, { timeout: 15000 });
      const rowText = await page.$eval('#photo-layer', (e) => e.innerText);
      check('photos: the menu row has the title and the count', !(await page.$eval('#photo-layer', (e) => e.hidden)) && rowText.includes('Fotografii istorice') && rowText.includes(String(P.counts.photos)), rowText.replace(/\n/g, ' | '));
      check('photos: the menu says how many photos have no known place', P.counts.unplaced === 0 ? true : rowText.includes(`${P.counts.unplaced} fără loc cunoscut`), rowText.replace(/\n/g, ' | '));
      await page.check('#photo-layer input');
      await settle(page);
      check('photos: the switch turns the markers on and writes l=photos', (await page.evaluate(() => window.__town.photos.on())) && page.url().includes('l=photos'), page.url());
      const banner = P.demo ? await page.$eval('#photo-demo', (e) => (e.hidden ? null : e.textContent)) : 'n/a';
      check('photos: the demonstration line shows while the layer is on', !P.demo || banner === 'Demonstrație: locurile și unghiurile în violet sunt inventate', String(banner));
      await page.click('#btn-layers'); // close the menu
      const key = await page.evaluate((fid) => window.__town.photos.markers().find((m) => m.fid === fid)?.key, house.fid);
      const nHouse = await page.evaluate((k) => window.__town.photos.markers().find((m) => m.key === k).photos.length, key);
      check('photos: the marker of a building has its number of photos', (await page.$eval(`.pm[data-key="${key}"]`, (e) => e.textContent)) === String(nHouse), `${nHouse}`);
      const pos = await page.$eval(`.pm[data-key="${key}"]`, (e) => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
      check('photos: the marker is on screen', pos[0] > 0 && pos[0] < 1280 && pos[1] > 0 && pos[1] < 800, JSON.stringify(pos));
      await page.mouse.click(pos[0], pos[1]);
      await settle(page);
      const rows = await page.$$eval('#photocard .photo-row', (b) => b.map((x) => x.dataset.photo));
      const expectRows = P.photos.filter((p) => P.places.some((pl) => pl.fid === house.fid && pl.photos.includes(p.id)) || p.subject?.fid === house.fid).sort((a, b) => (a.date?.from ?? 1e9) - (b.date?.from ?? 1e9) || (a.id < b.id ? -1 : 1)).map((p) => p.id);
      check('photos: a marker click opens the list of its photos, oldest first', rows.length === nHouse && JSON.stringify(rows) === JSON.stringify(expectRows), JSON.stringify(rows));
      check('photos: the list card names the place', (await page.$eval('#photocard h2', (e) => e.textContent)) === house.title);
      await page.click('#photocard .photo-row');
      await settle(page);
      const first = rows[0];
      check('photos: a row opens the photo and writes f= to the link', (await page.evaluate(() => window.__town.photos.openedId())) === first && page.url().includes(`f=${encodeURIComponent(first)}`), page.url());
      const text = await page.$eval('#photocard', (e) => e.innerText);
      check('photos: the card shows the title, the missing image text and the credit', text.includes(ph(first).title) && text.includes('Imaginea nu este încă disponibilă') && (!ph(first).author || text.includes(ph(first).author)), text.slice(0, 120).replace(/\n/g, ' | '));
      check('photos: the card links back to its place', (await page.$$eval('#photocard .photo-place', (b) => b.map((x) => x.textContent))).includes(house.title));
      check('photos: the open photo has a strong cone and a marker ring', (await page.evaluate(() => window.__town.photos.strongVisible())) === !!ph(first).camera && (await page.$$('.pm-open')).length >= 1);
      if (P.demo && ((ph(first).camera?.position === 'demo' || ph(first).camera?.bearing_from === 'demo' || ph(first).subject?.position === 'demo'))) check('photos: an invented value is named on the card', text.includes('poziție demonstrativă (inventată)'), text);
      // look in the direction of the photo
      const withBearing = ph(first).camera?.bearing !== undefined;
      if (withBearing) {
        await page.click('#photocard .photo-look');
        await settle(page);
        const st = await state(page);
        check('photos: "Privește în direcția fotografiei" turns the view to the bearing at the lowest tilt', near(st.bearing, ph(first).camera.bearing, 1.5) && near(st.tilt, 20, 0.6), `b=${st.bearing} p=${st.tilt} want ${ph(first).camera.bearing}`);
      }
      await page.keyboard.press('Escape');
      await settle(page);
      check('photos: Escape closes the card and removes f=', (await page.$eval('#photocard', (e) => e.hidden)) && !page.url().includes('f='), page.url());
      check('photos: no console errors', errors.length === 0, errors.join(' | '));
      await context.close();

      // a camera photo: the cone is drawn, a click on its camera point opens it
      if (camPhoto) {
        const v = await openView(browser, `${url}?photos=1`, `#t=${town}&l=photos${at(camPhoto.camera.xz, 3)}`);
        await v.page.waitForFunction(() => window.__town.photos.data, null, { timeout: 15000 });
        await settle(v.page);
        check('photos: cones are drawn for the photos with a camera', (await v.page.evaluate(() => window.__town.photos.coneCount())) > 0);
        const cp = await v.page.evaluate((id) => window.__town.photos.screenOfCamera(id), camPhoto.id);
        check('photos: the camera point is on screen', !!cp && cp[0] > 0 && cp[0] < 1280 && cp[1] > 0 && cp[1] < 800, JSON.stringify(cp));
        if (cp) {
          await v.page.mouse.click(cp[0], cp[1]);
          await settle(v.page);
          check('photos: a click on a camera point opens its photo', (await v.page.evaluate(() => window.__town.photos.openedId())) === camPhoto.id);
        }
        check('photos: no console errors (camera photo)', v.errors.length === 0, v.errors.join(' | '));
        await v.context.close();
      }

      // link f=: an encoded id opens, an unknown id is ignored
      const target = lost ? P.photos.find((p) => lost.photos.includes(p.id)) : P.photos[0];
      const l1 = await openView(browser, `${url}?photos=1`, `#t=${town}&f=${encodeURIComponent(target.id)}`);
      await l1.page.waitForFunction(() => window.__town.photos.data, null, { timeout: 15000 });
      await settle(l1.page);
      check('photos: f= opens the photo, also with the layer off', (await l1.page.evaluate(() => window.__town.photos.openedId())) === target.id && !(await l1.page.$eval('#photocard', (e) => e.hidden)));
      if (lost) {
        const t = await l1.page.$eval('#photocard', (e) => e.innerText);
        check('photos: a lost place says "dispărut" (with the year when known)', t.includes(lost.gone ? `dispărut (${lost.gone})` : 'dispărut'), t.replace(/\n/g, ' | '));
      }
      await l1.context.close();
      const l2 = await openView(browser, `${url}?photos=1`, `#t=${town}&f=${encodeURIComponent("nu-exista'1")}`);
      await l2.page.waitForFunction(() => window.__town.photos.data, null, { timeout: 15000 });
      await settle(l2.page);
      check('photos: an unknown f= is ignored', (await l2.page.$eval('#photocard', (e) => e.hidden)) && (await l2.page.evaluate(() => window.__town.photos.openedId())) === null && l2.errors.length === 0, l2.errors.join(' | '));
      await l2.context.close();

      // building card: also with the switch off; invented subjects apart
      const b = await openView(browser, `${url}?photos=1`, `#t=${town}${at(house.xz)}&s=${house.fid}`);
      await b.page.waitForFunction(() => window.__town.photos.data, null, { timeout: 15000 });
      await settle(b.page);
      const head = await b.page.$eval('#card-photos h3', (e) => e.textContent).catch(() => '');
      check('photos: the building card has "Fotografii istorice (n)" with the switch off', !(await b.page.evaluate(() => window.__town.photos.on())) && /^Fotografii istorice \(\d+\)$/.test(head), head);
      await b.page.click('#card-photos .photo-row');
      await settle(b.page);
      check('photos: a row of the building card opens the photo', (await b.page.evaluate(() => window.__town.photos.openedId())) !== null && !(await b.page.$eval('#photocard', (e) => e.hidden)));
      const demoB = P.photos.find((p) => p.subject?.position === 'demo' && p.subject.fid !== undefined && !P.places.some((pl) => pl.fid === p.subject.fid && pl.position !== 'demo'));
      if (demoB) {
        await b.page.evaluate((f) => window.__town.select(f, true), demoB.subject.fid);
        await settle(b.page);
        const secs = await b.page.$$eval('#card-photos h3', (h) => h.map((x) => x.textContent));
        check('photos: invented subjects are listed under "Exemplu demonstrativ" only', secs.some((x) => x.startsWith('Exemplu demonstrativ (')) && !secs.some((x) => x.startsWith('Fotografii istorice (')), secs.join(' | '));
      }
      check('photos: no console errors (building card)', b.errors.length === 0, b.errors.join(' | '));
      await b.context.close();
    }
  }

  // 20. Placement tool for historical photos (brief P03): `?place=photos`, two independent points, persistence, CSV out and back in.
  if (manifest.files.photos) {
    const P = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'photos.json'), 'utf8'));
    const groupsFile = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, 'buildings.json'), 'utf8')).groups ?? {};
    const outDir = process.env.P03_OUT; // a folder for the exported CSV and the points that the tool showed (the loop test)
    {
      const { context, page, errors } = await openView(browser, url, `#t=${town}`);
      check('place: without ?place=photos there is no panel and no hook', await page.evaluate(() => !document.getElementById('place-panel') && !window.__town.place));
      check('place: no console errors (without the tool)', errors.length === 0, errors.join(' | '));
      await context.close();
    }
    {
      const { context, page, errors } = await openView(browser, url, `?place=photos#t=${town}&p=70&l=photos`); // from high: no building in front of the one to click
      await page.waitForFunction(() => window.__town && window.__town.place, null, { timeout: 60000 });
      await settle(page);
      check('place: the panel shows and the catalogue layer is off (invented cones must not confuse)', await page.evaluate(() => !!document.getElementById('place-panel') && !window.__town.photos.on() && [...document.querySelectorAll('.pm')].every((e) => e.hidden)));
      const total = P.photos.length;
      const realCam = P.photos.filter((p) => p.camera && p.camera.position !== 'demo').length;
      const counts0 = await page.$eval('.pp-counts', (e) => e.textContent);
      check('place: the counts say placed out of total, a demo position counts as missing', counts0 === `Punct de fotografiere: ${realCam} din ${total}. Subiect: ${P.photos.filter((p) => p.subject && p.subject.position !== 'demo' && !p.subject.place).length} din ${total}.`, counts0);
      check('place: nothing is prefilled from the invented positions', await page.evaluate(() => Object.keys(window.__town.place.state()).length === 0));
      await page.selectOption('.pp select', 'nocam');
      const nNoCam = await page.locator('.pp-row').count();
      check('place: the filter "fără punct de fotografiere" lists the photos without a real camera point', nNoCam === total - realCam, `${nNoCam}`);
      const [ca, cb, cc] = [await page.locator('.pp-row').nth(0).getAttribute('data-code'), await page.locator('.pp-row').nth(1).getAttribute('data-code'), await page.locator('.pp-row').nth(2).getAttribute('data-code')];
      await page.selectOption('.pp select', 'all');
      await page.fill('.pp input[type=search]', ca);
      check('place: the text filter finds a photo by its code', (await page.locator('.pp-row').count()) >= 1 && (await page.locator(`.pp-row[data-code="${ca}"]`).count()) === 1);
      await page.fill('.pp input[type=search]', '');
      const rows = { nth: (i) => page.locator(`.pp-row[data-code="${[ca, cb, cc][i]}"]`) };
      const pos = await page.evaluate((f) => window.__town.screenOf(f), fid);
      const centre = [pos[0], pos[1]];
      // A: camera on the ground, then the subject on a building
      await rows.nth(0).click();
      check('place: choosing a photo arms the camera point first', (await page.evaluate(() => window.__town.place.mode())) === 'cam');
      const camPx = [centre[0] + 130, centre[1] + 90];
      await page.mouse.click(camPx[0], camPx[1]);
      await settle(page);
      check('place: the first click sets the camera point and arms the subject', (await page.evaluate(() => window.__town.place.mode())) === 'sub' && !!(await page.evaluate((c) => window.__town.place.state()[c]?.cam, ca)));
      const camScene = await page.evaluate((c) => window.__town.place.sceneOf(window.__town.place.state()[c].cam), ca);
      const back = await page.evaluate(([x, z]) => window.__town.place.screenOf(x, z), camScene);
      check('place: the camera point lies under the click (screen distance, px)', Math.hypot(back[0] - camPx[0], back[1] - camPx[1]) < 15, JSON.stringify([back, camPx])); // 15 px: a click on a roof hits the roof, above the ground that this check projects
      await page.mouse.click(centre[0], centre[1]);
      await settle(page);
      const stA = await page.evaluate((c) => window.__town.place.state()[c], ca);
      const b = buildingsFile[String(fid)];
      const expectOsm = b.parent && groupsFile[b.parent] && groupsFile[b.parent].fids.length > 1 ? b.parent : b.osm;
      check('place: a click on a building stores its OSM reference (a group: the id of the group)', !!stA.sub && stA.sub.osm === expectOsm, `${stA.sub?.osm} vs ${expectOsm}`);
      check('place: the cone is drawn (own group in the scene)', await page.evaluate((c) => window.__town.place.drawn().includes(c), ca));
      // B: the camera alone, with a direction by hand
      await rows.nth(1).click();
      await page.mouse.click(camPx[0] - 60, camPx[1] + 20);
      await settle(page);
      await page.keyboard.press('Escape');
      await page.fill('input[data-act=dir]', '250');
      await page.dispatchEvent('input[data-act=dir]', 'change');
      const stB = await page.evaluate((c) => window.__town.place.state()[c], cb);
      check('place: a camera point can be set alone, with a direction by hand', !!stB.cam && !stB.sub && stB.dir === 250, JSON.stringify(stB));
      // C: the subject alone, a lost building (point only)
      await rows.nth(2).click();
      await page.click('[data-act=set-sub]');
      await page.check('input[data-act=gone]');
      await page.mouse.click(centre[0], centre[1]);
      await settle(page);
      const stC = await page.evaluate((c) => window.__town.place.state()[c], cc);
      check('place: "clădirea nu mai există" stores the point only', !!stC.sub && stC.sub.osm === undefined && !stC.cam && stC.gone === true, JSON.stringify(stC));
      // clear one of the two
      await rows.nth(0).click();
      await page.click('[data-act=clear-cam]');
      const stA2 = await page.evaluate((c) => window.__town.place.state()[c], ca);
      check('place: clearing the camera point keeps the subject', !stA2.cam && !!stA2.sub);
      await page.mouse.click(1, 1); // no mode armed here (the subject is set): the click must not change anything
      await page.click('[data-act=set-cam]');
      await page.mouse.click(camPx[0], camPx[1]);
      await settle(page);
      check('place: a cleared point can be set again', !!(await page.evaluate((c) => window.__town.place.state()[c].cam, ca)));
      check('place: the counts follow', (await page.$eval('.pp-counts', (e) => e.textContent)).startsWith(`Punct de fotografiere: ${realCam + 2} din`));
      // export
      const [dl] = await Promise.all([page.waitForEvent('download'), page.click('.pp-foot button:first-child')]);
      const tmp = await dl.path();
      const csvBytes = readFileSync(tmp);
      const csv = csvBytes.toString('utf8');
      const lines = csv.replace(/^\uFEFF/, '').trim().split('\r\n');
      check('place: the export has a BOM, the contract headers and `;`', csvBytes[0] === 0xef && csvBytes[1] === 0xbb && csvBytes[2] === 0xbf && lines[0] === 'Cod inventariere;Lat (punct fotografiere);Lng (punct fotografiere);Direcție (grade);Lat (subiect);Lng (subiect);OSM (subiect)' && dl.suggestedFilename() === 'photo-cameras.csv');
      check('place: the export has the three photos of the tool and no invented one', lines.length === 4 && !/;demo/.test(csv), `${lines.length - 1} rows`);
      if (outDir) {
        writeFileSync(join(outDir, 'photo-cameras.csv'), csvBytes);
        const shown = await page.evaluate(() => { const pl = window.__town.place; const st = pl.state(); return Object.fromEntries(Object.entries(st).map(([c, e]) => [c, { cam: e.cam && pl.sceneOf(e.cam), sub: e.sub && pl.sceneOf(e.sub), osm: e.sub?.osm }])); });
        writeFileSync(join(outDir, 'shown.json'), JSON.stringify(shown, null, 1));
      }
      // reload keeps the work; the catalogue layer stays off
      await page.reload();
      await page.waitForFunction(() => window.__town && window.__town.place, null, { timeout: 60000 });
      await settle(page);
      check('place: a reload loses nothing (localStorage)', await page.evaluate(([a, b2, c]) => { const s = window.__town.place.state(); return !!s[a]?.cam && !!s[a]?.sub && !!s[b2]?.cam && !!s[c]?.sub; }, [ca, cb, cc]));
      // import the same file into an empty tool
      await page.evaluate(() => localStorage.clear());
      await page.reload();
      await page.waitForFunction(() => window.__town && window.__town.place, null, { timeout: 60000 });
      check('place: the state is empty after the store is cleared', await page.evaluate(() => Object.keys(window.__town.place.state()).length === 0));
      await page.setInputFiles('.pp-foot input[type=file]', { name: 'photo-cameras.csv', mimeType: 'text/csv', buffer: csvBytes });
      await page.waitForFunction(() => Object.keys(window.__town.place.state()).length === 3, null, { timeout: 5000 });
      const again = await page.evaluate(() => window.__town.place.csv());
      check('place: the exported file loads again and exports the same bytes', again === csv);
      check('place: no console errors (tool)', errors.length === 0, errors.join(' | '));
      await context.close();
    }
  }

  // 16. Brief 102: the ground photo in a town scene. A town without the file has no row and loads nothing. A town with the file (a copy of the fixture
  // with a one-pixel image, `fixture-ortho`, removed at the end) shows the row in the display menu, loads the file once, and restores the state from the link.
  if (!isArea && !manifest.files?.ortho) {
    const hash = (page) => page.evaluate(() => location.hash);
    {
      const { context, page } = await openView(browser, url, `#t=${town}`);
      check('town photo: a town without the file has no ortho row in any menu', (await page.locator('[data-key="ortho"]:not([hidden])').count()) === 0);
      check('town photo: a town without the file has no ortho in its link', !(await hash(page)).includes('ortho'));
      await context.close();
    }
    const copy = `fixture-ortho-${process.pid}`;
    const dir = join(viewerDir, 'public', 'towns', copy);
    try {
      cpSync(join(viewerDir, 'public', 'towns', 'fixture'), dir, { recursive: true });
      writeFileSync(join(dir, 'ortho.webp'), Buffer.from('UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA==', 'base64'));
      const fm = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'));
      const half = fm.size_m / 2;
      fm.id = copy;
      fm.files.ortho = { path: 'ortho.webp', bytes: 30, px_m: 0.5, size: 1, quality: 80, box: [-half, -half, half, half], shift_m: [0, 0] };
      writeFileSync(join(dir, 'manifest.json'), JSON.stringify(fm));
      const count = { n: 0 };
      const { context, page, errors } = await openView(browser, url, `#t=${copy}`, {}, (pg) => pg.on('request', (r) => r.url().includes('/ortho.webp') && count.n++));
      await page.waitForFunction(() => window.__town.look().ortho === 0.66, null, { timeout: 60000 }).catch(() => {});
      check('town photo: it is on at opening, at 66 %, and loads once', count.n === 1 && (await page.evaluate(() => window.__town.look().ortho)) === 0.66, String(count.n));
      await page.click('#btn-display');
      check('town photo: the row, the slider and the grey switch are in the display menu', (await page.locator('#display [data-key="ortho"]:not([hidden])').count()) === 1
        && (await page.locator('#display [data-fx="ortho"]:not([hidden])').count()) === 1);
      await page.check('#display [data-key="ortho"] input');
      await page.waitForFunction(() => window.__town.look().orthoLoaded && window.__town.look().ortho > 0, null, { timeout: 60000 });
      await page.uncheck('#display [data-key="ortho"] input');
      await page.check('#display [data-key="ortho"] input');
      await page.fill('#display [data-fx="ortho"] input', '50');
      await page.fill('#display [data-fx="orthosat"] input', '50');
      await settle(page);
      check('town photo: saturation 50 % sets the grey mix to 0.5 and the link says orthosat:50', near((await page.evaluate(() => window.__town.look().orthoBw)), 0.5, 1e-6) && /ortho:50,orthosat:50/.test(await hash(page)), await hash(page));
      await page.fill('#display [data-fx="orthosat"] input', '100');
      await settle(page);
      check('town photo: saturation 100 % is colour and writes no token', (await page.evaluate(() => window.__town.look().orthoBw)) === 0 && !(await hash(page)).includes('orthosat'), await hash(page));
      await page.fill('#display [data-fx="orthosat"] input', '0');
      await settle(page);
      const lk = await page.evaluate(() => window.__town.look());
      check('town photo: the switch loads the file once; the slider and saturation 0 work', count.n === 1 && near(lk.ortho, 0.5, 1e-6) && lk.orthoBw === 1 && lk.hill === 0 && lk.contours === 0, JSON.stringify(lk) + ` requests ${count.n}`);
      check('town photo: the link carries the photo, its strength and the saturation', /ortho:50,orthosat:0/.test(await hash(page)), await hash(page));
      {
        const { context: c3, page: p3 } = await openView(browser, url, `#t=${copy}&l=ortho:50,orthobw`);
        await p3.waitForFunction(() => window.__town.look().orthoLoaded, null, { timeout: 60000 });
        await settle(p3);
        if (await p3.isHidden('#display')) await p3.click('#btn-display');
        check('town photo: an old orthobw link opens grey and the slider shows 0', (await p3.evaluate(() => window.__town.look().orthoBw)) === 1 && (await p3.inputValue('#display [data-fx="orthosat"] input')) === '0' && /orthosat:0/.test(await p3.evaluate(() => location.hash)), await p3.evaluate(() => location.hash));
        await c3.close();
      }
      await context.close();
      const { context: c2, page: p2, errors: e2 } = await openView(browser, url, `#t=${copy}&l=ortho:30`);
      await p2.waitForFunction(() => window.__town.look().orthoLoaded, null, { timeout: 60000 });
      await settle(p2);
      const l2 = await p2.evaluate(() => window.__town.look());
      check('town photo: the link restores the photo at its strength', near(l2.ortho, 0.3, 1e-6) && (await p2.locator('#display [data-key="ortho"] input').isChecked()), JSON.stringify(l2));
      check('town photo: no console errors', errors.length + e2.length === 0, [...errors, ...e2].join(' | '));
      await c2.close();
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  }
  // 104. Related scenes: the section "În apropiere", and the jump to the same ground point (EPSG:3844 east/north = origin + (x, -z)).
  {
    const tdir = (id) => join(viewerDir, 'public', 'towns', id);
    const diskManifest = (id) => { try { return JSON.parse(readFileSync(join(tdir(id), 'manifest.json'), 'utf8')); } catch { return null; } };
    const en = (m, st) => [m.origin.east + st.cx, m.origin.north - st.cz];
    const sides = (m) => [].concat(m.size_m).length === 2 ? m.size_m : [m.size_m, m.size_m];
    const homeOf = (m) => ({ ...m.home_camera, cx: m.home_camera.target?.[0] ?? 0, cz: m.home_camera.target?.[1] ?? 0 });
    const jump = async (page, id) => {
      if (await page.$eval('#town-menu', (e) => e.hidden)) await page.click('#town-btn');
      const card = `#town-menu .atlas a[data-town="${id}"]`;
      await page.waitForSelector('#town-menu .atlas a.card');
      const inMenu = (await page.locator(card).count()) > 0;
      if (!inMenu) await page.keyboard.press('Escape'); // a part of a place: the link under the title
      await Promise.all([page.waitForNavigation(), page.click(inMenu ? card : `#scene-links a[data-scene="${id}"]`)]);
      await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
      await settle(page);
      return state(page);
    };
    // (a) The real index and the real releases of this TOWN.
    {
      const realIndex = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', 'index.json'), 'utf8'));
      const ids = new Set(realIndex.map((t) => t.id));
      const named = new Set(realIndex.find((t) => t.id === town)?.related ?? []);
      const expected = realIndex.filter((t) => t.id !== town && !t.draft && (named.has(t.id) || (t.related ?? []).includes(town))).map((t) => t.id);
      const { context, page, errors } = await openView(browser, url, `#t=${town}`);
      await page.waitForFunction(() => document.getElementById('town-btn').classList.contains('has-menu'), null, { timeout: 5000 }).catch(() => {});
      await page.click('#town-btn');
      const got = await page.$$eval('#town-related button[data-related]', (bs) => bs.map((b) => b.dataset.related));
      check(`related: the section of ${town} lists ${expected.join(',') || 'nothing'}`, got.join() === expected.join(), got.join());
      if (!expected.length) check('related: no section when there is no related scene', (await page.locator('#town-related').count()) === 0);
      else {
        const info = await page.evaluate(() => { const li = document.getElementById('town-related'); return { head: li.querySelector('.menu-head').textContent, beforeTowns: li.nextElementSibling.id === 'town-list' }; });
        check('related: head "În apropiere"', info.head === 'În apropiere', JSON.stringify(info));
        await page.waitForSelector('#town-menu .atlas a.card');
        const cards = await page.$$eval('#town-menu .atlas a.card[data-town]', (as) => as.map((x) => x.dataset.town));
        const hereCard = await page.$eval('#town-menu .atlas a.card[aria-current]', (a) => a.dataset.town);
        const marks = await page.$$eval('#town-menu .atlas a[data-mark="în apropiere"]', (as) => as.map((x) => x.dataset.town));
        check('related: the cards of the neighbours have the mark', expected.filter((id) => cards.includes(id) && id !== hereCard).every((id) => marks.includes(id)), marks.join());
        const links = await page.$$eval('#scene-links a', (as) => as.map((x) => x.dataset.scene));
        // the wide scene of a place does not link to the small one (brief 136: the same place)
        check('title links: the related scenes are there', expected.every((id) => links.includes(id) || (town === 'brasov-mare' && id === 'brasov')), links.join());
        check('related: a draft scene is not offered', !got.some((id) => realIndex.find((t) => t.id === id)?.draft));
        const start = await state(page);
        const here = diskManifest(town);
        const target = expected.find((id) => ids.has(id) && diskManifest(id));
        if (target && here) {
          const there = diskManifest(target);
          const s = await jump(page, target);
          const [e0, n0] = en(here, start);
          const [e1, n1] = en(there, s);
          const [w, d] = sides(there);
          const inside = Math.abs(e0 - there.origin.east) <= w / 2 && Math.abs(n0 - there.origin.north) <= d / 2;
          if (inside) {
            const err = Math.hypot(e1 - e0, n1 - n0);
            check(`related: ${town} -> ${target} lands on the same point within 5 m`, s.town === target && err <= 5 && near(s.bearing, start.bearing, 0.1) && near(s.tilt, there.home_camera.tilt, 0.1), `error ${err.toFixed(2)} m ${JSON.stringify(s)}`);
          } else {
            const h = homeOf(there);
            check(`related: ${town} -> ${target}: the point is outside the box, so the home view opens`, s.town === target && near(s.bearing, h.bearing, 0.1) && near(s.tilt, h.tilt, 0.1) && near(s.zoom, h.zoom, 0.01) && near(s.cx, h.cx, 0.1) && near(s.cz, h.cz, 0.1), JSON.stringify(s));
          }
        }
      }
      check('related: no console errors', errors.length === 0, errors.join(' | '));
      await context.close();
    }
    // (b) Test copies of the fixture with another origin, and a served index: inside the box, outside, a missing manifest, a draft.
    {
      const copy = (id, dEast, dNorth) => {
        rmSync(tdir(id), { recursive: true, force: true });
        cpSync(tdir('fixture'), tdir(id), { recursive: true });
        const m = JSON.parse(readFileSync(join(tdir(id), 'manifest.json'), 'utf8'));
        m.id = id;
        m.origin.east += dEast;
        m.origin.north += dNorth;
        m.home_camera = { ...m.home_camera, bearing: 200, tilt: 60 };
        writeFileSync(join(tdir(id), 'manifest.json'), JSON.stringify(m));
        return m;
      };
      const ids = [NEAR, FAR];
      try {
        const near_ = copy(NEAR, 120, -80);
        copy(FAR, 5000, 0);
        const served = [
          { id: 'fixture', name: 'Fixture', related: [NEAR, FAR, MISSING, 'rel-draft'] },
          { id: NEAR, name: 'Aproape' }, { id: FAR, name: 'Departe' }, { id: MISSING, name: 'Lipsă' }, { id: 'rel-draft', name: 'Ciornă', draft: true },
        ];
        const route = (p) => p.route('**/towns/index.json*', (r) => r.fulfill({ json: served }));
        const hashOf = async (page) => { await page.waitForFunction(() => /c=/.test(location.hash), null, { timeout: 10000 }); return page.evaluate(() => location.hash); };
        const open = () => openView(browser, url, '#t=fixture&b=77&p=30&z=1.5&c=40,-30', {}, route);
        let { context, page, errors } = await open();
        await page.click('#town-btn');
        const got = await page.$$eval('#town-related button[data-related]', (bs) => bs.map((b) => b.dataset.related));
        check('related: the section lists the scenes of the index, a draft left out', got.join() === `${NEAR},${FAR},${MISSING}`, got.join());
        const start = await state(page);
        const fx = JSON.parse(readFileSync(join(tdir('fixture'), 'manifest.json'), 'utf8'));
        const s = await jump(page, NEAR);
        const [e0, n0] = en(fx, start);
        const [e1, n1] = en(near_, s);
        const err = Math.hypot(e1 - e0, n1 - n0);
        check('related: a jump inside the box keeps the EPSG:3844 point within 5 m', s.town === NEAR && err <= 5, `error ${err.toFixed(3)} m`);
        console.log(`INFO related jump error ${err.toFixed(4)} m`);
        check('related: bearing kept, home tilt of the other scene, same ground width (same size: same zoom)', near(s.bearing, 77, 0.1) && near(s.tilt, 60, 0.1) && near(s.zoom, 1.5, 0.002), JSON.stringify(s));
        const link = await hashOf(page);
        check('related: the link is a normal link (t, b, p, z, c)', link.includes(`t=${NEAR}&`) && /b=77/.test(link) && /p=60/.test(link) && /z=1.5/.test(link) && /c=-80,-110/.test(link), link);
        await page.reload();
        await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
        await settle(page);
        const again = await state(page);
        check('related: a reload gives the same view', near(again.cx, s.cx, 0.06) && near(again.cz, s.cz, 0.06) && near(again.zoom, s.zoom, 0.002) && near(again.bearing, s.bearing, 0.06) && near(again.tilt, s.tilt, 0.06), JSON.stringify(again));
        await page.click('#town-btn');
        const back = await page.$$eval('#town-related button[data-related]', (bs) => bs.map((b) => b.dataset.related));
        check('related: the link shows in both directions (the other entry names nothing)', back.join() === 'fixture', back.join());
        check('related: no console errors after a jump', errors.length === 0, errors.join(' | '));
        await context.close();
        ({ context, page, errors } = await open());
        const far = await jump(page, FAR);
        check('related: a point outside the other box opens its home view', far.town === FAR && near(far.bearing, 200, 0.1) && near(far.tilt, 60, 0.1) && near(far.zoom, fx.home_camera.zoom, 0.01) && far.cx === 0 && far.cz === 0, JSON.stringify(far));
        await context.close();
        ({ context, page, errors } = await open());
        await page.click('#town-btn');
        await Promise.all([page.waitForNavigation(), page.click('#town-menu .atlas a[data-town="' + MISSING + '"]')]);
        await page.waitForSelector('#message:not([hidden])', { timeout: 60000 }); // the scene is not built: the error screen, at the home link
        const missing = await page.evaluate(() => location.hash);
        check('related: a missing manifest opens the link of the scene alone', missing === `#t=${MISSING}`, missing);
        await context.close();
      } finally {
        for (const id of ids) rmSync(tdir(id), { recursive: true, force: true });
      }
    }
  }
  // 117. Joined scenes: the neighbour appears near the edge; crossing the edge changes the open scene at the same EPSG:3844 point, and back.
  {
    const realIndex = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', 'index.json'), 'utf8'));
    const named = new Set(realIndex.find((t) => t.id === town)?.joins ?? []);
    const others = (page) => page.evaluate(() => window.__town.join.info().others);
    const read = (id) => JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', id, 'manifest.json'), 'utf8'));
    // brief 136: a nested scene (one box holds the other) has its own checks; the checks below are for scenes side by side
    const inner = linked.filter((id) => holds(boxOfTown(town), boxOfTown(id)));
    const joined = linked.filter((id) => !outer.includes(id) && !inner.includes(id));
    for (const id of outer) {
      const there = read(id);
      const [, d] = [].concat(manifest.size_m, manifest.size_m);
      for (const [label, hash, move] of [
        ['past the edge', `#t=${town}&b=0&p=50&z=1&c=0,0`, ['c', `0,${d / 2 + 300}`]],
        ['zoom out', `#t=${town}&b=0&p=50&z=0.2&c=0,0`, ['z', '0.02']],
      ]) {
        const { context, page, errors } = await openRaw(browser, url, hash);
        await page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.state === 'ready'), id, { timeout: 120000 });
        const [o] = await others(page);
        check(`nested: ${id} is known and not drawn (${label})`, o.triangles === 0 && (await page.locator('.join-pill:visible').count()) === 0, JSON.stringify(o));
        await page.evaluate(([k, v]) => { const h = new URLSearchParams(location.hash.slice(1)); h.set(k, v); location.hash = h.toString().replaceAll('%2C', ',').replaceAll('%2F', '/'); }, move);
        await page.waitForTimeout(100);
        const before = await state(page);
        check(`nested: ${label}: the wait message shows`, await page.waitForFunction((t) => window.__town?.state().town === t && document.documentElement.classList.contains('joining'), town, { timeout: 5000, polling: 20 }).then(() => true, () => false));
        await page.waitForFunction((t) => window.__town?.state().town === t && window.__town.arrivalMs !== null, id, { timeout: 180000 });
        await settle(page);
        const after = await state(page);
        const err = Math.hypot(there.origin.east + after.cx - manifest.origin.east - before.cx, there.origin.north - after.cz - manifest.origin.north + before.cz);
        check(`nested: ${label}: ${town} -> ${id} at the same point, bearing and tilt`, err <= 5 && Math.abs(after.bearing - before.bearing) < 0.1 && Math.abs(after.tilt - before.tilt) < 0.1, `${err.toFixed(1)} m ${JSON.stringify(after)}`);
        check(`nested: ${label}: no console errors`, errors.length === 0, errors.join(' | '));
        await context.close();
      }
    }
    if (!joined.length && !outer.length) {
      const { context, page, errors } = await openView(browser, url, `#t=${town}`);
      await page.waitForTimeout(3500); // the first view ends: a joined scene would be read now
      await settle(page);
      check('joined: a scene without joins reads no neighbour', (await others(page)).length === 0 && errors.length === 0, errors.join(' | '));
      await context.close();
    }
    for (const id of joined) {
      const there = read(id);
      const dx = there.origin.east - manifest.origin.east;
      const dy = (there.origin.elevation ?? 0) - (manifest.origin.elevation ?? 0);
      const dz = manifest.origin.north - there.origin.north;
      const [w, d] = [].concat(manifest.size_m, manifest.size_m);
      const [wn] = [].concat(there.size_m, there.size_m);
      const side = Math.sign(dz); // the trial joins go north and south
      const edge = (side * d) / 2;
      const xm = (Math.max(-w / 2, dx - wn / 2) + Math.min(w / 2, dx + wn / 2)) / 2;
      const hash = (cz, extra = '') => `#t=${town}&b=0&p=50&z=1&c=${xm},${cz}${extra}`;
      const other = async (page) => (await others(page)).find((o) => o.id === id);
      const ready = (page) => page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.state === 'ready'), id, { timeout: 120000 });
      const en = (m, st) => [m.origin.east + st.cx, m.origin.north - st.cz];
      /** Pan along z with the arrow keys until the target is at `cz` (metres in the open scene). */
      const panTo = async (page, cz) => {
        const from = (await state(page)).cz;
        const key = cz > from ? 'ArrowDown' : 'ArrowUp';
        for (let i = 0; i < 200; i++) {
          const now = (await state(page)).cz;
          if (cz > from ? now >= cz : now <= cz) break;
          await page.keyboard.press(key);
        }
      };
      const arrived = async (page, to) => {
        await page.waitForFunction((t) => window.__town?.state().town === t && window.__town.arrivalMs !== null, to, { timeout: 120000 });
        await page.waitForFunction(() => !document.getElementById('join-still'), null, { timeout: 30000 });
        await settle(page);
        return state(page);
      };

      // away from the edge: the neighbour is not loaded
      {
        const { context, page, errors } = await openView(browser, url, `#t=${town}&b=0&p=80&z=2&c=${xm},${-edge * 0.6}`);
        await page.waitForTimeout(3500);
        await settle(page);
        const o = await other(page);
        check(`joined: ${id} is not loaded away from the edge`, o?.state === 'idle', JSON.stringify(o?.state));
        check(`joined pill: none for ${id} away from the edge`, await page.locator(`.join-pill[data-join="${id}"]:visible`).count() === 0);
        check(`joined: offset of ${id}`, near(o.offset[0], dx, 0.01) && near(o.offset[1], dy, 0.01) && near(o.offset[2], dz, 0.01), JSON.stringify(o.offset));
        check(`joined: no console errors (${id}, away)`, errors.length === 0, errors.join(' | '));
        await context.close();
      }
      // the pill (brief 122): it shows near the edge, clear of the controls, and a click or a tap goes there
      for (const [label, options] of [['desktop', {}], ['phone, reduced motion', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce' }]]) {
        const { context, page, errors } = await openView(browser, url, hash(edge - side * 700), options);
        await ready(page).catch(() => {});
        const pill = page.locator(`.join-pill[data-join="${id}"]`);
        await pill.waitFor({ timeout: 120000 });
        await ready(page);
        await settle(page);
        const seen = await page.evaluate((i) => {
          const p = document.querySelector(`.join-pill[data-join="${i}"]`);
          const r = p.getBoundingClientRect();
          const over = ['controls', 'town-btn', 'scene-links', 'credit-line'].filter((k) => { const q = document.getElementById(k)?.getBoundingClientRect(); if (!q) return false; return r.left < q.right && r.right > q.left && r.top < q.bottom && r.bottom > q.top; });
          return { label: p.getAttribute('aria-label'), state: p.dataset.state, over, inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, hit: p.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)), n: document.querySelectorAll(`.join-pill[data-join="${i}"]`).length };
        }, id);
        check(`joined pill (${label}): one button "Mergi la ${there.name}", ready`, seen.n === 1 && seen.label.startsWith('Mergi la ') && there.name.includes(seen.label.slice(9)) && seen.state === 'ready', JSON.stringify(seen));
        check(`joined pill (${label}): inside the window, on top, clear of the controls, the name and the credit`, seen.inside && seen.hit && seen.over.length === 0, JSON.stringify(seen));
        const before = await state(page);
        if (options.hasTouch) await pill.tap();
        else await pill.click();
        const s = await arrived(page, id);
        const [, nb] = en(there, s);
        const inside = side * (manifest.origin.north - edge - nb);
        check(`joined pill (${label}): goes to ${id}, about 400 m inside, same bearing, tilt, zoom`, s.town === id && inside > 150 && inside < 800 && near(s.bearing, before.bearing, 0.1) && near(s.tilt, before.tilt, 0.1) && near(s.zoom, before.zoom, 0.002), `${inside.toFixed(0)} m ${JSON.stringify(s)}`);
        check(`joined pill (${label}): no console errors (${id})`, errors.length === 0, errors.join(' | '));
        await context.close();
      }
      // cross the edge and come back
      {
        const { context, page, errors } = await openView(browser, url, hash(edge - side * 250, '&o=method&m=clay'));
        await ready(page);
        await settle(page);
        check(`joined: ${id} appears near the edge`, true);
        const history0 = await page.evaluate(() => history.length);
        await panTo(page, edge + side * 90);
        await page.waitForTimeout(4500);
        check(`joined: 90 m outside, ${town} stays the open scene`, (await state(page)).town === town && (await state(page)).cz * side > d / 2, JSON.stringify(await state(page)));

        // an open card blocks the change
        const nearest = Object.entries(buildingsFile).filter(([, b]) => b.centroid && b.kind === 'building' && !b.parent)
          .sort((a, b) => Math.hypot(a[1].centroid[0] - xm, a[1].centroid[1] - edge) - Math.hypot(b[1].centroid[0] - xm, b[1].centroid[1] - edge)).slice(0, 20);
        // a record can have no mesh of its own: take the nearest one that opens its card
        for (const [f] of nearest) {
          await page.evaluate((n) => window.__town.select(n), Number(f));
          if ((await state(page)).selected !== null) break;
        }
        await panTo(page, edge + side * 400);
        await page.waitForTimeout(4500);
        check(`joined: an open card blocks the change to ${id}`, (await state(page)).town === town && (await page.isVisible('#card')), JSON.stringify(await state(page)));
        const before = await state(page);
        await page.click('#card-close');
        const s = await arrived(page, id);
        const [e0, n0] = en(manifest, before);
        const [e1, n1] = en(there, s);
        const err = Math.hypot(e1 - e0, n1 - n0);
        check(`joined: ${town} -> ${id} at the same point within 5 m`, err <= 5, `error ${err.toFixed(2)} m`);
        check(`joined: ${town} -> ${id} keeps bearing, tilt, zoom, overlay and look`, near(s.bearing, before.bearing, 0.1) && near(s.tilt, before.tilt, 0.1) && near(s.zoom, before.zoom, 0.002) && s.overlay === 'method' && s.look === 'clay', JSON.stringify(s));
        check(`joined: ${id}: the link is a normal link, and the history has no new entry`, new RegExp(`#t=${id}&b=`).test(page.url()) && (await page.evaluate(() => history.length)) === history0, page.url());
        await page.reload();
        await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
        await ready(page).catch(() => {});
        await settle(page);
        const again = await state(page);
        check(`joined: ${id}: the link reloads to the same view`, again.town === id && near(again.cx, s.cx, 0.06) && near(again.cz, s.cz, 0.06) && near(again.zoom, s.zoom, 0.002), JSON.stringify(again));
        // back: the old scene is now the neighbour
        await page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.state === 'ready'), town, { timeout: 120000 });
        const [, dt] = [].concat(there.size_m, there.size_m);
        await panTo(page, (-side * dt) / 2 - side * 300);
        const back = await arrived(page, town);
        const [e2, n2] = en(manifest, back);
        const wanted = there.origin.north + (side * dt) / 2 + side * 300; // the north of the point that the keys reached, within one key step
        check(`joined: ${id} -> ${town} works, at the same point`, back.town === town && Math.abs(e2 - e1) <= 5 && Math.abs(n2 - wanted) <= (0.6 * there.tiles.tile_m) / 12 + 1 && Math.abs(back.cz) < d / 2, `east ${(e2 - e1).toFixed(2)} m, north ${(n2 - wanted).toFixed(1)} m ${JSON.stringify(back)}`);
        check(`joined: no console errors (${id}, crossing)`, errors.length === 0, errors.join(' | '));
        await context.close();
      }
      // brief 122: the detail of the neighbour is drawn in place, the change comes later, and a need for the scene brings it at once
      {
        const near3 = hash(edge - side * 250).replace('&z=1&', '&z=1.6&');
        const open = async () => {
          const v = await openView(browser, url, near3);
          await ready(v.page);
          await settle(v.page);
          return v;
        };
        /** The view as it was, and the tiles, at the moment the page left. */
        const onLeave = (page) => page.evaluate((i) => addEventListener('pagehide', () => {
          const o = window.__town.join.info().others.find((n) => n.id === i);
          sessionStorage.setItem('e2e-left', JSON.stringify({ open: JSON.parse(sessionStorage.getItem('joined-still') ?? '{}').open, at: Date.now(), there: o.tiles.ready, here: Object.values(window.__town.tiles()).filter((st) => st === 'ready').length, state: window.__town.state() }));
        }), id);
        const left = (page) => page.evaluate(() => JSON.parse(sessionStorage.getItem('e2e-left')));
        {
          const { context, page, errors } = await open();
          await onLeave(page);
          await panTo(page, edge + side * 250);
          const moved = await page.evaluate(() => Date.now());
          const s = await arrived(page, id);
          const l = await left(page);
          check(`joined detail: tiles of ${id} load in the open scene ${town} before the change`, l.state.town === town && l.there.length > 0, JSON.stringify(l.there));
          check(`joined detail: one budget of 12 tiles for both scenes (${id})`, l.there.length + l.here <= 12, `${l.there.length} + ${l.here}`);
          check(`joined detail: the change to ${id} waits for a rest of about 2.5 s`, l.at - moved >= 2200, `${l.at - moved} ms`);
          const [e0, n0] = en(manifest, l.state);
          const [e1, n1] = en(there, s);
          check(`joined detail: then ${id} is the open scene, at the same point`, s.town === id && Math.hypot(e1 - e0, n1 - n0) <= 5, JSON.stringify(s));
          check(`joined detail: no console errors (${id})`, errors.length === 0, errors.join(' | '));
          await context.close();
        }
        {
          const { context, page, errors } = await open();
          await panTo(page, edge + side * 90); // over the neighbour, but no automatic change: only the click can bring it
          await settle(page);
          // click on buildings of the neighbour beyond the edge, the nearest to the view first
          const from = await state(page);
          const spots = Object.values(JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', id, 'buildings.json'), 'utf8')).buildings)
            .filter((b) => b.centroid && b.kind === 'building').map((b) => [b.centroid[0] + dx, b.centroid[1] + dz])
            .filter(([, z]) => side * (z - edge) > 15)
            .sort((a, b) => Math.hypot(a[0] - from.cx, a[1] - from.cz) - Math.hypot(b[0] - from.cx, b[1] - from.cz)).slice(0, 40);
          let leaving = false, clicks = 0;
          page.on('request', (r) => r.isNavigationRequest() && (leaving = true));
          for (const [bx, bz] of spots) {
            if (leaving) break;
            const [x, y] = await page.evaluate(([a, b, c]) => window.__town.join.project(a, (window.__town.join.groundAt?.(a, c) ?? b) + 3, c), [bx, dy, bz]).catch(() => [-1, -1]);
            if (x < 0 || y < 60 || x > 1200 || y > 760) continue;
            clicks++;
            await page.mouse.click(x, y);
            await page.waitForTimeout(300);
          }
          if (!clicks) console.log(`SKIP joined detail, click: no building of ${id} on the screen near the edge`); // the forest between the two halves of Bucegi
          else {
            const s = await arrived(page, id);
            check(`joined detail: a click on a building of ${id} changes the scene and selects it there`, s.selected !== null && (await page.isVisible('#card')), JSON.stringify(s));
          }
          check(`joined detail: no console errors (${id}, click)`, errors.length === 0, errors.join(' | '));
          await context.close();
        }
        {
          const { context, page, errors } = await open();
          await onLeave(page);
          await panTo(page, edge + side * 250);
          // at once: page.click waits for still frames, and on a busy machine the automatic change (2.5 s) came first
          await page.evaluate(() => document.getElementById('btn-search').click());
          await arrived(page, id);
          const l = await left(page);
          // the change carries the button to press only when the button asked for it (an automatic change has none)
          check(`joined detail: search over ${id} changes at once and opens there`, l.open === 'btn-search' && (await page.isVisible('#search')), `${l.open} ${page.url()}`);
          check(`joined detail: no console errors (${id}, search)`, errors.length === 0, errors.join(' | '));
          await context.close();
        }
        // a drag that starts while the next page loads is passed on
        {
          const { context, page, errors } = await open();
          let slow = false;
          await page.route(`**/towns/${id}/manifest.json*`, async (r) => {
            if (slow) await new Promise((res) => setTimeout(res, 2000));
            await r.continue();
          });
          await panTo(page, edge + side * 250);
          slow = true;
          const from = await state(page);
          await page.waitForEvent('framenavigated', { timeout: 60000 });
          await page.waitForSelector('#join-still', { state: 'attached' });
          await page.mouse.move(400, 300);
          await page.mouse.down();
          await page.mouse.move(400, 400, { steps: 5 });
          await page.mouse.up();
          const s = await arrived(page, id);
          const [, n0] = en(manifest, from);
          const [, n1] = en(there, s);
          check(`joined detail: a drag during the still moves the map (${id})`, Math.abs(n1 - n0) > 50, `${(n1 - n0).toFixed(0)} m`);
          check(`joined detail: no console errors (${id}, drag)`, errors.length === 0, errors.join(' | '));
          await context.close();
        }
      }
      // the ground photo of the neighbour (brief 120): it follows the switch of the visitor, in both directions of a change
      if (manifest.files.ortho && there.files.ortho) {
        const OFF = '&l=';
        const ON = '&l=ortho:70,orthosat:35';
        const photoUrl = new RegExp(`/towns/${id}/${there.files.ortho.path.replace('.', '\\.')}`);
        const watch = (into) => (p) => p.on('request', (r) => /ortho[^/]*\.webp|\/ortho\//.test(r.url()) && into.push(r.url()));
        const click = (page) => page.evaluate(() => document.querySelector('[data-key="ortho"] input').click());
        const still = async (page) => {
          await page.waitForTimeout(1200); // the fade of the photo
          await settle(page);
        };
        /** A picture of the neighbour ground, 150 m beyond the edge. */
        const shot = async (page) => {
          const [x, y] = await page.evaluate(([a, b, c]) => window.__town.join.project(a, b, c), [xm, dy, edge + side * 150]);
          return page.screenshot({ clip: { x: x - 60, y: y - 40, width: 120, height: 80 } });
        };
        {
          const asked = [];
          const { context, page, errors } = await openView(browser, url, hash(edge - side * 150, OFF), {}, watch(asked));
          await ready(page);
          await still(page);
          check(`joined photo: off, ${id} loads no photo`, asked.length === 0 && (await other(page)).photo === 'none', asked.join(' '));
          const off = await shot(page);
          await click(page);
          await page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.photo === 'ready'), id, { timeout: 60000 });
          await still(page);
          check(`joined photo: the switch loads the photo of ${id} and draws it`, asked.filter((u) => photoUrl.test(u)).length === 1 && !off.equals(await shot(page)) && !asked.some((u) => u.includes(`/towns/${id}/ortho/`)), asked.join(' '));
          await click(page);
          await still(page);
          check(`joined photo: off again, ${id} is drawn as before`, off.equals(await shot(page)));
          check(`joined photo: no console errors (${id}, switch)`, errors.length === 0, errors.join(' | '));
          await context.close();
        }
        {
          const { context, page } = await openView(browser, url, hash(edge - side * 150, ON), {}, (p) => void p.route(`**/towns/${id}/${there.files.ortho.path}*`, (r) => r.abort()));
          await page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.photo === 'failed'), id, { timeout: 60000 });
          await still(page);
          const failed = await shot(page);
          const okState = (await other(page)).state === 'ready' && (await page.isHidden('#toast')) && (await page.isHidden('#message')) && (await state(page)).ortho === true;
          await click(page);
          await still(page);
          check(`joined photo: a failed photo leaves ${id} as it is without a photo`, okState && failed.equals(await shot(page)));
          await context.close();
        }
        for (const [label, layers, on] of [['off', OFF, false], ['on', ON, true]]) {
          const asked = [];
          const { context, page, errors } = await openView(browser, url, hash(edge - side * 250, layers), {}, watch(asked));
          await ready(page);
          await still(page);
          await panTo(page, edge + side * 400);
          const s1 = await arrived(page, id);
          await page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.state === 'ready'), town, { timeout: 120000 });
          await still(page);
          const n1 = (await others(page)).find((o) => o.id === town).photo;
          const [, dt] = [].concat(there.size_m, there.size_m);
          await panTo(page, (-side * dt) / 2 - side * 300);
          const s2 = await arrived(page, town);
          check(`joined photo: ${label} stays ${label} from ${town} to ${id} and back`, !!s1.ortho === on && !!s2.ortho === on && n1 === (on ? 'ready' : 'none') && (on ? s1.fx?.ortho === 70 && s1.fx?.orthoSat === 35 : asked.length === 0), `${JSON.stringify([s1.ortho, s1.fx, s2.ortho, n1])} ${on ? '' : asked.join(' ')}`);
          check(`joined photo: no console errors (${id}, crossing, ${label})`, errors.length === 0, errors.join(' | '));
          await context.close();
        }
      }
      // a neighbour that does not load: the page behaves as without the join
      {
        const { context, page, errors } = await openView(browser, url, hash(edge - side * 250), {}, (p) => void p.route(`**/towns/${id}/overview.glb*`, (r) => r.abort()));
        await page.waitForFunction((i) => window.__town.join.info().others.some((o) => o.id === i && o.state === 'failed'), id, { timeout: 60000 });
        await panTo(page, edge + side * 400).catch(() => {});
        await page.waitForTimeout(1500);
        const s = await state(page);
        check(`joined: ${id} fails to load: ${town} stays, the target stays at its edge`, s.town === town && s.cz * side <= (d + manifest.buffer_m) / 2 + 0.1, JSON.stringify(s));
        const bad = errors.filter((e) => !/Failed to load resource/.test(e));
        check(`joined: ${id} fails to load without an error of the viewer`, bad.length === 0 && (await page.isHidden('#toast')) && (await page.isHidden('#message')), bad.join(' | '));
        await context.close();
      }
    }
  }

  // 143. Street names (brief 143, contract v2.63): the search finds a street and moves there; the names are off at the start; the switch shows them, the link
  // and the next page keep it. The street of the check: one line of about 300 m, with a name that no other street has.
  if (manifest.files?.streets) {
    const all = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', town, manifest.files.streets.path), 'utf8')).streets;
    const length = (l) => l.reduce((a, _, i) => (i >= 2 && i % 2 === 0 ? a + Math.hypot(l[i] - l[i - 2], l[i + 1] - l[i - 1]) : a), 0);
    const count = new Map();
    for (const s of all) count.set(s.name, (count.get(s.name) ?? 0) + 1);
    const pick = all.filter((s) => s.lines.length === 1 && count.get(s.name) === 1 && s.name.length < 30)
      .sort((a, b) => Math.abs(length(a.lines[0]) - 300) - Math.abs(length(b.lines[0]) - 300))[0] ?? all[0];
    const xs = pick.lines.flatMap((l) => l.filter((_, i) => i % 2 === 0));
    const zs = pick.lines.flatMap((l) => l.filter((_, i) => i % 2 === 1));
    const mid = [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...zs) + Math.max(...zs)) / 2];
    const shown = (page) => page.evaluate(() => window.__town.streets.shown());
    const panel = async (page) => {
      if (!(await page.isVisible('#layers'))) await page.click('#btn-layers');
    };
    const { context, page, errors } = await openView(browser, url, `#t=${town}`);
    await page.keyboard.press('Shift');
    await settle(page);
    check('streets: the names are off at the start', !(await state(page)).streetsOn && (await shown(page)).length === 0 && !page.url().includes('streets'), page.url());
    await page.click('#btn-search');
    await page.fill('#search-input', pick.name);
    await page.waitForFunction(() => [...document.querySelectorAll('#search-list li small')].some((e) => e.textContent.startsWith('Stradă')), null, { timeout: 30000 });
    const first = await page.textContent('#search-list li');
    check('streets: the search finds a street', first.startsWith(pick.name) && first.includes('Stradă'), first);
    await page.locator('#search-list li', { hasText: 'Stradă' }).first().click();
    check('streets: the line of the street is marked', await page.evaluate(() => window.__town.streets.marked()));
    await settle(page);
    const st = await state(page);
    check('streets: the view moves to the middle of the street', Math.hypot(st.cx - mid[0], st.cz - mid[1]) < 40, `${st.cx.toFixed(0)},${st.cz.toFixed(0)} want ${mid.map(Math.round)}`);
    check('streets: the search shows no names while the switch is off', (await shown(page)).length === 0);
    await panel(page);
    await page.click('#layers [data-key="streets"] input');
    await page.waitForFunction(() => window.__town.streets.shown().length > 0, null, { timeout: 30000 }).catch(() => {});
    await settle(page);
    if (all.length < 5 && !(await shown(page)).length) { // a village with two named streets: no place for the name here, so look at the home view
      await page.click('#btn-home');
      await settle(page);
      await page.waitForFunction(() => window.__town.streets.shown().length > 0, null, { timeout: 30000 }).catch(() => {});
    }
    const names = await shown(page);
    check('streets: names show, none upside down', names.length > 0 && names.every((n) => Math.abs(n.angle) <= 95), `${names.length}: ${names.slice(0, 6).map((n) => n.name).join('; ')}`);
    // measured at full resolution: the band of the letters is inside the limits
    const covered = await page.evaluate(() => window.__town.streets.cover().filter((n) => !n.fits).map((n) => n.name));
    check('streets: no name lies on a roof or a wood', covered.length === 0, covered.join('; '));
    check('streets: a name shows once in 400 px', names.every((a, i) => names.every((b, j) => i === j || a.name !== b.name || Math.hypot(a.x - b.x, a.y - b.y) >= 399)));
    await page.mouse.click(2, 400);
    check('streets: a click removes the mark', !(await page.evaluate(() => window.__town.streets.marked())));
    await page.keyboard.press('Escape');
    // a small pan keeps the names at their places on the ground
    await settle(page);
    const before = await shown(page);
    await page.keyboard.press('ArrowRight');
    await settle(page);
    const after = await shown(page);
    const kept = before.filter((b) => after.some((a) => a.name === b.name));
    check('streets: a small pan keeps most names', before.length === 0 || kept.length >= before.length * 0.5, `${kept.length} of ${before.length}`);
    // a turn takes the names away until the view rests (brief 146)
    const turned = await page.evaluate(() => new Promise((r) => {
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'e', bubbles: true }));
      requestAnimationFrame(() => requestAnimationFrame(() => r({ away: document.getElementById('street-names').classList.contains('turned'), shown: window.__town.streets.shown().length })));
    }));
    check('streets: the names are away while the camera turns', turned.away && turned.shown === 0, JSON.stringify(turned));
    await settle(page);
    check('streets: the names are back when the view rests', !(await page.evaluate(() => document.getElementById('street-names').classList.contains('turned'))) && (await shown(page)).length > 0);
    await page.waitForFunction(() => location.hash.includes('streets'), null, { timeout: 5000 }).catch(() => {});
    check('streets: the link holds the on state', page.url().includes('streets'), page.url());
    await page.reload();
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    await settle(page);
    await page.waitForFunction(() => window.__town.streets.shown().length > 0, null, { timeout: 30000 }).catch(() => {});
    check('streets: a reload keeps them on', (await state(page)).streetsOn === true && (await shown(page)).length > 0);
    const next = await context.newPage();
    await next.goto(`${url}#t=${town}`);
    await next.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    check('streets: the next page keeps the switch', (await state(next)).streetsOn === true);
    await next.close();
    await panel(page);
    await page.click('#layers [data-key="streets"] input');
    await settle(page);
    await page.waitForFunction(() => !location.hash.includes('streets'), null, { timeout: 5000 }).catch(() => {});
    check('streets: the switch hides the names', (await shown(page)).length === 0 && (await page.locator('#street-names > *').count()) === 0 && !page.url().includes('streets'), page.url());
    check('streets: no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
  }
  // 153. The trial search bar (brief 153): `?bara=1` and `?bara=2`, off without the switch, kept for the session, no bar at 700 px or less.
  for (const n of [1, 2]) {
    const { context, page, errors } = await openView(browser, url, `?bara=${n}#t=${town}`, { viewport: { width: 1280, height: 720 } });
    const look = () => page.evaluate(() => {
      const box = (s) => { const e = document.querySelector(s); const r = e?.getBoundingClientRect(); return r && r.height ? [r.left, r.top, r.right, r.bottom].map(Math.round) : null; };
      return { field: box('#search.bar input'), list: box('#search-list'), button: box('#btn-search'), controls: box('#controls'), title: box('#town-btn'), links: box('#scene-links'), credit: box('#credit-line'), card: box('#card'), focus: document.activeElement?.id };
    });
    const apart = (a, b) => !a || !b || a[2] <= b[0] || b[2] <= a[0] || a[3] <= b[1] || b[3] <= a[1];
    const at = await look();
    check(`bar ${n}: the field shows, the button does not`, !!at.field && !at.button && !at.list && (await page.getAttribute('#search-input', 'placeholder')) === 'Caută o stradă sau un loc', JSON.stringify(at));
    check(`bar ${n}: the field is clear of the name, the links, the controls and the credit line`, [at.title, at.links, at.controls, at.credit].every((b) => apart(at.field, b)), JSON.stringify(at));
    check(`bar ${n}: no street data before the first focus`, await page.evaluate(() => !performance.getEntriesByType('resource').some((e) => e.name.includes('streets.json'))));
    await page.keyboard.press('/');
    await page.keyboard.type('qqzzxx');
    const open = await look();
    check(`bar ${n}: the key / focuses the field and the list opens`, open.focus === 'search-input' && !!open.list && (await page.textContent('#search-list')) === 'Nimic găsit', JSON.stringify(open));
    await page.fill('#search-input', 'a');
    const full = await look();
    check(`bar ${n}: the list is clear of the field, the name and the controls`, [full.field, full.title, full.controls].every((b) => apart(full.list, b)) && full.list[1] >= 0 && full.list[3] <= 720, JSON.stringify(full));
    await page.keyboard.press('Escape');
    const shut = await look();
    check(`bar ${n}: Escape closes the list, the field stays`, !shut.list && !!shut.field && shut.focus !== 'search-input', JSON.stringify(shut));
    await page.click('#search-input');
    const nf = Object.values(buildingsFile).find((b) => b.name && !b.parent && b.centroid);
    if (nf) {
      await page.fill('#search-input', nf.name);
      await page.keyboard.press('Enter');
      await settle(page);
      const card = await look();
      check(`bar ${n}: a result opens the card, clear of the field`, !!card.card && !card.list && apart(card.field, card.card), JSON.stringify(card));
    }
    await page.goto(`${url}#t=${town}`);
    await page.reload();
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    check(`bar ${n}: the switch stays for the session`, !!(await look()).field);
    await page.setViewportSize({ width: 390, height: 800 });
    await page.waitForFunction(() => !document.querySelector('#search.bar'), null, { timeout: 5000 }).catch(() => {});
    const phone = await look();
    check(`bar ${n}: a phone has the button and no bar`, !phone.field && !!phone.button && (await page.evaluate(() => document.getElementById('search').hidden)), JSON.stringify(phone));
    check(`bar ${n}: no console errors`, errors.length === 0, errors.join(' | '));
    await context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
console.log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exit(failures ? 1 : 0);
