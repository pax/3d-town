# Report 114, group B: Iași, Craiova, Băile Herculane

Brief: `docs/briefs/114-ten-places-build.md`. Date: 2026-12-23. Branch `brief-114-b`.
Scratch, releases and pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-114/<id>/`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## 1. Deviations from the brief

- **Iași uses `tile_m: 400`, not 500.** The engine needs an odd number of tiles on a side (`tiles.py`). 2000 / 500 is 4. The window of 2000 m stays. The other choice was 2500 m with 500 m tiles. The same problem applies to Brăila and Galați (group C).
- Craiova and Herculane do not list `overture-places`. GISint has no file for these towns.
- Iași keeps `overture-places`, but the file covers only 55 % of the new window.
- Iași uses a new orthophoto pin, `iasi-2000`. The pin `iasi` holds the old window.

## 2. Windows and network (measured)

| Place | Centre lat, lon | Size / tiles | Orthophoto | GLO-30 | GEDTM30 window file |
|---|---|---|---|---|---:|
| Iași | 47.16380, 27.58220 | 2000 / 25 of 400 m | 4 requests, 34,645,528 B | pinned before | 16,823 B |
| Craiova | 44.31792, 23.79494 | 1500 / 9 of 500 m | 1 request, 16,372,597 B | N44 E023, 43,979,052 B | 9,318 B |
| Herculane | 44.88500, 22.41950 | 2500 / 25 of 500 m | 4 requests, 38,193,398 B | N44 E022, 44,453,419 B | 34,563 B |

The GEDTM30 read is a remote window read. I did not count its range requests (assumed under 5 for each place).

## 3. Numbers (measured)

| | Iași | Craiova | Herculane |
|---|---:|---:|---:|
| Buildings | 3873 | 2741 | 266 |
| Fill buildings | 690 (17.8 %) | 549 (20.0 %) | 0 |
| `eubucco_estimate` / `eubucco_area` | 3102 / 0 | 1963 / 105 | 263 / 0 |
| `osm_levels` / `osm_height` / model | 497 / 16 / 1 | 549 / 0 / 0 | 2 / 0 / 0 |
| Default heights | 257 (6.6 %) | 124 (4.5 %) | 1 (0.4 %) |
| Roofs: flat / pitched | 1025 / 2848 | 707 / 2034 | 7 / 259 |
| Solver calls / errors / crashes | 2841 / 3 / 0 | 2034 / 0 / 0 | 259 / 0 / 0 |
| T7: burial over 3 m / max | 9 / 8.59 m | 5 / 7.91 m | **21 / 11.85 m, T7 FAILED (92.1 %, limit 98 %)** |
| Plinth over 1 m / over 3 m / max | 684 / 28 / 5.00 m | 208 / 10 / 5.00 m | 193 / 56 / 5.00 m |
| T1 GEDTM30 minus GLO-30 | -1.0 m | -0.4 m | **-10.0 m (the limit is 10 m)** |
| Photo shift E, N | +0.75, -0.50 | +0.75, -2.75 | 0, 0 (**fit not trusted**) |
| Roof colour trusted / neighbour / palette | 764 / 691 / 2417 | 598 / 561 / 1582 | 48 / 10 / 208 |
| Aerial trees kept / yard green m² | 8473 / 1,211,243 | 3464 / 901,039 | 1760 / 305,188 (+10,000 forest) |
| Overview gzip | 884,884 | 548,717 | 753,118 |
| Tiles gzip (sum) | 6,537,342 | 3,337,392 | 4,465,254 |
| `buildings.json` (raw) | 1,619,080 | 1,181,207 | 105,503 |
| Release on disk | 25.5 MB | 13.7 MB | 12.5 MB |
| First view (limit 3 MB) | 2.74 MB | 2.55 MB | 2.76 MB |
| Whole scene gzip (limit 12 MB) | 7.89 MB | 4.07 MB | 5.33 MB |
| Build time | 163 to 193 s | 89 to 107 s | 68 to 87 s |
| Thumbnail | 26,394 B | 22,814 B | 20,374 B |

## 4. Verdicts and faults, ranked (assumed, from the pictures)

**Iași: good.** The Palace of Culture is in the scene. Streets, railway, tram line, parks and the red old roofs read well.

1. The Palace of Culture is a flat beige slab of 12 m with windows (`building:levels`). The photo shows steep grey roofs and a tall tower. This is the worst fault.
2. Turnul Goliei is 9.4 m (EUBUCCO). The real tower is about 30 m (assumed).
3. Primăria (Roznovanu palace, 6 m) and the National Theatre (9 m) are low flat blocks.
4. Nine buildings sink more than 3 m, six of them in tile 3_4 near the Palace.

**Craiova: acceptable.** A dense, plausible town with its park and streets. No building stands out.

1. Palatul Constantin Mihail has an orange hip roof of 12 m. The photo shows a light ornate roof.
2. Large public buildings (university, theatre) are flat grey blocks.
3. The photo is dark. 1582 of 2741 roofs have a palette colour only.
4. The university outline has a burial of 7.91 m in a flat town. I did not find the cause.

**Băile Herculane: the best picture of the three, with a ground fault.** The valley, the Cerna, the forest and the two building groups read very well.

1. 21 of 266 buildings sink more than 3 m into the slope (T7 failed). Worst: `way/271690064` 11.85 m, `way/271686159` 10.47 m, `way/271690062` 7.27 m, Hotel Roman `way/271690044` 7.01 m.
2. T1 is at the limit (-10.0 m). A small change of the window can stop the build.
3. The orthophoto fit hit the border of the search. In the crop, roofs lie about 5 m from the outlines.
4. The Imperial Baths are a flat grey block. The photo shows a ruin with no roof.
5. At low tilt, the hill can hide the whole street.

## 5. Missed landmarks (input for models)

| Iași | Craiova | Herculane |
|---|---|---|
| Palatul Culturii `relation/399268` | Palatul Constantin Mihail `way/292832237` | Băile Imperiale `way/271718930` |
| Turnul Goliei `way/48994676` | Universitatea `relation/9506449` | Pavilionul 4 `relation/3626417` |
| Catedrala Mitropolitană `way/203149116` | Teatrul Marin Sorescu `way/151414404` | Pavilionul 6 `way/271690057` |
| Trei Ierarhi `way/42251470` | Biserica Madona Dudu `way/843620632` | Hotel Cerna `way/271714973` |
| Teatrul Național `way/210661473` | Casa Băniei `way/224300731` | Biserica Romano-Catolică `way/271690050` |

## 6. Pictures (in `<id>/pics/`)

`home.png`, `far.png`, `street.png`, `overlay.png`, `vert.png`, two landmark pictures, one orthophoto crop. Contact sheets: `sheet.png`, `sheet2.png` (Craiova, Herculane), `sheet3.png` (Herculane).

## 7. Checks

- Two builds of Craiova are identical; only the `built` line of `manifest.json` differs.
- `TOWN=<id> pnpm e2e` on port 5188: ALL PASSED for the three places.
- `pnpm test`: 201 passed. `tests/test_landmarks_new_towns.py`: 39 passed.
- Iași override and test data: the model centroid and the fixture ring moved by -154.396 m east and +289.742 m north.
- Not run: full `pytest`. `thumbs.mjs` has a fixed port, so I ran a copy in the scratch folder with port 5188.

## 8. Proposed backlog lines

- [ ] Herculane: 21 buildings sink over 3 m on the slopes (T7 failed). The floor rule needs a steep-ground case.
- [ ] Herculane: the orthophoto fit hits the search border; widen the range or set the shift.
- [ ] Iași: a model or reviewed roof and height for the Palace of Culture; a height for Turnul Goliei.
- [ ] Iași: a GISint `overture-places` file for the new window.
- [ ] Brief 114 group C: 2000 m is not an odd multiple of 500 m.
