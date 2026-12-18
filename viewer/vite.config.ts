import { execSync } from 'node:child_process';
import { defineConfig } from 'vite';

// The landing shows the commit that the viewer was built from (index.html: %VITE_COMMIT%).
process.env.VITE_COMMIT = execSync('git rev-parse --short HEAD').toString().trim();

export default defineConfig({
  base: './',
  build: { chunkSizeWarningLimit: 700 },
  test: { include: ['tests/**/*.test.ts'] },
});
