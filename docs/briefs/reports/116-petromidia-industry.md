# Brief 116: Petromidia reads as a refinery (report)

Date: 2026-12-23. Branch: `brief-116`. Local work only: no push, no upload.

## Summary

- 117 round tanks are white or light grey cylinders. No tank has a red cone.
- 24 basins are low rims, with water where the list says so.
- 245 objects come from a reviewed photo list. They have 7 chimneys, 5 flare towers, 1 cooling tower, 22 spheres and 210 vessels.
- Roof colour comes from the MApN photo: 12 requests, 159 MB.
- All heights of the listed objects are **assumed**. No object of known height was in the photo.
- First view 0.90 MB gzip (budget 3 MB). Whole release 6.61 MB gzip (budget 12 MB).
- `pytest` and `pnpm test` pass. `pnpm e2e` has 10 failures, all from tiles that are not loaded.

## 1. Counts

| Item | Count |
|---|---:|
| Buildings (before: 1977) | 1899 |
| Tanks (116 storage tanks, 1 silo) | 117 |
| Basins | 24 |
| Chimneys | 7 (130, 115, 80, 65, 30, 9, 9 m) |
| Flare towers | 5 (85, 85, 85, 50, 32 m) |
| Cooling tower | 1 (32 m, 36 m wide) |
| Spheres (13 tan, 9 white) | 22 |
| Vessels and small tanks (167 upright, 43 horizontal) | 210 |
| Buildings with a photo roof colour (193 trusted, 78 from a neighbour) | 271 |

- Heights of the buildings: 1782 EUBUCCO estimate, 85 default, 32 OSM levels.
- Of the 138 tank ways, 116 stay tanks. The other 22, and the two `chimney` ways, are basins (`towns/petromidia/overrides/basins.yaml`, with a reason for each).
- The 2 basins without water are empty rings. They are probably foundations of removed tanks.
- 73 EUBUCCO fill outlines are skipped: 24 on water, 49 that double a sphere, a vessel or a small tank.

**Left out**

- 6 of 12 OSM chimney nodes: the photo shows no stack there.
- 18 of 250 OSM tank and gasometer nodes: 14 I cannot identify, 3 lie in a chimney shadow, 1 is under earth.
- A long white vessel near (2575, 305) and green horizontal vessels near (-225, -510). They have no OSM node.

## 2. Measured and assumed

**Read from the photo or OSM:** positions, the kind of each object, colours, and the red and white bands of 4 flare towers.
The largest chimney (-27, -402) is not in OSM. The 4 flare towers of the flare field are not tagged as flares: OSM has their triangular bases as buildings.

**Assumed:**

- All heights of listed objects. The shadow ratio (1.1 m of shadow for 1 m of height) is an assumption, not a calibration.
- The heights of the flare towers at (1067, -488) and (1013, -573). They copy the tower at (1117, -401), which I measured.
- Diameters, lengths and bearings. I read them by eye.
- The flare tower model: one stack with three legs, not a lattice.

A known height (for example of the 130 m chimney) would calibrate all shadow heights.

## 3. Bytes

| Item | Value |
|---|---|
| First view, built viewer (`first-view.mjs`, `PROD=1`) | 0.90 MB gzip (brief 115: 0.85) |
| Whole release | 19.80 MB, 6.61 MB `gzip -9` (brief 115: 6.49) |
| Tiles | 17.23 MB, 5.78 MB gzip |
| Overview | 1.12 MB, 0.36 MB gzip |
| Photo download | 12 requests, 158,978,989 bytes |

## 4. Checks

| Check | Result |
|---|---|
| `uv run pytest -q` | 880 passed, 31 skipped. It ran before the 5 flare records changed; no code changed after it. |
| `tests/test_industry.py` (after all changes) | 37 passed |
| `pnpm test` | 210 passed |
| `TOWN=petromidia pnpm e2e` | 162 passed, 10 failed |
| Two builds | Same bytes, except the `built` line |
| `fixture-py` writer, engine of `ba92de2` against this engine | Same bytes |
| `fagaras-combinat`, same comparison | Same bytes, except `built` and the commit line |
| Pictures | 15 views, before and after, looked at |

**The 10 e2e failures.** The script picks a building and does not load its tile.

- 4 card checks (also in brief 115): with the tile loaded, the card shows the interval text, the pitch and the plinth. The low plinth is not shown.
- 6 aerial checks: the picked building (id 1313) has no OSM id. With the tile loaded, it has the photo colour. With `x=roof` it has the palette colour.
- I did not test the switch clicks, the source overlay or the reload with the tile loaded.
- I did not change the script. A fix is one `tilesIdle` wait on a view of the building.
- The landing check needed a temporary link to a `brasov` release. I removed it.

Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-116/pics/` (`cmp-*.png` side by side). `cmp-skyline.png` and `cmp-skyline2.png` look from the Mamaia side.
Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-116/release/petromidia`.

## 5. Not checked

- The heights against any published value.
- A real phone, frame rate and memory.
- The south breakwater, process columns and pipe racks (not in the brief).
- Each of the 232 sphere and vessel records a second time.
- A full sweep for tall objects at high zoom. I found the flare field late, in an overview sweep. A small stack can still be missing.

**Limits of the picture.** Large tanks are white, also where the photo shows rust (the brief). Some EUBUCCO fill blobs at the process units stay irregular.

## 6. Proposed contract text (merged as v2.54)

> **Industry (opt-in).** `town.yaml` key `industry: {tanks: true}` changes a round outline tagged `man_made=storage_tank`, `silo` or `gasometer`: white or light grey, flat roof from 40 m width, else a low cone. The building keeps its id, record and height source.
> A tiled town can have `overrides/industry.yaml` and `overrides/basins.yaml`.
> An industry record has `kind` (`chimney`, `flare`, `cooling_tower`, `sphere`, `vessel`), `at`, `height_m`, `diameter_m`, `colour`, `source`, and optional `bands`, `bearing`, `length_m`, `osm`, `assumed`.
> The object is in the `piers` layer of the tile of its base point. It has no `_FEATURE_ID` and no `buildings.json` record. An object over 30 m is also in an `ovw_` layer.
> A way or relation id in `osm` removes that building. A basin record removes its building and draws a rim, with water when `water` is true. An unknown id stops the build.
> `eubucco_fill_skip.ids` can name the fill outlines that an object replaces.

## 7. Backlog and log lines

Backlog:

- `- [x] Petromidia industry (brief 116): tanks, basins, chimneys, flare field, cooling tower, spheres, roof colour. Report 116.`
- `- [ ] Waits for owner: one known height at Petromidia (for example the 130 m chimney), to calibrate the shadow heights.`
- `- [ ] e2e: the card and aerial checks fail when the picked building is in a tile that is not loaded (petromidia, 10 checks).`

Log:

`### 2026-12-23 — Petromidia reads as a refinery (brief 116). Done: 117 tanks, 24 basins, 245 listed objects, roof colour; first view 0.90 MB, 6.61 MB total. Hard: the flare field is not tagged in OSM; no known height for the shadows. Decided: tanks white (the brief), heights marked assumed, objects without feature id.`
