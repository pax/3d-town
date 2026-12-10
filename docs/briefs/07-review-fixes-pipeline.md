# Brief 07 — Pipeline fixes from the Opus review

**For:** Sonnet. **Folder:** `pipeline/`, `towns/`. **Do not push.**

## Goal

Fix the pipeline findings of `docs/reviews/2026-12-10-opus-review.md`, and implement the floor rule for slopes. Rebuild Brașov and Sibiu.

## Read first

`CLAUDE.md`, `docs/reviews/2026-12-10-opus-review.md` (all of it), `docs/specs/scene-contract.md` (v1.2: read the *Changes* section), `docs/specs/terrain.md` §10 (new), `docs/specs/roofs.md`, then the code.

## Tasks

Each item names the finding in the review. Read the finding for the file, the lines and the evidence.

1. **F1 + F17 (high)**: a building with an OSM floor count keeps its floor-count wall: `eave_m = levels × 3 m`. The roof rises above it within the allowance. Decide and document how `height_m` follows. Add the test of F17.
2. **Floor rule** (`terrain.md` §10): implement it with T3 and T7. Write `floor_m` to `buildings.json`.
3. **F12**: the build summary reports buried walls for detailed and context buildings separately.
4. **F5, F6, F9, F10, F11**: fix each as the review proposes. For F11, count the affected outlines in both towns and report the number.
5. **F7**: the tower rule writes `roof_shape: tower`.
6. **F8**: remove the useless retry, or count it. Say which.
7. **F16**: write `roof_pitch_deg` to `buildings.json`.
8. **F18, F19, F20**: fix the three tests as the review proposes.
9. **F22, F24, F25 (manifest part)**: add `licence` and `licence_url` to the manifest. Give each `sources` entry a `licence_url`, and a `changes` text where the data is modified (GEDTM30: resampled to 10 m). Give the OSM entry `"url": "https://www.openstreetmap.org/copyright"` and keep the download address in a `download` field.
10. **Sources lock**: after each fetch, write a copy of `SOURCES.json` to `pipeline/sources.lock.json` and commit it. The NAS file is not in git.
11. **Sibiu size**: the Sibiu `scene.glb` is 3,121,664 bytes, over the 3 MB target. Measure the bytes of each layer. Apply only a lossless cut (for example shared vertices in `context`, or indexed geometry where vertices repeat). If no lossless cut reaches 3 MB, report the numbers and change nothing.
12. **Rebuild** both towns. Render the previews. Look at them (Read tool), mostly the slope west of the Brașov square and the lower town of Sibiu: plinths must look like a base, not like a floating floor.

## Constraints

- The Brașov and Sibiu bytes change in this brief. Report old and new counts by `height_method`, `roof_shape`, fit class, and the buried-wall statistics for each town.
- Do not touch `viewer/` source. Another agent works on it. The viewer reads a number in `s=`, and unknown JSON fields do not break it.
- Do not change `docs/specs/`. If the floor rule gives a wrong picture, keep it, and report what you see with a proposed change.
- The internal disk has about 550 MB free. Before any `uv` command, export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-07` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`. Temp files and previews go under `/Volumes/geana/NAS-devbox/3d-cities/work/`.
- No new downloads beyond what the fetch step already pins.

## Done when

All tests pass, both towns build, and the report lists each finding as fixed, not fixed (with the reason) or not reproduced.

## Report

Commit in small chunks. End with `docs/briefs/reports/07-review-fixes-pipeline.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
