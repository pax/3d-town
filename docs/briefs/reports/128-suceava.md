# Report 128, part B: Suceava, town scene

Brief: `docs/briefs/128-suceava.md`, part B. Date: 2026-12-24. Branch `brief-128`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- The scene builds: 2000 m, 5 x 5 tiles of 400 m, 3400 buildings. It is a draft entry.
- The fortress is a mesh of 6,909 triangles (limit 8,000). It replaces 13 OSM outlines and 1 EUBUCCO fill outline.
- The town terrain has no moat. The mesh brings its own courtyard, moat and slope, and lowers the terrain under them.
- The orthophoto ground layer is in (`ortho.webp`, 2.85 MB). It is off at opening.
- Weak point: the ground of the mesh is flat green. On the photo it shows as a patch round the fortress.

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-128/release/suceava`.

## 1. Windows (measured)

| Window | Centre (lat, lon) | OSM outlines | Tagged | Match, untagged | EUBUCCO area not in OSM | Buildings | Default | Cathedral | Zamca |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| 1500 | 47.6450, 26.2633 | 1559 | 85.2 % | 28.1 % | 15.5 % | 1894 | 5.4 % | no | no |
| 2000 (chosen) | 47.6450, 26.2605 | 2732 | 85.2 % | 40.1 % | 18.4 % | 3434 | 4.0 % | yes | no |
| 2500 | 47.6462, 26.2578 | 3446 | 84.6 % | 45.9 % | 20.9 % | 4527 | 3.7 % | yes | yes |

All three windows hold Mirăuți, Hanul Domnesc, Sf. Gheorghe (Sf. Ioan cel Nou) and the fortress.
2000 m adds the cathedral (Piața Mărășești) and 180 m of ground east of the fortress. 2500 m adds Zamca, and a third more buildings (assumed: not worth it).

## 2. Build (measured)

| Item | Value |
|---|---:|
| Buildings | 3400 |
| `osm_height` / `osm_levels` / `eubucco_estimate` / `eubucco_area` / default / model | 2290 / 41 / 838 / 106 / 124 / 1 |
| T7, burial over 3 m | 0 of 3399 (3.00 m max) |
| Roof solver errors / crashes | 1 / 0 |
| First view, without the photo (limit 3 MB) | 2.75 MB |
| `ortho.webp`, 4000 x 4000 px (loads only with the layer) | 2,850,818 bytes |

Ortho shift: east +0.34, north +0.59 m, 3 fits trusted. Grade `neutral`, gain 1.58 / 1.49 / 1.60.

## 3. The fortress in the town

- Source: `experiments/cetatea-suceava/town.py`, which uses `build.py` of part A. It writes `towns/suceava/overrides/`.
- Longer wall pieces (4 m) and no courtyard paths, moat stones or counterscarp buttresses. Loopholes stay.
- 6,909 triangles (1,450 ground); 4,175 in the overview. No tree stands in the site (22,622 m2).
- The walls stand on the ground of the mesh. The terrain stays under it (relief). The outer edge goes 0.6 m under the terrain. I saw no floating part.
- Without the mesh ground there is no moat: GEDTM30 (30 m) gives a smooth hill (assumed from the grid; not built that way).

## 4. Choices

1. Branch `brief-128` merges `monument-cetatea-suceava` (not changed), for `build.py`.
2. 21 fill outlines are out (`eubucco_fill_skip`): paving, trees, parked cars, graves, sport grounds. I checked the 42 outlines on open ground, not the other 650.
3. The thumbnail shows the fortress, not the centre. Five views: fortress, Piața 22 Decembrie, Sf. Ioan cel Nou, Mirăuți, cathedral.
4. No `overture-places`: GISint has no file for this town. `forest: true` (wood 5.4 %).

## 5. Faults, ranked

1. On the photo layer, the mesh ground is a flat green collar with a sharp edge.
2. The moat ends in a vertical step in the south-west (a dark notch). The north and west faces are guesses (part A).
3. The churches are plain extrusions. The cathedral has one flat brown roof and round towers. Mirăuți has no tower.
4. The photo is dark and blue-green, also after the grade.
5. 89 fill outlines are irregular and get flat roofs. Some outlines in dark tree cover can be false.
6. The centre blocks have flat grey roofs.

## 6. Five landmarks for later models (not modelled)

| Priority | OSM | Building | Free photos on Wikimedia Commons |
|---:|---|---|---|
| 1 | `way/31591973` | Biserica Sf. Gheorghe, Mănăstirea Sf. Ioan cel Nou | at least 1 near the point (CC0); name search not run |
| 2 | `way/31606688` | Biserica Sf. Gheorghe Mirăuți | 50+ search hits (CC BY 3.0, public domain) |
| 3 | `way/31592710` | Hanul Domnesc | 31 search hits (public domain, CC0, CC BY) |
| 4 | `way/544832442` | Palatul Administrativ | 50+ search hits (public domain, CC0, CC BY) |
| 5 | `way/687446995` | Biserica Sf. Dumitru and its tower | not checked (Commons search was busy) |

I did not look at the pictures. Search hits can include other subjects. Check this before a model.

## 7. Downloads (measured)

| Source | Requests | Bytes |
|---|---:|---:|
| Copernicus GLO-30 tile N47_E026 | 1 | 42,793,170 |
| MApN orthophoto | 4 | 27,957,495 |
| GEDTM30 window (saved file) | range requests, not counted | 17,262 |
| Wikimedia Commons API (metadata only) | about 20 | under 0.1 MB |

Total: about 71 MB. EUBUCCO RO21 and the OSM file were pinned before.

## 8. Checks

See the final report of the session for `pytest`. Two builds: the same bytes, except the `built` line. `TOWN=suceava pnpm e2e`: passed. `pnpm test`: 229 passed.

## 9. Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-128/pics/`: `home`, `far`, `centre`, `square`, `fort`, `fort-top`, `fort-east`, `fort-west`, `fort-south`, `fort-close`, `cathedral`, `mirauti`, `sf-ioan`, `hanul`, `lut`, `heights`, `overlay`, `ortho-centre`, `ortho-fort`, `ortho-fort-far`, `390-home`, `390-fort`, `thumb.webp`.

## 10. Not checked

A real phone and frame rate. Height accuracy. Layer pins one by one. A street-level view. The GEDTM30 request count.

## 11. Proposed lines (not added)

Backlog:

- [ ] Suceava: the mesh ground hides the photo round the fortress. Option: the viewer drapes the photo on a mesh ground part.
- [ ] Suceava models: Mănăstirea Sf. Ioan cel Nou, Mirăuți, Hanul Domnesc, Palatul Administrativ, Sf. Dumitru.
- [ ] Waits for owner: remove `"draft": true` for Suceava and upload.

Activity log:

`### 2026-12-24 — Suceava, town scene with the fortress (brief 128 B)` — Done: 2000 m draft scene, 3400 buildings, fortress mesh 6,909 triangles, photo layer. Hard: the 10 m terrain has no moat. Decided: 2000 m (holds the cathedral); the mesh brings its ground (cost: a green patch on the photo).
