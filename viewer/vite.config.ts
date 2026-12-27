import { execSync } from 'node:child_process';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { extname, join } from 'node:path';
import { defineConfig, type Connect } from 'vite';

// The landing shows the commit that the viewer was built from (index.html: %VITE_COMMIT%).
process.env.VITE_COMMIT = execSync('git rev-parse --short HEAD').toString().trim();
// The link preview of a chat application needs full addresses.
const SITE = (process.env.TOWN3D_DEPLOY_URL || 'https://lab.gov2.ro/ro3d/').replace(/\/*$/, '/');
process.env.VITE_SITE = SITE;

// The special projects are plain files in experiments/<name>/site; the host serves them beside the viewer. The dev and preview servers do the same.
const TYPES: Record<string, string> = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const projects: Connect.NextHandleFunction = (req, res, next) => {
  const [dir = '', ...rest] = decodeURIComponent((req.url ?? '').split('?')[0]!).split('/').slice(1);
  const shared = sharePages().get(`${dir}/${rest[0]}`);
  if (shared) { res.setHeader('Content-Type', 'text/html'); return void res.end(shared); }
  const site = join(import.meta.dirname, '../experiments', dir === 'monument-kit' ? 'monument_kit' : dir, 'site');
  if (!/^[a-z0-9-]+$/.test(dir) || rest.includes('..') || !existsSync(site)) return next();
  let file = join(site, ...rest);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!existsSync(file)) return next();
  res.setHeader('Content-Type', TYPES[extname(file)] ?? 'application/octet-stream');
  res.end(readFileSync(file));
};

// The start page draws its cards from this list, which goes into the build: no request before the layout. The old way read all manifests (456 KB) for one line of text on each card.
const read = (p: string): any => (existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : null);
const atlas = (): string => {
  const towns = join(import.meta.dirname, 'public/towns');
  const facts: Record<string, unknown> = {};
  for (const t of read(join(towns, 'index.json')) ?? []) {
    const m = read(join(towns, t.id, 'manifest.json'));
    if (m) facts[t.id] = { size_m: m.size_m, at: m.origin?.lon ? [m.origin.lon, m.origin.lat] : undefined, stats: { buildings: m.stats?.buildings, selections: m.stats?.selections } };
  }
  return `export const TOWNS = ${JSON.stringify(read(join(towns, 'index.json')) ?? [])}; export const FACTS = ${JSON.stringify(facts)}; export const PROJECTS = ${JSON.stringify(read(join(import.meta.dirname, '../experiments/scene/site/index.json')) ?? [])};`;
};

// One small page for each scene: t/<town>/ and m/<monument>/. A chat application does not see the part of a link after "#", so each scene needs an address of its own for its title and picture (public/og/, scripts/og-pics.mjs). The page opens the scene at once.
const nf = new Intl.NumberFormat('ro-RO', { maximumFractionDigits: 1 });
const esc = (s: string): string => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
const sharePages = (): Map<string, string> => {
  const pub = join(import.meta.dirname, 'public'), pages = new Map<string, string>();
  const camera = Object.fromEntries([...readFileSync(join(import.meta.dirname, 'src/atlas.ts'), 'utf8').matchAll(/^  '([a-z-]+)': '([^']+)'/gm)].map((m) => [m[1], m[2]]));
  const add = (path: string, pic: string, name: string, text: string, to: string): void => {
    const img = `${SITE}og/${existsSync(join(pub, 'og', `${pic}.jpg`)) ? pic : 'landing'}.jpg`;
    pages.set(path, `<!doctype html>
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(name)} în 3D</title>
<meta name="description" content="${esc(text)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ro3d"><meta property="og:locale" content="ro_RO">
<meta property="og:title" content="${esc(name)} în 3D"><meta property="og:description" content="${esc(text)}"><meta property="og:url" content="${SITE}${path}/">
<meta property="og:image" content="${img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="${esc(name)}, model 3D">
<meta name="twitter:card" content="summary_large_image">
<script>location.replace('../../${to.split('#')[0]}' + (location.hash || '#${to.split('#')[1]}'));</script>
</head><body><p><a href="../../${esc(to)}">${esc(name)}</a></p></body></html>
`);
  };
  for (const t of read(join(pub, 'towns/index.json')) ?? []) {
    if (t.draft) continue;
    const m = read(join(pub, 'towns', t.id, 'manifest.json')), s = [m?.size_m ?? []].flat(), n = m?.stats?.selections ?? m?.stats?.buildings;
    const facts = [s.length ? `${nf.format(s[0] / 1000)} × ${nf.format((s[1] ?? s[0]) / 1000)} km` : '', n ? `${nf.format(n)} clădiri` : ''].filter(Boolean).join(', ');
    add(`t/${t.id}`, t.id, t.name, `Hartă 3D interactivă${facts ? `: ${facts}` : ''}.`, `#t=${t.id}${camera[t.id] ? `&${camera[t.id]}` : ''}`);
  }
  for (const p of read(join(import.meta.dirname, '../experiments/scene/site/index.json')) ?? []) add(`m/${p.id}`, `m-${p.id}`, p.name, `Model 3D interactiv${p.place && p.place !== p.name ? `: ${p.place}` : ''}.`, `scene/#${p.id}`);
  return pages;
};

export default defineConfig({
  plugins: [{ name: 'atlas', resolveId: (id) => (id === 'virtual:atlas' ? '\0atlas' : null), load: (id) => (id === '\0atlas' ? atlas() : null) }, { name: 'projects', configureServer: (s) => void s.middlewares.use(projects), configurePreviewServer: (s) => void s.middlewares.use(projects) },
    { name: 'share-pages', apply: 'build', generateBundle() { for (const [path, source] of sharePages()) this.emitFile({ type: 'asset', fileName: `${path}/index.html`, source }); } }],
  base: './',
  build: { chunkSizeWarningLimit: 700 },
  test: { include: ['tests/**/*.test.ts'] },
});
