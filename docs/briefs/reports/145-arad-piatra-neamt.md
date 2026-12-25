# Report 145: Arad and Piatra-Neamț

Brief: `docs/briefs/145-arad-piatra-neamt.md`. Date: 2026-12-25. Branch `brief-145`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- Both scenes build. Both are draft entries in `index.json`.
- **Arad:** 2500 m, 25 tiles of 500 m. The whole fortress is in the scene. Models: Palatul Administrativ and Palatul Cultural.
- **Piatra-Neamț:** 2000 m, 25 tiles of 400 m. Curtea Domnească, the centre and the Cozla slope. Models: Turnul lui Ștefan and Biserica Domnească.
- Verdict (my judgement): **both good.** The four models look like their photos from a distance. The fortress shows as a star, but its walls are a plain stand-in.
- **A defect outside this brief:** the ground photo of **Buzău** is wrong (section 8).

## 1. Windows (measured before the builds)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-145/tools/measure.py`, `work/brief-145/res.json`.

| Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Buildings | Fill % | Default % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| arad 2000 | 46.1765, 21.3195 | 1957 | 37.1 | 85.0 | 22.0 | 2757 | 28.7 | 4.8 |
| arad 2000-s | 46.1755, 21.3190 | 1992 | 35.3 | 87.4 | 24.0 | 2804 | 28.7 | 4.1 |
| arad 2500 | 46.1755, 21.3220 | 2425 | 35.3 | 83.8 | 30.9 | 4190 | 41.9 | 4.5 |
| **arad 2500-e** | 46.1750, 21.3250 | 2201 | 37.8 | 81.3 | 29.8 | 3819 | 42.2 | 5.1 |
| piatra-neamt 1500 | 46.9330, 26.3685 | 1764 | 29.8 | 95.2 | 10.4 | 1875 | 5.9 | 3.2 |
| piatra-neamt 2000 | 46.9335, 26.3680 | 2800 | 30.9 | 95.7 | 10.7 | 3012 | 7.0 | 2.8 |
| **piatra-neamt 2000-n** | 46.9355, 26.3680 | 2612 | 30.0 | 96.0 | 12.2 | 2847 | 8.2 | 2.6 |
| piatra-neamt 2500 | 46.9335, 26.3700 | 3805 | 34.7 | 95.1 | 11.2 | 4189 | 9.1 | 2.9 |

- **Arad: 2500 m.** It holds the Palatul Administrativ, the theatre, the Palatul Cultural, the Red Church, both cathedrals and the whole fortress (OSM outline 21.326 to 21.339 E). A 2000 m window cannot hold the fortress. The build centre is 46.1755, 21.3242 (between the two 2500 rows), so that the west part keeps the cathedral square.
- **Piatra-Neamț: 2000 m, moved north.** It holds Curtea Domnească, the tower, the pedestrian centre, the station, the lower station of the gondola and the Cozla slope with the upper terminal.
- Switches: Arad `eubucco_transfer` on and `eubucco_fill` on. Piatra-Neamț `eubucco_transfer` off (match over 90 %) and `eubucco_fill` on (missing area over 10 %).

## 2. Build (measured)

| | arad | piatra-neamt |
|---|---:|---:|
| Buildings | 3,879 | 2,837 |
| Fill buildings (share) / left out by id | 1,622 (42 %) / 11 | 224 (8 %) / 10 |
| `eubucco_estimate` / `eubucco_area` | 2768 / 74 | 1980 / 0 |
| `osm_levels` / `osm_height` / `landmark_model` | 816 / 19 / 2 | 778 / 3 / 2 |
| Default heights | 200 | 74 |
| T1, GEDTM30 minus GLO-30 | -2.0 m | -2.4 m |
| T7, burial of at most 3 m (limit 98 %) | 99.9 % | 99.8 % |
| Photo shift applied E, N | 0.00, +1.25 m (3 fits) | -1.09, -3.75 m (2 fits) |
| Roof colour: photo / neighbour / palette | 1976 / 633 / 1268 | 533 / 490 / 1812 |
| First view (limit 3 MB, e2e) | 2.72 MB | 2.88 MB |
| Whole scene, gzip (limit 12 MB) | 11.63 MB | 10.27 MB |

