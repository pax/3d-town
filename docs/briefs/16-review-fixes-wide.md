# Brief 16 — Fixes from the review of the wide Brașov

**For:** Sonnet. **Folder:** `pipeline/`, `towns/brasov/`, `viewer/`. **Do not push.**

## Read first

`CLAUDE.md`, `docs/reviews/2026-12-11-opus-review-wide.md` (all), `docs/specs/landmarks.md` §17, `docs/specs/terrain.md` §11, `docs/specs/scene-contract.md`, the reports 09, 12, 13 and 14 in `docs/briefs/reports/`.

## Tasks

Reproduce each finding before you fix it.

1. **Floor rule for steep ground** (`terrain.md` §11), with the T7 warning and test (M3). Report the buried counts and the plinth counts for each town, before and after.
2. **Landmark amendments** (`landmarks.md` §17): the bastion eave rise for each vertex (17.1), the Sfântul Nicolae clock tower (17.2), and L3, L4, L10, L11.
3. **Tests**: M1 (the courtyard test must fail on a closed courtyard), L6 (a mirrored or turned model must fail), L7, L8.
4. **M2**: end-to-end checks for tile loading and the overview swap, in `viewer/scripts/e2e.mjs`.
5. **L1, L2, L9, L12** as the review proposes.
6. **Town walls** (visible fault 2): read `barrier=city_wall` and `historic=citywalls` ways (and what else the Brașov data uses; measure it) and draw them as stone wall volumes with a stated height and thickness, in a `walls_city` layer or the landmark layer. Say what you chose and why. Contract text in the report.
7. **Roof and ground variety** (visible fault 4): roof colour varies by `fid` within a clay range wide enough to see at home zoom; ground without mapped cover gets a quieter tone than beige where it is not a street or a square. Show before and after shots.
8. **The "BRAȘOV" sign on Tâmpa** (visible fault 1): OSM has a node (node/11151033893). Build a simple sign model (white letters as boxes on a frame) at that node, facing the town, with a size from a published source or a Commons photo; mark the values as assumed if you find none. Label it "Model ilustrativ".
9. Rebuild Brașov, Sibiu (and Oradea if present). Look at the shots (Read tool): the bastion from four sides, Șchei slopes, Tâmpa with the sign, the walls below Tâmpa.

## Notes after briefs 13 and 14

- The overview now has four node kinds for each tile (`ovt_`, `ovs_`, `ovl_`, `ov_`) and the viewer unloads tiles at far zoom. The town walls and the sign must also show in the overview. Roof colour variety must match between a tile and its overview volumes.
- Overview roads are chosen by width. Carry the `highway` class through `features.py` and choose main roads by class.
- `pipeline/sources.lock.json`: with fix L12 the build writes it only when the content changes. Run the builds of all four towns, then commit the file once.
- Viewer: a building with `osm: null` (EUBUCCO-only, Oradea) must select by `fid` in the URL; fix it in `viewer/src/` with a test. The card must not show an eave row equal to the height on a flat roof.
- Keep tests fast: run the full pipeline suite once at the end, alone.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/fixes-16/`.
- Bytes of all towns change in this brief (floor rule, colours). Report old and new statistics.
- The first view of Brașov stays at most 3 MB gzip; the whole scene at most 12 MB gzip.
- Do not change `docs/specs/`. No Google data. No Sketchfab login.
- Stop your background processes before you report.

## Report

Commit in small chunks. End with `docs/briefs/reports/16-review-fixes-wide.md` (commit it): each finding as fixed / not fixed (reason) / not reproduced, then **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
