# Brief 32 — Build four landmarks in Cluj, Iași and Timișoara; shift the Timișoara scene

**For:** Sonnet. **Folder:** `pipeline/`, `towns/cluj`, `towns/iasi`, `towns/timisoara`. **Do not push.** Starts after brief 29 is merged (same files).

## Read first

`CLAUDE.md`, `docs/specs/landmarks-new-towns.md` (the spec: build exactly what it says), `docs/specs/landmarks.md` and `landmarks-sighisoara.md` (vocabulary), `pipeline/pipeline/landmarks.py`, `towns/sighisoara/overrides/landmarks.yaml` (the pattern), contract v2.7 (groups).

## Tasks (one commit each)

1. **Baseline:** build the nine towns; record hashes of all files except `manifest.json`.
2. **Generator checks first** (the spec author did not test them): a landmark whose `outline` is a relation (Sfântul Mihail, relation/12141980), and one whose outline is a group parent with parts to suppress (the Dom, way/191194846, 9 parts). Fix the generator if either fails; tests on synthetic inputs.
3. **Primitive** `ngon(cu, cv, r, n, start_deg)` and the frustum `stack` on it, as the spec defines; `octagon` stays as the case n = 8 with identical output (prove: Brașov and Sighișoara bytes unchanged).
4. **The four models**, from the spec: Biserica Sfântul Mihail and Catedrala Mitropolitană (Cluj), Catedrala Sfânta Maria Regină (Iași), Domul (Timișoara). Create `towns/<id>/overrides/landmarks.yaml`. Keep each source comment and uncertainty from the spec in the YAML. Stay inside the triangle estimates (about 3,520 in total).
5. **Timișoara scene shift** (overseer's decision, reversible): centre to lon 21.22924, lat 45.75707 (100 m south), so that the Orthodox Cathedral enters the scene. Report the building count before and after, named buildings lost or gained, and whether the Bega now lies in the scene. Do not change Iași.
6. Rebuild the three towns. Shots of each model from four bearings and one home view per town; look at them with the Read tool and compare with the Commons photos named in the spec. Say plainly what looks wrong. Where the picture shows that a spec value is wrong, report it and keep the spec value, unless the model is clearly broken.

## Acceptance

- Brașov, Sibiu, Oradea, Sighișoara, Constanța, Ploiești: identical bytes.
- Each model stands on its outline (`expect` values pass), the right way round, with the card showing "Model ilustrativ" and its height.
- Budgets hold. Full pipeline suite clean in the last run; viewer unit tests; build; e2e on cluj, iasi, timisoara and both fixtures.

## Constraints

- One env file, sourced in every command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline`, `UV_NO_SYNC=1`. Never `uv add`, `uv remove`, `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-32/`.
- Do not change `docs/specs/`; write deviations in the report. No Google data. Commons pages only for comparison.
- Stop your background processes. Leave the nine releases in your worktree.

## Report

`docs/briefs/reports/32-landmarks-new-towns.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, triangle counts, deviations from the spec, test results verbatim, shot paths and which you opened. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