The whole-scene row is the sum of each file compressed alone, without the thumbnail.

Release commit of both: `b66ad35`.

## 3. Choices that the brief did not give

1. **Arad is 2500 m.** A 2000 m window cannot hold the fortress. The scene stays under both size limits.
2. **Fortress walls:** `walls` with plain volumes, 5.0 m high and 2.5 m thick, on the OSM `barrier=city_wall` ways. Both numbers are assumed. The rampart profile of Alba Iulia was not tried: most lines here are the two sides of a ditch, so its "outer side" rule would be wrong for half of them (assumed).
3. **Second model of Arad:** Palatul Cultural, not the Red Church. Photos of two sides were there.
4. **`terrain.flatten: true`** in both towns.
5. **`forest: true`** in both towns (10.8 % and 36.6 % wood in the window, measured).
6. **No height override** anywhere. I have no source, and the viewer would call my guess "Verificată".

## 4. Verdicts and faults (assumed, from the pictures)

### Arad: good
The boulevard, the Mureș bend, the town hall with its tower, the Palatul Cultural with its portico and the star of the fortress read well.

1. The fortress has walls only. It has no ditches and no earth ramparts, and forest covers the outer works.
2. Catedrala Sfânta Treime is a plain block with a grey roof and no domes. The Red Church has no tower. The theatre is a box.
3. `way/222802647`, next to the town hall, is a flat block of 28.8 m (EUBUCCO estimate). It competes with the model. The height can be too high.
4. The ground under the town hall still rises by 6 m across the outline (GEDTM30, measured). The flatten rule does not mark this group. I saw no high plinth in the pictures.
5. 42 % of the buildings are machine outlines. I looked at 60 of 267 irregular flat ones and at 30 of 94 on open ground, and left out 11 false ones by id. More false ones remain. Many outlines on open ground are half on a house and half on a street.
6. Many outlines of blocks are flat, plain slabs.

### Piatra-Neamț: good
Curtea Domnească is the best view of the two towns: the tower, the church and the square. The wooded Cozla slope frames the town.

1. The square of the court is one pale area. The ruins, the other houses of the court and the gate have no models.
2. 64 % of the roofs use the palette (measured). I left out 10 false machine outlines (roads, paths, cars); I looked at all 25 that the check selected. The photo is dark (gain 1.9).
3. The gondola has no cable and no cabins.
4. The home view is half forest. The centre sits at the lower edge of it.
5. Blocks of flats are plain boxes.

## 5. Checks

| Check | Result |
|---|---|
| Two builds, same bytes except `built` | pass, both (final releases, 0 solver timeouts; see below) |
| `pytest`, full | 1210 passed, 31 skipped, 1 failed (37 min, load about 15); the failed test and three related files then passed: 38 passed |
| `tsc` | pass |
| `pnpm test` | 276 passed |
| `pnpm e2e` | all pass: arad 225, piatra-neamt 233 |
| First view at most 3 MB; scene at most 12 MB | pass, both |

**A fault of determinism, not mine to fix:** one Arad roof (`way/34130465`) is near the 10 s limit of the roof solver. On a loaded machine one build had a timeout and drew another roof (tile `1_3` differed). Two builds without a timeout gave the same bytes. The limit is a constant in `roofs.py`; a `town.yaml` key does not exist.

## 6. Downloads (measured)

