# Report 141: Buzău

Brief: `docs/briefs/141-buzau.md`. Date: 2026-12-25. Branch `brief-141`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## 1. Windows (measured before the build)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-141/tools/measure.py`, `work/brief-141/res.json`.
OSM and EUBUCCO RO22 are the pinned files. All rows are region RO22.

| Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Buildings | Fill % | Default % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1500 | 45.15367, 26.82037 | 2936 | 14.1 | 85.2 | 11.7 | 3335 | 11.3 | 5.6 |
| 1500-s | 45.15150, 26.82000 | 3338 | 12.2 | 88.3 | 10.5 | 3685 | 8.8 | 4.4 |
| 2000 | 45.15367, 26.82037 | 5083 | 12.0 | 87.2 | 14.9 | 5936 | 14.0 | 5.1 |
| 2000-s | 45.15000, 26.81800 | 5404 | 12.3 | 89.1 | 13.1 | 6065 | 10.5 | 4.6 |
| 2000-w | 45.15050, 26.81500 | 5032 | 12.9 | 87.0 | 11.8 | 5704 | 11.3 | 5.5 |
| **2000-b** | 45.15000, 26.81720 | 5301 | 12.0 | 88.4 | 12.0 | 5955 | 10.5 | 4.9 |

- **Choice: 2000-b.** It holds Piața Dacia with the Palatul Comunal, the cathedral and the palace of the bishopric, the railway station, the theatre and the county museum.
- Crâng park (centre about 45.146, 26.798) does not fit in a 2000 m window that holds the station.
- Switches: `eubucco_transfer` on (match under 90 %), `eubucco_fill` on (missing area over 10 %).
- The 1500 m windows hold the Palatul Comunal and the cathedral too. They are the fallback if the 2000 m scene exceeds 12 MB.

## 2. Summary

