// The special projects in one page: list, monument, about. One header, one footer, one canvas; a change of monument, version, view or look loads no new page.
// Address: #<monument>[/<version>][&m=mesh|clay][&cmp=<version>[.<look>],...][&v=<view>|&c=<camera>]; # is the list, #despre the credits.
import { MONUMENTS } from './scenes.js';

const $ = (id) => document.getElementById(id);
const stageBox = $('stage'), canvas = $('view'), last = $('last'), poster = $('poster');
const calm = matchMedia('(prefers-reduced-motion:reduce)'), small = matchMedia('(max-width:700px)');
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const press = (box, on) => { for (const b of box.children) b.setAttribute('aria-pressed', String(on(b))); };
const LOOK_NAMES = [['', 'Normal'], ['mesh', 'Rețea'], ['clay', 'Lut']];

// ---- address
const version = (mon, id) => mon.versions.find((v) => v.id == id);
function read() {
  const [path, ...rest] = decodeURIComponent(location.hash.slice(1)).split('&'), [id, ver] = path.split('/'), q = Object.fromEntries(rest.map((x) => x.split('=')));
  const mon = MONUMENTS.find((m) => m.id == id);
  if (!mon) return { page: id == 'despre' ? 'about' : 'list' };
  const look = (x) => (x == 'mesh' || x == 'clay' ? x : ''), panes = [{ v: version(mon, ver) || mon.versions[0], look: look(q.m) }];
  for (const x of (q.cmp || '').split(',').filter(Boolean).slice(0, 2)) { const [a, b] = x.split('.'); panes.push({ v: version(mon, a) || panes[0].v, look: look(b) }); }
  const cam = (q.c || '').split(',').map(Number);
  return { page: 'scene', mon, panes, cam: cam.length == 7 && cam.every(Number.isFinite) ? cam : null, view: panes[0].v.presets[+q.v - 1] ? +q.v - 1 : null };
}
function write(r) {
  const [a, ...more] = r.panes;
  let h = r.mon.id + (a.v == r.mon.versions[0] ? '' : '/' + a.v.id) + (a.look ? '&m=' + a.look : '');
  if (more.length) h += '&cmp=' + more.map((p) => p.v.id + (p.look ? '.' + p.look : '')).join(',');
  if (r.cam) h += '&c=' + r.cam.map((x) => +x.toFixed(1)).join(',');
  else if (r.view) h += '&v=' + (r.view + 1);
  return '#' + h;
}
const keep = () => history.replaceState(null, '', write(now));
function open(r, push = true) { history[push ? 'pushState' : 'replaceState'](null, '', write(r)); go(r); }

// ---- the drawing side loads with the first monument
let G = null, now = { page: null }, shown = null, dirty = true, flight = null, nav = 0;
const cache = new Map(); // "<monument>/<version>" -> {promise, stage}; the newest last
const redraw = () => { dirty = true; };
async function engine() {
  const [T, { OrbitControls }, S] = await Promise.all([import('three'), import('../biertan/vendor/OrbitControls.js'), import('./stages.js')]);
  if (G) return G;
  const R = new T.WebGLRenderer({ canvas, antialias: true });
  R.setPixelRatio(Math.min(devicePixelRatio, 2));
  R.shadowMap.enabled = true;
  R.shadowMap.type = T.PCFSoftShadowMap;
  const C = new T.PerspectiveCamera(20, 1, 5, 6000), O = new OrbitControls(C, canvas);
  O.maxPolarAngle = 1.54;
  O.dampingFactor = 0.12;
  O.enableDamping = !calm.matches;
  O.addEventListener('change', redraw);
  O.addEventListener('start', () => { flight = null; if (now.view != null) { now.view = null; marks(); } });
  let t;
  O.addEventListener('end', () => { clearTimeout(t); t = setTimeout(() => { if (now.page == 'scene' && now.view == null) { now.cam = pose(); keep(); } }, 500); });
  G = { T, R, C, O, S };
  new ResizeObserver(() => { if (now.page == 'scene') { size(); frame(); } }).observe(stageBox);
  R.setAnimationLoop(() => { if (now.page != 'scene') return; if (flight) flight(); else O.update(); if (dirty) frame(); });
  return G;
}
function stageOf(mon, v) {
  const key = mon.id + '/' + v.id;
  let c = cache.get(key);
  if (c) cache.delete(key);
  else {
    c = {};
    c.promise = engine().then(({ R, C, S }) => S.makeStage(v, { R, C, redraw, small: small.matches, progress: (e) => { if (e.loaded && !c.stage) { c.mb = e.loaded / 1048576; busy(); } } })).then((s) => { c.stage = s; return s; });
    c.promise.catch(() => cache.delete(key));
  }
  cache.set(key, c);
  return c;
}
function trim() { // a few monuments stay ready; the oldest go
  const used = new Set((shown || []).map((p) => p.c)), room = Math.max(used.size, small.matches ? 2 : 4);
  for (const [key, c] of cache) if (cache.size > room && c.stage && !used.has(c)) { cache.delete(key); G.S.freeStage(c.stage); }
}

