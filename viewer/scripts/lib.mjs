// Shared helpers for the Playwright scripts: a Vite dev server and a headless Chromium with software GL.
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { createServer, preview } from 'vite';

export const viewerDir = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Dev server, or the built `dist/` when PROD=1 (run `pnpm build` first). */
export async function startServer(port = 5199) {
  if (process.env.PROD) {
    const server = await preview({ root: viewerDir, preview: { port, strictPort: false, host: '127.0.0.1' }, logLevel: 'error' });
    const addr = server.httpServer.address();
    return { server: { close: () => new Promise((r) => server.httpServer.close(r)) }, url: `http://127.0.0.1:${addr.port}/` };
  }
  const server = await createServer({ root: viewerDir, server: { port, strictPort: false, host: '127.0.0.1' }, logLevel: 'error' });
  await server.listen();
  const url = `http://127.0.0.1:${server.config.server.port}/`;
  return { server, url };
}

export async function launch() {
  return chromium.launch({
    headless: true,
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'],
  });
}

/** Open the viewer at `hash`, wait until the scene has rendered, and collect console errors. */
export async function openView(browser, url, hash, contextOptions = {}) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...contextOptions });
  const page = await context.newPage();
  const errors = [];
  page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  page.on('pageerror', (e) => errors.push(String(e)));
  const t0 = Date.now();
  await page.goto(`${url}${hash}`);
  await page.waitForFunction(() => window.__town && document.getElementById('loading').hidden, null, { timeout: 30000 });
  const wallMs = Date.now() - t0; // navigation start to first rendered frame
  await settle(page);
  return { context, page, errors, wallMs };
}

/** Wait for two animation frames so that on-demand renders and the hash debounce have finished. */
export async function settle(page) {
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  await page.waitForTimeout(350);
}