- The scene `buzau` builds: 2000 m, 5 x 5 tiles of 400 m, 5933 buildings. It is a draft entry in `index.json`.
- Two landmarks: the Palatul Comunal and the old church of the bishopric (spec `landmarks-ten-places.md` section 36).
- Verdict (my judgement): **good.** The square with the palace is the best part. The bishopric is weak because of too high neighbours.
- Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-141/release/buzau`, built from commit `1114f98`.

## 3. Build (measured)

| | buzau |
|---|---:|
| Buildings | 5933 |
| Fill outlines added / left out by id / share of buildings | 628 / 20 / about 10 % |
| `eubucco_estimate` / `eubucco_area` | 4738 / 255 |
| `osm_levels` / `osm_height` / `landmark_model` | 641 / 7 / 2 |
| Default heights | 290 (4.9 %) |
| Roofs flat / pitched and other | 548 / 5385 |
| Roof solver calls / errors (fallback 1 / 2) | 5337 / 4 (3 / 1) |
| Roof colour: photo / neighbour / palette | 1527 / 1860 / 2544 |
| Photo shift applied E, N | +0.25, -4.00 m (2 of 3 fits trusted) |
| T1, GEDTM30 minus GLO-30 | -1.8 m |
| T7, burial of at most 3 m | 100 % |
| Plinth over 1 m / over 3 m | 75 / 1 (max 4.49 m) |
| First view (limit 3 MB) | 2.71 MB |
| Whole scene, gzip (limit 12 MB) | 10.91 MB, of which `ortho.webp` 2.47 MB |
| `thumb.webp` | 15,388 B |

## 4. Choices that the brief did not give

1. **`ground_px_m: 0.625`** (3200 px). With the default 0.5 m the whole scene was 12.21 MB, over the limit.
2. **The second landmark is the old church** (`way/181341820`). The new cathedral has photos from one side only.
3. **20 fill outlines left out** (`town.yaml`). Twelve of them lay over many low houses and drew as flat slabs, 11 to 19 m high.
4. **No height override** for the bishopric wings. I have no source, and the viewer would call my guess "Verificată".
5. `forest: false`: wood covers 0.01 % of the window.
6. The home camera uses bearing 30, because `e2e.mjs` needs it with a `target`.

## 5. Faults, ranked (assumed, from the pictures)

1. **Bishopric:** EUBUCCO gives the low monastery wings 15 to 19 m. They hide the old church from most sides. One photo shows 2 storeys.
2. **New cathedral:** generic blocks with small drums. It has no facade and no towers like the real ones.
3. **Fill heights are too high** where a fill outline is a house or a small group: flat blocks of 10 to 17 m remain.
4. **Roof colour:** 43 % of the roofs use the palette.
5. **Palace:** windows are painted shapes, the loggias have no depth, the ornament and the inscription are absent. The rear and the court are assumed.
6. Under the palace the terrain rises by 3.24 m (GEDTM30, a false rise in a flat town). The floor is at 2.9 m. Brief 140 works on this.
7. Piața Dacia is a blank pale area. The fountains and the statues are absent.
8. Crâng park is outside the scene. The theatre is at the west edge.
9. Viewer: the search for "Piața Dacia 2" lists "Piața Dacia Bl.2" first.

## 6. Checks

| Check | Result |
|---|---|
| Two builds, same bytes except `built` | pass |
| First view at most 3 MB; scene at most 12 MB | pass |
| `pytest`, full, at commit `8c9e1f7` | 1176 passed, 31 skipped |
| `pytest` of 4 files after the fill skip | 32 passed |
| `pnpm e2e`, `TOWN=buzau FID=4994` | 225 PASS, **2 FAIL** (below) |
| `pnpm test` | not run (no viewer change) |

The two failures:
- `country map: each place has one pin`: it names `bucegi-sud` (no release link here) and `yogyakarta` (the check excludes it). Cause: the local links (assumed).
- `search: Enter selects a building with that address`: fault 9. It is viewer behaviour with this data.

Without `FID`, 5 more checks fail. `chooseBuilding` takes a building near `home_camera.target`, but the round-trip check starts at `c=0,0`. So the building is off screen. This is a test defect for a target far from the centre.
For the e2e run, `viewer/public/towns/brasov` was a link to `fixture-tiled` and the other releases were links to those of the main checkout. I removed these links.

## 7. Downloads

| Source | Requests | Bytes | Licence |
|---|---:|---:|---|
| MApN orthophoto, 4 pieces | 4 | 33,897,740 | CC BY 4.0 |
| GLO-30 tile `N45_00_E026` (new pin) | 1 | 43,584,684 | Copernicus, attribution |
| GEDTM30 window (saved file) | range reads, not counted | 11,650 | CC BY 4.0 |
| Wikimedia Commons: 8 API calls, 11 thumbnails | 19 | 3,220,852 | section 36.3; not in git |

Two of the API calls were searches that answered "too busy". EUBUCCO RO22, OSM and the GISint layer files were on disk. No request holds a name or an address.

## 8. Not checked

- A phone on real hardware, and the frame rate.
- Height accuracy against floor counts.
- Fill outlines one by one: I looked at those on open ground (6) and the flat ones over 250 m2 (26), out of 628.
- Roof outlines of OSM buildings over the photo, except near the palace, the square and the bishopric.
- The palace from the north.

## 9. Proposed lines (not added: the brief forbids it)

Backlog:

- [ ] Waits for owner: remove `"draft": true` for Buzău and upload.
- [ ] Buzău: heights of the monastery wings of the bishopric (needs a source).
- [ ] Buzău: model the new cathedral (needs photos from a second side).
- [ ] `e2e.mjs`: the round-trip check starts at `c=0,0`; start it at the chosen building when `home_camera.target` is far.
- [ ] Search: rank an exact house number before "Bl.2".
- [ ] Fill: a flat irregular outline over many houses draws as a high slab; consider a rule in the engine.

Activity log:

`### 2026-12-25 — Buzău, a new scene with two landmarks (brief 141)` — Done: draft scene of 2000 m with 5933 buildings, the Palatul Comunal and the old bishopric church. Hard: blob fill outlines as tall slabs; the scene was 12.21 MB with the default photo pixel. Decided: `ground_px_m` 0.625 (10.91 MB; a 1500 m window would lose the station); the old church in place of the new cathedral (two sides of photos).
