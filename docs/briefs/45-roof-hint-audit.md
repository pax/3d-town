# Brief 45 — Audit the roof changes of brief 44 that nobody compared with the photo

**For:** Sonnet. **No code change**, unless the result calls for the one-line change of step 4. The data disk can be detached at short notice: run nothing that you cannot stop in a minute; commit in small chunks.

## Why

Brief 44 made 147 flat roofs pitched from the aerial colour. Only 47 were compared with the photo. The least checked group is the 66 buildings in Cluj that the tall block rule (row 5a) had made flat.

## Steps

1. The lists are in `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/<town>/changed.json` (fields `fid`, `osm`, `row`, `area_m2`, `family`, `xy`). The buildings that have a `<fid>.png` there are already compared. Take all the others (about 100: Cluj 79, Brașov 14, Timișoara 7).
2. For each, make one picture: the crop of the pinned photo (`sources/mapn-rgbs42s70/<town>/`, apply the shift of `manifest.stats.aerial`) at 4 px per metre after upscaling, about 80 m wide, **with the building outline drawn** as a thin cyan line (take the outline from the pipeline features of the town, not the centroid: a centroid of a courtyard block lies in the yard). Label: fid, row, area, family. Put them on contact sheets of 24 (6 × 4, 1440 px wide) under `/Volumes/geana/NAS-devbox/3d-cities/work/roofaudit-45/<town>-<row>-<n>.png`. Reuse the comparison script of brief 44 if it helps (`work/roofhint-44/cmp.py`).
3. Read every sheet. Judge each building inside its outline: **pitched** (tile or sheet slopes, a ridge or hips visible), **flat** (uniform grey or white, parapet, roof equipment), **mixed** (a pitched rim around a flat or glazed centre), **unclear**. It is your eye; say so. Write the verdicts to `docs/calibration/roof-hint-audit.csv` (town, fid, osm, row, area_m2, family, verdict, note).
4. Decision rule (the overseer decided): for each town and row group with at least 10 judged buildings, if **flat is over 20%** of the judged ones (unclear left out), turn the hint off for that group in that rule row (a constant or a `town.yaml` key, the smallest change), rebuild the towns it touches, run the roof tests, and report the count that returns to flat. Below 20%: change nothing. For a single clear flat case, list it; do not add a per-building override.
5. Report `docs/briefs/reports/45-roof-hint-audit.md`: the tally per town and row, the list of flat and mixed cases with fid and name, the sheet paths, what you did not judge.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. No downloads. No push, no upload. Stage only your paths.