// ---- panes: side by side on a wide stage, one above the other on a tall one
function rects() {
  const w = stageBox.clientWidth, h = stageBox.clientHeight, n = shown.length, rows = h > w;
  return shown.map((_, i) => (rows ? { x: 0, y: h - (i + 1) * h / n, w, h: h / n } : { x: i * w / n, y: 0, w: w / n, h }));
}
function size() {
  const w = stageBox.clientWidth, h = stageBox.clientHeight;
  $('panes').classList.toggle('rows', h > w);
  stageBox.style.setProperty('--text', $('text').offsetHeight + 'px');
  if (G && w && h) { G.R.setSize(w, h, false); dirty = true; }
}
function frame() {
  if (!shown || !stageBox.clientHeight) return;
  dirty = false;
  const { R, C, O, S } = G, list = rects();
  shown.forEach((p, i) => { if (p.c.stage) S.drawStage(R, p.c.stage, p.look, C, O.target, list[i]); });
  R.setScissorTest(false);
  if (shown.length == 1) moveLabels(list[0]);
}
/** Keep the present picture on top and let it fade, so that nothing jumps. */
function fade(change) {
  if (shown && !stageBox.classList.contains('empty')) {
    frame();
    last.width = canvas.width;
    last.height = canvas.height;
    last.getContext('2d').drawImage(canvas, 0, 0);
    last.className = 'on';
  }
  change();
  frame();
  requestAnimationFrame(() => requestAnimationFrame(() => { last.className = 'off'; }));
}

// ---- camera
const pose = () => [...G.C.position.toArray(), ...G.O.target.toArray(), G.C.fov];
function still() { const { O } = G, d = O.enableDamping; O.enableDamping = false; O.update(); O.enableDamping = d; }
function limits() { const s = shown[0].c.stage; G.O.minDistance = s.min; G.O.maxDistance = s.max; }
function place([x, y, z, a, b, c, fov]) { const { C, O } = G; C.fov = fov; C.updateProjectionMatrix(); O.target.set(a, b, c); C.position.set(x, y, z); O.update(); dirty = true; }
function presetPose(i) {
  const p = now.panes[0].v.presets[i][1], r = rects()[0], wide = shown[0].c.stage.wide, off = G.S.polar(p.az, p.el, p.d * Math.max(1, wide / (r.w / r.h)));
  return [p.t[0] + off.x, p.t[2] + off.y, -p.t[1] + off.z, p.t[0], p.t[2], -p.t[1], p.f];
}
function suns(az, sh) { for (const p of shown) if (p.c.stage && p.c.stage.sun != az) p.c.stage.setSun(az, sh); }
function view(i, fly = true) {
  now.view = i;
  now.cam = null;
  marks();
  if (!shown?.[0].c.stage) return;
  const [, p] = now.panes[0].v.presets[i], to = presetPose(i);
  still();
  if (!fly || calm.matches) { flight = null; suns(p.sun, p.sh); place(to); return; }
  // fly round the monument: turn, height angle and distance change together
  const polarOf = (q) => { const d = [q[0] - q[3], q[1] - q[4], q[2] - q[5]], n = Math.hypot(...d); return [Math.atan2(d[0], -d[2]) * 180 / Math.PI, Math.asin(d[1] / n) * 180 / Math.PI, Math.log(n)]; };
  const turn = (a, b) => ((b - a) % 360 + 540) % 360 - 180, from = pose(), A = polarOf(from), B = polarOf(to), s0 = shown[0].c.stage.sun, t0 = performance.now(), mix = (a, b, k) => a + (b - a) * k;
  if (Math.abs(A[1]) > 85) A[0] = B[0]; // from straight above the direction means nothing
  flight = () => {
    const t = Math.min(1, (performance.now() - t0) / 1000), k = t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2, c = [3, 4, 5].map((j) => mix(from[j], to[j], k));
    const o = G.S.polar(A[0] + turn(A[0], B[0]) * k, mix(A[1], B[1], k), Math.exp(mix(A[2], B[2], k)));
    suns(t == 1 ? p.sun : s0 + turn(s0, p.sun) * k, p.sh);
    place([c[0] + o.x, c[1] + o.y, c[2] + o.z, ...c, mix(from[6], to[6], k)]);
    if (t == 1) flight = null;
  };
}

