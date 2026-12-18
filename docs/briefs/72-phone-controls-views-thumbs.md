# Brief 72 — Every control reachable on a phone; named views; a camera for each thumbnail

**For:** Sonnet. **Folders:** `viewer/src/`, `viewer/index.html`, `viewer/src/style.css`, `viewer/scripts/` (e2e, `thumbs.mjs`), `viewer/tests/`, `pipeline/pipeline/export.py` and the `town.yaml` reader (only to copy two keys into the manifest), `pipeline/tests/`, the `town.yaml` files named below, `docs/specs/scene-contract.md` (only a new v2.24 section), one report. Check the mount of the data disk before each use.

Read first: `docs/reviews/2026-12-18-project-audit.md` (the Hunedoara and index paragraphs, finding 3); the activity log entry "Brief 68"; `viewer/src/main.ts` (free map area, `revealAboveCard`, the town menu); `viewer/scripts/thumbs.mjs`.

Other sessions work in the viewer: ro3d-meta0 (brief 81, a "Straturi" menu, contract v2.23) and 3d-ro-1812-hiking (branch `trails`). Keep your change of the town menu and of the controls column small. Rebase on `main` before the last commit.

## Part A — every control is reachable (left from brief 68)

At 844 × 390 the side controls run off the bottom of the screen: Share, Info and the layer button cannot be reached. At 390 × 844, an open card covers the lower controls. Fix both with the smallest layout change. A suggestion: on a short screen, put the controls in two columns, or drop the zoom buttons there (pinch and wheel zoom stay); with the card open on a phone, keep the controls above the card. e2e at 390 × 844 and 844 × 390, card closed and open, on Brașov: `elementFromPoint` at the centre of each control returns that control.

## Part B — named views and a thumbnail camera (contract v2.24, decided by the overseer; write this section into the contract, then implement it)

- `town.yaml` may hold `views`: a list of `{id, name, bearing, tilt, zoom, cx, cz}` (name in Romanian; `cx`, `cz` in local metres as in the URL `c=`). The manifest copies it as `views`. The home view is not repeated in the list.
- `town.yaml` may hold `thumb_camera`: `{bearing, tilt, zoom, cx?, cz?}`. The manifest copies it. `thumbs.mjs` renders the thumbnail from `thumb_camera` when present, else from `home_camera`.
- Viewer: when `views` exist, the town menu shows them under a heading "Vederi", below the list of towns. A choice animates the camera to the view and writes the URL as any camera move does. Nothing else changes.
- A release without these keys is valid and looks as before. Two builds give the same bytes; all `.glb` files stay byte-identical.

## Part C — choose the cameras (look at every picture)

1. **Hunedoara:** two views, "Castelul Corvinilor" and "Centrul" (the square or the main street centre; read report 64 and the OSM names to place it). The castle view must show the whole castle outline; the home view stays as it is unless one of the two views is clearly better as the opening view (then say so in the report and change nothing: the overseer decides).
2. **Thumbnails:** for every place, look at the current thumbnail (`viewer/public/towns/<id>/thumb.webp` in the main checkout) and the audit index picture. Set `thumb_camera` where the crop edge or the grey buffer takes more than about a quarter of the picture (the audit names Sibiu and Oradea), or where the main landmark is missing. Keep each thumbnail under 40 KB (Râșnov is close).
3. Rebuild only the places whose `town.yaml` you changed, into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-72/<id>/`; compare with the releases in the main checkout: `.glb` and `buildings.json` identical, the manifest differs only in `views`, `thumb_camera` and `built`. Render the new thumbnails from these builds into the same folder. Give before and after thumbnails side by side in one sheet per place (PNG in the work folder).

## Output

Report `docs/briefs/reports/72-phone-controls-views-thumbs.md`: the change, the e2e and test results, the cameras chosen and why, the sheets you looked at, and what you did not check. `pnpm build`, `pnpm test`, `pnpm e2e` and `TOWN=brasov pnpm e2e` must pass. Commit on branch `brief-72`. Do not copy releases or thumbnails into the main checkout; the overseer does that.

## Rules

First run `git checkout -B brief-72 main` in your worktree. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other spec sections, or files outside the folders above. No network request. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`; in pytest add `-k "not solver_crash"`. Revert any change to `pipeline/sources.lock.json` that a build makes. Dev server and e2e: use port 5188 for your own server; keep the committed default ports in the scripts. Stop only processes you started, by process id. No push, no upload.
