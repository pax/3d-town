# Report: Castelul Bran (brief 127)

2026-12-24, branch `monument-castelul-bran`. Local only: no push, no upload.

## What works

- Page `#castelul-bran` with two versions: "Model" (8 views) and "Scanare" (5 views).
- A clean model in the project style: roofs, towers, chimneys, crenels and arcades, windows, courtyard with timber galleries, well and tree, rock under the walls, entrance stair, park house, village houses, road, river, trees, relief.

## Evidence

| Source | Use | Licence |
|---|---|---|
| Scan "Bran Castle - Romania", VibrantNebula (from the video by Alex -124) | shape, roof planes, heights, openings | CC BY-SA 4.0 |
| OpenStreetMap (extract of the pinned PBF) | position, scale, north, surroundings | ODbL |
| GEDTM30 v1.2 window | relief and the level above sea | CC BY 4.0 |
| Wikimedia Commons photos (Prymasal, Michal Gorski, Mark Ahsmann, Alexander Murvanidze) | checks and details; not in git | CC BY-SA 3.0 / 4.0 |

We did not see the licence of the video.

## Placement and dimensions

- The fit of the red-roof plan to the OSM outline gives 28.43 m for each scan unit and a turn of 85.1 degrees. The overlap (IoU) is 0.755. The outline residual is 0.36 m median and 1.29 m at 80%. The round tower is 1.7 m and the domed turret 0.6 m from OSM.
- The next best turn (264.6 degrees) has an overlap of 0.615.
- A wrong first attempt: a fit of the wall points to the outline gave 33.2 m per unit and put the round tower 8 m off.
- The scan file leans 0.59 degrees. The level comes from the plumb walls.
- Camera fit on the park photo: 14 points, residual 0.3 px median and 1.1 px maximum. The fitted camera is 11.5 m from the photo geotag. The distance ratio is 0.85. This is a weak check of the scale, because a phone position is about 10 m wrong.
- Heights above the inner court (792 m a.s.l.): great tower roof about 32 m, its crenels about 28 m, round tower apex 22 m, south-east tower eave 17 m, gatehouse 17 m, north-west crenels 14 m. The lowest ground of the scan is about -23 m.
- No published height was found (Wikipedia in five languages). OSM gives 50 m for the whole castle and 55 to 73 m for tower parts. The scan gives about 55 m from the lowest ground to the top.
- **Confidence:** scale about +-10%, horizontal and vertical. It rests on one fit to OSM. Two OSM tower parts are about 5 m from the scan.

## Size

| File | Bytes | Triangles |
|---|---|---|
| `site/castelul-bran.glb` | 1,428,872 | 54,144 (castle 9,647, rock 8,991, the rest is surroundings) |
| `site/scan.glb` | 1,446,868 | 99,982 |

The GLB files and `site/trees.json` are not in git (as for the other monuments).

## Checks

| Check | Result |
|---|---|
| `check.mjs` (towns of the main checkout) | 371 of 371 passed |
| Floating parts | none |
| Proof: round tower lifted by 20 m | detected |
| Two builds, same bytes (`castelul-bran.glb`, `trees.json`, `scan.glb`) | same |
| `scan.py` and `from_scan.py` run again | same arrays |
| Views at 1300 and 390 px | all looked at |
| Model edges over the park photo | walls, windows and roofs agree |
| Model edges over the courtyard photo | **weak**: 6 px median, 26 px maximum; the two windows are about one window high off, roof lines differ by more |
| Model edges over the scan elevations | good, done before the last changes |
| A lighter mesh for a town scene | **not made** |

## Limits

- The south front had a green scaffold in the video. The wall, its windows and the door position there are assumed. "Scanare" shows the scaffold.
- The courtyard galleries and loggia are by eye. The courtyard is the weakest part.
- Village house heights and park tree positions are estimates.
- On the phone the camera shows much hill above and below the castle.

## Run again

In `pipeline/` terms of the brief, from the worktree root, with work folder `W` and the scan file `SCAN`:

```sh
python experiments/castelul-bran/scan.py $SCAN $W
python experiments/castelul-bran/from_scan.py $W     # after place.json
python experiments/castelul-bran/build.py
python experiments/castelul-bran/scan_page.py $W
python experiments/castelul-bran/fit_photo.py $W experiments/castelul-bran/photos.json
python experiments/castelul-bran/overlay.py $W
```

`extract.py`, `place.py` and `terrain.py` made `osm.json`, `place.json` and `terrain.npz`. The docstring of each script gives its arguments.

## Proposed backlog and log lines

- `- [ ] Castelul Bran: the owner reviews the page; then decide the upload.`
- `- [ ] Castelul Bran: a lighter mesh for a Bran town scene, when that scene exists.`
- `### 2026-12-24 — Castelul Bran monument (brief 127)` Done: page with a model and the scan. Hard: a wall-point fit gave a wrong scale (33.2 against 28.4 m per unit). Decided: fit the roof plan to OSM; redraw the castle from roof planes, do not ship the scan texture in the model.
