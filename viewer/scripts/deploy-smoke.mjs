// Smoke test of a deployed site (brief 31). Opens each town at the given URL, measures the first-view transfer,
// and checks that a click selects a building.
// Usage: node scripts/deploy-smoke.mjs <site url, e.g. http://127.0.0.1:8931/3d/> <town,town,...>
// The transfer numbers come from the browser (Chrome DevTools Protocol): `wire` is the compressed size,
// `raw` is the size after decompression.
import { launch, openView, settle } from './lib.mjs';

const [site, list] = process.argv.slice(2);
if (!site || !list) {
  console.error('Usage: node scripts/deploy-smoke.mjs <site url> <town,town,...>');
  process.exit(2);
}
const base = site.endsWith('/') ? site : `${site}/`;
const browser = await launch();
let failures = 0;
try {
  for (const town of list.split(',')) {
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await context.newPage();
    const cdp = await context.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    const reqs = new Map();
    cdp.on('Network.responseReceived', (e) => reqs.set(e.requestId, { url: e.response.url, status: e.response.status, enc: e.response.headers['content-encoding'] ?? e.response.headers['Content-Encoding'] ?? '', raw: 0, wire: 0 }));
    cdp.on('Network.dataReceived', (e) => { const r = reqs.get(e.requestId); if (r) r.raw += e.dataLength; });
    cdp.on('Network.loadingFinished', (e) => { const r = reqs.get(e.requestId); if (r) r.wire = e.encodedDataLength; });
    const errors = [];
    page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
    page.on('pageerror', (e) => errors.push(String(e)));
    await page.goto(`${base}#t=${town}`);
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
    await settle(page);
    const sum = (f) => [...reqs.values()].filter(f).reduce((a, r) => ({ raw: a.raw + r.raw, wire: a.wire + r.wire, n: a.n + 1 }), { raw: 0, wire: 0, n: 0 });
    const inTown = (r) => r.url.includes(`/towns/${town}/`);
    const shell = sum((r) => !inTown(r) && !r.url.includes('/towns/'));
    const data = sum(inTown);
    const tiles = sum((r) => inTown(r) && r.url.includes('/tiles/'));
    const bad = [...reqs.values()].filter((r) => r.status >= 400).map((r) => `${r.status} ${r.url}`);
    // pick a building near the origin and click it
    const cands = await page.evaluate(async (u) => {
      const b = (await (await fetch(u)).json()).buildings;
      return Object.entries(b).filter(([, v]) => v.kind === 'building' && !v.parent && v.centroid).sort((x, y) => Math.hypot(...x[1].centroid) - Math.hypot(...y[1].centroid)).slice(0, 12).map(([k]) => Number(k));
    }, `${base}towns/${town}/buildings.json`);
    let selected = null;
    for (const fid of cands) {
      const pos = await page.evaluate((f) => window.__town.screenOf(f), fid);
      if (!pos || pos[0] < 0 || pos[0] > 1280 || pos[1] < 0 || pos[1] > 800) continue;
      await page.mouse.click(pos[0], pos[1]);
      await settle(page);
      if ((await page.evaluate(() => window.__town.state().selected)) === fid) { selected = fid; break; }
    }
    const ok = bad.length === 0 && errors.length === 0 && selected !== null && data.n > 0;
    if (!ok) failures++;
    console.log(JSON.stringify({ town, ok, selected, errors, bad, shell, data, tiles, ms: await page.evaluate(() => window.__town.info().loadMs) }));
    await context.close();
  }
} finally {
  await browser.close();
}
process.exit(failures ? 1 : 0);
