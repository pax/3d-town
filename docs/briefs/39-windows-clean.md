# Brief 39 — Windows, clean version: centred on each wall, by building class

**For:** Sonnet. **Folder:** `pipeline/` (wall mesh attributes), `viewer/src/fx.ts`. **Do not push.**

## Read first

`CLAUDE.md`; `docs/briefs/reports/33-spike-shader-windows.md` (how the pattern works and its five faults); `viewer/src/fx.ts`, `viewer/src/town.ts`; `docs/specs/scene-contract.md` (layers, attributes, v2.9 note on windows); `pipeline/pipeline/scene.py`, `tiled.py`, `export.py` (how wall faces and `_FEATURE_ID` are written).

## Problem

Windows are on by default (owner, 2026-12-16), drawn by the wall shader with no texture. Faults: windows are cut at wall corners (the position along the wall is not tied to the wall start); sheds and halls get windows like houses; the plinth under a house on a slope is a heavy plain band; landmark models look barer than their neighbours; the floor height is 3.0 m for everything.

## Tasks (one commit each)

1. **Baseline:** hashes of the nine releases built from `main`; home and street shots of Brașov, Cluj, Timișoara.
2. **Wall coordinates from the pipeline:** a per-vertex attribute on `walls` (propose the name, for example `_WALL`), with the distance along the wall face from its start, the face length, and the height above the building floor (so that the load-time pass in `fx.ts` can go). Keep it small (measure the gzip growth per town; budget: at most +8% on tiles). The shader centres a whole number of window bays on each face, with a margin at both ends; a face shorter than one bay gets no window.
3. **Building class** as a small per-vertex or per-feature value (propose: reuse `buildings.json` at load, keyed by `_FEATURE_ID`, if that avoids new bytes): no windows on sheds, garages, roofs-only, halls, bunkers, towers of walls, buildings under about 30 m² or under 3.5 m to the eave; industrial and retail halls get a sparse strip; blocks (flat roof, 5 floors or more) get a regular grid without a shop band unless tagged shops; old-core houses get taller floors (ground 4.0 m, upper 3.4 m; assumed) and denser bays. Use tags the pipeline already reads; list what you used.
4. **Party walls and plinth:** a face shared with a neighbour (the pipeline knows party edges) gets no windows. The plinth below the floor gets a slightly darker stone tone, so that it reads as a base, not as a blank wall.
5. **Landmarks:** no pattern on landmark models (they have their own details). Report which of the 28 models look bare beside windowed neighbours; do not change them.
6. **Fade and moiré:** keep the fade by pixel size; check stills at five zooms and a slow rotation (a screen recording or 12 frames) for flicker.
7. **Shots:** before/after at street and district zoom for Brașov centre, a Brașov block area, Cluj, Timișoara, Sighișoara citadel; one phone-size shot. Open every one and say plainly what still looks wrong.

## Acceptance

- Geometry positions and colours unchanged: only the new attribute and the manifest differ (prove by comparing accessors, or explain what else changed). Two builds give identical bytes. First-view e2e check (3 MB) still passes on brasov, cluj, sighisoara.
- A release without the attribute still renders (old behaviour or no windows; say which).
- Full pipeline suite clean in one final run with nothing else running; viewer unit tests; build; e2e on brasov, cluj, timisoara, sighisoara, fixture, fixture-tiled. Regenerate `fixture-py` if the writer changed, and say so.

## Constraints

- Another agent (brief 38) changes `pipeline/pipeline/aerial.py`, roof colour pools in `scene.py`, and `aerial:` blocks in `towns/*/town.yaml` at the same time. Keep your edits to wall code and `viewer/src/fx.ts`, `town.ts`; do not touch roof colours.
- One env file: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline`, `UV_NO_SYNC=1`. Never `uv add`, `uv remove`, `uv lock`, `uv sync`. Do not commit `pipeline/sources.lock.json` changes that a build makes.
- Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/windows-39/`. Port other than 5173. Leave the nine releases in your worktree.
- Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`.

## Report

`docs/briefs/reports/39-windows-clean.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, byte growth per town, shot paths and which you opened, test results verbatim, the contract text to add.
