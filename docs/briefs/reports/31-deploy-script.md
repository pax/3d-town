# Report 31 — Deploy script

## Done
- `scripts/deploy.sh`, `scripts/deploy.env.example`, `scripts/htaccess.template`, `docs/deploy.md`, `viewer/scripts/deploy-smoke.mjs` (new). No existing viewer file changed.
- Flags: none (dry run), `--go`, `--towns a,b`, `--viewer-only`, `--towns-only`, `--index`, `--no-build`, `-h`. Target from `~/.3d-town-deploy.env` (`TOWN3D_DEPLOY_TARGET`, `TOWN3D_DEPLOY_URL`, optional `TOWN3D_TOWNS_DIR`); a variable set in the shell also works (as in gov2).
- Checks (also in dry run): `pnpm build`; no `.map` in dist; credit line in the page and `OpenStreetMap` in the script; per town every manifest file exists with the right bytes and sha256, no unlisted file; manifest sources name OSM, EUBUCCO and a terrain source with licence and credit; fixtures refused.
- Upload order: `.htaccess`, viewer assets, town data (all towns), manifests, `towns/index.json`, `index.html`. rsync `-rlRcz --delay-updates --backup --backup-dir=../3d-town-backup-<stamp>`, no delete; a lock folder prevents two uploads at once.

## Hard
- `AddOutputFilterByType` needs `mod_filter` in Apache 2.4. The first template gave HTTP 500 on a local Apache without it. Fixed with a nested `<IfModule mod_filter.c>`; tested both ways (with and without `mod_filter`: 200 in both cases).
- The viewer `dist/towns` holds the committed fixtures. The script never sends it; towns come from a separate folder.
- `--delay-updates` with `-c` and `--backup` works (tested). Time-only changes made noisy dry runs; dropped `-t`.

## Decided
- No viewer change. The viewer already uses `base: './'` and `?v=<built>` on every town file except `manifest.json?v=1` (constant) and `index.json` (no query). So manifest, index and page get `no-cache`; hashed/versioned files get one-year `immutable`. A cache-version fix is not needed.
- `towns/index.json` on the host is generated from the source index without fixtures and without towns that lack a release. With `--towns` the menu is not sent unless `--index` is given (a partial list would shrink the menu).
- The target is one dedicated folder; `.htaccess` there is replaced (old one goes to the backup).
- Brotli stays commented out. In a local test with both blocks active, a client that sends `gzip, br` got gzip.
- The e2e script starts its own server and cannot take a URL; I wrote `viewer/scripts/deploy-smoke.mjs` (load a town, measure transfer, click selects a building) and ran it against a real local Apache.

## Measured
Raw and gzip (zlib level 6, the whole town folder), and the first view in Chromium 1280x800 at the home camera under `/3d/` on Apache with the real `.htaccess` (wire = compressed transfer, raw = after decompression):

| Town | Folder raw MB | Folder gzip MB | First view wire MB | First view raw MB | Files in first view |
|---|---|---|---|---|---|
| brasov | 33.8 | 10.2 | 4.85 | 16.60 | 12 (9 tiles) |
| sibiu | 3.8 | 1.1 | 1.09 | 3.82 | 3 |
| oradea | 2.5 | 0.8 | 0.80 | 2.51 | 3 |
| sighisoara | 15.5 | 4.3 | 4.44 | 15.49 | 12 (9 tiles) |
| cluj | 13.3 | 4.3 | 4.44 | 13.26 | 12 (9 tiles) |
| constanta | 6.9 | 2.3 | 2.40 | 6.87 | 12 (9 tiles) |
| iasi | 12.6 | 3.9 | 3.97 | 12.61 | 12 (9 tiles) |
| timisoara | 10.1 | 3.8 | 3.85 | 10.13 | 12 (9 tiles) |
| ploiesti | 12.2 | 3.7 | 3.82 | 12.23 | 12 (9 tiles) |
| **towns total** | **110.7** | **34.4** | **29.7** | **93.5** | |

Viewer build: 667 KB raw, 171 KB gzip (html, one script, one css), the same for every first view. In one 1280x800 view, 9 of 25 or 9 tiles load, so the first view is the whole town for 1.5 km towns. Without compression, the first view is about 3.1 times larger. The `index.json` request is not counted. `viewer/public/towns` raw: 107 MB by `du`, 110.7 MB by file bytes.
Local upload of all towns to a folder: 2.3 s. A second run sends nothing. An update test (one changed tile and manifest) sent only those two files and put the old two in the backup folder. A corrupt tile stopped the script (exit 1).
Headers on Apache 2.4.71 with the template: `.glb` `model/gltf-binary` + gzip + immutable; `buildings.json` gzip + immutable; manifest, index, page `no-cache`, `If-None-Match` gives 304; js `text/javascript`; brotli block works when enabled; a folder without final slash redirects 301.
Local test result, verbatim last lines:
```
{"town":"brasov","ok":true,"selected":242,"errors":[],"bad":[],...
{"town":"sibiu","ok":true,"selected":6,"errors":[],"bad":[],...
Test Files  5 passed (5)   Tests  47 passed (47)   (pnpm test)
```
All 9 towns passed at `/3d/`; sibiu and sighisoara also at `/deep/er/path/`. Each ran with no console error and no HTTP error.

## Assumed (not verified)
- DreamHost has `mod_deflate`, `mod_filter`, `mod_headers`, `mod_mime`, and allows `.htaccess` overrides for these directives. Only a local Apache was tested.
- The basic-auth block was not run. Brotli on DreamHost is unknown.
- GitHub Pages (docs.github.com, 2026-12-15): verified: 1 GB site limit, 1 GB recommended repository size, 50 MiB warning and 100 MiB block per file, 100 GB per month soft bandwidth, 10 minute deploy timeout, publishing from a branch root, `/docs`, a dedicated branch or an Actions artifact, private sites only on Enterprise Cloud, no commercial use. Not verified: `.glb` compression and MIME type, custom headers or cache times, whether a public repository forces a public site.
- The 100 GB bandwidth figure in the docs (20 000 to 100 000 first views) is my arithmetic.

## Open
- A visitor in the few seconds between data step and manifest step, or a tab open during an update, can see old and new files together (reload fixes). Closing it needs a release-named folder from the pipeline, or an SSH rename step.
- A data file changed without a new `built` stays cached for one year. The script does not detect it (idea: warn when a data file changes and the manifest does not).
- The dry run opens an SSH connection (rsync reads the host list). The dry run does not print a total of bytes to send; it prints each file size.
- Backup folders on the host grow; nothing prunes them.
- Other agents' viewer changes: the smoke script uses `window.__town` (`screenOf`, `state().selected`, `info().loadMs`, `quiet`) from `viewer/src/main.ts`.
