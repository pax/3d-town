// Brief 58: time of the roof switch with the home tiles loaded. Env: TOWN (default brasov), PORT. Prints milliseconds from the click to the next painted frame.
import { launch, openView, settle, startServer } from './lib.mjs';
const town = process.env.TOWN ?? 'brasov';
const { server, url } = await startServer(Number(process.env.PORT ?? 5459));
const browser = await launch();
try {
  const { context, page } = await openView(browser, url, `#t=${town}${process.env.HASH ?? ''}`);
  await page.waitForTimeout(Number(process.env.WAIT ?? 10000)); // the first view stops after the home tile; the rest streams in when it is idle
  await page.evaluate(() => window.__town.tilesIdle());
  await settle(page);
  const tiles = await page.evaluate(() => Object.values(window.__town.tiles() ?? {}).filter((s) => s === 'ready').length);
  console.log(`${town}: ${tiles} tiles loaded`);
  await page.click('#btn-display');
  const time = (sel, on) => page.evaluate(([s, v]) => new Promise((resolve) => {
    const box = document.querySelector(s);
    const t = performance.now();
    box.checked = v;
    box.dispatchEvent(new Event('change'));
    const js = performance.now() - t;
    requestAnimationFrame(() => requestAnimationFrame(() => resolve({ js: +js.toFixed(1), toFrame: +(performance.now() - t).toFixed(1) })));
  }), [sel, on]);
  const roof = '#display [data-key="roof"] input';
  for (const [label, on] of [['palette (first, builds the arrays)', false], ['photo', true], ['palette (again)', false], ['photo', true]]) console.log(label, JSON.stringify(await time(roof, on)));
  console.log('trees off', JSON.stringify(await time('#display [data-key="trees"] input', false)), 'on', JSON.stringify(await time('#display [data-key="trees"] input', true)));
  console.log('green off', JSON.stringify(await time('#display [data-key="green"] input', false)), 'on', JSON.stringify(await time('#display [data-key="green"] input', true)));
  console.log('note: headless software GL, so frame time is larger than on a GPU; "js" is the synchronous cost of the switch');
  await context.close();
} finally { await browser.close(); await server.close(); }