// ---- header, footer and the texts on the stage
$('bar').append(link('#', 'Toate'), ...MONUMENTS.map((m) => link('#' + m.id, m.name)), Object.assign(link('#despre', 'Despre și credite'), { className: 'about' }));
function link(href, name) { return el('a', { href, textContent: name }); }
function header() {
  const at = now.page == 'scene' ? '#' + now.mon.id : now.page == 'about' ? '#despre' : '#';
  for (const a of $('bar').children) {
    if (a.getAttribute('href') != at) { a.removeAttribute('aria-current'); continue; }
    a.setAttribute('aria-current', 'page');
    $('bar').scrollTo({ left: a.offsetLeft - $('bar').clientWidth / 2 + a.offsetWidth / 2, behavior: calm.matches ? 'auto' : 'smooth' });
  }
}
function busy(text) {
  const c = shown?.length || !now.panes ? null : cache.get(now.mon.id + '/' + now.panes[0].v.id);
  if (text) $('say').textContent = text;
  else if (loading) $('say').textContent = 'Se încarcă modelul…' + (c?.mb ? ' ' + c.mb.toFixed(1).replace('.', ',') + ' MB' : '');
  $('wait').hidden = !loading;
}
let loading = false;
function marks() {
  const v = now.panes[0].v, st = shown?.[0].c.stage;
  press($('views'), (b) => (b.className == 'extra' ? !!st?.extra?.on : +b.dataset.view == now.view));
  if (!loading) $('say').textContent = st?.extra?.on ? st.extra.caption : now.view == null ? '' : v.presets[now.view][2];
}
function chrome() {
  const { mon, panes } = now, many = panes.length > 1, v = panes[0].v;
  document.title = `${v.title}${mon.keep && v != mon.versions[0] ? ', ' + v.name.toLowerCase() : ''} — ro3d`;
  stageBox.dataset.theme = v.theme || 'sky';
  stageBox.classList.toggle('many', many);
  const change = (i, part) => open({ ...now, view: mon.keep || !part.v ? now.view : 0, cam: mon.keep && part.v && now.view == null ? pose() : now.cam, panes: panes.map((p, j) => (j == i ? { ...p, ...part } : mon.keep || !part.v ? p : { ...p, ...part })) }, !!part.v);
  $('panes').className = many ? 'split' : '';
  $('panes').replaceChildren(...panes.map((p, i) => {
    const top = el('div', { className: 'top' }), box = el('div', { className: 'pane' }, top);
    if (many) {
      const pick = (label, list, at, done) => { const s = el('select', { ariaLabel: label }, ...list.map(([id, name]) => el('option', { value: id, textContent: name, selected: id == at }))); s.onchange = () => done(s.value); return s; };
      if (mon.versions.length > 1 && (mon.keep || !i)) top.append(pick('Versiune, partea ' + (i + 1), mon.versions.map((x) => [x.id, x.name]), p.v.id, (id) => change(i, { v: version(mon, id) })));
      top.append(pick('Aspect, partea ' + (i + 1), LOOK_NAMES, p.look, (look) => change(i, { look })));
      if (!cache.get(mon.id + '/' + p.v.id)?.stage) box.append(el('div', { className: 'busy', textContent: 'Se încarcă…' }));
      return box;
    }
    const names = el('div', { className: 'names' }, el('h1', { textContent: v.title })), group = (label, cls, list, at, done) => {
      const g = el('div', { className: 'pick ' + cls, role: 'group', ariaLabel: label }, ...list.map(([id, name]) => el('button', { type: 'button', textContent: name, onclick: () => id != at && done(id) })));
      list.forEach(([id], k) => g.children[k].setAttribute('aria-pressed', String(id == at)));
      return g;
    };
    if (mon.versions.length > 1) names.append(group('Versiune', 'versions', mon.versions.map((x) => [x.id, x.name]), v.id, (id) => change(0, { v: version(mon, id) })));
    top.append(names, group('Aspect', 'looks', LOOK_NAMES, p.look, (look) => change(0, { look })));
    return box;
  }));
  const on = $('panes').querySelector('.versions [aria-pressed=true]');
  if (on) on.parentNode.scrollLeft = on.offsetLeft - on.parentNode.clientWidth / 2 + on.offsetWidth / 2;
  $('views').replaceChildren(...v.presets.map((p, i) => { const b = el('button', { type: 'button', textContent: p[0], onclick: () => { view(i); keep(); } }); b.dataset.view = i; return b; }));
  const extra = shown?.[0].c.stage?.extra;
  if (extra) $('views').append(el('button', { type: 'button', className: 'extra', textContent: extra.name, onclick: async (e) => { const b = e.currentTarget; b.disabled = true; await extra.toggle(); b.disabled = false; if (now.panes.some((p) => p.look)) lines(); marks(); redraw(); } }));
  $('split').replaceChildren(...[1, 2, 3].map((n) => {
    const b = el('button', { type: 'button', title: n == 1 ? 'O singură vedere' : `${n} vederi alăturate`, ariaLabel: n == 1 ? 'O singură vedere' : `${n} vederi alăturate`, onclick: () => split(n) }, el('i', {}, ...Array.from({ length: n }, () => el('s'))));
    b.setAttribute('aria-pressed', String(n == panes.length));
    return b;
  }));
  $('credit').innerHTML = '<a class="all" href="#despre">Toate creditele</a>' + [...new Set(panes.map((p) => p.v))].map((x) => (many && mon.versions.length > 1 && mon.keep ? `<b>${x.name}:</b> ` : '') + x.credit).join(' ');
  legend(!many && v.labels || []);
  marks();
  size();
}
/** 2 or 3 panes: first the other versions of the monument, then the looks. */
function split(n) {
  const { mon, panes } = now, list = panes.slice(0, n), has = (v, look) => list.some((p) => p.v == v && p.look == look), a = panes[0];
  const more = [...(mon.keep ? mon.versions.filter((v) => !v.id.endsWith('-1')).map((v) => ({ v, look: a.look })) : []), ...LOOK_NAMES.map(([look]) => ({ v: a.v, look }))];
  for (const p of more) if (list.length < n && !has(p.v, p.look)) list.push(p);
  open({ ...now, panes: list }, false);
}
let labels = [], hideTimer;
function legend(list) {
  $('legend').hidden = !list.length;
  $('legend').replaceChildren(...list.map((l) => el('li', { textContent: l[0] })));
  labels = list.map((l, i) => ({ b: el('b', { textContent: i + 1 }), at: [l[1], l[3], -l[2]] }));
  $('labels').replaceChildren(...labels.map((l) => l.b));
}
function moveLabels(r) {
  if (!labels.length) return;
  const { T, C } = G;
  for (const l of labels) { const q = new T.Vector3(...l.at).project(C); l.b.style.transform = `translate(${(q.x + 1) * r.w / 2}px,${(1 - q.y) * r.h / 2}px)`; }
  clearTimeout(hideTimer);
  hideTimer = setTimeout(() => { // a number behind a wall goes away
    const meshes = shown?.[0].c.stage?.meshes?.filter((m) => m.name != 'ground') || [], ray = new T.Raycaster();
    for (const l of labels) { const d = new T.Vector3(...l.at).sub(C.position), n = d.length(); ray.set(C.position, d.normalize()); ray.far = n - 3; l.b.style.opacity = ray.intersectObjects(meshes, false).length ? 0 : 1; }
  }, 140);
}
async function lines() { for (const p of [...(shown || [])]) if (p.look && p.c.stage && !p.c.stage.lined | p.c.stage?.extra?.on) await G.S.makeLines(p.c.stage, redraw); window.lined = true; }

