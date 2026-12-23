// The site as it is on the host, from this checkout: /scene/, /biertan/, ... from experiments/*/site, and / from viewer/dist (run `pnpm build`) with viewer/public.
// node serve.mjs [port]. TOWN3D_TOWNS_DIR: another folder with the town releases.
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const root = fileURLToPath(new URL('../../', import.meta.url)), TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary' };
export const find = (url) => {
  const [first, ...rest] = decodeURIComponent(url.split('?')[0]).split('/').filter(Boolean), site = first && path.join(root, 'experiments', first == 'monument-kit' ? 'monument_kit' : first, 'site');
  for (const f of [first == 'towns' && process.env.TOWN3D_TOWNS_DIR && path.join(process.env.TOWN3D_TOWNS_DIR, ...rest), site && fs.existsSync(site) && path.join(site, ...rest), path.join(root, 'viewer/dist', first || '', ...rest), path.join(root, 'viewer/public', first || '', ...rest)]) {
    if (!f || rest.includes('..')) continue;
    for (const g of [f, path.join(f, 'index.html')]) if (fs.existsSync(g) && fs.statSync(g).isFile()) return g;
  }
};
export const answer = (req, res) => { const f = find(req.url); if (!f) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-cache' }); fs.createReadStream(f).pipe(res); };
export const serve = (port = 0) => new Promise((ok) => { const s = http.createServer(answer).listen(port, '127.0.0.1', () => ok({ url: `http://127.0.0.1:${s.address().port}/`, close: () => s.close() })); });
if (process.argv[1] == fileURLToPath(import.meta.url)) console.log((await serve(+process.argv[2] || 8140)).url);
