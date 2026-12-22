# Brief 104 — A link between related scenes ("the same place, in the other scene")

**For:** Sonnet. **Folders:** `viewer/src/main.ts` (the town menu and the first camera), a new small module `viewer/src/related.ts` with its unit test, `viewer/src/landing.ts` and `landing.css` only for point 5, `viewer/public/towns/index.json` (the `related` fields and the order of entries), `viewer/scripts/e2e.mjs` (new checks), `docs/specs/scene-contract.md` (one line where `towns/index.json` is described), one report. No pipeline change. No release is rebuilt.

Read first: `setupTownMenu` and the named views in `viewer/src/main.ts` (about lines 50 to 130); how the link state carries the camera (`hash.ts`: `c=x,z`, `z=`, `b=`, `p=`); `manifest.origin` (`east`, `north` in EPSG:3844 metres) and `manifest.size_m` (a number, or a pair for a rectangle, v2.38); the draft flag (`"draft": true`, commit `4ffe575`).

## Why

Owner, 2026-12-22: "Constanta Harbour can also be attached to Constanta, no?", then "yes, please build the link". Constanța is a 1.5 km town scene with every roof; "Constanța — Portul" is a 9 × 15 km area scene that also covers the old town at lower detail. They stay two releases. The visitor must be able to pass from one to the other and arrive at the same place. The same serves Brașov and its hiking scene, Făgăraș and the Combinat.

## Work

1. **Data.** A new optional field of a `towns/index.json` entry: `"related": ["<id>", ...]`. The link is shown in both directions when either entry names the other (do not require both). Set it for: `constanta` ↔ `constanta-port` (put the field on `constanta` only: the entry of `constanta-port` belongs to another session, do not edit it), `constanta` ↔ `mamaia`, `brasov` ↔ `brasov-trasee`, `brasov` ↔ `poiana-brasov`, `brasov` ↔ `brasov-mtb`, `fagaras` ↔ `fagaras-combinat`, `fagaras` ↔ `mandra`, `calbor`, `sona`. Move entries so that related ones are adjacent in the menu where it costs nothing (`fagaras-combinat` and the three villages after `fagaras`; `brasov-trasee` and `poiana-brasov` after `brasov-mtb`). Do not move or change the `constanta-port` entry.
2. **Menu.** In the town menu, between the towns and "Vederi", a short section (head "În apropiere" or a better two-word Romanian head; say which you chose) with one button for each related scene of the current scene. A related scene that is a draft, or is missing from the list, is not shown (on the host a draft is absent from the list). No section when there is none.
3. **The same place.** A click opens the other scene with the camera on the same ground point: the current camera target in EPSG:3844 (this scene's `origin.east`/`north` plus the local target; check the sign of the z axis against the code, do not assume) minus the other scene's origin. The other scene's origin is in its `manifest.json`: fetch it on the click (not at start-up), or pass the point in the link and let the opened scene convert it; choose the simpler one and say which. Keep the bearing. Tilt and zoom: use the other scene's home tilt, and a zoom that keeps roughly the same ground width on screen, clamped to what the other scene allows; if that is hard to do well, open at the other scene's home zoom and say so.
   - If the point lies outside the other scene's box (`size_m`, a number or a pair), open the other scene at its home view.
   - The opened link must be a normal shareable link (the usual tokens), so a reload gives the same view.
4. **Robustness.** A missing or broken manifest of the other scene: open it at its home view. No script error in any case. The existing town change (a plain menu click) is unchanged.
5. **Landing (small, optional).** If it is a few lines: on the landing grid, a card shows a small line "vezi și: X, Y" for its related scenes, each a link. Skip it if it crowds the card; say what you did.
6. **Tests.** Unit: the conversion between two origins (both directions give back the start point), the inside-the-box test for a square and for a rectangle, the symmetric lookup of `related`, drafts left out. e2e with two fixtures or two real releases (`constanta` and `mamaia`, `fagaras` and `fagaras-combinat` are in the main checkout): the section shows; a click lands on the same EPSG:3844 point within 5 m; a point outside the other box opens the home view; a scene with no related entry has no section; a draft is not offered. Run `pnpm test`, `pnpm build`, e2e on `fixture`, `constanta` and `fagaras-combinat`.
7. **Pictures.** The menu open with the section, at 1280 × 800 and at 390 × 844 (the menu scrolls there: check that the section is reachable), and one before/after pair of a jump (Făgăraș town to the Combinat scene at the same street).

## Output

Report `docs/briefs/reports/104-related-scenes.md`. Commit on branch `brief-104`.

## Rules

First run `git checkout -B brief-104 main` in your worktree. Do not edit the pipeline, `town.yaml` files, `docs/backlog.md`, `docs/activity-log.md`, or the `constanta-port` entry of `index.json`. Other sessions work in `main.ts`, `town.ts` and `e2e.mjs`: keep your edits there small and say exactly which lines. Symlink the releases of the main checkout (`/Users/pax/xdev/l/3d-town/viewer/public/towns/<id>`) into your worktree's `viewer/public/towns/`; do not commit the links; write nothing into those folders. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again. Dev server port 5194 for pictures. Pictures and scratch files go to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-104/` (the Mac disk is nearly full). Stop only processes you started. No network, no push, no upload.
