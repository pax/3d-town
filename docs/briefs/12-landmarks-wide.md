# Brief 12 — Implement the landmarks of the wider Brașov

**For:** Sonnet. **Files:** `pipeline/pipeline/landmarks.py`, `pipeline/tests/test_landmarks.py`, `towns/brasov/overrides/landmarks.yaml`. **Do not push.**

## Goal

Implement Part 2 of `docs/specs/landmarks.md` (§7 to §16): the polish of Casa Sfatului and Biserica Neagră, and six new parametric landmarks: Turnul Alb, Turnul Negru, Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae, Poarta Șchei.

## Read first

`CLAUDE.md`, `docs/specs/landmarks.md` (all; Part 2 is your design), `docs/briefs/reports/11-landmarks-wide-spec.md`, `docs/briefs/reports/04b-landmarks.md`, `docs/briefs/reports/09-brasov-wide.md` (the scene is now about 2 × 2 km; read how tiles and the terrain window work), then the code.

## Decisions already taken (overseer, 2026-12-11)

- The new code of §7 is accepted: `axis_fold`, the `loft` primitive, the `arch` part.
- Heights as the spec gives them: Turnul Alb 17.0 m, Turnul Negru masonry 11.0 m.
- way/1552524394 goes on the suppress list of Biserica Neagră.
- Triangle caps: 1,500 for each new landmark, 6,000 for the eight, 10,000 for the landmark layer.
- Bastionul Țesătorilor: build the tower layout of the spec (south tall, east and north small). It is not verified. Keep the tower corners as YAML parameters, so that a later check changes one line.
- Keep the current colours of Biserica Neagră in `landmarks.yaml` (stone `#8A8172`, tiles `#6B4E3E`).

## Tasks

1. Implement §7 (new rules and primitives) with tests.
2. Apply §8 (polish of the two existing models).
3. Implement the six landmarks (§9 to §14) from YAML parameters. No landmark number lives in code.
4. Tests as in brief 04b for each landmark: closed mesh, outward normals, triangle cap, highest point equals `height_m`, footprint within the buffered outline, suppressed objects absent from other layers, the guard fails on a changed outline.
5. Renders: each landmark alone from four sides and above, and in the scene from two bearings. Look at them (Read tool). Check each point of the "what a visitor must recognise" sections. Then run the viewer (`TOWN=brasov pnpm shots`, and a shot centred on each landmark) and look again.
6. Each landmark must work in the tile layout of brief 09 (a landmark belongs to one tile; its `fid` and OSM reference select it in the viewer).

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Temp files and renders under `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-12/`.
- Use the spec values as written, including those marked assumed. If a value gives a visibly wrong shape, keep it, and report a proposed value.
- The INP scans on Sketchfab need a login. Do not create an account and do not use scan geometry.
- Do not change `docs/specs/`, `viewer/src/`, `roofs.py` or `terrain.py`. If the spec cannot be implemented as written, stop that item, do the rest, and report.
- The Sibiu bytes must not change.

## Done when

The Brașov build shows eight landmark models, all tests pass, and the report lists each recognition point of the spec as seen or not seen.

## Report

Commit in small chunks. End with `docs/briefs/reports/12-landmarks-wide.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
