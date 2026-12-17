# Brief 57 — Landing page: an index of the towns

**For:** Sonnet. **Folders:** `viewer/` (`index.html`, `src/`, `scripts/e2e.mjs`, tests, `public/towns/index.json`), `scripts/deploy.sh` only if the new files need it, one report.

Owner request (2026-12-18): "On the UI, I would like landing to be an index of cities, and remove 'scena de proba'."

Read first: `viewer/src/main.ts` (town choice at start, the town menu, the fallback to `fixture`), `viewer/public/towns/index.json`, `viewer/scripts/e2e.mjs`, `docs/specs/scene-contract.md` (manifest fields), `docs/deploy.md`.

## Task

1. **Landing.** An address without `#t=` shows an index of the towns, not Brașov. One card for each town of `towns/index.json`, in that order: the name, a small picture of the town, and one line of facts from its `manifest.json` (for example the size of the area and the number of buildings; use fields that exist, invent none). A click opens the town at its home view (`#t=<id>`). Romanian UI copy: short sentences, one term for each concept; a page title and one line that says what the site is (work in progress, illustrative models).
2. **Pictures.** A script (`viewer/scripts/`) renders one thumbnail per town from its release with Playwright (home view, no UI chrome), as WebP or JPEG, at most 40 KB each, into `viewer/public/towns/<id>/thumb.<ext>` (build output, git ignores it; the deploy script must upload it: check its file lists). A missing thumbnail shows a neutral placeholder, not a broken image.
3. **Weight.** The landing loads no GLB and no Three.js scene: the first paint needs only the HTML, the CSS, the index, the manifests (or one small generated `towns/cards.json` if that is simpler and smaller) and the thumbnails. Report the transferred bytes of the landing. Keep the viewer bundle for a town link unchanged in behaviour.
4. **Remove "Scenă de probă"** from the menu and the index (`index.json`). The `fixture` release stays in the repository for tests and still opens with `#t=fixture`. The fallback "Brașov is not available, see a test scene" goes: an unknown or missing town shows the existing message and a link back to the index.
5. **Way back.** The town menu in the viewer gets an entry (or the site title is a link) that returns to the index. Browser back and forward work between the index and a town. A shared link with `#t=` and camera values opens the town as before.
6. Phone layout (390 px wide): cards in one column, tap targets at least 44 px. Keyboard: cards are links, focus is visible. Respect `prefers-reduced-motion`.
7. Update `e2e.mjs` for the new start (the checks that relied on the default town or on the `fixture` menu entry) and add checks: the landing lists the towns of `index.json`; a card opens its town; the landing requests no `.glb`.

## Checks

`pnpm test`; `pnpm build` (strict tsc); `pnpm e2e` on fixture, fixture-tiled, brasov, sibiu; `PROD=1` once. Screenshots of the landing at 1280 × 800 and 390 × 844, and of the way back; read them and say what is ugly. `scripts/deploy.sh` dry run: say which new files it lists (do not run `--go`). Report `docs/briefs/reports/57-landing-index.md` with backlog and log lines and what you did not check.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/`. No new runtime dependency; no web font or other request to another host. No host name, user or path of the deploy target in the repository. Another agent (brief 58) adds a display toggle in `viewer/src` (the overlay menu and `town.ts`): keep your change to the start-up, the menu and new files, and keep diffs in shared files small. Use your own port, not 5173. Start no detached process; stop only programs that you started, by process id. No push, no upload.
