// Home view load time of an area scene (brief T09): first frame and quiet time, median of RUNS runs. Env: TOWNS=a,b (default: the three massifs), RUNS (default 3), PORT.
import { launch, openView, startServer, waitQuiet } from './lib.mjs';

const towns = (process.env.TOWNS ?? 'piatra-craiului,bucegi,fagaras-mountains').split(',');
const runs = Number(process.env.RUNS ?? 3);
const med = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
const { server, url } = await startServer(Number(process.env.PORT ?? 5192));
const browser = await launch();
try {
  for (const town of towns) {
    const first = [], quiet = [];
    let info = null;
    for (let r = 0; r < runs; r++) {
      const t0 = Date.now();
      const { context, page, wallMs } = await openView(browser, url, `#t=${town}`);
      first.push(wallMs);
      await waitQuiet(page, 300000);
      quiet.push(Date.now() - t0);
      info = await page.evaluate(() => ({ ...window.__town.info(), firstFrame: window.__town.firstFrame }));
      await context.close();
    }
    console.log(town, `first frame ${med(first)} ms (${first.join(', ')}), quiet ${med(quiet)} ms (${quiet.join(', ')}), calls ${info.calls}, triangles ${info.triangles}`);
  }
} finally {
  await browser.close();
  await server.close();
}
