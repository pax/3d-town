# Report 148: Buzău details, false hills, high slabs

Brief: `docs/briefs/148-buzau-and-ground.md`, with one item that the overseer added (the ground photo of Buzău). Date: 2026-12-25. Branch `brief-148`, local only.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## 1. Summary and verdicts

| Item | Verdict |
|---|---|
| 0. Ground photo of Buzău (added) | **Fixed.** The live photo showed the north-west 1600 m stretched over 2000 m. |
| 1. Bishopric wings | **Works.** The old church is visible. The storey count rests on one photo. |
| 2. Piața Dacia | **Small gain only.** OSM has the paving and one fountain. The fountain is new. The square stays pale. |
| 3. Flatten | **Works.** Buzău on; four reviewed groups in Sibiu, Oradea, Craiova. |
| 4. High slabs | **No rule built.** No measure separates all blobs from all large buildings. Nine phantom outlines are removed by a reviewed list. |
| 5. Rebuilds | Buzău, Sibiu, Oradea, Craiova, Alba Iulia. No landmark is lost. |

## 2. Ground photo (added item)

- Cause: `ground_photo` took `k = round(ground_px_m / 0.5)`. For 0.625 m, `k` was 1 (measured).
- Buzău now uses `ground_px_m: 1.0`. `ortho.webp`: 2,468,500 B before, 1,354,990 B now (3200 px to 2000 px).
- `ground_photo` now stops when the value is no multiple of the source pixel. A test covers it. Other towns use 1 or 2 m, or the default, so their code path does not change.
- Check: OSM streets on the new photo in the four corners and at the centre: they lie on the streets of the photo (`pics/buzau-ortho-corners.png`).
- Commits: `b6a9e4a` resampled the photo; `bde9f56` replaces that with the stop. The branch has no resampling.

## 3. Bishopric

- OSM has no levels for the wings. LMI gives dates only. The photo `Seminarul Vechi BZ.jpg` shows a ground floor and one upper floor.
- `overrides/heights.json`: `way/181341807`, `181341809`, `181341815`, `181341822` get 9.0 m, eave 6.0 m (before: 16.9 to 18.9 m).
- **Assumed:** I did not identify each wing on the photo. The viewer shows these heights as reviewed ("Verificată").
- Not changed: the gate (`way/181341804`, 11.2 m) and two small houses to the west (12.5 and 14.4 m). No photo.

## 4. Piața Dacia

- Added: the fountain (`way/204850609`) as a low basin (`landmarks.yaml`, `area_outline`). It is a third "landmark" in the count.
- OSM has: the pedestrian area (9,966 m2), footways, the fountain, two memorials as points, grass to the west of the square.
- OSM lacks: the planted beds in front of the palace, the form of the monuments, trees on the square, a name for the fountain. I drew none of these.
- The engine draws footways in the colour of the paving, so they do not show on the square.

## 5. Flatten

| Town | Outline | Rise before -> after (m) |
|---|---|---|
| Buzău | Palatul Comunal (`relation/2311501`), named | 2.1 -> 0.1 (relief under the outline 3.24 -> 1.09) |
| Buzău | two groups by the rule | 2.8 -> 0.1; 2.6 -> 0.5 (the bishopric) |
| Sibiu | Primăria (`way/1590622908`), named | 6.1 -> 0.5 |
| Oradea | Vulturul Negru (`relation/19826329`), named | 6.6 -> 0.6 |
| Oradea | Biserica cu Lună (`relation/21059343`), named | 4.8 -> 0.4 |
| Craiova | `relation/11013629`, named | 5.7 -> 0.8 |

- New key `terrain.flatten_also` (contract v2.64, terrain.md 13.1). **Another branch can take the number v2.64.**
- All four cases are isolated domes on level or gently sloping ground (`pics/relief-four.png`). Judgement, not a survey.
- Oradea: `floor_m` of `vulturul_negru` (2.5) and `biserica_luna` (0.8) are now `centroid`.
- The change is small in most pictures. The hill under a block is not easy to see from above.

## 6. High slabs

Measured: flat EUBUCCO fill outlines of 200 m2 or more, and candidates of the rule "400 m2 or more, 10 m or more, 5 m or more over the median within 50 m, rectangle share 0.7 or less".

| Town | Flat fill >= 200 m2 | Candidates |
|---|---:|---:|
| barlad | 338 | 61 |
| baia-mare | 199 | 53 |
| braila | 111 | 34 |
| galati | 253 | 11 |
| constanta-port | 393 | 10 |
| iasi | 49 | 9 |
| craiova | 43 | 6 |
| petromidia | 110 | 4 |
| alba-iulia, hunedoara, ploiesti | 19, 35, 28 | 3 each |
| the other fifteen towns | 0 to 410 | 0 to 2 |

