// First-view file list under CPU throttling (brief 51).
// Usage: node scripts/first-view-cpu.mjs <town,...> [--rates 1,4,8] [--runs 5] [--net KB/s]   (PROD=1 for the built viewer)
// Prints one line for each run: the files under /towns/<town>/ read until the viewer is quiet, and the wire total (shell not counted).
import { launch, startServer, settle, trackTransfer } from './lib.mjs';

const args = process.argv.slice(2);
const opt = (n, d) => (args.includes(n) ? args[args.indexOf(n) + 1] : d);
const towns = (args[0] ?? 'brasov,cluj').split(',');
const rates = opt('--rates', '1,4,8').split(',').map(Number);
const runs = Number(opt('--runs', 5));
const kbps = Number(opt('--net', 0)); // download limit in KB/s, 0 = none (a slow phone link)
const { server, url } = await startServer(5251);
const browser = await launch();
let bad = 0;
try {
  for (const town of towns) {
    const lists = new Map();
    for (const rate of rates) {
      for (let i = 0; i < runs; i++) {
        const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
        const page = await context.newPage();
        const cdp = await context.newCDPSession(page);
        await cdp.send('Emulation.setCPUThrottlingRate', { rate });
        if (kbps) await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 100, downloadThroughput: kbps * 1024, uploadThroughput: kbps * 1024 });
        const tr = trackTransfer(page);
        await page.goto(`${url}#t=${town}`);
        await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 240000 });
        await settle(page);
        await tr.done();
        const files = tr.entries.filter((e) => e.path.includes(`/towns/${town}/`)).map((e) => e.path.split(`/towns/${town}/`)[1]).sort();
        const wire = tr.entries.filter((e) => e.path.includes(`/towns/${town}/`)).reduce((a, e) => a + e.wire, 0);
        const key = files.join(',');
        lists.set(key, (lists.get(key) ?? 0) + 1);
        console.log(`${town} rate ${rate} run ${i + 1}: ${(wire / 1e6).toFixed(2)} MB  ${files.join(' ')}`);
        await context.close();
      }
    }
    console.log(`${town}: ${lists.size} distinct file list(s)`);
    if (lists.size !== 1) bad++;
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(bad ? 1 : 0);
