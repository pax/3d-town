# Monument: Cetatea de Scaun a Sucevei (brief 128, part A; branch `monument-cetatea-suceava`)

## Summary

The model is on the page of the special projects (`#cetatea-suceava`, eight views). It shows the state after the restoration of 2015.
It has the inner fort (roofless rooms, broken walls, the covered tower, the gate with the arch), the outer wall with the bastions, the moat, the counterscarp walls, the bridge, the OSM roads and houses, the terrain and the trees.
It is not merged, not pushed and not uploaded. Part B (the town) is not started.

## Method

- `rectify.py`: a homography lays the museum plan on OSM from 13 places. Misfit: rms 1.25 m, largest 2.0 m. A plain turn and scale gives 1.65 m. Scale of the plan: 0.078 m for each pixel.
- `fit.py`: one bundle solves four cameras. Residuals: aerial photo of 2019 2.8 px (of 900), drone photo 2.6 px (of 1024), stock photo 5.6 px (of 1500), photo before the restoration 5.3 px (of 915). The last two keep one point with an error of 14 to 17 px (a roof corner that I named differently in two pictures).
- The winter photo (7) is not solved. It adds no side.
- `trace.py`: the walls are traced on the photo of 2019 with a height for each point. `build.py` puts them on those heights with the solved camera.
- Terrain: GEDTM30 v1.2 (CC BY 4.0). No window for Suceava was pinned. I read one window from the cloud file into the work folder (`dem.npz`, sha1 0800d590), not into `sources/`. The sampled grid is in `around.json`.
- Map: the pinned Romania PBF. No request to Commons or to any other service.

## Dimensions (metres)

| Item | Value | Quality |
|---|---|---|
| Outer wall with bastions, east-west / north-south | about 120 / 98 | OSM and photo, about +-2 |
| Inner fort with its towers | about 57 x 44 | plan and photo, about +-2 |
| Outer wall, floor of the moat to the top | 8 to 13 | +-2 |
| Outer wall above the courtyard | 2 to 6 | +-1 |
| Covered tower, apex above the courtyard | 19.9 | solved on one view, +-1.5 |
| Covered tower, eave | 14 | +-1.5 |
| Inner fort walls | 3 to 7.5; the tall broken walls 12.6 | read by eye, +-1.5 |
| Moat floor below the courtyard | 7.5 | one level for the whole moat, +-2 |

The sources disagree. Wikipedia gives an inner fort of 36 x 40 m. The plan and the photo give about 57 x 44 m with the towers. The difference is probably the first fort without its later towers (not checked).

## Measured, read by eye, assumed

**Measured:** camera positions; the plan place of walls and towers (OSM, plan, photo); the covered tower; the levels at the feet of the bastions (they scatter from -4 to -10 m, so the floor is a middle value).

**Read by eye:** the height of each traced wall; windows, loopholes and niches; the gate arch; colours; the wing and the sloped mass of the covered tower; the row of trees; the paved place (from the stock photo).

**Assumed:** one flat courtyard and one flat moat floor; the moat edge in the south-west and north; the slopes outside (GEDTM30 is a 30 m grid and cannot show the moat); the broken tops (random steps of 0.15 m on restored walls and 0.4 m on old walls); all trees; 127 of 643 house heights; house roofs.

**Weak evidence:** the north and west faces of the outer wall. No picture shows them from outside.

## Size

| Item | Value |
|---|---|
| Triangles, monument | 11,243 |
| Triangles, whole page model | 38,422 |
| GLB | 1,364,816 bytes |
| `trees.json` | 83,733 bytes, 3,224 trees |

For part B: the town mesh has a limit of 8,000 triangles. The wall pieces (step 1.7 m) must become longer for that.

## Checks

| Check | Result |
|---|---|
| Two builds | same bytes (GLB sha1 ee0ab355, trees c374c995) |
| `kit.floating()` for each part (bridge and moat marks excluded) | none float; the covered tower lifted 3 m on purpose is found |
| `node experiments/scene/build.mjs cetatea-suceava/model` | done |
| `node experiments/scene/check.mjs` | 367 of 367 passed (`TOWN3D_TOWNS_DIR` on the main checkout) |
| Eight views at 1300 and 390 px | looked at; no page errors, no other hosts |
| Overlay on the photos of 2019 and on the stock photo | looked at; walls, towers and houses fit |

Not run: pytest (no pipeline change), viewer `pnpm test` (no viewer change), a real phone.
`check.mjs` and `build.mjs` choose a free loopback port themselves, not one of 5361 to 5369.

## Limits

- The ground has faint hairline gaps between grid cells in far views.
- The moat has a sharp step where the counterscarp is not traced.
- The house windows and the car park with vehicles are not modelled. The museum houses are plain blocks from OSM.

## Commands

`extract.py <area.geojsonseq> <dem.npz>` then `build.py`. `fit.py`, `rectify.py` and `overlay.py <view> <out.jpg> 0.5` need the pictures in `tmp/images/suceava/`.

## Proposed backlog lines

- `[ ] Waits for owner: merge branch monument-cetatea-suceava and upload the page (Cetatea de Scaun a Sucevei).`
- `[ ] Suceava town (brief 128 part B) with the fortress as a mesh of at most 8,000 triangles.`
- `[ ] Cetatea Sucevei: photos of the north and west faces from outside, and of the courtyard from the ground.`

## Proposed activity-log entry

### 2026-12-24 — Cetatea de Scaun a Sucevei: walls traced on a solved aerial photo (branch `monument-cetatea-suceava`)
**Done:** `experiments/cetatea-suceava/`, one entry in `scenes.js`, 11,243 triangles for the monument, `check.mjs` 367 of 367.
**Hard:** the moat: the 30 m terrain shows none, so the levels come from the photos.
**Decided:** trace wall tops on the solved photo with a height for each point. The plan alone shows the building phases, not the walls of today. The cost: heights are read by eye.
