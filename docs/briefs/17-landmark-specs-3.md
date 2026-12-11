# Brief 17 — Landmark specs: two Brașov churches and Sighișoara

**For:** Opus. **Output:** new sections at the end of `docs/specs/landmarks.md` (Brașov) and a new `docs/specs/landmarks-sighisoara.md`. **Do not push.**

## Goal

1. Brașov: full specs, in the form of Part 2 of `docs/specs/landmarks.md`, for **Biserica Sfinții Petru și Pavel** (way/271476824) and **Biserica Adormirea Maicii Domnului** on Piața Sfatului (way/314375354). The review of 2026-12-11 ranks them among the five most visible faults: they are plain blocks.
2. Sighișoara, the next town (100% ready by `docs/data-sources.md`): choose the scene centre and size from the OSM data (the citadel and the lower town; say whether 500 m is enough or a tiled 1.5 km scene is better), then full specs for **Turnul cu Ceas**, **Biserica din Deal**, **Biserica Mănăstirii** and the **Scara acoperită**, and a short list of the citadel towers with one line each on whether one shared tower model with parameters is enough.

## Read first

`CLAUDE.md`, `docs/specs/landmarks.md` (all, with §7 and §17), `docs/briefs/reports/12-landmarks-wide.md` (what the implementer had to adjust), `docs/reviews/2026-12-11-opus-review-wide.md` (questions 2 and 6), `pipeline/pipeline/landmarks.py` and `towns/brasov/overrides/landmarks.yaml` (the primitives that exist).

## Rules

- Same evidence rules as brief 11: each value is measured (OSM geometry from the pinned PBF in `/Volumes/geana/NAS-devbox/3d-cities/sources/`, or a Commons photo with its licence), published (URL fetched in this session) or assumed. No Google-derived geometry or measurements. No Sketchfab login.
- Lessons to apply: check that every part stays inside the outline on both sides (the Sfântul Nicolae case); state the terrain relief under each outline and give an eave rise for each vertex where the relief is over 3 m (the bastion case); keep turrets clear of roofs (the Poarta Ecaterinei case); prefer existing primitives.
- Downloads under 2 GB into `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-17/`. Python through `uv` with `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`; never run `uv add`, `uv remove` or `uv lock`. Another agent runs pipeline builds: do not run a build that writes into the repository.
- Do not change existing spec sections. Do not write pipeline code. Do not edit `landmarks.yaml`, `docs/backlog.md` or `docs/activity-log.md`.

## Report

Commit the specs. End with `docs/briefs/reports/17-landmark-specs-3.md`: one line for each landmark (OSM id, top height and its source, main shapes), the Sighișoara centre and size with the reason, measured / published / assumed, not verified, decisions for the owner.
