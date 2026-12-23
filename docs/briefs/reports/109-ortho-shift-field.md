# Report 109: the ground photo follows a smooth shift field (Constanța port)

## Verdict
The field is clearly better than the one shift. It is not better everywhere: at some halls in the south port the photo is about 1 m farther from the outline. The accept rule "no place is worse" is therefore not fully met. Opus decides.

## Built
- `aerial.ground_shift: field` (`towns/constanta-port/town.yaml`). `true` and `false` keep their meaning.
- `aerial.photo_field`: one fit for each 300 m block on the outlines of buildings up to 15 m. Then a least squares fit on 200 m nodes: Huber data term (1 m), squared differences of neighbour nodes. The smoothness weight grows by 1.3 until the slope is at most 1 m for 100 m. No new dependency (scipy).
- Fewer than 4 trusted blocks: a log line, and the one shift.
- `ground_photo` and `ground_tiles` resample through the same function (`_warp`), cubic spline (order 3). The no-data test reads the nearest source pixel.
- `files.ortho.shift_field` in the manifest. `shift_m` stays the mean of the three scene fits.
- The roof stage keeps its own field (`stats.aerial.shift_field`). Roof colours do not change.

## Measurement on held-out patches
100 m patches, random halves, 3 seeds, both folds (6 runs). Fit on one half. Score on the other half against the patch's own trusted best shift (1,664 patches). "Gradient" is the mean image gradient along the held-out outlines.

| option | median m | 90 % m | over 2 m | gradient | slope m/100 m |
|---|---|---|---|---|---|
| no shift | 4.37 | 8.31 | 88 % | 83.7 | 0 |
| one shift of today | 2.74 | 7.57 | 70 % | 92.5 | 0 |
| one shift, fit on the training half | 2.90 | 7.79 | 67 % | 94.4 | 0 |
| 300 m blocks, median filter | 1.78 | 8.25 | 46 % | 102.9 | 8.4 |
| 600 m blocks, median filter | 1.98 | 7.81 | 50 % | 101.1 | 3.8 |
| **300 m blocks, first-order smoothing, weight 0.4** | **1.84** | **7.73** | **47 %** | **102.4** | **0.91** |
| 150 m blocks, second-order smoothing, weight 1 | 1.75 | 7.80 | 46 % | 103.0 | 1.02 |
| 300 m overlapping blocks, second order, weight 0.3 | 1.72 | 7.81 | 45 % | 103.2 | 1.05 |

- The score is noisy. The own shifts of two adjacent patches differ by 1.9 m (median) and 8.7 m (90 %). This is why the 90 % value does not move.
- Against held-out 300 m blocks (less noise, 245 a run): one shift 2.48 m median, 66 % over 2 m; the chosen kind of field 1.38 m, 37 %.
- Height limit: up to 15 m and all buildings give the same result. Up to 8 m is worse (2.08 m).
- Chosen: first-order smoothing. It cannot leave the range of the block fits where there is no building. The second-order options are 0.1 m better and can run on a trend into the sea (assumed, not tested).
- Patches better by more than 1 m than with the one shift: 39 %. Worse by more than 1 m: 8 %.

## The field of the release (measured)
- 322 of 437 blocks trusted. East -4.20 to +0.84 m, north -4.63 to +0.34 m.
- Steepest change 0.94 m for 100 m, at local x -4100, y 6900.
- Block fit minus field: median 1.02 m, 90 % 7.06 m (false block fits in the south port).
- Real sharp jumps that the field spreads (read from the block map): the north shift in the west half runs as a saw tooth and jumps by about 4 m near y 6900, 3900 and 2050. Assumed cause: photo strips.

## Sharpness (three tiles, mean gradient against release 105)
| interpolation | ratio |
|---|---|
| nearest | 1.00 (error up to 0.25 m, one-pixel steps on slanted lines: assumed) |
| linear | 0.92 to 0.93 |
| cubic (chosen) | 0.99 to 1.00 |

All 103 tiles: median ratio 0.99, minimum 0.78. The lowest tiles are flat sea.

