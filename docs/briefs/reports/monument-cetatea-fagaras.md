# Monument: Cetatea Făgăraș (branch `monument-cetatea-fagaras`)

## Summary

The model is on the page of the special projects (`experiments/scene/site/`, `#cetatea-fagaras`, six views).
It has the castle (four wings, courtyard, loggia), five towers with the corner turret, the gate tower and both gate-side wings, the outer walls, four bastions, the inner walls, the moat, two wooden bridges, footpaths, houses and trees.
It is not merged, not pushed and not uploaded. The town scene `fagaras` is not changed.

It shows the restored state of the two newest drone photos (34 and 02 = `Cetatea-Fagaras.jpg`: new tile roofs, footpaths, no car park). The photogrammetry pictures show an older state (mottled roofs, car park).

## Reference pictures (`tmp/images/cetatea-fagaras/`, not in git)

No picture has a known author or licence. Use them for measurement only. Do not commit, texture or publish them. The photogrammetry model was not downloaded.

| Pictures (index in name order) | Kind | Shows best |
|---|---|---|
| 05 (top) to 18 | screenshots of a textured photogrammetry model | plan, shape, all sides |
| 19 to 25 (22 is a wireframe) | untextured screenshots | roof shape |
| 01 to 04, 26, 30 to 35 (34 and 35 are the same) | photographs (mostly from a drone) | current state (34), west tower close (31) |
| 00, 27, 28, 29, 36, 37, 38 | Orthodox cathedral, a different building | not used |
| one saved web page (`.html`) | not read | |

Scale comes from OSM, not from any picture.

For a later model of the cathedral (Catedrala Sf. Ioan Botezătorul): 37 gives the entrance front head-on, 28/29 the upper front and domes, 00 and 27 two other sides from drone or street, 36 and 38 the roof masses from a drone. With the OSM outline this is enough for a measured model. A vertical view is missing. 28, 29 and 37 are watermarked stock images.

## Method

- `fit.py` solves six screenshots together (camera, focal length, principal point) with 3D points. Priors come from OSM. Residuals: 1.0 to 2.8 px on 1,000 to 1,400 px pictures.
- `fit.py` then solves each real drone photo alone against 7 or 8 of those points: 34 2.8 px, 02 2.6 px.
- `rectify.py` lays a solved picture on the ground; the footpaths are traced there.
- `measure.py` cuts the rays with known planes. `build.py` puts traces from the top view (05) on the plane of their height.
- O = EPSG:3844 (498092, 482829). z = 0 is the grass at the foot of the outer walls.

## Main dimensions (metres)

| Item | Value |
|---|---|
| Bastion tips, NE to SW tip / NW to SE tip | 211 / 179 |
| West tower, roof apex | 30.8 |
| Big north-east / south-east tower, apex | 26.8 / 26.0 |
| North-west tower apex / north middle tower ridge | 26.0 / 25.0 |
| Gate tower apex | 22.0 |
| Castle wings, eave / ridge | 16.5 / 23 to 24 |
| Outer walls / inner walls | 8 to 10 / 4.5 |

## Measured, read by eye, assumed

**Measured** (on the solved views; about +-0.5 m in plan, +-1.5 m in height)
- Plan of towers, roofs, gate wings, walls and bastions (view 05).
- Tower radius and number of sides (12 for the north-east tower, 8 for the others).
- Apex, eave and ridge heights; outer wall heights; thickness of the outer wall.
- Footpaths: the loop round the island, the triangle on the west and the paved square by the north bridge (photos 34 and 02, about +-2 m). The two bridges agree with OSM.
- Windows of the castle wings: number on each facade and position along it (table below).

**Read by eye**
- String course, windows of the west tower, loggia (seven arches, two storeys), gate face, dormers.
- Window heights and sizes (+-1 m). Colours: the outer walls and bastions come from sunlit and shaded patches of photo 34, toned down for the light of the page. Split between stone and plaster on the towers and walls.
- The grass floor of the east bastion (between the two bridges): photo 02 shows grass, the older screenshots show paving. Photo 34 does not show this bastion.
- Thickness and height of the inner walls.

**Assumed**
- Courtyard windows: the number on each face is counted, the even spacing on the two long faces is assumed.
- The footpath round the south-west bastion, from (-81, 14) to (-68, -44): no picture shows it. It closes the loop.
- Windows of the towers and of the gate wings (regular rows).
- Flat ground, courtyard at the level of the island, water level -1.1 m, shape of the banks.
- Trees (positions, sizes), bridge profile and posts, shed on the north wall.
- Houses: OSM outlines with release heights; roof shapes are simple.

