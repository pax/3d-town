# Report 150: faults of the new towns

Brief: `docs/briefs/150-new-town-faults.md`. Date: 2026-12-25 and 26. Branch `brief-150`. Nothing is pushed or uploaded.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

| Item | Result | Verdict (my judgement) |
|---|---|---|
| 1. Roof override | A reviewed `hip`, `gable`, `cone` or `pyramid` wins over the flat rules | **Done.** Three towns give the same bytes. |
| 2. Curtea de Argeș | Palatul Episcopal 14.5 m and Seminary 10.5 m, both with hip roofs | **Better, with a caution.** The heights are estimates, and the viewer calls them "Verificată". The palace walls stay beige, not red brick. |
| 3. Arad | Models of the Red Church and Catedrala Sfânta Treime; block beside the town hall 28.8 m to 18 m; no ditch and no rampart | **Good.** The two models are the best result of this brief. The fortress is as before. |
| 4. Bistrița | A light arcade in front of five houses of Șirul Sugălete | **Good from the square.** The arches are painted and all alike. |

## 1. Roof override

- `roofs.py`: a pitched override now wins over the flat types, the levels and area rules, the tall block and the large round outline. The brief names "the flat rule"; I read it as each rule that gives a flat roof. `docs/specs/roofs.md` section 11 records it.
- When the shape does not fit a flat-rule outline, the roof stays flat.
- Proof: Oradea, Sibiu and Hunedoara, built before and after. Each pair differs only in `built`, `commit` and `dirty` in `manifest.json` (measured). Hunedoara is the only other town with `roof_shape` overrides.
- Test: three cases in `tests/test_roofs.py`.

## 2. Curtea de Argeș

`towns/curtea-de-arges/overrides/heights.json`; the note of each entry names the evidence.

| Building | Before | After | Evidence |
|---|---|---|---|
| Palatul Episcopal (`way/238199259`, LMI `AG-II-m-A-13628.03`, 1886) | flat, 22.7 m | eave 10.5, ridge 14.5 m, hip, grey | Commons photo of the palace (storeys), orthophoto (roof) |
| Seminary (`way/167051377`) | flat, 20.3 m | eave 7, ridge 10.5 m, hip, red from the photo | orthophoto only (short shadow, visible south walls) |

- **Assumed:** all four numbers, ±2.5 m. I found no photo of the Seminary: Commons search answered "too busy" each time. OSM and LMI give no storeys.
- One height serves the whole palace. Its end pavilions have two floors and its wings one.
- The palace has a tall chapel tower in the photos. The scene does not show it.

## 3. Arad

| Model | Height m | Triangles |
|---|---:|---:|
| Biserica Roșie | 53.6 | 1,698 |
| Catedrala Sfânta Treime | 51.2 | 4,167 |

- Numbers and labels: `docs/specs/landmarks-ten-places.md` section 39. The heights come from photos (±10 to 15 %), not from a published source.
- The south transept apse of the cathedral and the south turret of the Red Church are assumed by symmetry.
- New saved view "Biserica Roșie"; the cathedral view now frames the model.
- **`way/222802647`:** 18 m (`overrides/heights.json`). The evidence is weak: one photo of the town hall and the shadow (±3 m).
- **Ditch and rampart: none added.** OSM has only the `barrier=city_wall` lines; no ditch or embankment of the works. GEDTM30 shows a raised ring between the two main lines: median 112 to 113 m inside the outer line, 107.5 to 108 m outside (measured). The ring is already in the scene ground. It shows no ditch. A sharper profile would be invented.
- **Size:** 11.63 MB to 11.78 MB gzip (measured), under the 12 MB limit. I removed nothing to make room. About 0.2 MB of room remains.

## 4. Bistrița

