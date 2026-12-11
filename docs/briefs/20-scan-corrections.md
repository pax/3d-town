# Brief 20 — Landmark corrections from the scans, and small leftovers

**For:** Sonnet. **Folder:** `pipeline/`, `towns/`, `viewer/`. **Do not push.**

## Read first

`CLAUDE.md`, `docs/briefs/reports/19-height-checks.md` (all; the proposed YAML and the uncertainty of each scan), `docs/evidence/landmark-scan-check.json`, `docs/specs/landmarks.md` (§2 Casa Sfatului, §12 and §17.1 bastion, the sections of each landmark you change), `docs/briefs/reports/18-sighisoara-and-churches.md` (open problems), `docs/backlog.md`.

## Decisions already made (overseer, 2026-12-11)

- **Casa Sfatului top: 49.0 m, not 58.0 m.** The scan fits the OSM outline at scale 1.013 and gives 48.65 m ± 1.6 m; the tower cornice agrees with the spec (38.85 against 39.5 m); Wikidata publishes 49 m. Two sources against one. Keep the cornice; rescale the parts above it (roof, lantern, onion, spire) so that the top is 49.0 m and the proportions of the scan hold. Look at the scan itself (`/Volumes/geana/NAS-devbox/3d-cities/sources/inp-scans/casa_sfatului_-_brasov.glb`) for the heights of those parts.
- Apply only the corrections from scans with a good fit (Casa Sfatului, Biserica Neagră, Biserica Sfântul Nicolae, Poarta Ecaterinei), and Turnul Negru (uncertainty 0.7 m): the values of the report's YAML proposal. Leave Turnul Alb, Poarta Șchei, Petru și Pavel and Adormirea unchanged.
- **Bastionul Țesătorilor towers:** move the tall tower to the W/SW arc (centre near (-20.9, -2.7)) and the E tower to (16.6, -9.7); the N tower stays. The position uncertainty is about 1.5 m; keep each tower on the ring and inside the outline. First open `/Volumes/geana/NAS-devbox/3d-cities/work/checks-19/plots/scan-bastion-towers.png` and the scan, and confirm that the layout is plausible. If it is not, do not move the towers, and say why.

## Tasks

1. The landmark corrections above, with the tests updated. Record each as-built value.
2. Brașov sign: an unlit (or emissive) white material for the letter fronts, so that they read white from the town. The contract change (how a mesh is marked unlit) goes in the report.
3. Tiled builds: print the list of buildings that fail the burial check (fid, OSM id, tile, burial). Then find the Sighișoara building at 23.08 m and report the cause. Fix it if the fix is local and safe; else describe it.
4. Viewer: a label for the dataset `docs/specs/landmarks-sighisoara.md`.
5. Rebuild Brașov and Sighișoara. Shots (look at them with the Read tool): Casa Sfatului from four sides and from Piața Sfatului at eye-like tilt, the bastion from four sides, the sign from the square.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/fixes-20/`.
- Sibiu and Oradea bytes do not change. Do not change `docs/specs/`; write the spec text to change in the report.
- Run the full pipeline suite once at the end, and again after any test you edit. Stop your background processes before you report.

## Report

Commit in small chunks. End with `docs/briefs/reports/20-scan-corrections.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, old and new values for each landmark part, test results verbatim, shot paths. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