**Weak evidence**
- No picture misses a whole side. There is one close photograph only (west tower). There is none of the gate face, the courtyard from the ground or the north side.
- The south-east and south-west bastion heights come mostly from the top view.
- The vertical scale comes from the perspective of screenshots of unknown field of view. No surveyed height confirms it.
- Most useful new picture: a level telephoto from across the moat, and one ground photo of the gate.

## Windows of the castle wings

| Facade | Outside | Courtyard side (top / middle / ground) | Pictures |
|---|---|---|---|
| Gate side (ESE) | one row of 4 + 3, and the door | 6 / 7 / 7, and the passage | 08, 15; 11 |
| South | 5 with pediments, 6 below | loggia, seven arches on two storeys over a plain ground floor with pillars and one door | 06, 34; 09, 10 |
| West | 5 with pediments, 1 low | 3 / 3 / 0, a door and a small balcony | 06, 34; 10, 18 |
| North | 2 (one part), none (other part) | 6 / 8 / 8, and a door | 09, 16; 11, 18 |

## Corrections after the first review (2026-12-23)

- Outer walls, bastions and the walls of the low wing by the gate: pale pink-grey instead of brick red.
- Footpaths: one closed loop with branches to the two bridges and the gate.
- Windows: the counted numbers replace the regular rows.
- East bastion: grass instead of paving (photo 02 is newer than the screenshots).
- Caption "Poarta": "aripa scundă cu acoperiș cenușiu" replaces "aripa veche" (photo 02 shows a low wing with a dull grey-brown roof).
- View "Turnul zvelt": raised from 9 to 15 degrees; a house hid the foot on a phone.

## Checks

| Check | Result |
|---|---|
| `kit.floating()` for each part | none float; the west tower lifted 3 m on purpose is found. The test skips `ground`, `landscape`, `roads`, `village` |
| Two builds | same bytes (GLB and trees.json) |
| `node experiments/scene/build.mjs cetatea-fagaras/model` | done |
| `node experiments/scene/check.mjs` | 330 of 330 passed, with `TOWN3D_TOWNS_DIR=<main checkout>/viewer/public/towns` (without it, 35 of 365 fail: the town releases are absent in a worktree) |
| Six views at 1300 px and 390 px | looked at; no page errors, no other hosts |
| Edge overlay on views 02, 05, 06, 34; traced paths drawn on 34 and 02 | looked at; they fit |

Not run: viewer `pnpm test` (no viewer change), a real phone, a town build with the mesh.

Size: page GLB 557,888 bytes, 18,943 triangles (monument about 10,100; the rest is surroundings); `trees.json` 31 KB.

## How the model can stand in the town scene `fagaras` (not done)

Follow `docs/specs/mesh-landmarks.md`, as for Râșnov.

- A `town.py` writes `towns/fagaras/overrides/cetatea-fagaras.npz` with `write_mesh`: the parts of `build.build()` (monument only). A test write of the first version gave 10,111 triangles and 85 KB; this version has 9,975 triangles, site 19,100 m2. This is under the limit of about 45,000 triangles.
- `meshes.yaml`: `osm: way/74301876`, `east: 498092`, `north: 482829`, `height_m: 31`, `eave_m: 17`, `replaces:` ways 270578616 to 270578621, 270579469 and 356294593 (all eight are in the release now).
- Terrain: GEDTM30 gives 424 to 435 m in the site (median 428.6), but the island is flat. Add a `relief` of one level under the site, about `elevation_m` 428.5.
- The moat: the town has the `osm-water` layer. The 10 m terrain cannot show the banks. Decide after a look at the built scene whether the model brings its own `surface` part and bridges.
- The page surface patterns (tile, stone) do not come along (rule 6).

## Proposed backlog lines

- `[ ] Waits for owner: merge branch monument-cetatea-fagaras and upload the page (Cetatea Făgăraș).`
- `[ ] Put Cetatea Făgăraș into the town scene fagaras as a mesh (docs/briefs/reports/monument-cetatea-fagaras.md).`
- `[ ] Model the Orthodox cathedral of Făgăraș from the pictures in tmp/images/cetatea-fagaras/.`

## Proposed activity-log entry

### 2026-12-23 — Cetatea Făgăraș: a model from screenshots of a photogrammetry model (branch `monument-cetatea-fagaras`)

- **Done:** `experiments/cetatea-fagaras/` and one entry in `scenes.js`. 9,975 triangles for the monument. `check.mjs` 330 of 330.
- **Hard:** the OSM outlines of the castle are up to a few metres off, so the plan comes from the top view. Single-sided walls looked like holes until each face got an outward direction.
- **Decided:** solve screenshots of the photogrammetry model as pinhole cameras in one bundle (1.0 to 2.8 px); this gave plan and heights without the model file. The alternative (eye estimates on photos) costs accuracy. Show the restored state; the older screenshots give shape only.
