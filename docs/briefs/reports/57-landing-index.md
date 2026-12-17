# Report 57 — Landing page: an index of the towns

## Done
- An address without `t=` shows the index: title, one line of status, one card per town of `towns/index.json` (name, thumbnail, size of area and building count from `manifest.json`). A card links to `#t=<id>`.
- `src/boot.ts` is the new entry. With `t=` it imports `main.ts` (Three.js loads only then). Without it, it imports `landing.ts` (1.4 KB). A hash change between index and town reloads the page, so back and forward work.
- "Scenă de probă" removed from `index.json`. `#t=fixture` still opens. The fallback to the fixture is removed. A missing town shows the old message and a link "Toate orașele".
- The town menu has a first entry "Toate orașele" (pushes a history entry).
- `viewer/scripts/thumbs.mjs` renders `towns/<id>/thumb.webp` (480 x 300, at most 40 KB; Playwright screenshot at 960 x 600, scaled and encoded as WebP in the page). Measured: 28.4 to 38.7 KB.
- `scripts/deploy.sh`: one change. The release check no longer reports `thumb.webp` as "not in the manifest". The dry run lists the 9 `towns/<id>/thumb.webp` files and the changed `index.html`. Not run with `--go`.
- `e2e.mjs`: new section 15 (landing list and order, names, no `.glb`, no main chunk, card opens town, menu returns, back and forward, phone layout, shared link). Menu selector uses `button[data-town]`. Missing-town check has the back link.

## Measured
- Landing transfer, PROD build, gzip level 6: 23 requests, 353,267 bytes (about 312 KB thumbnails, about 33 KB manifests, about 8 KB page, CSS, JS). Raw 464 KB. No `.glb`, no `main-*.js` (170 KB gzip).
- Dev server, same page: 410 KB gzip, 28 requests (unbundled modules).
- Tests: `pnpm test` 55 passed. `pnpm build` ok. `pnpm e2e` ALL PASSED on fixture, fixture-tiled, brasov, sibiu. `PROD=1` on brasov ALL PASSED.
- Screenshots (read): `/private/tmp/claude-501/s/422993064509/scratchpad/shots/` : `landing-1280.png`, `landing-390.png`, `town-menu.png`, `way-back.png`, `missing-town.png`. (The shots were taken before the small separator style under "Toate orașele" was added.)

## What looks weak
- Thumbnails use each town's home view, so framing differs: Sibiu and Oradea (500 m) show the tile edge and the grey buffer; the 1.5 km towns fill the card. Brașov is a close crop of a 2.5 km area. Acceptable, not uniform.
- 9 manifests are fetched for two facts (33 KB). A small `cards.json` would save about 30 KB and 8 requests, but needs a generated file in the deploy. Not done.
- The 390 px page is long (9 cards, about 270 px each). Plain, no search.
- The town has no way back to the index if `towns/index.json` fails to load (the menu is absent). The message screen has the link.

## Not verified
- Real phone, real network, Safari/Firefox (Chromium with software GL only). WebP in old browsers: not checked (missing image shows the grey placeholder).
- Keyboard focus ring and `prefers-reduced-motion` on the landing: by CSS only, no screenshot. Touch target height is tested (cards 284 px high).
- `deploy.sh --go`, the host, caching headers for `thumb.webp` (htaccess not changed).
- Brief 58 merge: it edits `viewer/src` shared files; my changes there are in `main.ts` (menu entry, load fallback) only.

## Choices
- Separate entry module, not a branch in `main.ts`: keeps Three.js out of the landing, with a small diff in `main.ts`.
- Reload on hash change between index and town: simple, matches the existing town switch.
- WebP encoded in the page: no new dependency.
- Landing CSS in new `landing.css`: avoids conflicts in `style.css`.

## Backlog / log lines
- [x] Landing is an index of towns; "Scenă de probă" removed from the menu (brief 57).
- [ ] Run `viewer/scripts/thumbs.mjs` after each town build; deploy sends `thumb.webp`.
- 2026-12-18 — Landing index: landing loads 353 KB gzip (23 requests, no GLB, no Three.js); thumbnails 28 to 39 KB each; the fixture fallback is gone.
