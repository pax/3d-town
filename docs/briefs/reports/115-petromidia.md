# Brief 115: Petromidia scene (report)

Date: 2026-12-23. Branch: `brief-115`. Local work only: no push, no upload. No engine or contract change.

## Summary

- Scene `petromidia` builds with the engine as it is: 7 x 5 km, 35 tiles, 1977 buildings, draft in `index.json`.
- First view 0.85 MB gzip (budget 3 MB). Whole release 6.49 MB gzip (budget 12 MB).
- The seam with `mamaia` is good: terrain differs by at most 8 mm, no building is drawn twice.
- The south breakwater of Midia lies south of the edge. East of x 792,500 it is in no scene.
- Verdict: keep it as a draft. Do not publish it yet: about 19 open wastewater basins are drawn as 12 m drums.
- No roof colour: the photo window of the full box passes the 100 MB limit.

## 1. Extent

All coordinates are EPSG:3844. All numbers are measured from the pinned OSM extract.
The south edge is y 320,800. The west and east edges lie on the `mamaia` lattice.

| Box | x | y | Tiles | Refinery area inside | Harbour area inside, north of the edge | North Năvodari strip inside | OSM outlines |
|---|---|---|---:|---:|---:|---:|---:|
| A | 788,500 to 793,500 | to 325,800 | 25 | 98.6 % | 80.9 % | 0 % | 744 |
| B | 788,500 to 795,500 | to 325,800 | 35 | 100 % | 100 % | 0 % | 918 |
| **C (chosen)** | 787,500 to 794,500 | to 325,800 | 35 | 100 % | 100 % | 49 % | 1161 |

- A depth of 3 km (to y 323,800) cuts the top of the refinery and of the tank terminal. The depth is 5 km.
- B and C have the same size. C has the same west edge as `mamaia`, and it holds half of the Năvodari strip north of the edge.
- C has a small margin in the east: the harbour ends at x 794,485 north of the edge.
- **What C cuts:**
  - The south breakwater and the outer mole, all south of y 320,800. The mole tip is at x 794,832, y 320,200.
  - Năvodari west of x 787,500.
  - The coast north-east of the harbour (east of x 794,500, from y 322,850).
  - Corbu.
- "The full harbour" is not possible with the south edge of the brief. `mamaia` draws the south mole only to x 792,500.
- Năvodari town lies mostly south of y 320,800. It is in `mamaia`, not in this scene.

## 2. Stock (measured, box C)

### Buildings

| Item | Value |
|---|---:|
| OSM building outlines | 1163 |
| with a `height` tag | 0 |
| with a `building:levels` tag | 32 |
| `building=industrial` | 437 |
| EUBUCCO rows inside | 1459 |
| Untagged outlines with a one-to-one match | 92.3 % |
| EUBUCCO area with no OSM building | 24.3 % |
| Fill outlines: under 60, 60 to 150, 150 to 400, over 400 m2 | 408, 252, 117, 61 |

The rules of report 112 give: transfer off (match 90 % or more), fill on (missing over 10 %).
The build drops 24 fill outlines on water (`eubucco_fill_skip: {on_water: true}`).
It draws 1977 buildings: 1858 EUBUCCO estimate, 87 default, 32 OSM levels.

`eubucco_fill_roofs: pitched` is **off**. I built both variants.
The houses of Năvodari look about the same, because most houses are OSM outlines.
The refinery gets false red gable roofs on small industrial boxes. 356 of the 814 fill outlines that stay are inside the refinery (approximate: counted before the water skip).

### `man_made` objects

No object has a `height` or a `diameter` tag (measured).

| Value | Nodes | Ways | `content` | What the engine draws | Height used |
|---|---:|---:|---|---|---|
| `storage_tank` | 189 | 138 (all `building=yes`) | 10 nodes (`gas`) | ways: prism, flat roof or red cone. Nodes: nothing | EUBUCCO 137, default 1; median 12.0 m |
| `gasometer` | 61 | 0 | none | nothing | - |
| `chimney` | 12 | 3 | none | nodes: nothing. Ways: tower with a pointed roof | default 15 m |
| `flare` | 1 | 0 | none | nothing | - |
| `tower` | 0 | 6 (`building=yes`) | none | pointed tower; the cooling tower is a flat drum | EUBUCCO, 5 to 10 m |
| `silo` | 0 | 1 | none | prism | EUBUCCO, 11.1 m |
| `lighthouse` | 0 | 1 | none | building (9,365 m2 outline) | EUBUCCO, 8.3 m |
| `mast` | 3 | 0 | none | nothing | - |
| `pipeline` | 0 | 6 (4.2 km) | `substance=gas` on 2 | nothing | - |
| `wastewater_plant` | 0 | 6 | none | nothing | - |
| `tailings_pond` | 0 | 1 | none | nothing (assumed from the code; not looked at) | - |
| `works` | 0 | 0 | - | - | - |