// ---- navigation
async function go(r) {
  const me = ++nav, before = now;
  now = r;
  window.ready = false;
  document.body.dataset.page = r.page;
  header();
  if (r.page != 'scene') {
    flight = null;
    loading = false;
    shown = null;
    if (before.page != r.page) { await (r.page == 'about' ? about() : list()); $('page').scrollTop = 0; }
    window.ready = true;
    return;
  }
  const same = before.page == 'scene' && before.mon == r.mon && shown, first = stageOf(r.mon, r.panes[0].v), carry = same && (r.mon.keep || before.panes[0].v == r.panes[0].v);
  const others = r.panes.slice(1).map((p) => stageOf(r.mon, p.v));
  loading = !first.stage;
  if (!same) { // another monument: its picture comes at once, the model follows
    if (shown && !first.stage) { fade(() => { shown = null; stageBox.classList.add('empty'); }); }
    shown = first.stage ? shown : null;
    if (!first.stage) { poster.src = `thumbs/${r.mon.id}-${r.panes[0].v.id}.webp`; poster.className = 'on'; stageBox.classList.add('empty'); }
  }
  if (!r.cam && r.view == null && !carry) r.view = 0;
  chrome();
  busy();
  try {
    await first.promise;
  } catch (e) {
    console.error(e);
    if (me != nav) return;
    loading = false;
    busy('Modelul nu s-a încărcat. ');
    const b = el('button', { type: 'button', textContent: 'Încearcă din nou', onclick: () => go(now) });
    b.style.cssText = 'pointer-events:auto;min-height:38px;padding:0 12px';
    $('say').append(b);
    return;
  }
  if (me != nav) return;
  loading = false;
  fade(() => {
    const empty = !shown, count = shown?.length;
    shown = r.panes.map((p, i) => ({ ...p, c: i ? others[i - 1] : first }));
    size();
    limits();
    stageBox.classList.remove('empty');
    if (r.cam) { flight = null; still(); place(r.cam); }
    else if (!carry || empty) view(r.view || 0, false);
    else if (r.view != null && (count != shown.length || before.panes[0].v != r.panes[0].v)) { const p = r.panes[0].v.presets[r.view]; if (count != shown.length) view(r.view, false); else if (p) suns(p[1].sun, p[1].sh); }
    const lead = first.stage.sun;
    suns(lead);
  });
  poster.className = 'off';
  chrome();
  busy();
  window.lined = !r.panes.some((p) => p.look);
  for (const c of others) c.promise.then((s) => { if (me != nav) return; if (s.sun != first.stage.sun) s.setSun(first.stage.sun); fade(() => {}); chrome(); lines(); }, (e) => { console.error(e); const b = $('panes').querySelector('.busy'); if (b) b.textContent = 'Modelul nu s-a încărcat.'; });
  await Promise.allSettled(others.map((c) => c.promise));
  if (me != nav) return;
  trim();
  lines();
  window.ready = true;
}
addEventListener('hashchange', () => { if (now.page != 'scene' || location.hash != write(now)) go(read()); });
addEventListener('popstate', () => { if (now.page != 'scene' || location.hash != write(now)) go(read()); });