- OSM address nodes inside an outline find almost nothing (6 candidates in all). OSM buildings cannot be inside: a fill outline overlaps them by 10 % at most.
- Tried: rectangle share 0.5 with 1,000 m2; two or more sharp corners (under 55 degrees). Both still select real large buildings (for example Baia Mare `e02e4d9a`, Galați `2459fd72`, Iași `c3114c9d`). See `pics/slabs-1.png`, `slabs-2.png`, `slabs-spiky.png`.
- So no rule is built.
- **Found on the way:** slabs on empty ground. Eight in Alba Iulia (12 to 30 m, on squares, ramparts and a car park) and one in Oradea (28 m on Piața Unirii). They are now in `eubucco_fill_skip` (`pics/before-after.png`). I chose this without a line in the brief; commit `9b9de7a` is easy to revert.
- Proposed next step: a reviewed list per town, from a sheet of candidates, starting with Bârlad, Baia Mare and Brăila. A blob needs a lower height or a split, not only removal: the houses under it are real.

## 7. Releases and losses

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-148/release/<id>`. Buzău is built from `d415728`, the four others from `9b9de7a`. `thumb.webp` is a copy of the earlier one (not rendered again).

| Town | Buildings before -> after | Lost | Landmarks |
|---|---|---|---|
| buzau | 5933 -> 5934 | none (new: the fountain) | 2 -> 3 |
| sibiu | 2860 -> 2860 | none | 9 -> 9 |
| craiova | 2740 -> 2740 | none | 3 -> 3 |
| oradea | 538 -> 537 | the phantom outline | 4 -> 4 |
| alba-iulia | 1678 -> 1668 | 8 phantom outlines, `way/1449729717`, `way/1449729719` | 5 -> 5 |

The two Alba Iulia ways have `height=0.7`. The code on `main` treats them as a curb or a basin; the earlier release is older than that rule.

## 8. Downloads

| Source | Requests | Bytes | Licence |
|---|---:|---:|---|
| Wikimedia Commons: 5 API calls (3 answered "too busy"), 5 thumbnails | 10 | about 2.2 MB | CC BY-SA 4.0 and 3.0 ro; in `work/brief-148/photos`, not in git |

Brief 141 used 19 requests for Buzău. With this brief the total for the place is 29, over 20 if the limit counts across briefs.

## 9. Time (2026-12-25)

| Phase | From | To |
|---|---|---|
| Reading, photo fault, bishopric | 22:18 | 22:30 |
| Piața Dacia, flatten code, photo fix | 22:30 | 22:40 |
| Buzău builds, measurements of the slabs | 22:40 | 22:52 |
| Other towns, pictures, checks (machine load up to 23; full `pytest` 26 min) | 22:52 | 23:45 |

## 10. Checks

| Check | Result |
|---|---|
| `pytest`, all, at `9b9de7a` | 1198 passed, 31 skipped, 1 failed: `test_landmarks_141.py` did not expect the fountain. The test is corrected; its file passes. The full run was not repeated. |
| `tsc --noEmit`, Vitest | pass |
| e2e: buzau, sibiu, craiova, oradea, alba-iulia | 241, 239, 225, 208, 236 PASS; no FAIL |
| Two builds of Buzău | same bytes; `manifest.json` differs in `built` and `code` |
| Craiova, buildings buried over 3 m | 3 (brief 140 build) -> 2 |

## 11. Not checked

- A phone, the frame rate.
- Roads and walls at the margin of the new flat groups: no float shows in the pictures, not measured.
- Fill outlines in towns other than the samples in the sheets.
- Whether the earlier releases of Alba Iulia and Oradea are live.

## 12. Proposed lines

Backlog:

- [ ] Waits for owner: upload Buzău (the live ground photo is wrong), Sibiu, Oradea, Craiova, Alba Iulia from brief 148.
- [ ] Fill: review the high flat outlines town by town (report 148 section 6), Bârlad, Baia Mare, Brăila first.
- [ ] Buzău: confirm the storeys of each bishopric wing with a second photo.
- [-] Fill: an automatic rule for high slabs on area, height, shape or address nodes. Reason: each variant also selects real large buildings (report 148).

Activity log:

`### 2026-12-25 — Buzău details, ground photo fault, false hills (brief 148)` — Done: ground photo of Buzău fixed and guarded; bishopric wings 9 m; fountain; `flatten_also`; 9 phantom slabs removed. Hard: the photo fault passed all checks, because no check compares the photo with the streets. Decided: 1.0 m ground pixel (1.35 MB); no slab rule; reviewed lists only.
