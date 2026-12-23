import { execSync } from 'node:child_process';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { extname, join } from 'node:path';
import { defineConfig, type Connect } from 'vite';

// The landing shows the commit that the viewer was built from (index.html: %VITE_COMMIT%).
process.env.VITE_COMMIT = execSync('git rev-parse --short HEAD').toString().trim();

// The special projects are plain files in experiments/<name>/site; the host serves them beside the viewer. The dev and preview servers do the same.
const TYPES: Record<string, string> = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.woff2': 'font/woff2' };
const projects: Connect.NextHandleFunction = (req, res, next) => {
  const [dir = '', ...rest] = decodeURIComponent((req.url ?? '').split('?')[0]!).split('/').slice(1);
  const site = join(import.meta.dirname, '../experiments', dir === 'monument-kit' ? 'monument_kit' : dir, 'site');
  if (!/^[a-z0-9-]+$/.test(dir) || rest.includes('..') || !existsSync(site)) return next();
  let file = join(site, ...rest);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!existsSync(file)) return next();
  res.setHeader('Content-Type', TYPES[extname(file)] ?? 'application/octet-stream');
  res.end(readFileSync(file));
};

export default defineConfig({
  plugins: [{ name: 'projects', configureServer: (s) => void s.middlewares.use(projects), configurePreviewServer: (s) => void s.middlewares.use(projects) }],
  base: './',
  build: { chunkSizeWarningLimit: 700 },
  test: { include: ['tests/**/*.test.ts'] },
});