// ---- the list and the credits
const card = (m, v, sub) => el('li', {}, el('a', { href: `#${m.id}${v == m.versions[0] ? '' : '/' + v.id}` }, el('img', { src: `thumbs/${m.id}-${v.id}.webp`, alt: '', loading: 'lazy', width: 960, height: 600 }), el('b', { textContent: m.keep ? m.name : v.name }), el('span', { textContent: sub })));
function list() {
  document.title = 'Proiecte speciale — ro3d';
  const scans = MONUMENTS.at(-1), one = MONUMENTS.filter((m) => m.keep);
  $('page').replaceChildren(el('h1', { textContent: 'Proiecte speciale' }), el('p', { textContent: 'Monumente modelate una câte una, din fotografii, scanări și date deschise. Fiecare se poate vedea normal, ca rețea sau în lut, și în două sau trei vederi alăturate.' }),
    el('ul', { className: 'cards' }, ...one.map((m) => card(m, m.versions[0], m.versions.length > 1 ? `${m.versions.length} versiuni` : m.place))), el('h2', { textContent: 'Scanări foto' }), el('ul', { className: 'cards' }, ...scans.versions.map((v) => card(scans, v, v.place))));
}
async function about() {
  document.title = 'Despre și credite — ro3d';
  const page = $('page'), item = (html) => el('li', { innerHTML: html });
  page.replaceChildren(el('h1', { textContent: 'Despre și credite' }),
    el('p', { innerHTML: 'ro3d arată orașe, munți și monumente din România în 3D, construite din date deschise, fotografii și scanări. Înălțimile multor clădiri sunt estimări. Codul este pe <a href="https://github.com/pax/3d-town">GitHub</a>.' }),
    el('h2', { textContent: 'Proiecte speciale' }));
  for (const m of MONUMENTS) page.append(el('h3', { textContent: m.name }), el('ul', { className: 'sources' }, ...m.versions.map((v) => item((m.versions.length > 1 ? `<b>${v.name}.</b> ` : '') + v.credit))));
  const towns = el('ul', { className: 'sources', id: 'town-sources' }, el('li', { textContent: 'Se încarcă…' }));
  page.append(el('h2', { textContent: 'Orașe și zone' }), towns, el('h2', { textContent: 'Programe și fonturi' }), el('ul', { className: 'sources' },
    item('<a href="https://threejs.org/">Three.js</a>, licență MIT.'), item('<a href="https://github.com/zeux/meshoptimizer">meshoptimizer</a> de Arseny Kapoulkine, licență MIT.'), item('Fonturile <a href="https://fonts.google.com/specimen/Alegreya+Sans">Alegreya Sans</a> și <a href="https://fonts.google.com/specimen/Grenze+Gotisch">Grenze Gotisch</a>, SIL Open Font License 1.1.')));
  // each town release names its own sources: collect them, so that this page is never behind
  const get = async (u) => { const r = await fetch(u); if (!r.ok) throw Error(u); return r.json(); };
  try {
    const all = (await get('../towns/index.json')).filter((t) => !t.draft), found = new Map();
    await Promise.all(all.map(async (t) => { const m = await get(`../towns/${t.id}/manifest.json`).catch(() => null); for (const s of m?.sources || []) { const k = s.name + '|' + s.licence, x = found.get(k) || { ...s, credits: new Set(), towns: [] }; x.credits.add(s.credit); if (!x.towns.includes(t.name)) x.towns.push(t.name); found.set(k, x); } }));
    const count = all.length, web = (u) => /^https?:\/\//.test(u || '');
    towns.replaceChildren(...[...found.values()].sort((a, b) => b.towns.length - a.towns.length || a.name.localeCompare(b.name, 'ro')).map((s) => el('li', {}, el('b', { textContent: s.name + '. ' }), [...s.credits].join('; ') + '. ', web(s.licence_url) ? el('a', { href: s.licence_url, textContent: s.licence }) : s.licence || '', el('br'), el('small', { textContent: s.towns.length == count ? 'În toate scenele.' : 'În: ' + s.towns.sort((a, b) => a.localeCompare(b, 'ro')).join(', ') + '.' }))));
  } catch (e) { console.warn(e); towns.replaceChildren(el('li', { textContent: 'Lista surselor nu s-a încărcat. Fiecare oraș își arată sursele la butonul de informații.' })); }
}
window.app = { get now() { return now; }, get shown() { return shown; }, get flying() { return !!flight; }, get G() { return G; }, cache, view, frame };
go(read());
