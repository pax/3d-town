# Brief 18 — Sighișoara, and two more Brașov churches

**For:** Sonnet. **Folder:** `pipeline/`, `towns/sighisoara/`, `towns/brasov/overrides/`, `viewer/public/towns/index.json`. **Do not push.**

## Read first

`CLAUDE.md`, `docs/specs/landmarks.md` (§7, §17, Part 3 §18–§21), `docs/specs/landmarks-sighisoara.md` (all), `docs/briefs/reports/17-landmark-specs-3.md`, `docs/briefs/reports/16-review-fixes-wide.md`, `docs/specs/scene-contract.md`, `towns/brasov/town.yaml`.

## Decisions already made (overseer, 2026-12-11)

- Landmarks on sloping ground get a level floor (`floor_m` from the terrain at a reference point) with walls down to the lowest ground. No eave rise for each vertex on these models.
- Sighișoara is a tiled 1.5 km scene: 3 × 3 tiles of 500 m, `forest: true`, centre lon 24.7919, lat 46.2193.
- Pipeline extensions allowed: `floor_m`, a line anchor (for the Scara acoperită), and `model: wall_tower` (one shared tower model with parameters).
- The Adormirea transept stays inside the OSM outline, as specified.

## Tasks

1. Brașov: build Biserica Sfinții Petru și Pavel and Biserica Adormirea Maicii Domnului from Part 3. Keep the landmark triangle limit.
2. Pipeline extensions above, each with tests. Brașov models that do not use them must not change (prove by hashes of the landmark parts or of the tiles).
3. `towns/sighisoara/town.yaml`; pin the GEDTM30 window and the GLO-30 tile through the normal fetch (small downloads); record the T1 check.
4. Sighișoara landmarks: Turnul cu Ceas, Biserica din Deal, Biserica Mănăstirii, Scara acoperită, then the eight wall towers as the spec lists them. The city walls use the wall rule of brief 16.
5. Add Sighișoara to `viewer/public/towns/index.json`. Run `TOWN=sighisoara pnpm e2e`.
6. Look at the shots (Read tool): each landmark from four sides, the citadel from the lower town, the far view, the Scara from the side. Say plainly what looks wrong.

7. Brașov sign on Tâmpa: it reads "BAASOV" in grey. Give the letters B, R, A, Ș, O, V distinct shapes (R with a diagonal leg, A with a pointed or chamfered top and a crossbar, Ș with a mark below) and a white colour that stays white in the lit view. Show a close shot and a shot from Piața Sfatului.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/sighisoara-18/`.
- Sibiu and Oradea bytes do not change. First view at most 3 MB gzip.
- Do not change `docs/specs/`. Record each deviation in the report. No Google data.
- Run the full test suite once at the end. Stop your background processes before you report.

## Report

Commit in small chunks. End with `docs/briefs/reports/18-sighisoara-and-churches.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, with counts by height method, roof and solver statistics, T7, sizes, test results verbatim and shot paths. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
