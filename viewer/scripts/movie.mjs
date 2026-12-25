// A teaser film of the project: the start page, flights through towns in the three looks, monument pages with one, two and three panes.
// Each frame is set and captured on its own (no real time), then piped to ffmpeg. One mp4 for each part, then one film with cross-fades.
//
//   node scripts/movie.mjs                      # desktop, 1920 x 1080
//   FORMAT=portrait node scripts/movie.mjs      # 1080 x 1920
//   ONLY=brasov,port node scripts/movie.mjs     # only these segments (the film is not joined)
//   STILLS=1 node scripts/movie.mjs             # pictures at the keys of each segment, to tune the cameras
//   JOIN=1 node scripts/movie.mjs               # only join the segments that exist
// Env: ROOT + URL (film another checkout through its running dev server), OUT (folder, default on the external volume),
// FPS (30), DPR (2: drawn at twice the size, then scaled down), DEBUG=1.
// Monument models are build output: a file that the checkout does not have comes from MODELS (another checkout's experiments/).
import { spawn, execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from 'playwright';
import { startServer, viewerDir } from './lib.mjs';

const FORMAT = process.env.FORMAT === 'portrait' ? 'portrait' : 'desktop';
const [W, H] = FORMAT === 'portrait' ? [1080, 1920] : [1920, 1080];
const P = FORMAT === 'portrait';
const FPS = Number(process.env.FPS ?? 30);
const STILLS = !!process.env.STILLS;
const DPR = Number(process.env.DPR ?? (STILLS ? 1 : 2));
const OUT = process.env.OUT ?? `/Volumes/geana/NAS-devbox/3d-cities/work/movie/${FORMAT}`;
const ROOT = process.env.ROOT ?? viewerDir;      // the viewer/ folder of the checkout that the film shows
const URL0 = process.env.URL;                    // a dev server of that checkout that runs already; without it the script starts one on ROOT
const MODELS = process.env.MODELS ?? join(viewerDir, '../.claude/worktrees/ortho-start/experiments');
const ONLY = process.env.ONLY?.split(',');
const SPEED = Number(process.env.SPEED ?? 2);      // the film runs this many times faster than the seconds of the story
const FADE = 0.8;       // seconds of cross-fade into a segment; `fade` of a segment replaces it (a short shot: 0.4)
const debug = (...a) => process.env.DEBUG && console.log(...a);

// ---- the story, in film order. `id` names the files; `town` is the scene (default: the id).
// A town key: t (seconds), b bearing, p tilt, z zoom, c [x, z]. The bearing may pass 360: the turn goes on.
//   `aim`: a building id to hold at the screen point `at` (fractions, default [0.5, 0.45]) in place of `c`; the script finds `c`.
//   `zf`: zoom factor for the portrait film. `passes`: [look, start second] or [name, look, layers of the link `l=`, start second]; the same flight is rendered in each look and one fades into the next.
// A monument: `flight` goes through the preset views of the page ([second, preset index]); `passes` are [name, address, start second]:
//   the same flight with another look or another number of panes. `mix`: seconds of fade between two passes.
const ORTHO = 'ortho:66,orthosat:66,relief:0';      // the aerial photo on the ground, as the owner's link of the harbour
const STORY = [
  { kind: 'landing', id: 'landing', pins: ['suceava', 'fagaras'] },
  { kind: 'town', id: 'brasov', fade: 0.5, mix: 1.0, passes: [['clay', 0], ['mesh', 1.7], ['normal', 4.5]], keys: [
    { t: 0, b: 0, p: 30, z: 1.6, c: [-40, 40] },
    { t: 2.5, b: 55, p: 26, z: 3.6, aim: 5630 },                  // Biserica Neagră
    { t: 5, b: 140, p: 30, z: 3.2, aim: 5624, at: [0.5, 0.5] },   // Casa Sfatului
    { t: 7.5, b: 205, p: 36, z: 1.5, c: [0, 0] },
  ] },
  { kind: 'monument', id: 'cetatuia-brasov', mix: 0.6, flight: [[0, 0], [2, 2], [4, 3], [6, 4]], passes: [
    ['one', 'cetatuia-brasov/model&m=clay', 0],
    ['two', 'cetatuia-brasov/model&m=clay&cmp=model.mesh', 1.8],
    ['three', 'cetatuia-brasov/model&m=clay&cmp=model.mesh,model', 3.6],
  ] },
  { kind: 'town', id: 'sighisoara', mix: 0.8, passes: [['mesh', 0], ['clay', 1.3]], keys: [
    { t: 0, b: 150, p: 34, z: 1.6, c: [30, 40] },
    { t: 1.5, b: 205, p: 23, z: 4.2, aim: 2486, at: [0.5, 0.3] },   // Turnul cu Ceas
    { t: 3, b: 255, p: 28, z: 2.6, c: [0, 70] },
  ] },
  // short shots: one landmark for each town
  { kind: 'town', id: 'cluj', mix: 0.7, passes: [['clay', 0], ['normal', 0.9]], keys: [
    { t: 0, b: 200, p: 26, z: 2.6, aim: 1780 },                   // Biserica Sfântul Mihail
    { t: 2.6, b: 262, p: 23, z: 4.2, aim: 1780 },
  ] },
  { kind: 'town', id: 'timisoara', mix: 0.7, passes: [['normal', 0], ['mesh', 0.9]], keys: [
    { t: 0, b: 40, p: 27, z: 2.4, c: [-10, -100] },               // Piața Unirii, then Domul Sfântul Gheorghe
    { t: 2.6, b: 105, p: 24, z: 4, aim: 1034 },
  ] },
  { kind: 'town', id: 'iasi', mix: 0.7, passes: [['normal', 0], ['clay', 1.0]], keys: [
    { t: 0, b: 140, p: 25, z: 2.4, aim: 3163 },                   // Palatul Culturii
    { t: 2.6, b: 205, p: 23, z: 3.6, aim: 3163 },
  ] },
  // the harbour: the wide view with and without the aerial photo, the cranes, then the peninsula and the casino
  { kind: 'town', id: 'port', town: 'constanta-port', whip: 0.35, mix: 0.8, passes: [
    ['photo', 'normal', ORTHO, 0], ['plain', 'normal', '', 1.6], ['photo2', 'normal', ORTHO, 3.4], ['plain2', 'normal', '', 8.6],
  ], keys: [
    { t: 0, b: 315.7, p: 22.9, z: 0.514, c: [-1190, -4031] },
    { t: 3.5, b: 335, p: 23, z: 0.8, c: [-1500, -3900] },
    { t: 6.5, b: 380, p: 24, z: 3.2, c: [-1900, -3350] },            // the cranes of the north quays
    { t: 9, b: 430, p: 26, z: 1.7, c: [-1350, -4350] },
    { t: 11.5, b: 495, p: 23, z: 6, aim: 2, at: [0.5, 0.52] },
    { t: 14, b: 525, p: 24, z: 7.5, aim: 2, at: [0.5, 0.52] },                      // Cazinoul
  ] },
  { kind: 'town', id: 'ct-ovidiu', town: 'constanta', fade: 0.4, passes: [['mesh', 0]], keys: [
    { t: 0, b: 190, p: 22, z: 6.5, aim: 791, at: [0.5, 0.6] },    // Statuia lui Ovidiu, the museum behind it
    { t: 1.8, b: 228, p: 22, z: 8, aim: 791, at: [0.5, 0.6] },
  ] },
  { kind: 'town', id: 'bucegi', mix: 0.7, passes: [['normal', 0], ['mesh', 0.9]], keys: [
    { t: 0, b: 285, p: 22, z: 0.22, c: [800, -1500] },
    { t: 2.5, b: 330, p: 27, z: 0.38, c: [400, -1300] },
  ] },
  { kind: 'monument', id: 'cetatea-fagaras', mix: 0.8, flight: [[0, 0], [1.75, 4], [3.5, 3]], passes: [
    ['mesh', 'cetatea-fagaras&m=mesh', 0],
    ['normal', 'cetatea-fagaras', 1.5],
  ] },
  { kind: 'end', id: 'end' },
];

// ---- a smooth path through keys [{t, v: [numbers]}] (cubic Hermite). The camera moves at both ends too:
// a cross-fade between two moving pictures reads as one flight.
function spline(K) {
  const slope = (i, c) => (i === 0 ? (K[1].v[c] - K[0].v[c]) / (K[1].t - K[0].t) : i === K.length - 1 ? (K[i].v[c] - K[i - 1].v[c]) / (K[i].t - K[i - 1].t)
    : ((K[i + 1].v[c] - K[i].v[c]) / (K[i + 1].t - K[i].t) + (K[i].v[c] - K[i - 1].v[c]) / (K[i].t - K[i - 1].t)) / 2);
  return (t) => {
    let i = 0;
    while (i < K.length - 2 && t > K[i + 1].t) i++;
    const a = K[i], b = K[i + 1], h = b.t - a.t, s = Math.min(1, Math.max(0, (t - a.t) / h));
    return a.v.map((x, c) => (2 * s ** 3 - 3 * s ** 2 + 1) * x + (s ** 3 - 2 * s ** 2 + s) * h * slope(i, c) + (-2 * s ** 3 + 3 * s ** 2) * b.v[c] + (s ** 3 - s ** 2) * h * slope(i + 1, c));
  };
}
// The flight is fast at both ends of a segment and slow in the middle: the change of scene reads as one sweep.
const WHIP = 0.65;      // speed at the ends: 1 + WHIP times the mean; in the middle: 1 - WHIP times
const whip = (seg, end) => (t) => t + ((seg.whip ?? WHIP) * end * Math.sin((2 * Math.PI * t) / end)) / (2 * Math.PI);
const ease = (k) => (k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2);
const hashOf = (id, v, zf = 0.8, l) => `${l === undefined ? '' : `l=${l}&`}t=${id}&b=${(((v.b % 360) + 360) % 360).toFixed(3)}&p=${Math.min(80, Math.max(20, v.p)).toFixed(3)}&z=${(v.z * (P ? zf : 1)).toFixed(4)}&c=${v.cx.toFixed(2)},${v.cz.toFixed(2)}`;
/** The frame numbers of pass `i`: from its start to the end of the fade into the next pass, or to the end of the segment. */
function windowOf(seg, i, end) {
  const from = seg.passes[i].at(-1), to = i + 1 < seg.passes.length ? seg.passes[i + 1].at(-1) + (seg.mix ?? 1) : end;
  return [Math.round((from / SPEED) * FPS), Math.round((to / SPEED) * FPS)];
}

// ---- ffmpeg: frames in through a pipe, one mp4 out
function encoder(name) {
  const file = join(OUT, `${name}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-',
    '-vf', `scale=${W}:${H}:flags=lanczos`, '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((ok, no) => ff.on('close', (c) => (c ? no(new Error(`ffmpeg ${c}`)) : ok(file))));
  let n = 0;
  return {
    async add(buf, times = 1) { for (let i = 0; i < times; i++) { n++; if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r)); } },
    async end() { ff.stdin.end(); await done; console.log(`${name}: ${n} frames, ${(n / FPS).toFixed(1)} s`); return file; },
  };
}
const shot = (page) => page.screenshot({ type: 'jpeg', quality: 95 });
const still = (page, name) => page.screenshot({ path: join(OUT, `still-${name}.jpg`), type: 'jpeg', quality: 85 });
const raf2 = (page) => page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));

// ---- the pointer of the film (the real one does not show in a screenshot)
const CURSOR = `(() => { const c = document.createElement('div'); c.id = 'mv-cursor';
  c.innerHTML = '<svg width="34" height="34" viewBox="0 0 24 24"><path d="M5 2.5v17l4.6-4.3 2.9 6.6 2.7-1.2-2.9-6.5h6.2z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:99999;pointer-events:none;display:none;filter:drop-shadow(0 2px 3px rgb(0 0 0/.5))';
  (document.getElementById('landing') ?? document.body).append(c); // the start page hides the other children of body
  window.mvCursor = (x, y) => { c.style.display = 'block'; c.style.transform = 'translate(' + x + 'px,' + y + 'px)'; };
  // the hover of a map pin, by frame: the miniature grows and its colour picture comes
  window.mvHover = (key, k) => { const a = document.querySelector('.country [data-pin="' + key + '"], .country [data-pins~="' + key + '"]'); if (!a) return;
    const m = a.querySelector('.mini'), col = a.querySelector('.col'); a.style.zIndex = k > 0 ? 3 : '';
    if (m) { m.style.scale = 1 + 0.22 * k; m.style.translate = '0 ' + (-4 * k) + 'px'; } if (col) col.style.opacity = k; }; })()`;

// ---- the start page: the pointer visits two places on the country map, then the page scrolls to its last card, faster and faster
async function landing(page, url, seg) {
  await page.goto('about:blank');
  await page.goto(url);
  await page.waitForSelector('.atlas a.card');
  const max = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
  // the pictures load near the screen: walk the page once, then wait for all of them
  for (let y = 0; y <= max + H; y += H / 2) { await page.evaluate((y) => scrollTo(0, y), y); await page.waitForTimeout(150); }
  await page.waitForLoadState('networkidle');
  await page.waitForFunction(() => [...document.querySelectorAll('.atlas img')].every((i) => i.complete && i.naturalWidth));
  await page.evaluate(() => { scrollTo(0, 0); document.documentElement.style.scrollBehavior = 'auto'; });
  // a pin loads its colour picture at the first real hover
  const pins = [];
  for (const key of seg.pins ?? []) {
    const a = page.locator(`.country [data-pin="${key}"], .country [data-pins~="${key}"]`).first();
    if (!(await a.count())) { console.log('no pin for', key); continue; }
    await a.hover();
    await a.locator('.col.in').waitFor({ state: 'attached', timeout: 5000 }).catch(() => console.log('no colour picture for', key));
    const box = await a.locator('.mini').boundingBox();
    pins.push({ key, at: [box.x + box.width * 0.55, box.y + box.height * 0.6] });
  }
  await page.mouse.move(20, 24);      // the sea of the country map: nothing under the real pointer
  await page.mouse.move(24, 30);
  await page.addStyleTag({ content: '.atlas img, .country .mini, .country .col { transition: none !important } .pin-list, #street-names { display: none !important }' });
  await page.evaluate(() => { document.activeElement?.blur?.(); scrollTo(0, 0); });
  await page.evaluate(CURSOR);
  await page.waitForTimeout(600);
  await raf2(page);
  if (seg.kind === 'end') { if (STILLS) return; const enc = encoder(seg.id); await enc.add(await shot(page), Math.round(1.4 * FPS)); return enc.end(); }
  if (STILLS) { for (const p of pins) { await page.evaluate(([p]) => { window.mvCursor(...p.at); window.mvHover(p.key, 1); }, [p]); await still(page, `landing-${p.key}`); await page.evaluate((k) => window.mvHover(k, 0), p.key); } return; }
  const enc = encoder(seg.id);
  let at = [W * 0.3, H * 0.62];
  await page.evaluate((p) => window.mvCursor(...p), at);
  await enc.add(await shot(page), Math.round((0.3 / SPEED) * FPS));
  for (const [i, p] of pins.entries()) {
    const n = Math.round((0.45 / SPEED) * FPS), before = pins[i - 1];
    for (let f = 1; f <= n; f++) {      // on the way: the place before lets go, this one answers near the end
      const k = ease(f / n);
      await page.evaluate(([x, y, key, on, old, off]) => { window.mvCursor(x, y); window.mvHover(key, on); if (old) window.mvHover(old, off); },
        [at[0] + (p.at[0] - at[0]) * k, at[1] + (p.at[1] - at[1]) * k, p.key, Math.max(0, (f / n - 0.6) / 0.4), before?.key ?? null, Math.max(0, 1 - (f / n) * 2.5)]);
      await enc.add(await shot(page));
    }
    at = p.at;
    await enc.add(await shot(page), Math.round((0.35 / SPEED) * FPS));
  }
  const n = Math.round((3.4 / SPEED) * FPS), lastPin = pins.at(-1);
  for (let f = 1; f <= n; f++) {
    const k = f / n;
    await page.evaluate(([y, key, off]) => { scrollTo(0, y); if (key) window.mvHover(key, off); if (off === 0) document.getElementById('mv-cursor').style.display = 'none'; }, [max * (0.45 * k + 0.55 * k ** 3), lastPin?.key ?? null, Math.max(0, 1 - k * 6)]);
    await raf2(page);
    await enc.add(await shot(page));
  }
  return enc.end();
}

// ---- a town: the camera goes through the link hash
async function town(page, url, seg) {
  const id = seg.town ?? seg.id;
  const file = JSON.parse(readFileSync(join(ROOT, 'public/towns', id, 'buildings.json'), 'utf8')).buildings;
  for (const k of seg.keys) if (k.aim !== undefined) k.c ??= [...file[k.aim].centroid];
  const end = seg.keys.at(-1).t, warp = whip(seg, end);
  for (const [i, pass] of seg.passes.entries()) {
    const name = pass[0], look = pass.length > 2 ? pass[1] : pass[0], l = pass.length > 2 ? pass[2] : undefined;
    await page.goto(url);      // the look comes from the settings of the visitor (prefs.ts)
    await page.evaluate((look) => localStorage.setItem('ro3d-view', JSON.stringify({ look })), look);
    await page.goto('about:blank');
    await page.goto(`${url}#${hashOf(id, { ...seg.keys[0], cx: seg.keys[0].c[0], cz: seg.keys[0].c[1] }, seg.zf, l)}`);
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 180000 });
    await page.evaluate(() => window.__town.tilesIdle());
    const go = async (h) => {
      await page.evaluate((h) => new Promise((ok) => {
        if (location.hash === h) return ok();
        addEventListener('hashchange', () => ok(), { once: true });
        location.hash = h;
      }), h);
      await page.waitForFunction(() => window.__town.quiet(), null, { polling: 'raf', timeout: 120000 });
      await raf2(page);
    };
    // a key with `aim`: move the view centre until the building stands at its screen point
    for (const k of seg.keys) {
      if (k.aim === undefined || k.done) continue;
      const view = () => `#${hashOf(id, { ...k, cx: k.c[0], cz: k.c[1] }, seg.zf, l)}`, b = (k.b * Math.PI) / 180, [fx, fy] = k.at ?? [0.5, 0.45];
      const where = async () => { await go(view()); return page.evaluate((f) => window.__town.screenOf(f), k.aim); };
      const a = await where();
      k.c[0] += 20 * Math.cos(b); k.c[1] += 20 * Math.sin(b);          // 20 m to the right gives the scale
      const a2 = await where();
      const mpp = a && a2 ? 20 / Math.abs(a2[0] - a[0]) : 0;
      for (let j = 0; mpp && j < 5; j++) {
        const q = await where();
        if (!q) break;
        const dx = q[0] - fx * W, dy = q[1] - fy * H;
        if (Math.hypot(dx, dy) < 6) break;
        const right = dx * mpp, ahead = (-dy * mpp) / Math.sin((k.p * Math.PI) / 180);
        k.c[0] += Math.cos(b) * right + Math.sin(b) * ahead; k.c[1] += Math.sin(b) * right - Math.cos(b) * ahead;
      }
      k.done = true;
      debug(seg.id, 'aim', k.aim, k.c.map((v) => v.toFixed(1)).join(','));
    }
    const at = spline(seg.keys.map((k) => ({ t: k.t, v: [k.b, k.p, Math.log(k.z), k.c[0], k.c[1]] })));
    const set = (t) => { const v = at(t); return go(`#${hashOf(id, { b: v[0], p: v[1], z: Math.exp(v[2]), cx: v[3], cz: v[4] }, seg.zf, l)}`); };
    if (STILLS) { for (const [j, k] of seg.keys.entries()) { await set(k.t); await still(page, `${seg.id}-${name}-${j}`); } continue; }
    const enc = encoder(`${seg.id}-${name}`), [f0, f1] = windowOf(seg, i, end);
    for (let f = f0; f <= f1; f++) { await set(warp((f * SPEED) / FPS)); await enc.add(await shot(page)); }
    await enc.end();
  }
}

