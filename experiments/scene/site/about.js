// The information page: how to use, then all credits in columns. One copy for the monuments (#despre) and for the maps (the info button loads this file).
// `own`: the element with the sources of the open map; it comes first in the columns.
import { MONUMENTS } from './scenes.js';

const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const item = (html) => el('li', { innerHTML: html });
const web = (u) => /^https?:\/\//.test(u || '');
const USE = [
  ['Mouse', ['Pe hartă, trage ca să te deplasezi. Clic dreapta sau Shift și tragere rotesc.', 'La un monument, trage ca să rotești.', 'Rotița mărește și micșorează.']],
  ['Ecran tactil', ['Pe hartă, un deget deplasează, iar două degete rotesc, măresc și înclină.', 'La un monument, un deget rotește, iar două degete măresc.']],
  ['Tastatură (pe hartă)', ['Săgețile deplasează.', 'Q și E rotesc, + și − măresc și micșorează.', 'PgUp și PgDn înclină.']],
  ['Mai departe', ['Atinge o clădire ca să vezi înălțimea ei și de unde vine.', 'Numele locului, sus în stânga, deschide lista cu toate locurile.']],
];

export function renderAbout(page, { own = null, titleId = '' } = {}) {
  if (!document.getElementById('about-css')) document.head.append(el('link', { id: 'about-css', rel: 'stylesheet', href: new URL('about.css', import.meta.url).href }));
  const towns = el('ul', { id: 'town-sources' }, el('li', { textContent: 'Se încarcă…' }));
  const box = el('div', { className: 'about-page' },
    el('h1', { textContent: 'Credite și informații', id: titleId }),
    el('section', { className: 'use' }, el('h2', { textContent: 'Cum folosești' }), el('div', { className: 'use-cols' }, ...USE.map(([name, rows]) => el('div', {}, el('h3', { textContent: name }), el('ul', {}, ...rows.map((t) => el('li', { textContent: t }))))))),
    el('p', { className: 'intro', innerHTML: 'ro3d arată orașe, munți și monumente din România în 3D, construite din date deschise, fotografii și scanări. <b>Multe înălțimi sunt estimări, iar ferestrele și fațadele sunt ilustrative. Harta nu este făcută pentru măsurători.</b> Codul este pe <a href="https://github.com/pax/3d-town">GitHub</a>.' }),
    el('div', { className: 'cols' }, ...(own ? [own] : []),
      el('section', {}, el('h2', { textContent: 'Toate orașele și zonele' }), towns),
      el('section', {}, el('h2', { textContent: 'Monumente' }), ...MONUMENTS.map((m) => el('div', {}, el('h3', { textContent: m.name }), el('ul', {}, ...m.versions.map((v) => item((m.versions.length > 1 ? `<b>${v.name}.</b> ` : '') + v.credit)))))),
      el('section', {}, el('h2', { textContent: 'Programe și fonturi' }), el('ul', {},
        item('<a href="https://threejs.org/">Three.js</a>, licență MIT.'), item('<a href="https://github.com/zeux/meshoptimizer">meshoptimizer</a> de Arseny Kapoulkine, licență MIT.'),
        item('Fonturile <a href="https://fonts.google.com/specimen/Alegreya+Sans">Alegreya Sans</a> și <a href="https://fonts.google.com/specimen/Grenze+Gotisch">Grenze Gotisch</a>, SIL Open Font License 1.1.')))));
  page.replaceChildren(box);
  void townSources(towns);
}

// each town release names its own sources: collect them, so that this page is never behind
async function townSources(list) {
  const get = async (u) => { const r = await fetch(new URL(u, import.meta.url)); if (!r.ok) throw Error(u); return r.json(); };
  try {
    const all = (await get('../towns/index.json')).filter((t) => !t.draft), found = new Map();
    await Promise.all(all.map(async (t) => { const m = await get(`../towns/${t.id}/manifest.json`).catch(() => null); for (const s of m?.sources || []) { if (s.name.startsWith('Fotografii istorice')) continue; /* hidden layer, viewer/src/photos.ts */ const k = s.name + '|' + s.licence, x = found.get(k) || { ...s, credits: new Set(), towns: [] }; x.credits.add(s.credit); if (!x.towns.includes(t.name)) x.towns.push(t.name); found.set(k, x); } }));
    list.replaceChildren(...[...found.values()].sort((a, b) => b.towns.length - a.towns.length || a.name.localeCompare(b.name, 'ro')).map((s) => el('li', {}, el('b', { textContent: s.name + '. ' }), [...s.credits].join('; ') + '. ', web(s.licence_url) ? el('a', { href: s.licence_url, textContent: s.licence }) : s.licence || '', el('br'), el('small', { textContent: s.towns.length == all.length ? 'În toate scenele.' : s.towns.length > 6 ? `În ${s.towns.length} din ${all.length} de scene.` : 'În: ' + s.towns.sort((a, b) => a.localeCompare(b, 'ro')).join(', ') + '.' }))));
  } catch (e) { console.warn(e); list.replaceChildren(el('li', { textContent: 'Lista surselor nu s-a încărcat. Fiecare hartă își arată sursele la butonul de informații.' })); }
}
