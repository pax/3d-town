// End-to-end checks with Playwright. Env: TOWN=<id> (default fixture), FID=<fid to click>.
import { launch, openView, settle, startServer } from './lib.mjs';

const town = process.env.TOWN ?? 'fixture';
const fid = Number(process.env.FID ?? (town === 'fixture' ? 4 : 0));
const { server, url } = await startServer(5198);
const browser = await launch();
let failures = 0;
const check = (name, ok, detail = '') => {
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` ${detail}` : ''}`);
  if (!ok) failures++;
};
const near = (a, b, tol) => Math.abs(a - b) <= tol;
const state = (page) => page.evaluate(() => window.__town.state());

try {
  // 1. Link round trip: set a view by real input, select a building, turn on the overlay, reload.
  {
    const { context, page, errors } = await openView(browser, url, `#t=${town}`);
    await page.mouse.move(640, 400);
    await page.mouse.wheel(0, -500); // zoom in
    await page.keyboard.press('e');
    await page.keyboard.press('e');
    await page.keyboard.press('e'); // +15 deg
    await page.keyboard.press('PageUp');
    await page.keyboard.press('ArrowRight');
    await settle(page);
    const pos = await page.evaluate((f) => window.__town.screenOf(f), fid);
    check('building is on screen', !!pos && pos[0] > 0 && pos[0] < 1280 && pos[1] > 0 && pos[1] < 800, JSON.stringify(pos));
    if (pos) await page.mouse.click(pos[0], pos[1]);
    await page.click('#btn-overlay');
    await settle(page);
    const before = await state(page);
    const href = page.url();
    check('hash holds the state', /s=\d+/.test(href) && /o=method/.test(href), href);
    check('selection is the clicked building', before.selected === fid, `selected=${before.selected}`);
    check('bearing changed by keys', near(before.bearing, 30 + 15, 0.5), `bearing=${before.bearing}`);

    await page.reload();
    await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
    await settle(page);
    const after = await state(page);
    const same = near(after.bearing, before.bearing, 0.06) && near(after.tilt, before.tilt, 0.06) && near(after.zoom, before.zoom, 0.002) && near(after.cx, before.cx, 0.06) && near(after.cz, before.cz, 0.06) && after.selected === before.selected && after.overlay === before.overlay;
    check('reload restores camera, selection, overlay', same, `${JSON.stringify(before)} -> ${JSON.stringify(after)}`);
    check('card visible after reload', await page.isVisible('#card'));
    check('legend visible after reload', await page.isVisible('#legend'));
    check('card shows a height', /^≈ \d/.test((await page.textContent('#card-height')) ?? ''), await page.textContent('#card-height'));

    // A shared link opens in a fresh browser context with the same state.
    const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const p2 = await ctx2.newPage();
    await p2.goto(href);
    await p2.waitForFunction(() => window.__town && document.getElementById('loading').hidden);
    await settle(p2);
    const shared = await state(p2);
    check('shared link opens in a new context with the same selection', shared.selected === before.selected && near(shared.bearing, before.bearing, 0.06), JSON.stringify(shared));
    await ctx2.close();
    check('no console errors', errors.length === 0, errors.join(' | '));
    await context.close();
  }

  // 2. Limits: tilt, zoom, pan, bearing wrap.
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=350&p=50&z=1&c=0,0`);
    for (let i = 0; i < 40; i++) await page.keyboard.press('PageUp');
    check('tilt capped at 80', (await state(page)).tilt === 80);
    for (let i = 0; i < 60; i++) await page.keyboard.press('PageDown');
    check('tilt floor at 20', (await state(page)).tilt === 20);
    for (let i = 0; i < 80; i++) await page.keyboard.press('+');
    check('zoom capped at 8', (await state(page)).zoom === 8);
    for (let i = 0; i < 120; i++) await page.keyboard.press('-');
    check('zoom floor at 0.5', (await state(page)).zoom === 0.5);
    for (let i = 0; i < 80; i++) await page.keyboard.press('ArrowRight');
    const s = await state(page);
    check('pan limited to the scene', Math.hypot(s.cx, s.cz) <= 260 * 1.5 && Math.abs(s.cx) <= 200 && Math.abs(s.cz) <= 200, `c=${s.cx},${s.cz}`);
    for (let i = 0; i < 5; i++) await page.keyboard.press('e'); // 350 + 25 -> wraps
    const w = (await state(page)).bearing;
    check('bearing wraps through 360', w >= 0 && w < 360 && near(w, 15, 0.5), `bearing=${w}`);
    await page.click('#btn-compass');
    await page.waitForTimeout(700);
    check('compass resets north', near((await state(page)).bearing % 360, 0, 0.5) || near((await state(page)).bearing, 360, 0.5));
    await context.close();
  }

  // 3. Drag pans, shift-drag rotates, Escape clears selection, buttons have accessible names.
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=0&p=50&z=2&c=0,0`);
    const s0 = await state(page);
    await page.mouse.move(600, 400);
    await page.mouse.down();
    await page.mouse.move(500, 400, { steps: 5 });
    await page.mouse.up();
    const s1 = await state(page);
    check('drag left moves the view centre east', s1.cx > s0.cx + 5 && near(s1.bearing, s0.bearing, 0.01), `cx ${s0.cx} -> ${s1.cx}`);
    await page.keyboard.down('Shift');
    await page.mouse.move(600, 400);
    await page.mouse.down();
    await page.mouse.move(700, 400, { steps: 5 });
    await page.mouse.up();
    await page.keyboard.up('Shift');
    check('shift-drag rotates', Math.abs((await state(page)).bearing - s1.bearing) > 5);
    const names = await page.$$eval('#controls button', (bs) => bs.map((b) => b.getAttribute('aria-label')));
    check('all buttons have an accessible name', names.length === 9 && names.every((n) => n && n.length > 2), names.join(', '));
    await page.click('#btn-share', { force: true });
    await page.waitForSelector('#toast:not([hidden])', { timeout: 3000 }).catch(() => {});
    check('share shows a confirmation', /Linkul a fost copiat|Nu am putut copia/.test((await page.textContent('#toast')) ?? ''), await page.textContent('#toast'));
    await context.close();
  }

  // 3b. Touch: one finger pans, two fingers rotate and zoom (CDP touch events).
  {
    const { context, page } = await openView(browser, url, `#t=${town}&b=0&p=50&z=1&c=0,0`, { hasTouch: true });
    const cdp = await context.newCDPSession(page);
    const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
    const s0 = await state(page);
    await touch('touchStart', [[600, 400]]);
    for (let i = 1; i <= 6; i++) await touch('touchMove', [[600 - i * 15, 400]]);
    await touch('touchEnd', []);
    await settle(page);
    const s1 = await state(page);
    check('one finger pans', Math.hypot(s1.cx - s0.cx, s1.cz - s0.cz) > 5 && near(s1.bearing, 0, 0.01) && near(s1.zoom, 1, 0.001) && s1.selected === null, `c=${s1.cx},${s1.cz}`);
    // two fingers: spread (zoom in) and twist 30 degrees clockwise (bearing decreases)
    await touch('touchStart', [[540, 400], [740, 400]]);
    for (let i = 1; i <= 6; i++) {
      const a = (i * 5 * Math.PI) / 180;
      const r = 100 + i * 15;
      await touch('touchMove', [[640 - r * Math.cos(a), 400 - r * Math.sin(a)], [640 + r * Math.cos(a), 400 + r * Math.sin(a)]]);
    }
    await touch('touchEnd', []);
    await settle(page);
    const s2 = await state(page);
    check('two fingers zoom', s2.zoom > 1.5, `zoom=${s2.zoom}`);
    check('two fingers rotate', near(s2.bearing, 360 - 30, 3), `bearing=${s2.bearing}`);
    await context.close();
  }

  // 4. Failures give a readable message.
  {
    const { context, page } = await openView(browser, url, '#t=nu-exista').catch(async () => {
      const context = await browser.newContext();
      const page = await context.newPage();
      await page.goto(`${url}#t=nu-exista`);
      return { context, page };
    });
    await page.waitForSelector('#message:not([hidden])', { timeout: 10000 });
    check('missing town shows a message', /încărca/.test((await page.textContent('#message-title')) ?? ''), await page.textContent('#message-text'));
    await context.close();
    const ctx = await browser.newContext();
    await ctx.addInitScript(() => {
      HTMLCanvasElement.prototype.getContext = () => null;
    });
    const p = await ctx.newPage();
    await p.goto(`${url}#t=${town}`);
    await p.waitForSelector('#message:not([hidden])', { timeout: 10000 });
    check('no WebGL shows a message', /WebGL/.test((await p.textContent('#message-text')) ?? ''), await p.textContent('#message-text'));
    await ctx.close();
  }
} finally {
  await browser.close();
  await server.close();
}
console.log(failures ? `${failures} FAILED` : 'ALL PASSED');
process.exit(failures ? 1 : 0);
