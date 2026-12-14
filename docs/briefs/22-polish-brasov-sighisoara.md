# Brief 22 — Polish: Brașov leftovers and Sighișoara towers

**For:** Sonnet. **Folder:** `pipeline/`, `towns/`, `viewer/`. **Do not push.**

## Read first

`CLAUDE.md`, `docs/backlog.md` (open items of Brașov and Sighișoara), `docs/briefs/reports/18-sighisoara-and-churches.md`, `docs/briefs/reports/19-height-checks.md`, `docs/briefs/20-scan-corrections.md` and the activity log entry of brief 20, `docs/specs/landmarks.md` (§7, §12, §17, §22), `docs/specs/landmarks-sighisoara.md`, `scripts/check_landmark_scans.py`.

## Tasks

1. **Town walls of Brașov from the scans.** The scans of Bastionul Țesătorilor, Turnul Alb, Turnul Negru, Bastionul Graft (not downloaded: skip) include wall stubs. Measure wall height and thickness where a scan shows a wall (state the fit and the uncertainty). Published values near Tâmpa: about 12 m high, 4.3 m thick at the base. Then set the wall height for each OSM wall way in `towns/brasov/town.yaml` (a default and overrides for each way), with the source of each value. Walls must meet the bastion and the towers without a gap or a step that looks wrong.
2. **Weak-fit scans.** For Turnul Alb, Poarta Șchei and Biserica Sfinții Petru și Pavel, fit the scan by hand with one published or OSM-measured length each, and report scan against model. Apply a correction only when the difference is larger than the uncertainty.
3. **Parish house tower on Piața Sfatului** (way/314375353): a small parametric model from OSM geometry and Wikimedia Commons photos (licence noted); it is what visitors see from the square. Triangle budget 200. Mark each value measured, published or assumed.
4. **Sighișoara wall towers.** For the seven towers with assumed values, find published heights or Commons photos and correct height, roof shape and colour where the evidence is clear. Take four-side shots of all eight.
5. **Scara acoperită.** Make the mesh closed (no zero-thickness ridge edge). Add the look of a stepped, roofed timber gallery within 300 triangles: wall posts or openings along the sides, as the Commons photos show.
6. **Sign on Tâmpa.** Measure the letter height against the trees or a person in a Commons photo, or from the OSM-mapped length of the sign if any; correct the size if the evidence beats the current assumption (5 m).
7. Rebuild Brașov and Sighișoara. Look at the shots (Read tool) and say plainly what still looks wrong.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache` before each `uv` command, and `PYTHONPATH=<your worktree>/pipeline`. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/polish-22/`.
- Sibiu and Oradea bytes do not change (compare all files except the manifest timestamp).
- Budgets: first view at most 3 MB gzip; Brașov landmark triangles at most 6,500 in total.
- No Google data. Do not change `docs/specs/`; write the spec text in the report.
- Run the full pipeline suite at the end; the last full run must be clean. Viewer unit tests and e2e for brasov and sighisoara. Stop your background processes before you report.

## Report

Commit in small chunks. End with `docs/briefs/reports/22-polish-brasov-sighisoara.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, old and new values, test results verbatim, shot paths. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
