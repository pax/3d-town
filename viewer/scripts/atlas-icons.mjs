// The miniatures of the country map: OUT=<folder> URL=<dev server> node scripts/atlas-icons.mjs [id ...]. Then scripts/atlas-pack.py makes AVIF of them.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { launch } from './lib.mjs';
const W = fileURLToPath(new URL('..', import.meta.url)), O = process.env.OUT, url = process.env.URL ?? 'http://127.0.0.1:5173/';
mkdirSync(O, { recursive: true });
/** Place: [town, name of the building (all its parts), bearing]. */
const TOWN = { 'curtea-de-arges': ['Mănăstirea Curtea de Argeș', 55], bistrita: ['Biserica Evanghelică', 50], arad: ['Palatul Administrativ', 118], 'piatra-neamt': ['Biserica Domnească Sfântul Ioan|Turnul lui Ștefan cel Mare', 340], prejmer: ['Biserica fortificată din Prejmer', 20], saschiz: ['Biserica fortificată din Saschiz și Turnul cu Ceas', 20], buzau: ['Palatul Comunal', 340], brasov: ['Biserica Neagră', 20], sibiu: ['Catedrala Evanghelică Sfânta Maria', 20], sighisoara: ['Turnul cu Ceas', 200], 'targu-mures': ['Palatul Culturii', 20], 'sfantu-gheorghe': ['Vártemplom', 20], 'miercurea-ciuc': ['Castelul Mikó', 110], cluj: ['Biserica Sfântul Mihail', 110], 'constanta-port': ['Cazinoul din Constanța', 300], iasi: ['Palatul Culturii', 110], timisoara: ['Catedrala Mitropolitană Ortodoxă', 110], craiova: ['Palatul Constantin Mihail', 110], herculane: ['Băile Imperiale Austriece', 60], braila: ['Biserica Greacă Buna Vestire', 110], galati: ['Palatul Navigației', 20], radauti: ['Biserica Pogorârea Sfântului Duh', 110], onesti: ['Catedrala Ortodoxă Pogorârea Sfântului Duh', 110], barlad: ['Primăria Municipiului Bârlad', 290], rasnov: ['Cetatea Râșnov', 20], hunedoara: ['Castelul Corvinilor', 290], fagaras: ['Cetatea Făgărașului', 20], viscri: ['Biserica fortificată din Viscri', 20], suceava: ['Cetatea de Scaun a Sucevei', 150], sinaia: ['Castelul Peleș', 20], oradea: ['Primăria Oradea', 20], 'alba-iulia': ['Catedrala Reîntregirii Neamului', 110], 'baia-mare': ['Turnul Sf. Ștefan', 20], ploiesti: ['Halele Centrale', 20] };
const MON = { biertan: ['biertan/biertan-2.glb', ['lower_houses', 'long_house', 'village', 'context', 'ground', 'landscape', 'roads'], 20], 'm-castelul-bran': ['castelul-bran/castelul-bran.glb', ['village', 'surface', 'landscape', 'roads', 'gate_cottage', 'court', 'stair'], 20], 'm-castelul-cantacuzino': ['castelul-cantacuzino/scan.glb', [], 105], 'm-cetatea-rupea': ['cetatea-rupea/scan.glb', [], 295], 'm-biserica-prejmer': ['biserica-prejmer/scan.glb', [], 200], munte: [null, [], 20] };
const jobs = [];
for (const [id, [names, bearing]] of Object.entries(TOWN)) {
  const d = `${W}public/towns/${id}/`; const all = JSON.parse(readFileSync(`${d}buildings.json`, 'utf8')).buildings; const m = JSON.parse(readFileSync(`${d}manifest.json`, 'utf8'));
  const hit = Object.entries(all).filter(([, r]) => names.split('|').includes(r.name)); if (!hit.length) { console.log('FAIL no building', id); continue; }
  const file = new Map((m.tiles?.list ?? []).map((t) => [t.id, t.path ?? t.file ?? `tiles/${t.id}.glb`]));
  jobs.push({ id, bearing, size: 230, fids: hit.map(([k]) => Number(k)), urls: [...new Set(hit.map(([, r]) => (r.tile ? file.get(r.tile) : 'scene.glb')))].map((f) => `${url}towns/${id}/${f}`) });
}
for (const [id, [f, skip, bearing]] of Object.entries(MON)) jobs.push({ id, bearing, size: 230, skip, urls: f && [`${url}${f}`] });
const only = process.argv.slice(2), todo = jobs.filter((j) => (only.length ? only.includes(j.id) : true)), b = await launch();
await Promise.all([0, 1].map(async () => { const p = await b.newPage(); await p.goto(`${url}scripts/atlas-icons.html`); await p.waitForFunction(() => window.iconReady, null, { timeout: 20000 });
  for (let j; (j = todo.shift());) for (const clay of [true, false]) try { writeFileSync(`${O}/${j.id}~${clay ? 'clay' : 'col'}.png`, Buffer.from((await p.evaluate((q) => window.icon(q), { ...j, clay })).split(',')[1], 'base64')); } catch (e) { console.log('FAIL', j.id, String(e).slice(0, 200)); } }));
await b.close(); console.log('icons done');