## Release
`/Volumes/geana/NAS-devbox/3d-cities/work/brief-109/release/constanta-port`
- Against `brief-105`: `manifest.json`, `ortho.webp` and all 103 tile photos differ. All other files are equal. `thumb.webp` is missing: another script makes it.
- Manifest: `built`, `files.ortho` (bytes, hash, `shift_field`, tile entries; grade numbers change by 0.2 levels at most).
- Manifest size 208 KB to 339 KB; gzip 25 KB to 34 KB.
- Tile bytes 40.8 MB to 37.5 MB.
- Build: 1,050 s while two test runs used the machine; maximum RSS 11.1 GB. Report 105: 623 s. Cubic resampling costs time (estimate: several minutes); I did not time it alone.
- Without a field, `ground_photo` and three tiles give the same bytes as the code before this brief (scratch check).

## Pictures (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-109/pics/`, all looked at)
Left: release 105. Right: the field. Yellow: outlines.
- Clearly better: `oldtown`, `south_town`, `southblock`, `diff_tanks` (houses south of the port).
- A little better: `steepest`.
- No visible difference: `silos`, `rezervoare`, `tankfarm`, `pier_rails`, `pier_rails_wide`, `moles`, `jump_y3900`, `jump_y2050`, `sud_moles`, `canal`, `breakwater_far`, `seashore`, `worst1`, `worst2`, `worst4`, `worst5`, `worst6`, `zoom_shed`.
- **Worse:** `zoom_hall` and `worst3` (x -1072, y -3748): the east error grows from about 1.0 m to 2.1 m.
- Quays, rails and pipes stay straight in all pictures.
- `southblock` is at x -2950, y -6150. The point of the brief (x -3148, y -5557) is a field with no building.

## The worse places
In the south port the block fits disagree by up to 17 m (large halls with repeated lines). The field there is near (-0.9, -1.0); the one shift is (-2.08, -2.17). Gradient check over 336 blocks of 300 m with the release field: 236 better than the one shift by over 3 %, 44 worse by over 3 %, 17 worse by over 10 %.

One possible change, measured but not built: the block search leans to the scene shift (`FIELD_PULL`, as in the roof stage).

| pull | held-out median | blocks worse by over 10 % |
|---|---|---|
| 0 (built) | 1.83 m | 17 |
| 0.02 | 1.88 m | 13 |
| 0.04 | 1.98 m | 7 |

## Tests
- `tests/test_aerial.py`: 34 passed. New: drift corrected in the whole photo and in tiles; two tiles agree at the border; a constant field gives the pixels of the one shift; no step over an empty area; fallback; manifest key.
- Full pytest in two runs: `test_tiled.py` 47 passed; all other files 731 passed, 31 skipped.
- No test builds with a wrong `ground_shift` value.

## Contract text (proposal; the contract is not edited)
> `files.ortho.shift_field` (optional): the shift field of the ground photo, in the shape of `stats.aerial.shift_field`: `{"origin_m": [x, y], "cell_m": [w, h], "dx": [[...]], "dy": [[...]]}`, rows from south to north, one value at each cell centre, bilinear between, constant outside. The photo and the tile photos show at a place the image at that place plus the field. It is not the field of the roof colours. `files.ortho.shift_m` stays the mean scene shift. The viewer ignores the field.

## Not done
- Not looked at in the viewer. No viewer code changed; `tsc`, Vitest and e2e did not run.
- No other scene was built with `field`.
- The values of the smoothing and the block size come from this one scene.

## Proposed lines (backlog and log not edited)
- Backlog: `[ ] Waits for owner: compare the port photo of brief 109 with the live one; if yes, approve the contract text for files.ortho.shift_field.`
- Backlog: `[ ] Ground photo of the port: false block fits at the south port halls (about 1 m worse near x -1070, y -3750).`
- Log: "2026-12-23 — Ground photo by a smooth shift field (port): held-out median 2.74 to 1.84 m, over 2 m 70 to 47 %, steepest 0.94 m/100 m; some south port halls about 1 m worse."
