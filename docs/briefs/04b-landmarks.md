# Brief 04b — Parametric landmarks

**For:** Sonnet. **Files:** `pipeline/pipeline/landmarks.py` (new), `pipeline/tests/test_landmarks.py` (new), `towns/brasov/overrides/landmarks.yaml` (new), and a small hook in `pipeline/pipeline/build.py` and `scene.py`. **Do not push.**

## Goal

Casa Sfatului and Biserica Neagră appear in the Brașov scene as parametric models, written in code, as `docs/specs/landmarks.md` defines. A visitor recognises each one from all four sides.

## Read first

`CLAUDE.md`, `docs/specs/scene-contract.md` (v1.1), `docs/specs/landmarks.md` (your full design), `docs/briefs/reports/01-pipeline.md`, then the code in `pipeline/pipeline/` (`scene.py`, `build.py`, `export.py`).

## Tasks

1. **Primitives**: the functions of `landmarks.md` §1.3, in NumPy, with outward normals and closed meshes.
2. **Parameters**: `towns/brasov/overrides/landmarks.yaml` with the values of §2 and §3. The generator reads the file; no landmark number lives in code.
3. **Models**: Casa Sfatului (§2.2) and Biserica Neagră (§3.2) in the local frame of §1.1, with the guard on outline area and angle.
4. **Hook**: suppress the generated volumes and parts (§1.2), write the models to the `landmarks` layer with the `_FEATURE_ID` of the outline way, and write the `buildings.json` record of §1.4. A town without `landmarks.yaml` builds as before.
5. **Tests**: closed meshes, outward normals, triangle budget, highest point equals `height_m`, the model footprint stays within the OSM outline buffered by 1.5 m, the suppressed parts are absent from `walls` and `roofs`, the guard fails on a changed outline.
6. **Previews**: render each landmark alone from the four sides and from above, and in the scene. Look at the images (Read tool). Check them against §2.3 and §3.3 ("what a visitor must recognise"). Fix proportions before you report.

## Constraints

- The internal disk has about 550 MB free. Before any `uv` command, export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-04b` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`. Temp files go under `/Volumes/geana/NAS-devbox/3d-cities/work/`.
- Sources already pinned are in `/Volumes/geana/NAS-devbox/3d-cities/sources/`. Do not download them again. No new downloads.
- A parallel agent (brief 04a) rewrites `roofs.py` and `terrain.py` and edits `build.py`. Keep your edits in `build.py` and `scene.py` to a few lines that call into `landmarks.py`, so that the merge is simple. Do not touch `roofs.py` or `terrain.py`. Read the terrain through the existing `Terrain` interface only.
- Colours: sRGB values in the YAML, converted to linear for `COLOR_0`, as the existing export does.
- The spec marks some values as assumed. Use them as written. If a value gives a visibly wrong shape, keep the spec value, and report it with a proposed value.
- Do not implement the next three landmarks (§4).
- If the spec cannot be implemented as written, stop that item, do the rest, and report. Do not change `docs/specs/`.

## Done when

The Brașov build shows both models, all tests pass (old and new), and the report lists triangles for each landmark, the GLB size, and each point of §2.3 and §3.3 as seen or not seen in the previews.

## Report

Commit in small chunks. End with `docs/briefs/reports/04b-landmarks.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
