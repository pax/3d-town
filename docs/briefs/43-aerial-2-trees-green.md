# Brief 43 — Aerial module 2: trees and yard green (`aerial-2`)

**For:** Sonnet. **Folders:** `pipeline/` (`aerial.py` or a new `aerial_green.py`, the scene and export code for the `trees` and `green` layers, tests), `viewer/` only if a layer needs it, one report. The data disk can be detached at short notice: commit in small chunks; track each detached job.

## Goal

The blocks and yards of a town show the trees and the green ground that the aerial photo shows. Today they come from OSM only, and OSM has almost none inside the blocks.

## Read first

`docs/specs/aerial-extractor.md` (§3 common stage, §4.4 trees, §4.5 ground, §5 provenance, §8 the first module), `docs/specs/scene-contract.md` (layers `trees`, `green`, `forest_trees`; the first-view budget of v2.9; `manifest.stats.aerial`), `docs/briefs/reports/34-*.md`, `36-*.md`, `38-*.md`, `pipeline/pipeline/aerial.py`.

## What to build (the overseer decided; report a problem instead of deviating)

- The module runs only in a town where `aerial.roof_colour` is on today (the shift fit is accepted there): Brașov, Timișoara, Sibiu, Oradea, Cluj. New switch in `town.yaml`: `aerial: {trees: true, yard_green: true}`, default off. With the switches off, a build gives the same bytes as before.
- **Trees:** the method of §4.4 (vegetation mask with a shadow test, outside buildings, roads and water; local maxima at least 3 m apart; crown radius 1.5 to 8 m). Not inside an OSM forest polygon. Not within 3 m of an OSM `natural=tree` point (that tree exists already). Each tree goes into the existing tree layer with the existing tree mesh, scaled by the crown radius. Provenance: count and source in `manifest.stats.aerial`.
- **Yard green:** ground that is neither building, road, water nor mapped green, and reads as vegetation over an area of at least 25 m², becomes a polygon in the `green` layer (simplified, at most 1 vertex per metre of outline). Shadowed ground stays as it is.
- **Budget:** the first view stays within 3 MB (contract v2.9) and a tile grows by at most 10% gzip. If the trees break the budget, cut by crown radius (small crowns first) and report the cut.
- No fetch: the pinned aerial pieces are on the disk. No new dependency.

## Checks

1. Numbers per town: trees found, trees kept, the share of OSM `natural=tree` points that have a detected crown within 3 m (the validation of §4.4), green area added in m² and as a share of the unmapped ground.
2. Two builds identical (the `built` line of `manifest.json` excepted). Switch off: identical to the baseline of `main`.
3. Full `uv run pytest -q`; `pnpm test`; `pnpm build`; `pnpm e2e` and the first-view script on brasov, timisoara, cluj.
4. Pictures: for each of the five towns, one block view before and after, and a crop of the photo for the same block (the pieces are in `sources/mapn-rgbs42s70/<town>/`). Read every PNG. Say what you see, including trees on streets or car parks that are wrong, and green on roofs.
5. Report `docs/briefs/reports/43-aerial-2-trees-green.md`, with proposed contract text (v2.13; v2.12 is the porting keys of brief 42), backlog and log lines.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-43/`. No push, no upload.
