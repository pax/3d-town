# Brief 113 — Pitched roofs for fill buildings (`eubucco_fill_roofs`)

**For:** Sonnet. Author: session `3d-worker-2312` (Opus), 2026-12-23. Branch `brief-113`.

## Why

`eubucco_fill` adds EUBUCCO outlines where OSM has no building. Each one gets the tag `roof:shape=flat` (`_eubucco_fill` in `pipeline/pipeline/build.py`, decision of brief 14: a jagged machine outline must not carry a roof invented from noise). Șona therefore shows 314 of 336 roofs as flat grey slabs, and the orthophoto shows pitched red roofs. Rădăuți, Galați, Brăila and perhaps more of the ten new places need the fill for many buildings. Brief 14 is right about the noise. The answer is a clean outline first, then a roof.

## Design (decided; tune only the numbers)

A new optional key in `town.yaml`: `eubucco_fill_roofs: pitched`. Without the key the bytes stay as before. It needs `eubucco_fill`; any other value is an error.

With the key, for each fill outline:

1. **Regular outline.** If the outline has no hole, its area is at most 400 m², and its area is at least 0.80 of the area of its minimum rotated rectangle: replace it with that rectangle, scaled about its centre to the area of the outline. Cut away what overlaps an OSM outline, an OSM part or an earlier fill outline. If the cut takes more than 10 % of the rectangle, keep the simplified outline.
2. **Roof.** A regular outline gets no `roof:shape` tag, so the normal rules of `roofs.md` choose the roof (rows 5 to 7, the tall-block rule, the solver).
3. **Other outlines** (large, L-shaped, bands of joined houses): no `roof:shape` tag only if the aerial stage gives a trusted `red` or `brown` colour; otherwise flat as now. Find the place in the code where this fits: the colour comes after `_eubucco_fill`. Look at the tile colour hint (brief 44, `roofs.md` section 10). If this rule makes ugly roofs on jagged outlines, leave these outlines flat and say so.
4. `source`, `osm: null`, the height and the `height_method` do not change. The feature order does not change.

Do not add other options. Keep the change small.

## Tasks

1. Read `docs/specs/roofs.md` sections 5 and 10, `docs/briefs/reports/14-height-transfer.md` (Fill), `docs/briefs/reports/98-fagaras-villages.md` section 5 (Șona), `pipeline/tests/test_fill_skip.py`.
2. Write the code and tests: the rectangle rule, the overlap cut, the unknown value, the key off gives the old items.
3. Measure on Șona: roofs by class before and after, solver errors, share of outlines that become rectangles, the overlap between the rectangle and the old outline (median and 10 % value), trusted roof colours before and after, build time. Count how many of the new pitched roofs carry a trusted red or brown colour and how many a trusted grey one.
4. Test also on one town with larger fill outlines: Ploiești or Iași (switch on in a scratch copy of the `town.yaml` only). Say if apartment blocks or halls get wrong pitched roofs.
5. Pictures, same camera, before and after: Șona home view, one street, one crop against the orthophoto; the town home view and one block area. Read every PNG and say plainly what is wrong.
6. Set the key in `towns/sona/town.yaml` only if the pictures are clearly better. Write the contract text (`scene-contract.md`, version v2.49; v2.48 belongs to brief 110) and a paragraph in `roofs.md` section 10.

## Checks

Two builds of Șona identical (`built` line excepted). Mândra (fill off) and Oradea (fill on, no key) byte-identical to a build of the branch start. Full `pytest -q` once at the end. `TOWN=sona PORT=5186 pnpm e2e`.

## Rules

- Environment for each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`. Never `uv add`, `uv remove`, `uv lock` or `uv sync`.
- Scratch, builds (`--out`) and pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-113/`. The internal disk is nearly full. Do not write into the releases of the main checkout.
- Do not edit `docs/backlog.md` or `docs/activity-log.md`: propose the lines in the report. No network. No push, no upload.
- Viewer: if `viewer/node_modules` is missing, link it: `ln -s /Users/pax/xdev/l/3d-town/viewer/node_modules viewer/node_modules`. Use only port 5186. No `pnpm build` into `viewer/dist`.
- Other sessions build on this machine. Run one heavy command at a time. Do not stop a process that you did not start.
- Report: `docs/briefs/reports/113-pitched-fill-roofs.md`, Simplified Technical English, "measured" or "assumed" for each claim. Commit in small chunks; stage only your paths.
