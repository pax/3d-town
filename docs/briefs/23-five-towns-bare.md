# Brief 23 — Five more towns, bare builds: Cluj-Napoca, Constanța, Iași, Timișoara, Ploiești

**For:** Sonnet. **Folder:** `towns/<id>/town.yaml`, `viewer/public/towns/index.json`. **No pipeline or viewer code change. Do not push.**

## Why

Four towns build. The owner asked (2026-12-15) whether five large towns can start in parallel. A bare build (no landmark models) costs little and tests how general the pipeline is: flat towns, a sea coast, bigger blocks, other EUBUCCO regions. Landmark models and height calibration wait until Brașov is convincing; a later rebuild picks them up.

## Read first

`CLAUDE.md`, `docs/data-sources.md` (section 4, the matrix rows of these five towns, and the readiness rules), `docs/specs/scene-contract.md`, `towns/sighisoara/town.yaml` and `towns/oradea/town.yaml` (the switches), `docs/briefs/reports/14-height-transfer.md`, `docs/briefs/reports/18-sighisoara-and-churches.md`.

## Tasks

For each town, in this order: Cluj-Napoca, Constanța, Iași, Timișoara, Ploiești.

1. Take the centre from the OSM data in the pinned PBF (the main square named in the matrix; for Ploiești choose the central square and say which). Measure the building count for a 1.5 km scene. Use a tiled 1.5 km scene (3 × 3 tiles of 500 m) unless the count or the size budget says otherwise; say why.
2. Write `towns/<id>/town.yaml`. Use `eubucco_transfer: true` where the one-to-one match rate is under 90% (measure it). Use `eubucco_fill` only if more than 10% of the EUBUCCO area has no OSM building. `forest: true` only where woods lie in the scene.
3. Build. Pin the terrain windows through the normal fetch (small downloads only). Record: buildings, counts by `height_method`, roof and solver statistics, T7, plinths, sizes raw and gzip, first view gzip, build time, T1 terrain check.
4. Add the town to `viewer/public/towns/index.json`. Run `TOWN=<id> pnpm e2e`.
5. Take shots (home view, far view, four bearings, the height-source overlay) and look at them with the Read tool. List the visible faults for each town, ranked. Expected trouble to check on purpose: the sea and the port in Constanța (`natural=coastline` is a line, not a polygon), rivers and bridges (Someș, Bega, Bahlui), large flat-roofed blocks, tram and rail land, towers and churches that are plain blocks (list the ten most missed landmarks for each town, with OSM ids, as input for later specs).
6. Do not fix the engine. When a build fails or a picture is wrong because of pipeline code, record the cause as exactly as you can (file, function, the OSM object) and go on to the next town. If a town cannot build at all, report it and continue.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command, and `PYTHONPATH=<your worktree>/pipeline`. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/towns-23/`.
- EUBUCCO region files are in `/Volumes/geana/NAS-devbox/3d-cities/sources/eubucco/`. No other large download.
- Two other agents build in their own worktrees. Build one town at a time; do not run builds in parallel.
- Budgets: first view at most 3 MB gzip, whole scene at most 12 MB gzip.
- The existing towns must not change.

## Report

Commit after each town. End with `docs/briefs/reports/23-five-towns-bare.md` (commit it): one section for each town (numbers, faults, missed landmarks), then a cross-town section: what the pipeline handles, what it does not, ranked engine work, and the agent time each town took. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
