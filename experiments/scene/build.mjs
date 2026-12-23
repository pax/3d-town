// node build.mjs [id/version ...]: draws the picture of each project (site/thumbs/) and writes site/index.json for the ro3d landing and menu. Needs viewer/node_modules.
import { writeFileSync, mkdirSync } from 'fs'; import { fileURLToPath } from 'url'; import { createRequire } from 'module';
import { serve } from './serve.mjs'; import { MONUMENTS, INDEX } from './site/scenes.js';
const at = (p) => fileURLToPath(new URL(p, import.meta.url)), { chromium } = createRequire(at('../../viewer/package.json'))('playwright');
writeFileSync(at('site/index.json'), JSON.stringify(INDEX, null, 1) + '\n');
mkdirSync(at('site/thumbs'), { recursive: true });
const only = process.argv.slice(2), todo = MONUMENTS.flatMap((m) => m.versions.map((v) => `${m.id}/${v.id}`)).filter((x) => !only.length || only.includes(x));
const s = await serve(), b = await chromium.launch({ args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const one = async () => {
  const p = await b.newPage({ viewport: { width: 960, height: 600 } });
  await p.addInitScript(() => addEventListener('DOMContentLoaded', () => { const st = document.createElement('style'); st.textContent = 'header,footer,#panes,#text,#labels,#wait,#last,#poster{display:none!important}'; document.head.append(st); }));
  for (let x; (x = todo.shift());) {
    await p.goto('about:blank');
    await p.goto(`${s.url}scene/#${x}`);
    await p.waitForFunction(() => window.ready, null, { timeout: 120000 });
    await p.waitForTimeout(900);
    const data = await p.evaluate(() => { app.frame(); return document.getElementById('view').toDataURL('image/webp', 0.8); });
    writeFileSync(at(`site/thumbs/${x.replace('/', '-')}.webp`), Buffer.from(data.split(',')[1], 'base64'));
    console.log(x);
  }
};
await Promise.all([one(), one(), one()]);
await b.close(); s.close();