// ---- a monument page: the camera flies through the preset views of the page, as its own buttons do
async function monument(page, url, seg) {
  const end = seg.flight.at(-1)[0], warp = whip(seg, end);
  for (const [i, [name, hash]] of seg.passes.entries()) {
    await page.goto('about:blank');
    await page.goto(`${url}scene/#${hash}`);
    await page.waitForFunction(() => window.ready === true && window.lined === true, null, { timeout: 180000 });
    await page.waitForTimeout(1000); // the fade of the first picture
    // the pose of each preset in this layout (the page fits the distance to the pane), as a turn round its target
    const poses = await page.evaluate((views) => {
      const { C, O } = app.G; O.enableDamping = false;
      const out = views.map((v) => { app.view(v, false); return [...C.position.toArray(), ...O.target.toArray(), C.fov]; });
      app.view(views[0], false);      // the sun of the first view stays for the whole flight
      return out;
    }, seg.flight.map((f) => f[1]));
    let last = null;
    const keys = poses.map((q, j) => {
      const d = [q[0] - q[3], q[1] - q[4], q[2] - q[5]], n = Math.hypot(...d);
      let az = Math.atan2(d[0], d[2]);
      if (last !== null) az = last + Math.atan2(Math.sin(az - last), Math.cos(az - last));      // the short way round
      last = az;
      return { t: seg.flight[j][0], v: [az, Math.asin(d[1] / n), Math.log(n), q[3], q[4], q[5], q[6]] };
    });
    const at = spline(keys);
    const set = (t) => page.evaluate(([az, el, ln, x, y, z, fov]) => {
      const { C, O } = app.G, n = Math.exp(ln), e = Math.min(1.5, Math.max(0.03, el));
      C.fov = fov; C.updateProjectionMatrix();
      O.target.set(x, y, z);
      C.position.set(x + n * Math.cos(e) * Math.sin(az), y + n * Math.sin(e), z + n * Math.cos(e) * Math.cos(az));
      O.update(); app.frame();
      return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    }, at(t));
    if (STILLS) { for (const [j, t] of (i ? [seg.passes[i].at(-1), end] : seg.flight.map((f) => f[0])).entries()) { await set(t); await page.waitForTimeout(250); await still(page, `${seg.id}-${name}-${j}`); } continue; }
    const enc = encoder(`${seg.id}-${name}`), [f0, f1] = windowOf(seg, i, end);
    for (let f = f0; f <= f1; f++) { await set(warp((f * SPEED) / FPS)); await enc.add(await shot(page)); }
    await enc.end();
  }
}

