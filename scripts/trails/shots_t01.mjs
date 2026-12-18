// T01 part C: screenshots and first-view bytes of a release. Run in viewer/: TOWN=poiana-glo30 OUT=<folder> node ../scripts/trails/shots_t01.mjs
// Dev server on port 5183 (5173 belongs to another session). Reuses viewer/scripts/lib.mjs.
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer, trackTransfer, wireSum } from '../../viewer/scripts/lib.mjs';

const town = process.env.TOWN ?? 'poiana-glo30';
const out = process.env.OUT;
mkdirSync(out, { recursive: true });
const views = JSON.parse(process.env.VIEWS ?? '{}');
const { server, url } = await startServer(5183);
console.log('server pid', process.pid, url);
const browser = await launch();
const metrics = {};
for (const [name, hash] of Object.entries(views)) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  const tr = trackTransfer(page);
  const t0 = Date.now();
  await page.goto(`${url}#t=${town}&${hash}`);
  await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 300000 });
  const firstMs = Date.now() - t0;
  const atFirst = wireSum(tr.entries, (e) => e.path.includes(`/towns/${town}/`));
  await settle(page);
  await tr.done();
  await page.screenshot({ path: join(out, `${name}.png`) });
  // frame time: 30 rAF intervals on the settled view
  const ft = await page.evaluate(() => new Promise((res) => { const d = []; let l = performance.now(); const f = (t) => { d.push(t - l); l = t; d.length < 30 ? requestAnimationFrame(f) : res(d); }; requestAnimationFrame(f); }));
  ft.sort((a, b) => a - b);
  metrics[name] = { firstFrameMs: firstMs, wireAtFirstFrame: atFirst, wireTotal: wireSum(tr.entries, (e) => e.path.includes(`/towns/${town}/`)), requests: tr.entries.filter((e) => e.path.includes(`/towns/${town}/`)).length,
    frameMsMedian: ft[15], frameMsP90: ft[27], ...(await page.evaluate(() => ({ info: window.__town.info(), firstFrame: window.__town.firstFrame, tris: window.__town.sceneTriangles, glb: window.__town.glbBytes })) ), errors };
  console.log(name, JSON.stringify(metrics[name]).slice(0, 400));
  await ctx.close();
}
writeFileSync(join(out, 'metrics.json'), JSON.stringify(metrics, null, 1));
await browser.close();
await server.close();
process.exit(0);
