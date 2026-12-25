# Report 136: Brașov continues into its surroundings

Branch `brief-131`. No upload, no push. Release: `work/brief-131/release-136/brasov-mare` (157 MB).

## What works

- `brasov` changes to `brasov-mare` when the view centre rests more than 150 m outside the 2.5 km square, or when the visitor zooms out below the old limit.
- The new scene opens at the same ground point, ground width, bearing, tilt and look. The still picture and the early load of brief 122 work.
- Neither scene draws the other one. The viewer sees the nesting from the two boxes, so `index.json` needs only `joins`.
- "Trasee montane" opens `brasov-mare` at the view of the old scene. Old `#t=brasov-trasee` links do the same, with their camera. A bare old link gets the old home view.
- The card "Brașov" still opens `brasov`. `brasov-trasee` is out of `index.json`.

## Numbers (10 Mbit/s, 100 ms)

| | `brasov` | `brasov-mare` before | `brasov-mare` now | `brasov-trasee` |
|---|---|---|---|---|
| First view | 3.03 MB, 3.4 s | 8.30 MB, 7.9 s | 5.89 MB, 5.9 s | 6.72 MB, 6.9 s |

The goal (6.72 MB at most) is met with `cover_mpp: 8` and `overview_min_area_m2: 150`. The overview, the hills and the town at mid zoom look the same (`shots/sheet-budget.png`).

Change of scene, with the browser cache on (1280 x 800 / 390 x 844):

| | change starts | still goes | complete view |
|---|---|---|---|
| Pan past the edge | 4.0 / 3.8 s | 5.8 / 5.6 s | 9.7 / 9.9 s |
| Zoom out | 3.2 / 3.2 s | 5.0 / 5.0 s | 5.0 / 5.0 s |

The times count from the move to 230 m outside the square, or from the zoom below the limit.

## Walls

The 204 m of extra wall lines are one OSM way, `way/432145433`: the wall of the fortified church of Ghimbav (`barrier=city_wall`, stone, height 4 m). It is not a town wall of Brașov, so `walls.ways` drops it (`drop: true`). `brasov-mare` now has the 10 lines and 1856 m of `brasov`.
I checked the OSM tags and the buildings around it. I did not check a photo: the ground photo of the release does not reach Ghimbav.
To draw it again at its real height, use `{height_m: 4.0, thickness_m: 1.2}` in place of `drop`.

## Choices

- Contract v2.58: `overrides`, `detail`, `terrain.window`, `walls.ways.drop` and nested scenes.
- The camera of `brasov` can go 400 m past the edge and zoom out 40 % more. Without this, no gesture can start the change.
- The rest before this change is 0.6 s, not 2.5 s: the ground past the edge is empty.
- The early load starts within 600 m of the edge or near the lowest zoom. It does not start at the home view.
- Names of the new scene stay hidden behind the still picture.
- On a phone, the message "Se încarcă ortofotoplanul" moved below the links under the title. It covered them.
- The e2e tool section picks the building nearest the home view, so it needs no `FID`.

## Limits

- Past the edge the visitor sees empty ground until the still picture and the new page come (3 to 4 s at 10 Mbit/s).
- Outside the 2.5 km square, `brasov-mare` has no ground photo, and the "Rețea" look shows the 20 m terrain grid (as `brasov-trasee` did).
- The viewer must go live before or with the new `index.json`. An older viewer draws the two scenes on top of each other.
- Not checked: a real phone, Safari, Firefox.
- `brasov-trasee` stays on the server. Nothing links to it after the upload.

## Checks

| Check | Result |
|---|---|
| `pytest` | 1042 pass, 31 skipped (30 min, loaded Mac) |
| `pnpm test`, `tsc` (after the last merge of `main`) | 261 pass |
| e2e `brasov-mare` | 335 pass, 0 fail |
| e2e `brasov` | 312 pass, 0 fail |
| e2e `constanta-port` (coast) | 280 pass, 0 fail |

The general e2e checks of `brasov` now run without the wider scene, because they go past the edge and below the lowest zoom. New checks cover both ways to the wider scene.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-131/shots/`: `sheet-pan-1280.png`, `sheet-zoom-1280.png`, `sheet-390.png`, `sheet-390-fixed.png` (before, edge, still, after), `sheet-budget.png` (old and new release).

## Activity entry (the log has an open entry of another session)

### 2026-12-25 — Brief 136: Brașov continues into its surroundings (branch `brief-131`, not uploaded)
- **Done:** nested join from `brasov` to `brasov-mare`, which replaces `brasov-trasee`. Contract v2.58. Old links keep their view.
- **Measured (10 Mbit/s):** first view of `brasov-mare` 8.30 to 5.89 MB. From the edge to a complete view 9.7 s (pan), 5.0 s (zoom out).
- **Hard:** nothing draws past the edge, so the change must start fast: a rest of 0.6 s and an early load near the edge.
- **Decided:** drop the church wall of Ghimbav from the town walls. No new key in `index.json`: the boxes show the nesting.