// ---- the passes of a segment become one clip: each pass fades into the next while both show the same flight
function blend(seg) {
  const ins = seg.passes.map(([name]) => join(OUT, `${seg.id}-${name}.mp4`)), out = join(OUT, `${seg.id}.mp4`);
  if (!ins.every(existsSync)) return;
  let graph = '', last = '0:v';
  for (let i = 1; i < ins.length; i++) { graph += `[${last}][${i}:v]xfade=transition=fade:duration=${(seg.mix ?? 1) / SPEED}:offset=${seg.passes[i].at(-1) / SPEED}[m${i}];`; last = `m${i}`; }
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...ins.flatMap((f) => ['-i', f]), '-filter_complex', `${graph}[${last}]format=yuv420p[out]`, '-map', '[out]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', out], { stdio: 'inherit' });
}

// ---- join: each segment fades into the next; the film ends on the start page and fades to black
function joinFilm(segs) {
  const files = segs.map((s) => join(OUT, `${s.id}.mp4`));
  const dur = files.map((f) => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString()));
  let graph = '', last = '0:v', at = 0;
  for (let i = 1; i < files.length; i++) {
    const fade = (segs[i].fade ?? FADE) / SPEED;
    at += dur[i - 1] - fade;
    graph += `[${last}][${i}:v]xfade=transition=fade:duration=${fade}:offset=${at.toFixed(3)}[x${i}];`;
    last = `x${i}`;
  }
  const total = at + dur.at(-1);
  graph += `[${last}]fade=t=out:st=${(total - 0.8).toFixed(3)}:d=0.8,format=yuv420p[out]`;
  const film = join(OUT, `3dro-${FORMAT}.mp4`);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...files.flatMap((f) => ['-i', f]), '-filter_complex', graph, '-map', '[out]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-movflags', '+faststart', film], { stdio: 'inherit' });
  console.log(`film: ${film}, ${total.toFixed(1)} s`);
}

