// Renders one thumbnail per town: viewer/public/towns/<id>/thumb.webp (480 x 300, at most 40 KB). The `thumb_camera` of the manifest (v2.24) or else the home view, without the page controls.
// Env: TOWNS=a,b limits the towns (default: every town of towns/index.json that has a release). Git ignores the files; the deploy script sends them.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { launch, openView, settle, startServer, viewerDir } from './lib.mjs';

const MAX_BYTES = 40_000;
const W = 480;
const H = 300;
const dir = join(viewerDir, 'public', 'towns');
const index = JSON.parse(readFileSync(join(dir, 'index.json'), 'utf8'));
if (process.argv.length > 2) { console.error('thumbs.mjs takes no arguments. Use TOWNS=a,b node scripts/thumbs.mjs'); process.exit(2); }   // an ignored argument rewrote every picture (2026-12-25)
const only = process.env.TOWNS?.split(',');
const ids = index.map((t) => t.id).filter((id) => (!only || only.includes(id)) && existsSync(join(dir, id, 'manifest.json')));

const { server, url } = await startServer(5232);
const browser = await launch();
let failed = 0;
try {
  for (const id of ids) {
    const tc = JSON.parse(readFileSync(join(dir, id, 'manifest.json'), 'utf8')).thumb_camera;
    const cam = tc ? `&b=${tc.bearing}&p=${tc.tilt}&z=${tc.zoom}&c=${tc.cx ?? 0},${tc.cz ?? 0}` : '';
    const { context, page, errors } = await openView(browser, url, `#t=${id}${cam}`, { viewport: { width: W * 2, height: H * 2 } });
    await page.addStyleTag({ content: '#title,#controls,#credit-line,#legend,#card,#toast,#street-names{display:none !important}' });
    await settle(page);
    const png = await page.screenshot({ type: 'png' });
    // Scale to W x H and encode as WebP in the page (Playwright saves only PNG and JPEG). Lower the quality until the file fits.
    const b64 = await page.evaluate(async ({ b64, W, H, MAX }) => {
      const img = new Image();
      img.src = `data:image/png;base64,${b64}`;
      await img.decode();
      const c = document.createElement('canvas');
      c.width = W;
      c.height = H;
      const g = c.getContext('2d');
      g.imageSmoothingQuality = 'high';
      g.drawImage(img, 0, 0, W, H);
      for (let q = 0.82; q >= 0.3; q -= 0.06) {
        const blob = await new Promise((r) => c.toBlob(r, 'image/webp', q));
        if (blob.size <= MAX || q < 0.35) {
          const buf = new Uint8Array(await blob.arrayBuffer());
          let s = '';
          for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode(...buf.subarray(i, i + 0x8000));
          return btoa(s);
        }
      }
    }, { b64: png.toString('base64'), W, H, MAX: MAX_BYTES });
    const out = Buffer.from(b64, 'base64');
    writeFileSync(join(dir, id, 'thumb.webp'), out);
    const ok = out.length <= MAX_BYTES && errors.length === 0;
    if (!ok) failed++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${id} ${out.length} bytes`, errors.join(' | '));
    await context.close();
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(failed ? 1 : 0);