- Tank way diameters (from the outline): 7 under 10 m, 50 from 10 to 20 m, 52 from 20 to 40 m, 29 of 40 m or more. Maximum 64 m.
- The gasometer nodes are LPG spheres and horizontal pressure vessels (seen on the photo).
- The 12 power tower nodes are not drawn (assumed from the code).

### Named process units

Oxygen station, Distribuție, Gas station, Polietilenă de Joasă Presiune, Polietilenă de Înaltă Presiune, Polipropilenă, E.I., G1, G3, Recuperare Gaze Faclă, Master, TMUCB, TIAB, IPA, GPL, CAPEX (HPP MHC), Sc. Rep. Atm., MTBE, FG, Aromate, DGRS, Cocsare, RGF, HPR/HPM/HB RC/FG/DA-DAV, Gaze lichefiate, Etilare, Epurare locală, Gara CFU, SRA1, SRA3, DCS, P.S.I., Mechanical Shop, Dispensar, Remiza CFU, Expediție.
Also: Terminal Petromidia and the settling pond "Iaz decantor Petromidia 3".
The units are land-use areas. The engine does not show their names.

## 3. Bare build

- Config: `towns/petromidia/town.yaml`. Terrain GLO-30, 20 m. Layers as `mamaia`. No `related`.
- Sea: 3.82 km2, 11 % of the box. Sea level 0.0 m absolute.
- Test T1 (GEDTM30 against GLO-30) did not run: no GEDTM30 window is pinned.
- Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-115/release/petromidia`. Build time about 40 s (measured).
- Two builds give the same bytes, except the `built` line.

## 4. Seam with `mamaia` at y 320,800 (measured)

Shared edge: x 787,500 to 792,500. Source: the tile meshes of both releases.

| Item | Result |
|---|---|
| Terrain, 251 nodes | difference at most 8 mm, mean 4 mm |
| Water on the edge | 2,969 m in both; level 0.0 m absolute in both |
| Roads on the edge | 151 m (`mamaia`) and 154 m (`petromidia`); 19 m differ (sampled 0.3 m inside each scene) |
| Rails on the edge | 6 m and 7 m |
| Buildings with the same id in both scenes | 0 |
| OSM building ways across the edge | 12; each is in exactly one scene, cut at the edge; 292 m2 cut in total |
| EUBUCCO-only outlines across the edge | 5; 4 are in one scene, 1 is in neither (cause not checked) |

- The two edges do not meet exactly: `mamaia` ends at y 320,799.96, `petromidia` starts at 320,800.02. The cause is the centre in degrees with 6 decimals. The gap is 6 cm.
- Visible differences at the edge: `mamaia` has roof colour from the photo and 152 trees; `petromidia` has none.
- `mamaia` draws the rails wider and softer. I assume an older build of that release.

## 5. Pictures

Folder: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-115/pics/`. I looked at each picture.

| File | What is wrong |
|---|---|
| `home.png` | The refinery reads as scattered small boxes on one flat colour. No skyline. |
| `refinery.png` | Small tanks have red cone roofs, like village towers. No process units, no pipe racks, no chimneys. Irregular blobs stand where process structures are (fill outlines). |
| `tanks.png`, `basins.png` | The 21 drums in rows are wastewater basins (about 19 on the photo). The 8 large tanks are correct. |
| `process.png` | The cooling tower is a 10 m drum. The large chimney is absent. |
| `spheres.png` | The area of the LPG spheres is empty ground. |
| `harbour.png` | Flat moles and an empty basin. No cranes, no ships, no rock slopes. |
| `navodari.png`, `houses.png` | Good. A lake shore with houses and streets. |
| `seam-petro.png`, `seam-joined.png` | Roads continue. Roof colour and rail style change at the edge. |
| `cmp-fill-roofs.png` | Flat fill roofs (left) against pitched (right). |

Photo crops with OSM outlines (reference only, not in the release): `photo-overview.png`, `photo-process.png`, `photo-tanks.png`, `photo-pressure.png`, `photo-terminal.png`, `photo-chimney-ways.png`, `photo-towers.png`, `photo-chimney-big.png`, `photo-cooling.png`.