// ---- run
mkdirSync(OUT, { recursive: true });
const want = (id) => !ONLY || ONLY.includes(id);
if (!process.env.JOIN) {
  const { server, url } = URL0 ? { server: { close() {} }, url: URL0 } : await startServer(5210);
  const browser = await chromium.launch({ headless: true, args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--enable-webgl'] });
  try {
    const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR });
    const page = await context.newPage();
    page.on('pageerror', (e) => console.log('page error:', String(e)));
    // a monument model that the checkout does not have
    await page.route(/\/[a-z0-9-]+\/[^?#]+\.(glb|json)(\?.*)?$/, (route) => {
      const [dir, ...rest] = new URL(route.request().url()).pathname.split('/').slice(1);
      const here = join(ROOT, '../experiments', dir, 'site', ...rest), other = join(MODELS, dir, 'site', ...rest);
      if (existsSync(join(ROOT, '../experiments', dir, 'site')) && !existsSync(here) && existsSync(other)) return route.fulfill({ path: other });
      return route.continue();
    });
    for (const seg of STORY) {
      if (!want(seg.id)) continue;
      if (seg.kind === 'town') await town(page, url, seg);
      else if (seg.kind === 'monument') await monument(page, url, seg);
      else await landing(page, url, seg);
    }
  } finally {
    await browser.close();
    await server.close();
  }
}
if (!STILLS && (!ONLY || process.env.JOIN)) {
  for (const seg of STORY) if (seg.passes) blend(seg);
  const missing = STORY.filter((s) => !existsSync(join(OUT, `${s.id}.mp4`)));
  if (missing.length) console.log('not joined, missing:', missing.map((s) => s.id).join(' '));
  else joinFilm(STORY);
}
