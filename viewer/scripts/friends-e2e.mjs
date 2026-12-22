// End-to-end checks of the friends layer (brief 108) on the committed fixtures, with synthetic segments and a random key.
// The encrypted file is served by request routing: nothing is written to public/friends. Env: PORT.
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { launch, settle, startServer, viewerDir } from './lib.mjs';
import { pack } from './friends-pack.mjs';

const scene = 'fixture-area';
const key = randomBytes(32);
const h = key.toString('base64url');
const routes = JSON.parse(readFileSync(join(viewerDir, 'public', 'towns', scene, 'routes.json'), 'utf8'));
const lines = Object.entries(routes.lines).filter(([, l]) => l.kind !== 'lift');
const counts = [{ run: 20, ride: 20 }, { hike: 4 }, { ski: 2 }];
const segments = lines.slice(0, 3).map(([, l], i) => ({ n: counts[i], xyz: l.xyz }));
const bin = pack(JSON.stringify({ schema: 1, segments }), key, scene);

const { server, url } = await startServer(Number(process.env.PORT ?? 5231));
const browser = await launch();
let failures = 0;
const check = (name, ok, detail = '') => {
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` ${detail}` : ''}`);
  if (!ok) failures++;
};
const index = [{ id: scene, name: 'Zona test', kind: 'area', related: ['fixture'] }, { id: 'fixture', name: 'Oraș test' }];

/** A view with a record of the requests and of the console. `serve`: the handler of the friends file. */
async function open(hash, serve = (r) => r.fulfill({ body: bin, contentType: 'application/octet-stream' })) {
  const requests = [];
  const logs = [];
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ['clipboard-read', 'clipboard-write'] });
  await context.route('**/towns/index.json', (r) => r.fulfill({ json: index }));
  await context.route('**/friends/*.bin', serve);
  const page = await context.newPage();
  page.on('request', (r) => requests.push({ url: r.url().split('#')[0], headers: r.headers() }));
  page.on('console', (m) => logs.push({ type: m.type(), text: m.text() }));
  page.on('pageerror', (e) => logs.push({ type: 'error', text: String(e) }));
  await page.goto(`${url}${hash}`);
  await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 120000 });
  await settle(page);
  return { context, page, requests, logs };
}
const friendsRequests = (v) => v.requests.filter((r) => /\/friends\/[^/]*\.bin/.test(r.url)).length;
const loaded = async (page) => {
  await page.waitForFunction(() => window.__town?.friends, null, { timeout: 30000 });
  await settle(page);
};
const picture = async (page) => (await page.locator('#view').screenshot()).toString('base64');
const hasH = (page) => page.url().includes(`h=${h}`);
const errorsOf = (v) => v.logs.filter((l) => l.type === 'error').map((l) => l.text);

try {
  // 1. Without the key: no request and no trace.
  {
    const v = await open(`#t=${scene}`);
    await v.page.click('#btn-layers');
    await settle(v.page);
    check('no key: no request for a friends file or module', friendsRequests(v) === 0 && !v.requests.some((r) => /\/src\/friends(\.ts|-data)/.test(r.url)));
    check('no key: no row, no hook, no text in the page', (await v.page.$('[data-key="friends"]')) === null && (await v.page.evaluate(() => window.__town.friends === undefined && !document.body.innerHTML.includes('Trasee parcurse'))));
    check('no key: no console errors', errorsOf(v).length === 0, errorsOf(v).join(' | '));
    await v.context.close();
  }

  // 2. With the key: the layer, the switches, the tap, the link.
  {
    const v = await open(`#t=${scene}&h=${h}`);
    await loaded(v.page);
    const { page } = v;
    const drawn = () => page.evaluate(() => window.__town.friends.drawn());
    check('key: one request, three segments, on by default', friendsRequests(v) === 1 && (await page.evaluate(() => window.__town.friends.segments() === 3 && window.__town.friends.visible())));
    check('key: the address keeps h', hasH(page));
    check('key: marks, bike trails and pistes start off', await page.$$eval('#trail-menu [data-layer="hiking"] input, #trail-menu [data-layer="bike"] input, #trail-menu [data-layer="piste"] input', (e) => e.length === 3 && e.every((x) => !x.checked || x.closest('label').hidden)));
    const on = await picture(page);
    await page.click('#btn-layers');
    await settle(page);
    check('menu: the row is checked, the switches of the types that exist, a legend', (await page.isChecked('[data-key="friends"] input')) && (await page.$$eval('#friends-box [data-type]', (e) => e.map((x) => x.dataset.type).join())) === 'run,ride,hike,ski' && (await page.$$('#friends-legend li')).length === 5);
    const all = await drawn();
    await page.uncheck('#friends-box [data-type="run"] input');
    await settle(page);
    check('switch: a segment stays when another of its types is on', (await drawn()) === all);
    await page.uncheck('#friends-box [data-type="ride"] input');
    await settle(page);
    const less = await drawn();
    check('switch: a count of 0 hides the segment', less > 0 && less < all, `${all} -> ${less}`);
    check('switch: the picture changes', (await picture(page)) !== on);
    await page.uncheck('[data-key="friends"] input');
    await settle(page);
    check('row off: the layer is hidden', !(await page.evaluate(() => window.__town.friends.visible())) && (await page.isHidden('#friends-box')));
    await page.check('[data-key="friends"] input');
    for (const t of ['run', 'ride']) await page.check(`#friends-box [data-type="${t}"] input`);
    await settle(page);
    check('row and types on again: all segments are drawn', (await drawn()) === all);
    await page.click('#btn-layers');
    await settle(page);
    const at = await page.evaluate((id) => window.__town.trails.screenOfLine(id), Number(lines[0][0]));
    if (at) await page.mouse.click(at[0], at[1]);
    const note = (await page.textContent('#toast')) ?? '';
    check('tap on a segment: the counts by type', !!at && /Trasee parcurse: .*alergare 20 · bicicletă 20/.test(note), note);
    await page.keyboard.press('Escape');
    await page.click('#btn-share');
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    check('copy link: no h, the address bar keeps h', copied.includes(`t=${scene}`) && !copied.includes('h=') && !copied.includes(h) && hasH(page));
    check('the key is in no request, header, console line, storage, state or page',
      !v.requests.some((r) => r.url.includes(h) || Object.values(r.headers).some((x) => x.includes(h)))
      && !v.logs.some((l) => l.text.includes(h))
      && (await page.evaluate((k) => !JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie, window.__town.state(), history.state, document.documentElement.outerHTML]).includes(k), h)));

    // A scene change keeps h: related scene, town menu, "Toate orașele", a card of the index.
    const reloaded = async (click, ready) => {
      await click();
      await page.waitForFunction(ready, null, { timeout: 120000 });
    };
    const inScene = (id) => `window.__town && document.getElementById('loading').hidden && location.hash.includes('t=${id}&') && document.getElementById('town-btn').classList.contains('has-menu')`;
    await page.click('#town-btn');
    await reloaded(() => page.click('#town-menu [data-related="fixture"]'), inScene('fixture'));
    await settle(page);
    check('related scene: h stays', hasH(page));
    await page.click('#town-btn');
    await reloaded(() => page.click(`#town-menu [data-town="${scene}"]`), inScene(scene));
    await loaded(page);
    check('town menu: h stays and the layer loads', hasH(page));
    await page.click('#town-btn');
    await reloaded(() => page.click('#town-all'), () => document.querySelector('#landing-list a[data-town]') !== null);
    check('index of towns: h stays in the address', hasH(page));
    await reloaded(() => page.click(`#landing-list a[data-town="${scene}"]`), () => !!window.__town?.friends);
    check('index card: h stays and the layer loads', hasH(page));
    check('key: no console errors', errorsOf(v).length === 0, errorsOf(v).join(' | '));
    await v.context.close();
  }

  // 3. A wrong key, a missing file, a broken file: no layer and no message.
  const broken = Buffer.from(bin);
  broken[broken.length - 1] ^= 1;
  const cases = [
    ['wrong key', randomBytes(32).toString('base64url'), undefined],
    ['cut key', h.slice(0, 20), undefined],
    ['missing file (404)', h, (r) => r.fulfill({ status: 404, body: 'no' })],
    ['broken file', h, (r) => r.fulfill({ body: broken })],
    ['a page in place of the file', h, (r) => r.fulfill({ contentType: 'text/html', body: '<!doctype html><title>x</title>' })],
  ];
  for (const [name, k, serve] of cases) {
    const v = await open(`#t=${scene}&h=${k}`, serve);
    for (let i = 0; i < 100 && !v.logs.some((l) => l.text.startsWith('friends:')); i++) await v.page.waitForTimeout(100);
    await settle(v.page);
    const debug = v.logs.filter((l) => l.text.startsWith('friends:'));
    check(`${name}: no layer, no row, no message`, (await v.page.$('[data-key="friends"]')) === null && (await v.page.isHidden('#toast')) && (await v.page.isHidden('#message')));
    check(`${name}: one console.debug`, debug.length === 1 && debug[0].type === 'debug', JSON.stringify(debug));
    const errors = errorsOf(v).filter((e) => !/Failed to load resource.*404/.test(e)); // the browser writes its own line for a 404
    check(`${name}: no console errors`, errors.length === 0, errors.join(' | '));
    await v.context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
console.log(failures ? `${failures} FAILED` : 'all friends checks passed');
process.exit(failures ? 1 : 0);
