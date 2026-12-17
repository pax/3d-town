# Brief 46 — Aerial trees: fewer false crowns, and crowns as GPU instances

**For:** Sonnet. **Folders:** `pipeline/` (`aerial_green.py`, the scene, tiled and export code for the tree layers, tests), `viewer/src` (loading of the new layer), one report. The data disk can be detached at short notice: run nothing that you cannot stop in a minute; commit in small chunks. Do part A first and commit it before part B.

Read first: `docs/briefs/reports/43-aerial-2-trees-green.md`, `docs/specs/scene-contract.md` (v2.8 `forest_trees`, v2.9, v2.14), `docs/specs/aerial-extractor.md` §4.4, `pipeline/pipeline/aerial_green.py`, the code that writes `forest_trees`, and how the viewer draws it.

## Part A — false crowns

1. No crown and no yard green inside an OSM `leisure=pitch`, `leisure=track`, `leisure=swimming_pool`, `amenity=fountain` or water polygon, nor within 2 m of one.
2. Dark roofs of buildings that OSM lacks (seen in Sibiu: about ten crowns and a patch on a dark grey hall roof): add a test that separates a roof from a crown. Suggestion: a crown is textured (local luminance variance) and has no long straight edge; a roof region is smooth and bounded by straight edges. Use what works on the Sibiu case and state the numbers. Do not lose more than 5% of the crowns that brief 43 kept in the Timișoara park and on the Brașov slope (count them in a fixed window before and after).
3. Numbers per town: crowns removed by each rule.

## Part B — crowns as instances (contract text below; the overseer decided)

- Aerial crowns leave the `trees` mesh layer. They go into a new layer **`aerial_trees`**, instanced with `EXT_mesh_gpu_instancing` (TRANSLATION and SCALE), in the same way as `forest_trees`, with the round crown mesh of the `trees` layer as the instanced mesh. Schema 1 towns (Sibiu, Oradea) get the same layer in `scene.glb`. OSM tree points stay in `trees` as today.
- The viewer draws `aerial_trees` like `forest_trees` (not pickable, hidden under the same toggles as trees). A release without the layer loads as before.
- The size budget stays: a tile grows by at most 10% gzip against a build without the module. With the cheaper trees the build keeps more of them: report found, kept and dropped per town, before and after.
- Yard green stays a draped mesh in this brief.
- `manifest.tiles.list[].tree_instances` counts both instanced layers, or add `aerial_tree_instances`: choose the one that keeps the viewer code smallest and say why.

## Checks

1. Two builds identical (the `built` line of `manifest.json` excepted). Switches off: identical to the baseline of `main` (the releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` of sighisoara, constanta, iasi, ploiesti are that baseline; for the five aerial towns build a switch-off baseline yourself before any change).
2. Full `uv run pytest -q` (alone, not beside a build or a browser test); `pnpm test`; `pnpm build`; `pnpm e2e` and `node scripts/first-view.mjs` on brasov, timisoara, cluj, sibiu. First view at most 3 MB.
3. Pictures: the Sibiu hall roof, the Brașov pitch, the Timișoara park, one dense block in Cluj: before (main) and after, same camera. Read every PNG; say what you see and what is worse. Frame rate: report the frame time of the Brașov default view before and after, if the e2e script prints one.
4. Report `docs/briefs/reports/46-aerial-trees-instances.md` with the proposed contract text (v2.15), backlog and log lines.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/trees-46/`. No downloads, no new dependency. No push, no upload.
