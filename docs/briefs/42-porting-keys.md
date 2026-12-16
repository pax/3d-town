# Brief 42 — Porting keys: projection, OSM extract, heights without EUBUCCO, terrain from several tiles

**For:** Sonnet. **Folders:** `pipeline/`, `scripts/deploy.sh` (the EUBUCCO check only), `viewer/scripts/e2e.mjs` (gap 12 only), `docs/guide/`. The data disk can be detached at short notice: commit in small chunks; track each detached job.

## Goal

A town outside Romania builds without code edits. The nine Romanian towns build to the same bytes as before. Read `docs/guide/porting-gaps.md` first: it gives file and function for each gap.

## Contract text (the overseer decided; implement exactly, report a problem instead of deviating)

`town.yaml`, all optional, each default gives the behaviour of today:

- `crs: "EPSG:3844"` — the metric grid of the scene. Any projected CRS in metres that pyproj knows. `manifest.origin.crs` carries it. The EUBUCCO match stays in EPSG:3035.
- `osm: {url: <Geofabrik .osm.pbf URL>}` — default: the Romania extract.
- `heights: {source: eubucco | none}` — default `eubucco`. With `none`, the build reads no EUBUCCO file, `eubucco_region` is not required, the credits do not list EUBUCCO, and each height comes from the rest of the priority chain.
- Terrain: the build reads every GLO-30 tile that touches the window (gap 4). No key.
- `sea: {level_m: 0}` (gap 9) only if it is a few lines.

Out of scope: adapters for other height files, the aerial service, viewer language, roof name rules (gaps 5 to 8, 11).

## Steps

1. Baseline: build the nine towns from your worktree before any change, into scratch on the data disk.
2. Implement gaps 1, 2, 3, 4, 10, 12 with tests (a unit test per key; a fixture test with a UTM `crs`).
3. Byte check: rebuild the nine towns; every file identical to the baseline, the `built` line of `manifest.json` excepted. A difference blocks the brief: find the cause.
4. **One test town outside Romania:** a 500 m scene, one file, `heights: {source: none}`, a UTM `crs`, in a small EU country with a small Geofabrik extract (suggestion: Luxembourg, old town; extract about 40 MB). Downloads allowed for this: one OSM extract under 100 MB and the GLO-30 tile, to the data disk. Pin them in a separate lock section or file so that the Romanian pins do not change. Build it, load it in the viewer on your own dev server (not port 5173), take two screenshots, read them, say what you see.
5. Full `uv run pytest -q`; `pnpm test`; `pnpm build`; `pnpm e2e` on fixture, brasov and the test town.
6. Update `docs/guide/README.md` and `porting-gaps.md`: mark what is now done and what was run.
7. Report `docs/briefs/reports/42-porting-keys.md` with the proposed spec text for `docs/specs/scene-contract.md` (do not edit the spec), backlog and log lines.

## Rules

Do not add the test town to `viewer/public/towns/index.json` in git; keep its release out of git. No push, no upload. No personal or project detail in a request. Stage only your paths. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/porting-42/`.
