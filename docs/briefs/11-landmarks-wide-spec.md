# Brief 11 — Landmark specs for the wider Brașov

**For:** Opus. **Output:** an addition to `docs/specs/landmarks.md` (new sections only, at the end). **Do not push.**

## Goal

The Brașov scene grows to about 2 × 2 km around Piața Sfatului (lon 25.5890, lat 45.6420). Specify the next parametric landmarks, in the same form as §2 and §3 of `docs/specs/landmarks.md`, so that a Sonnet agent implements them without research.

## Read first

`CLAUDE.md`, `docs/specs/landmarks.md` (all), `docs/briefs/reports/04b-landmarks.md` (what the implementer had to adjust), `pipeline/pipeline/landmarks.py` and `towns/brasov/overrides/landmarks.yaml` (the primitives and the YAML shape that exist).

## Tasks

1. **Polish of the two existing models**, as exact parameter changes: round arcade arches on Casa Sfatului, the onion cap proportions of its tower, the apse roof of Biserica Neagră. Give new primitives only if the existing ones cannot do it.
2. **Full specs** for: Turnul Alb, Turnul Negru, Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae (Șchei), Poarta Șchei. For each: OSM objects and measured footprint, frame, published heights with sources, decomposition into the existing primitives, what a visitor must recognise from each side, what to omit.
3. **Short list** of further candidates inside the 2 km square (for example Bastionul Graft, Bastionul Fierarilor, Sinagoga Neologă, Biserica Sfânta Treime, the Tâmpa cable car stations, the "Brașov" sign on Tâmpa), with OSM ids and one line each on whether a generated volume is good enough.
4. A triangle budget for all landmarks together.

## Rules

- Same evidence rules as brief 03: each value is measured (OSM geometry from the pinned PBF in `/Volumes/geana/NAS-devbox/3d-cities/sources/`, or a Commons photo), published (URL) or assumed. No Google-derived geometry or measurements.
- Downloads under 2 GB into `/Volumes/geana/NAS-devbox/3d-cities/research/`. Python through `uv` with `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-11` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`.
- Do not change §1 to §6 of the spec, except to fix an error that you can prove; list each such fix in the report.
- Do not write pipeline code. Do not edit `docs/backlog.md` or `docs/activity-log.md`.

## Report

Commit the spec. End with `docs/briefs/reports/11-landmarks-wide-spec.md`: measured, published, assumed, not verified, decisions for the owner.