Two more facts from the photo (assumed from one view each):

- The two chimney ways at the terminal look like square open basins. The engine draws two pointed 15 m towers there.
- The largest chimney has a shadow of about 140 m. Its base has no OSM node; the nearest nodes are some tens of metres away.

## 6. Verdict

**The bare scene is good enough for the owner to look at. It is not good enough to publish.**
Good: the site layout, the road and rail yard, the large tanks, the coast and the lakes, and the join with `mamaia`.
Bad: the things that make a refinery (chimneys, columns, pipe racks, spheres) are absent, and the basins are wrong.

### Engine work, ranked by effect and cost (nothing built)

| Rank | Work | Objects | Data that exist | What stays assumed | Cost | Effect |
|---|---|---:|---|---|---|---|
| 1 | Round tanks: own class, white or grey, flat or low dome, no red cone; a reviewed list that removes the open basins | 138 ways (about 21 basins) | outline and diameter; EUBUCCO height | height quality, roof form; no OSM tag marks a basin | low | high |
| 2 | Chimneys, flare stack and cooling tower, from a reviewed list like `cranes.yaml` | about 15 OSM points, 1 flare, 1 cooling tower | positions; cooling tower outline | all heights and diameters (photo shadows) | low to medium | high (skyline) |
| 3 | Spheres and horizontal vessels from the point tags | 61 `gasometer`, 189 tank nodes | positions only | kind, size and height | low to medium | medium to high |
| 4 | Process columns, from a reviewed list off the photo | tens to hundreds | none in OSM | position, size, height | high | high |
| 5 | Pipe racks, lines drawn off the photo | some km | 6 gas pipelines, which are not the racks | path, height, width | medium to high | medium (close views) |

Also: roof colour needs no engine work. It needs a yes for the download (section 7).

## 7. Downloads

| Source | Requests | Size |
|---|---:|---:|
| GLO-30 (tile already pinned) | 0 | 0 MB |
| MApN, through `aerial-fetch`, window `petromidia-ref` (refinery core 4.3 x 3.1 km) | 6 | 69.3 MB |
| Total (limit 60 requests, 100 MB) | 6 | 69.3 MB |

- The reference window is pinned in `SOURCES.json` under `petromidia-ref`. I removed its lines from `pipeline/sources.lock.json`, because no build uses it.
- Roof colour for the full box needs a new window: 12 requests, about 130 to 190 MB (estimate from 3.7 MB/km2 of `mamaia-v2` and 5.2 MB/km2 of the reference).

## 8. Checks

- `TOWN=petromidia PORT=5231 pnpm e2e`: **157 pass, 4 fail** (not a clean pass). A temporary link to the `brasov` release was necessary for the landing check.
- The 4 fails are the card checks (interval, roof pitch, plinth, low plinth). The script calls `select()` on a building whose tile is not loaded. I opened the same buildings with `s=` and the tile loaded: the cards show the expected text. This is a test assumption.
- With `home_camera.bearing: 345` one more check failed (360 is not 0 for the script). I set the bearing to 340.
- `pnpm test`: 204 passed.

## 9. Not checked

- Phone view, other bearings, the information cards of the layers.
- Tank heights against a second source.
- The EUBUCCO outline that is in neither scene.
- The counts from the photo (basins, spheres) have one reader.
- No `pytest` run: no pipeline code changed.
- Pictures other than `home.png` were taken before the change of the home bearing. The scene content is the same.

## 10. Proposed backlog and log lines

Backlog:

- `- [ ] Petromidia (brief 115): draft scene built. Waits for owner: (a) a photo download of about 130 to 190 MB for roof colour, (b) engine work for tanks and basins, then chimneys and flare. Ranked list: report 115 section 6.`
- `- [ ] Midia south breakwater: x 792,500 to 794,832, south of y 320,800, is in no scene. Decide with the neighbour-scenes work.`
- `- [ ] e2e on area scenes: the card checks call select() on a building whose tile is not loaded, and the town-switch check expects c=0,0 for a scene with a home target.`

Log:

`### 2026-12-23 — Petromidia explored (brief 115). Done: draft scene petromidia, 7 x 5 km, 1977 buildings, first view 0.85 MB, 6.49 MB total; seam with mamaia: terrain within 8 mm, no building twice. Hard: OSM tags about 19 open basins as storage tanks with building=yes. Decided: box x 787,500 to 794,500 (same west edge as mamaia); transfer off, fill on, fill roofs flat (pitched puts red gables on industrial boxes); no roof colour (over the download limit).`