- Five `composed` entries with `suppress: []` and `area_outline: true`. Each adds a ground floor (4.55 m) 0.3 m before the wall. The house keeps its walls and roof. No engine change was needed.
- Each entry adds a second record with the OSM id of its house. A click on the arcade shows "Șirul Sugălete", 4.55 m.
- **Assumed:** the five outlines `way/518244255` and `way/976005137` to `…140` are the houses 13 to 24. LMI gives the numbers with approximate points; OSM has no numbers. The south-west end can be wrong by one house (`way/518244249` is left out).
- The arches are painted openings. There is no passage behind them. Some real arches are pointed.
- New saved view "Șirul Sugălete".

## 5. Checks

Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-150/release/{curtea-de-arges,arad,bistrita}`, built from the clean commit `6b87b0d`.

| Check | Result |
|---|---|
| Two builds, same bytes except `built` | pass, all three (0 solver timeouts) |
| `pytest`, full | 1243 passed, 31 skipped (31 min) |
| `tsc` | pass |
| `pnpm test` | 284 passed |
| `pnpm e2e` | ALL PASSED: curtea-de-arges 225, arad 228, bistrita 227 |

| | curtea-de-arges | arad | bistrita |
|---|---:|---:|---:|
| First view (limit 3 MB, e2e) | 1.21 MB | 2.82 MB | 2.24 MB |
| Whole scene, gzip (limit 12 MB) | 7.19 MB | 11.78 MB | 4.38 MB |

## 6. Downloads (measured)

| Source | Requests | Bytes | Licence |
|---|---:|---:|---|
| Wikimedia Commons, Curtea de Argeș: 8 API calls, 10 pictures | 18 | about 5.9 MB | section 39.5; not in git |
| Wikimedia Commons, Arad: 3 API calls, 11 pictures | 14 | about 4.6 MB | section 39.5; not in git |
| Wikimedia Commons, Bistrița: 7 API calls, 6 pictures | 13 | about 2.0 MB | section 39.5; not in git |

No other download. No request holds a name or an address.

## 7. Time of each phase (clock of the machine)

| Phase | Start | End |
|---|---|---|
| Reading; item 1 with its proof builds | about 23:40 | 23:50 |
| Item 2 | 23:50 | 23:59 |
| Item 3 | 23:59 | 00:10 |
| Item 4 | 00:10 | 00:16 |
| Release builds, e2e, full pytest | 00:16 | 01:07 |

## 8. Not checked

- A phone on real hardware, and the frame rate.
- Height accuracy against floor counts or a published source.
- The rear sides of the two churches against a photo.
- The roofs of the two buildings of item 2 from the ground.
- The arches against the real count of arches.

## 9. Faults that remain

1. A reviewed height that is only an estimate shows as "Verificată". There is no "estimated by review" label.
2. An override has no wall colour, so the red brick palace is beige.
3. `way/167051383` beside the Seminary stays at 18 m (EUBUCCO estimate). The brief does not name it.
4. The Arad fortress is still plain walls.

## 10. Proposed lines

Backlog:

- [ ] Waits for owner: upload Arad, Curtea de Argeș and Bistrița (brief 150).
- [ ] Reviewed estimates show as "Verificată": add a label for a reviewed estimate (contract change).
- [ ] Curtea de Argeș: a model of the Palatul Episcopal with its chapel tower and red brick.
- [ ] Arad fortress: needs a finer terrain source or a measured rampart profile.

Activity log:

`### 2026-12-26 — Faults of Arad, Curtea de Argeș, Bistrița (brief 150)` — Done: a pitched roof override wins over the flat rules; two churches in Arad; arcades of Șirul Sugălete; three reviewed heights of blocks. Hard: Commons search was often busy (category and name lists work). Decided: no ditch or rampart in Arad, because OSM maps none and GEDTM30 shows only a weak ring; the arcade adds to the house and replaces nothing, so no engine change.

## 11. Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-150/pics/`: `sheet-cur.png`, `sheet-cur2.png` (item 2), `sheet-arad.png`, `sheet-arad2.png`, `r-cat.png`, `r-red.png` (item 3), `sheet-bi.png`, `sheet-bv.png` (item 4).
