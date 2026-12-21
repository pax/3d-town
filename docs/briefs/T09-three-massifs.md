# Brief T09 — Three mountain scenes: Piatra Craiului, Bucegi, Făgăraș

Track T (area scenes). Owner request 2026-12-21: "prepare Piatra Craiului, Bucegi and Fagaras". Start after brief T08 is merged: the larger scenes need its smaller overview and tiles.

## Measured (2026-12-21, pinned OSM PBF, boxes by hand, not final extents)

| Massif | Box (lon, lat) | Size | Hiking relations (km in the box) | Paths and tracks | Peaks | Huts and shelters | Lifts, pistes |
|---|---|---|---|---|---|---|---|
| Piatra Craiului | 25.14–25.32, 45.46–45.62 | 14 × 18 km | 45 (313 km), 1 MTB relation (29 km) | 446 km | 54 | 14 | none |
| Bucegi | 25.38–25.56, 45.33–45.50 | 14 × 19 km | 68 (408 km) | 575 km | 81 | 7 | 24 km lifts, 37 km pistes |
| Făgăraș | 24.30–25.10, 45.52–45.67 | 62 × 17 km | 92 (701 km) | 1,055 km | 163 | 23 | 4 km lifts |

Not measured: terrain quality (GEDTM30 against GLO-30) on the limestone ridge of Piatra Craiului and on the Bucegi plateau, the national park borders as information layers, build time and size.

## Part A — Piatra Craiului and Bucegi (squares, no new code expected)

1. Choose the centre and the size from OSM, as report T01 part A.0 did for Poiana Brașov: the main ridge, every marked route start that a visitor uses (Zărnești, Plaiul Foii; Bușteni, Sinaia, Moroeni, Bran side), the huts. Expect 19 × 19 km, `tile_m` 1000. Say what stays outside.
2. Write `towns/piatra-craiului/town.yaml` and `towns/bucegi/town.yaml` (`kind: area`, `forest: true`, terrain `gedtm30`, `cell_m` 20). Build into `/Volumes/geana/NAS-devbox/3d-cities/work/T09/`.
3. Check the T1 terrain test on the open ground and the cliffs: report the numbers. If GEDTM30 fails there, stop and report; do not switch the source on your own.
4. Report: build time, release size (raw, gzip, first view), line km by kind, places, the home camera, three screenshots per scene (home, a ridge close up, winter look for Bucegi).

## Part B — Făgăraș: a scene that is not a square

A square of 62 km holds 3,844 tiles of 1 km, of which about 70 % are outside the massif. Proposal: `size_m` may be two numbers `[width, depth]`, each an odd multiple of `tile_m`. Measure first, then choose:

- (a) the rectangle with 1 km tiles (about 63 × 19 = 1,197 tiles);
- (b) the rectangle with 2 km tiles (about 32 × 10 = 320 tiles), when the tiles hold only terrain and forest;
- (c) three or four square scenes along the ridge that overlap by 1 km.

Measure release size, build time and first view for (a) or (b) on a smaller piece (for example the 21 km from Bâlea to Negoiu), and estimate the whole. Change the contract first (a new section, "proposed"); the viewer limits (pan limit, zoom floor, home camera) must follow the rectangle. Stop and ask before (b) or (c) if (a) is within 2× of the size of Brașov MTB per km².

## Limits

- Own branch and worktree. Do not merge, push or upload.
- Large data on `/Volumes/geana`. Ask before one download of more than 2 GB.
- MTB trails from platforms are not part of this brief. The owner saves them by hand (`docs/specs/trails.md` §14).
- Stop and ask when a step would change `trails.md` sections 1 to 14 beyond this brief, or add a dependency.

## Report

`docs/briefs/reports/T09-three-massifs.md`, an activity log entry and the backlog lines. Give each choice its reason and the cost of the alternative.
