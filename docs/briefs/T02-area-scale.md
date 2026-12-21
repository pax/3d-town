# Brief T02 — Area scene, part 1: scene kind, terrain rule, tile size, forest

**For:** Sonnet (build). **Worktree:** `/Users/pax/xdev/l/3d-town-trails`, branch `trails`. Do not touch `/Users/pax/xdev/l/3d-town`.

Read first: `CLAUDE.md`; `docs/specs/trails.md` §1 to §4 and §9 (camera line); `docs/specs/scene-contract.md` section vA.1; report `docs/briefs/reports/T01-trails-poiana-feasibility.md` parts B to D (items 1, 5, 6, 9, 11).

## Goal

`towns/poiana-brasov/town.yaml` builds with GEDTM30 as a 7 km area scene that loads inside the first-view budget and shows a forest near the camera. No routes yet (brief T03).

## Work

1. **`kind: area`** in `town.yaml` (default `town`), written to `manifest.kind` only for an area. Add `kind` to the `poiana-brasov` entry of `viewer/public/towns/index.json` when you add the town there.
2. **T1 on open ground** for an area scene (`trails.md` §3). The wooded polygons are known before the terrain loads, or change the order with the smallest edit. Log the cell count and both medians.
3. **`terrain.cell_m`** (default 10): the tile grid step; the overview cell is 2 × `cell_m`. Build Poiana Brașov with 10 and with 20. Compare tile bytes, overview bytes, build time and pictures (a ridge view, the resort, a close slope). Keep 20 if buildings and roads sit correctly and the ridge lines do not visibly change; else keep 10 and say why. T7 is information for an area scene.
4. **Tiles of 1,000 m**, `size_m: 7000`. Measure the tile sizes (raw, gzip). If a tile exceeds 0.8 MB gzip, name the layers that weigh most and propose one cut; do not redesign.
5. **Overview for an area:** no forest cones; terrain at 2 × `cell_m`. Target at most 1.0 MB gzip. If streams or minor roads weigh much or look busy at massif zoom, keep only rivers and roads of class `tertiary` and above in the overview.
6. **Forest cap for each tile** for an area scene (`trails.md` §4); the release cap stays for towns. Report the tree count of the release and of the densest tile.
7. **Camera:** `home_camera.target` (contract vA.1); the orbit target follows the terrain height under it, also after a pan. Choose a home view for Poiana Brașov that shows the resort and the summit ridge. Set a `zoomMin` that shows the whole scene.
8. Replace the three throwaway configs of T01 by one `towns/poiana-brasov/town.yaml` (GEDTM30, aerial stage off). Commit the `pipeline/sources.lock.json` entry of the GEDTM30 window (it is modified in the worktree).
9. The picture notes 4 and 6 of report T01 (colour step at the border between the overview and a loaded tile; jagged forest edge on the overview): find the cause. Fix it if the fix is small and changes no town; else report it.

## Checks

- **Byte identity:** build Brașov and Sibiu before your first engine change (to the scratch folder, `--out`) and after your last; compare the sha256 of every release file. They must be equal. A difference stops the work: report it.
- `uv run pytest -q` and, in `viewer/`, `pnpm test` and `pnpm build` pass. Add tests for T1 on open ground, `cell_m`, the per-tile cap and `kind`.
- `TOWN=poiana-brasov pnpm e2e` runs; fix what an area scene breaks in the checks without weakening a town check. `TOWN=brasov pnpm e2e` still passes (use a release built to the scratch folder and linked into the worktree viewer; dev server port 5183).
- Two builds of Poiana Brașov give identical bytes.
- First view of Poiana Brașov: bytes (gzip) against the 3 MB budget, with the tiles that load.
- Pictures to `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T02/shots/`: home, whole massif from two sides, summit ridge, resort, a close slope, a close forest view. Look at them and say what is wrong.

## Rules

Environment and disk rules as in brief T01 (shared Python environment: `PYTHONPATH` to this worktree, `UV_NO_SYNC=1`; releases to the data disk with `--out`; at most 1 GB on the internal disk; port 5183; stop only your own processes). No push, upload or merge. No fetch from outside platforms. Stage only your paths; small commits; commit message ends with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

You may change `pipeline/`, `viewer/`, `towns/poiana-brasov/`, tests, and `viewer/public/towns/index.json`. The specs are set: when the code must deviate from `trails.md` or the contract, record the deviation in `trails.md` §11 with the measurement and continue; when a step would change an invariant, another spec or a dependency, stop that step and report. Do not edit `docs/backlog.md` or `docs/activity-log.md` (the main session writes them).

## Output

`docs/briefs/reports/T02-area-scale.md`: what changed (files), the measurement tables (cell 10 against 20; tile and overview bytes; trees; first view; build time), the byte-identity result with the hashes compared, test counts, the picture list with what they show, deviations, what you did not check. Final message: the commits, the five main numbers, each failure, each assumption.
