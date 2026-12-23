// node shots.mjs <out dir> [page.html]: pictures of the page from each preset, page errors, and requests to other hosts. Uses Playwright of ../../viewer in the main checkout.
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs';
const { chromium } = createRequire('/Users/pax/xdev/l/3d-town/viewer/package.json')('playwright');
const out = process.argv[2], name = (process.argv[3] || 'index.html').replace('.html', ''), page = process.argv[3] || 'index.html', dir = new URL('site/', import.meta.url).pathname;
const s = http.createServer((q, r) => { const f = dir + q.url.slice(1); if (!fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': f.endsWith('html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.css') ? 'text/css' : 'application/octet-stream' }); r.end(fs.readFileSync(f)); }).listen(0);
const b = await chromium.launch({ args: ['--use-angle=metal', '--enable-gpu'] }), p = await b.newPage({ viewport: { width: 1300, height: 900 } });
p.on('console', m => m.type() === 'error' && console.log('console:', m.text())); p.on('pageerror', e => console.log('error:', e.message));
p.on('request', q => !q.url().startsWith('http://localhost') && !q.url().startsWith('data:') && !q.url().startsWith('blob:') && console.log('outside request:', q.url()));
await p.goto(`http://localhost:${s.address().port}/${page}`); await p.waitForFunction('window.ready', null, { timeout: 60000 });
const n = await p.$$eval('button[id^=b]', x => x.length); if (page === 'scan.html') await p.waitForFunction('window.sharp', null, { timeout: 30000 });
for (let i = 0; i < n; i++) { await p.click('#b' + i); await p.waitForTimeout(400); await p.screenshot({ path: `${out}/${name}${i}.png` }); }
await p.setViewportSize({ width: 390, height: 800 }); for (let i = 0; i < n; i++) { await p.click('#b' + i); await p.waitForTimeout(400); await p.screenshot({ path: `${out}/${name}-phone${i}.png` }); }
await b.close(); s.close();