| Source | Requests | Bytes | Licence |
|---|---:|---:|---|
| MApN orthophoto, Arad | 4 | 42,338,158 | CC BY 4.0 |
| MApN orthophoto, Piatra-Neamț | 4 | 28,096,421 | CC BY 4.0 |
| GLO-30 tile `N46_00_E021` (new pin) | 1 | 42,926,722 | Copernicus, attribution |
| GEDTM30 windows (saved files) | range reads, not counted | 19,827 and 18,398 | CC BY 4.0 |
| Wikimedia Commons, Arad: 11 API calls, 8 pictures | 19 | about 2.7 MB | section 37.5; not in git |
| Wikimedia Commons, Piatra-Neamț: 6 API calls, 8 pictures | 14 | about 2.9 MB | section 37.5; not in git |

One Arad API call answered "too busy". OSM, EUBUCCO RO42 and RO21 and the GISint layer files were on disk. No request holds a name or an address.

## 7. Time of each phase (for the estimate of new scenes; 2026-12-25)

| Phase | Start | End |
|---|---|---|
| Reading, measuring the windows of both | about 20:05 | 20:13 |
| Arad: orthophoto, first builds, photos, two models, walls | 20:13 | 20:51 |
| Arad: release builds, thumbnail, e2e (beside the Piatra photos) | 20:51 | 21:06 |
| Piatra-Neamț: two models, first build, pictures | 21:06 | 21:13 |
| Piatra-Neamț: cameras, builds, e2e; both: determinism, tests | 21:13 | 21:40 |
| Fill review and final releases of both | 21:40 | 22:35 |

The times are the clock of the machine, to a few minutes. One build took 5 to 6 min (Arad) and 2.5 to 3.5 min (Piatra-Neamț) on a loaded Mac. The full `pytest` run took 37 min.

## 8. Found outside the brief: the ground photo of Buzău

`towns/buzau/town.yaml` has `aerial.ground_px_m: 0.625`. `aerial.ground_photo` rounds `px_m / 0.5` to a whole number, here 1. So `ortho.webp` shows only the north-west 1600 x 1600 m of the scene, stretched to 2000 m. I compared the release picture of brief 141 with the pinned source (`work/brief-145/pics/buzau-ortho-check.png`). The roofs, the trees and the green are not affected. Fix: remove the key, or use a multiple of 0.5, then build again. The engine should also refuse other values. I changed nothing there.

## 9. Not checked

- The second test run did not repeat the whole suite.
- A phone on real hardware, and the frame rate.
- Height accuracy against floor counts.
- Most fill outlines of Arad one by one.
- Roof outlines of OSM buildings over the photo.
- The rear sides of the four models against a photo.

## 10. Proposed lines (not added: the brief forbids it)

Backlog:

- [ ] Buzău: the ground photo is stretched (`ground_px_m: 0.625`); fix before or after the upload.
- [ ] `aerial.ground_photo`: stop when `ground_px_m` is not a multiple of 0.5.
- [ ] Waits for owner: remove `"draft": true` for Arad and Piatra-Neamț and upload.
- [ ] Arad: the fortress needs ditches and ramparts (a moat-aware profile).
- [ ] Arad: model Catedrala Sfânta Treime and the Red Church; height of `way/222802647`.
- [ ] Roof solver: make the 10 s timeout deterministic under load.

Activity log:

`### 2026-12-25 — Arad and Piatra-Neamț, two new scenes with four models (brief 145)` — Done: draft scenes of 2500 m and 2000 m, e2e passed. Hard: a roof solver timeout under load breaks the same-bytes check; machine outlines on a pool and on roads. Decided: Arad 2500 m for the fortress; plain walls in place of ramparts; no height overrides without a source.

## 11. Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-145/pics/`: `sheet-a1.png` to `sheet-a4.png` (Arad), `sheet-p1.png` to `sheet-p3.png` (Piatra-Neamț), `r-th.png`, `r-pc.png`, `r-pn.png` (models alone). `sheet-final.png` shows the final releases; the other sheets show builds before the last fill skips. `fill-*.png` in the work folder are the outline reviews.
