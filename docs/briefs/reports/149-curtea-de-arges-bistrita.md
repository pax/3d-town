# Report 149: Curtea de Argeș and Bistrița

Brief: `docs/briefs/149-curtea-de-arges-bistrita.md`. Date: 2026-12-25. Branch `brief-149`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- Both scenes build. Both are draft entries in `index.json`. Nothing is pushed or uploaded.
- **Curtea de Argeș:** 2000 m, 25 tiles of 400 m. The monastery and Curtea Domnească are in one scene. Models: the monastery church (four towers, two twisted) and Biserica Domnească.
- **Bistrița:** 1500 m, 9 tiles of 500 m. Models: the Evangelical church with its 75 m tower and Turnul Dogarilor.
- Verdict (my judgement): **both good.** The models are the best part. Bistrița is the better town: the old centre is dense and the church stands clear in Piața Centrală. Curtea de Argeș is good at the two churches and plain between them.
- The photo lies on the streets in all four corners of both scenes (checked with the OSM roads drawn on `ortho.webp`). `ground_px_m` is not set.
- Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-149/release/curtea-de-arges` (built from `9e811f4`) and `.../release/bistrita` (built from `57a0e82`).

## 1. Windows (measured before the builds)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-149/tools/measure.py`, `work/brief-149/res.json`.

| Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Buildings | Fill % | Default % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **curtea 2000** | 45.1494, 24.6756 | 1448 | 2.6 | 99.2 | 14.2 | 2132 | 32.1 | 0.5 |
| curtea 2000-e | 45.1494, 24.6775 | 1324 | 2.9 | 99.1 | 13.9 | 1914 | 30.8 | 0.6 |
| curtea 2000-w | 45.1494, 24.6735 | 1540 | 2.5 | 99.5 | 15.4 | 2305 | 33.2 | 0.3 |
| curtea 2500 | 45.1494, 24.6756 | 2104 | 1.9 | 99.5 | 17.5 | 3191 | 34.1 | 0.3 |
| **bistrita 1500** | 47.1322, 24.4975 | 1070 | 4.1 | 99.0 | 20.2 | 1642 | 34.7 | 0.6 |
| bistrita 1500-e | 47.1322, 24.4995 | 982 | 4.7 | 98.5 | 21.3 | 1543 | 36.2 | 0.9 |
| bistrita 2000 | 47.1322, 24.4975 | 1774 | 3.4 | 98.7 | 25.4 | 2903 | 38.8 | 0.8 |

- Switches in both: `eubucco_transfer` off (match over 90 %), `eubucco_fill` on (missing area over 10 %).
- The missing area is larger than `docs/data-sources.md` says for the 1 km windows (9 % and 14 %).
- A 2000 m window holds both sites of Curtea de Argeș (the churches are 1.65 km apart).

## 2. Build (measured)

| | curtea-de-arges | bistrita |
|---|---:|---:|
| Buildings | 2,125 | 1,627 |
| Fill buildings (share) / left out by id | 677 (32 %) / 7 | 557 (34 %) / 12 |
| `eubucco_estimate` / `osm_levels` / `osm_height` | 2074 / 38 / 0 | 1571 / 43 / 1 |
| `landmark_model` / default heights | 2 / 11 | 2 / 10 |
| Flat roofs | 113 | 89 |
| Roof colour: photo / neighbour / palette | 430 / 193 / 1500 | 983 / 221 / 421 |
| T1, GEDTM30 minus GLO-30 | -0.4 m | -1.8 m |
| T7, burial of at most 3 m (limit 98 %) | 100 % | 100 % |
| Plinth over 1 m / over 3 m | 159 / 1 (max 3.71 m) | 85 / 0 (max 2.00 m) |
| Photo shift applied E, N | +1.25, +0.75 m | +0.75, +1.00 m |
| First view (limit 3 MB, e2e) | 1.21 MB | 2.21 MB |
| Whole scene, gzip (limit 12 MB) | 7.19 MB | 4.34 MB |
| `thumb.webp` | 21,274 B | 29,092 B |

The whole-scene row is the sum of each file compressed alone, without the thumbnail.

## 3. Models

Numbers and labels: `docs/specs/landmarks-ten-places.md` section 38. Test: `pipeline/tests/test_landmarks_149.py`.

| Model | Height m | Triangles |
|---|---:|---:|
| Mănăstirea Curtea de Argeș | 29.8 | 4,904 |
| Biserica Domnească Sfântul Nicolae | 27.0 | 1,972 |
| Biserica Evanghelică, Bistrița | 75.0 | 2,754 |
| Turnul Dogarilor | 15.5 | 232 |

**The 75 m of the Bistrița tower:** OSM `height` gives 75, the same as the brief. I read no published source (the download list has none). The photo proportions agree within about ±10 % (assumed).

## 4. Choices that the brief did not give

1. **Curtea de Argeș is 2000 m**, centred between the two sites.
2. **No height override.** I have no source, and the viewer would call my guess "Verificată".
3. **Town wall in Bistrița:** only the OSM `city_wall` way beside Turnul Dogarilor (19 m), 7.0 m by 1.4 m, assumed.
4. **Fill review:** I looked at the machine outlines on squares, roads and parks, and at the flat ones over 250 m2. I left out 7 and 12 by id.
5. **`terrain.flatten: true`** and `forest: true` in both.

## 5. Verdicts and faults (assumed, from the pictures)

### Curtea de Argeș: good

The monastery church reads at once: four towers, two with spiral ribs, the porch and the park. Biserica Domnească reads well with its stripes and dark roofs.

