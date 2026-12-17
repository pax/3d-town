# Brief 48 — Yard green as a terrain tint

**For:** Sonnet. **Folders:** `pipeline/` (`aerial_green.py`, `terrain.py`, the scene, tiled and export code that colours the terrain, tests), `viewer/src` only if the terrain material needs it, one report. The data disk can be detached at short notice: run nothing that you cannot stop in a minute; commit in small chunks.

Read first: `docs/briefs/reports/43-aerial-2-trees-green.md` and `46-aerial-trees-instances.md`, `docs/specs/scene-contract.md` (v2.14, v2.15), `docs/specs/terrain.md`, `pipeline/pipeline/aerial_green.py` (`fit_layers`), `pipeline/pipeline/terrain.py` (`tile_mesh` has a `colour_at` argument already).

## Why

Yard green is a draped mesh in the `green` layer. It costs about 5 gzip bytes per m², and the 10% budget still cuts it: Brașov keeps 237,043 m², Cluj 89,309 m². After brief 46 it is the only item that the budget cuts.

## Task

1. **Measure first.** State the terrain grid spacing of a tile and of a schema 1 scene, and the gzip cost of a vertex colour change on that grid. A tint on a coarse grid (5 m or more) blurs a 6 m yard; say what the grid allows.
2. **Choose one design and say why**, with the measured cost of the other:
   - a. Vertex colours of the terrain mesh through `colour_at` (no new layer, no viewer change). If the grid is too coarse, a finer grid only where yard green lies is allowed if the tile growth stays inside the budget.
   - b. A small tint image per tile (for example 1 m per pixel, palette PNG inside the GLB) sampled by the terrain material. This needs a viewer change and a contract layer.
   Prefer (a) if the picture at street zoom is acceptable.
3. Roads, squares, water and building footprints keep their colours: the tint applies only where the draped patch applied before (unmapped ground). OSM green stays in the `green` layer.
4. The switch stays `aerial.yard_green`. With the switch off, a build gives the bytes of today. The budget rule stays (at most 10% gzip against a build without the module); report how much green is kept before and after, per town.
5. The overview has no tint, as today, unless it is free; say what you chose.

## Checks

1. Two builds identical (`built` line excepted). Switch off: identical to the `main` releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (sighisoara for a town without the module; for the five aerial towns build a switch-off baseline before any change).
2. Full `uv run pytest -q` (alone, and again after your last code change); `pnpm test`; `pnpm build`; `pnpm e2e` and `node scripts/first-view.mjs` on brasov, cluj, sibiu. First view at most 3 MB.
3. Pictures, before (main) and after, same camera: a dense old-town block with yards in Brașov, one in Cluj, the Sibiu hall area, and one hillside in Brașov. Read every PNG; say what you see and what is worse (stair-steps, green leaking onto streets, colour seams at tile borders).
4. Report `docs/briefs/reports/48-yard-green-terrain-tint.md` with the proposed contract text (v2.16), backlog and log lines, and what you did not measure.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Do not change the crown rules or thresholds of `aerial_green.py` (brief 47 audits them). Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/tint-48/`. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started. No downloads, no new dependency. No push, no upload. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1` (see `CLAUDE.md`). Another agent (brief 47) runs browser timing: do not run your e2e or first-view while a pytest or build of yours runs.
