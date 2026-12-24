// Trial: candidate pictures for the atlas. JOBS = JSON file: [[town, cx, cz, zoom, tilt, [bearings], extra?], ...]; OUT = folder.
import { readFileSync } from 'node:fs';
import { launch, openView, settle } from './lib.mjs';
const jobs = JSON.parse(readFileSync(process.env.JOBS, 'utf8')); const url = 'http://127.0.0.1:8161/';
const SH = { b: [1120, 700], w: [1120, 350], t: [560, 700], '': [560, 350] };
const browser = await launch(); const queue = [...jobs];
const work = async () => { for (let j; (j = queue.shift());) { const [t, cx, cz, z, p, bs, shape = '', extra = '', out = t] = j; const [W, H] = SH[shape];
  for (const b of bs) { try {
    const { context, page } = await openView(browser, url, `#t=${t}&b=${b}&p=${p}&z=${z}&c=${cx},${cz}${extra}`, { viewport: { width: W, height: H }, deviceScaleFactor: 1.5 });
    await page.addStyleTag({ content: '#title,#controls,#credit-line,#legend,#card,#toast,#ui-pick,#sheet,#labels{display:none !important}' });
    await settle(page); await page.screenshot({ path: `${process.env.OUT}/${out}.png` }); await context.close();
  } catch (e) { console.log('FAIL', t, b, String(e).slice(0, 120)); } } } };
await Promise.all([work(), work(), work()]); await browser.close(); console.log('done');