1. **Palatul Episcopal** (`way/238199259`), 100 m east of the monastery, is a flat block of 22.7 m (EUBUCCO estimate). It has a pitched roof on the photo and is far lower in reality. It spoils the view from the east. A `roof_shape` override does not work here: `roofs.py` returns the flat rule before it reads `hip`. The Seminary (20.3 m, flat) is the same case.
2. 71 % of the roofs use the palette. The photo gives few trusted colours (cause not examined).
3. About a third of the buildings are machine outlines. Some rectangles stand half on a yard.
4. The blocks of the centre are plain boxes. The centre has no model.
5. Commit `8bb73b0` says "pitched roof on the Palatul Episcopal". The next commits removed that attempt, because it had no effect.
6. The models have no stone carving. The north side and the east end of both churches are assumed.

### Bistrița: good

The dense old centre with its red roofs and the church in its square is one of the better town views.

1. **Șirul Sugălete has no arcades.** The houses of Piața Centrală keep their generated form. This is the main thing that is missing.
2. The church colours come from photos of before the fire of 2008. I saw no photo of the restored state.
3. Turnul Dogarilor is small and needs the saved view. The wall beside it is a plain dark slab without the wooden gallery, and it is very short.
4. Piața Centrală is a blank pale area.
5. The ruins of walls that OSM maps as `barrier=wall` are not drawn.
6. The orthophoto layer is hazy. This is the source picture.

## 6. Checks

| Check | Result |
|---|---|
| Two builds, same bytes except `built` | pass, both (final releases, 0 solver timeouts) |
| `pytest`, full | 1211 passed, 31 skipped (25 min) |
| `tsc` | pass |
| `pnpm test` | 276 passed |
| `pnpm e2e` | ALL PASSED: curtea-de-arges 222, bistrita 224 |
| First view at most 3 MB; scene at most 12 MB | pass, both |

The e2e runs used links to the other releases in `viewer/public/towns/` of the worktree (`work/brief-149/links-made.txt`). The Curtea de Argeș run was before the Bistrița entry in `index.json`.

## 7. Downloads (measured)

| Source | Requests | Bytes | Licence |
|---|---:|---:|---|
| MApN orthophoto, Curtea de Argeș | 4 | 29,045,374 | CC BY 4.0 |
| MApN orthophoto, Bistrița | 1 | 15,297,084 | CC BY 4.0 |
| GLO-30 tile `N47_00_E024` (new pin) | 1 | 43,443,264 | Copernicus, attribution |
| GEDTM30 windows (saved files) | range reads, not counted | 16,083 and 8,706 | CC BY 4.0 |
| Wikimedia Commons, Curtea: 15 API calls, 5 pictures | 20 | about 1.9 MB | section 38.9; not in git |
| Wikimedia Commons, Bistrița: 8 API calls, 8 pictures | 16 | about 4.9 MB | section 38.9; not in git |

- Curtea de Argeș is at the limit of 20 requests. Two searches answered "too busy"; then I used category listings.
- Some `allcategories` answers were not saved, so their bytes are not counted.
- OSM, EUBUCCO RO31 and RO11 and the GISint layer files were on disk. No request holds a name or an address.

## 8. Time of each phase (for the estimate of new scenes; 2026-12-25, clock of the machine)

| Phase | Start | End |
|---|---|---|
| Reading, measuring the windows of both | about 22:25 | 22:34 |
| Curtea: orthophoto, layers, first build, photos | 22:34 | 22:40 |
| Curtea: two models | 22:38 | 22:42 |
| Curtea: pictures, fill review, alignment, views, commits | 22:42 | 22:56 |
| Curtea: release builds and e2e (beside the Bistrița work) | 22:56 | 23:07 |
| Bistrița: photos, two models | 22:52 | 22:59 |
| Bistrița: orthophoto, builds, fill review, views, commit | 22:59 | 23:09 |
| Bistrița: release builds and e2e | 23:09 | 23:18 |

One build took 1 to 3 minutes. One e2e run took about 8 minutes at a load of 12 to 20.

## 9. Not checked

- A phone on real hardware, and the frame rate.
- Height accuracy against floor counts.
- Most fill outlines one by one.
- Roof outlines of OSM buildings over the photo.
- The rear sides of the models against a photo.
- The close view of Turnul Dogarilor from the north-east (the gate face) in the scene.

## 10. Proposed lines (not added: the rules keep them with the overseer)

Backlog:

- [ ] Waits for owner: remove `"draft": true` for Curtea de Argeș and Bistrița and upload.
- [ ] Roof override: `roof_shape: hip` or `gable` has no effect on an outline that the flat rule takes (`roofs.py`, before `override gable`).
- [ ] Curtea de Argeș: height and roof of the Palatul Episcopal and the Seminary (needs a source).
- [ ] Bistrița: arcades of Șirul Sugălete (a model or a facade rule).

Activity log:

`### 2026-12-25 — Curtea de Argeș and Bistrița, two new scenes with four models (brief 149)` — Done: draft scenes of 2000 m and 1500 m, e2e passed. Hard: Commons search was busy (category listings work); a roof override cannot undo the flat rule. Decided: one 2000 m window for both sites of Curtea de Argeș; no height overrides without a source.

## 11. Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-149/pics/`: `s-c2.png` and `s-cv.png` (Curtea), `s-b1.png`, `s-b2.png` and `s-bv.png` (Bistrița), `r-m.png`, `r-d.png`, `r-b.png`, `r-t.png` (models alone), `align-c.png`, `align-b.png` (photo corners with roads). `s-c1.png` shows the first Curtea build.
