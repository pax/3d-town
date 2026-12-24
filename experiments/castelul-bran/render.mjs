// render.mjs <spec.json>: renders GLB files headless with three.js, for the checks of this model. spec: {out, port, jobs: [{name, glb: [absolute paths], pos, target, up, fov | ortho, w, h, lit}]}, coordinates in glTF (y up).
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const ROOT = fileURLToPath(new URL('../../viewer', import.meta.url)), { chromium } = createRequire(ROOT + '/package.json')('playwright');
const spec = JSON.parse(fs.readFileSync(process.argv[2])), allow = new Set(spec.jobs.flatMap((j) => j.glb));
const HTML = `<body style="margin:0"><script type="importmap">{"imports":{"three":"/n/three/build/three.module.js","three/addons/":"/n/three/examples/jsm/"}}</script><script type="module">
import * as T from 'three'; import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const R = new T.WebGLRenderer({antialias:true, preserveDrawingBuffer:true}); document.body.append(R.domElement); const L = new GLTFLoader(), cache = {};
window.draw = async (j) => { const S = new T.Scene(); S.background = new T.Color('#c8d4dc'); R.setSize(j.w, j.h);
  for (const u of j.glb) { cache[u] ??= (await L.loadAsync(u)).scene; const g = cache[u]; g.traverse((o) => { if (o.isMesh) { o.material.side = T.DoubleSide; if (j.lit) o.material = new T.MeshLambertMaterial({vertexColors: true, side: T.DoubleSide, flatShading: true}); } }); S.add(g); }
  if (j.lit) { S.add(new T.HemisphereLight(0xffffff, 0x777766, 1.8)); const d = new T.DirectionalLight(0xffffff, 1.8); d.position.set(-60, 100, 80); S.add(d); }
  const C = j.ortho ? new T.OrthographicCamera(-j.ortho * j.w / j.h / 2, j.ortho * j.w / j.h / 2, j.ortho / 2, -j.ortho / 2, .1, 5000) : new T.PerspectiveCamera(j.fov || 30, j.w / j.h, .5, 8000);
  C.position.set(...j.pos); if (j.up) C.up.set(...j.up); C.lookAt(...j.target); R.render(S, C); return R.domElement.toDataURL('image/png'); };
window.ok = 1;</script>`;
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end(HTML); }
  const f = u.startsWith('/n/') && !u.includes('..') ? path.join(ROOT, 'node_modules', u.slice(3)) : allow.has(u.slice(2)) ? u.slice(2) : null; if (!f || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(spec.port || 5351, '127.0.0.1');
const b = await chromium.launch({ args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', (e) => console.log(e.message));
await p.goto(`http://127.0.0.1:${spec.port || 5351}/`); await p.waitForFunction(() => window.ok);
for (const j of spec.jobs) { const d = await p.evaluate((j) => window.draw(j), { ...j, glb: j.glb.map((g) => '/f' + g) }); fs.writeFileSync(spec.out + '/' + j.name + '.png', Buffer.from(d.split(',')[1], 'base64')); }
await b.close(); srv.close();
