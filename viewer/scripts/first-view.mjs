// First-view transfer (brief 37): opens each town at its home camera and prints the compressed bytes by file.
// Usage: node scripts/first-view.mjs <town,town,...|all> [--size 1280x800,390x844] [--json out.json] [--shots dir] [--late 6000]
// Uses the built viewer when PROD=1 (run `pnpm build` first), else the dev server. Bytes are gzip level 6 of each response body.
// `settled` = bytes when the viewer is quiet after load (the first view); `late` = bytes `--late` ms after that (idle loads).
import { mkdirSync, writeFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { FIRST_VIEW_BUDGET, launch, startServer, settle, trackTransfer, viewerDir } from './lib.mjs';

const args = process.argv.slice(2);
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const list = args[0] && !args[0].startsWith('--') ? args[0] : 'all';
const sizes = opt('--size', '1280x800,390x844').split(',').map((s) => s.split('x').map(Number));
const query = opt('--q', '');
const late = Number(opt('--late', 6000));
const shots = opt('--shots', '');
const jsonOut = opt('--json', '');
const all = readdirSync(join(viewerDir, 'public', 'towns'), { withFileTypes: true }).filter((d) => d.isDirectory() && !d.name.startsWith('fixture')).map((d) => d.name);
const towns = list === 'all' ? all : list.split(',');
if (shots) mkdirSync(shots, { recursive: true });
const { server, url } = await startServer(5237);
const browser = await launch();
const out = [];
try {
  for (const town of towns) {
    for (const [w, h] of sizes) {
      const context = await browser.newContext({ viewport: { width: w, height: h } });
      const page = await context.newPage();
      const cdp = await context.newCDPSession(page);
      await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
      const tr = trackTransfer(page);
      const errors = [];
      page.on('pageerror', (e) => errors.push(String(e)));
      await page.goto(`${url}${query}#t=${town}`);
      await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
      const firstFrameMs = await page.evaluate(() => window.__town.info().loadMs);
      if (shots) await page.screenshot({ path: join(shots, `${town}-${w}-first.png`) });
      await settle(page);
      await tr.done();
      const settled = tr.entries.map((e) => ({ ...e }));
      if (shots) await page.screenshot({ path: join(shots, `${town}-${w}-settled.png`) });
      await page.waitForTimeout(await page.evaluate(() => Math.max(0, window.__town.info().loadMs + 2000 - performance.now()))); // 2 s after the first frame
      if (shots) await page.screenshot({ path: join(shots, `${town}-${w}-2s.png`) });
      await page.waitForTimeout(late);
      await settle(page);
      await tr.done();
      if (shots) await page.screenshot({ path: join(shots, `${town}-${w}-late.png`) });
      const files = tr.entries.map((e) => ({ ...e, file: e.path.replace(/^.*\/towns\/[^/]+\//, '').replace(/^.*\//, (m) => m), late: !settled.some((s) => s.url === e.url) }));
      const sum = (f, k = 'wire') => files.filter(f).reduce((a, e) => a + e[k], 0);
      const row = {
        town, size: `${w}x${h}`, firstFrameMs: Math.round(firstFrameMs), errors,
        settledWire: sum((e) => !e.late), lateWire: sum((e) => e.late),
        shellWire: sum((e) => !e.path.includes('/towns/') && !e.late),
        files: files.filter((e) => e.path.includes(`/towns/${town}/`)).map((e) => ({ file: e.path.split(`/towns/${town}/`)[1], wire: e.wire, raw: e.raw, t: e.t, late: e.late })),
        tiles: await page.evaluate(() => window.__town.tiles()),
      };
      row.ok = row.settledWire <= FIRST_VIEW_BUDGET;
      out.push(row);
      const mb = (n) => (n / 1e6).toFixed(2);
      console.log(`${town.padEnd(11)} ${row.size.padEnd(8)} settled ${mb(row.settledWire)} MB (shell ${mb(row.shellWire)}) late +${mb(row.lateWire)} MB  ${row.ok ? 'ok' : 'OVER'}  tiles ${row.files.filter((f) => f.file.startsWith('tiles/') && !f.late).length}+${row.files.filter((f) => f.file.startsWith('tiles/') && f.late).length}`);
      await context.close();
    }
  }
} finally {
  await browser.close();
  await server.close();
}
if (jsonOut) writeFileSync(jsonOut, JSON.stringify(out, null, 1));
process.exit(out.every((r) => r.ok) ? 0 : 1);
