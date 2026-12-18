# Brief 66 — Viscri, the first Saxon village (bare scene)

**For:** Sonnet. **Folders:** `towns/viscri/town.yaml` (new), `viewer/public/towns/index.json`, `pipeline/sources.lock.json`, one report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit in small chunks.

Owner, 2026-12-18: "start Viscri". No landmark model and no pipeline code change in this brief.

Read first: `CLAUDE.md`, `docs/briefs/reports/65-villages-and-yogyakarta.md` Part A (the Viscri numbers, the rule gaps, the window advice), `docs/briefs/64-four-towns.md` and its report (the same steps for a town), `towns/rasnov/town.yaml` as a pattern.

## Task

1. `towns/viscri/town.yaml`: 1.5 km with 500 m tiles, centred so that the fortified church and the whole village street fit (state the centre and what is cut). `forest: true` if a wood is in the window. Choose the EUBUCCO switches by the rules of brief 23; do not use `eubucco_fill` if it gives flat-roofed barns (report 65): build both ways, compare a picture, and state the choice.
2. Pin the terrain window and the orthophoto window (`aerial-fetch`), with hashes in `sources.lock.json`. State the bytes. One request at a time, generic client name.
3. Build with the aerial stage on. Judge the photo fit by the rules of brief 50.
4. Numbers: buildings, share per height method, roofs per class, how many roofs the deep-plot step 5a changed, solver errors, trees, yard green, sizes, first view.
5. Look: home view, the church and its ring wall, one street view along the main street, one photo-fit overlay. Read every PNG. Say plainly what is wrong against what a Saxon village looks like (gable to the street, long plots, barns across the back, the church on its mound, the ring wall). For each rule gap of report 65 (hip where a gable belongs, windows on barns, ring wall ignored, flat fill roofs): count the buildings it affects in Viscri and show one picture.
6. Add Viscri to `viewer/public/towns/index.json`; make its thumbnail.

## Checks

Two builds identical (`built` line excepted). `pnpm e2e` on viscri, first view at most 3 MB. Full `uv run pytest -q` alone at the end; `pnpm test`.

## Output

Report `docs/briefs/reports/66-viscri.md` (write the file): numbers, pictures, a plain verdict, the rule gaps ranked by how much each would improve the picture, what a fortified-church model needs (OSM ids of church, towers, wall), backlog and log lines, what you did not check.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/pipeline/`. Build into `viewer/public/towns/viscri/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/viscri-66/`. No Google or street-level imagery. No new dependency. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload.
