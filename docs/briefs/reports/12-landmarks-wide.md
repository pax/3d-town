# Report 12 — Landmarks of the wider Brașov

Branch `worktree-agent-a898d6238a690fdd4`. Not pushed. Spec: `docs/specs/landmarks.md` Part 2 (§7 to §14).
Build: `uv run python -m pipeline build ../towns/brasov/town.yaml` (from `pipeline/`, about 31 s). Tests: `uv run pytest -q`.

## Done

- §7: `axis_fold` (in `check_guard`, key `expect.axis_fold`), the `loft` primitive, the `arch` composite, the rotated box and its pyramid (`place()` and `cone`).
- §8: polish of Casa Sfatului (lantern, onion, ball, four round arches) and Biserica Neagră (apse roof of 17 points, choir ridge to u 36.43, 8 apse buttresses from the new key `apse_points`, way/1552524394 on the suppress list).
- §9 to §14: Turnul Alb, Turnul Negru, Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae, Poarta Șchei. All numbers are in `towns/brasov/overrides/landmarks.yaml`; the code holds none.
- Tests: 173 pass (new: eight-model parametrisation, loft, arch on a `v` and a `u` face, `axis_fold`, ring checks, open bastion courtyard, triangle caps, suppression). `tests/landmark_outlines.json` holds the six new OSM outlines.
- The Brașov build shows eight landmark models (`by height_method: landmark_model 8`). Each one is in the tile of its outline point and is selected in the viewer by `s=way/…` (checked for all eight; card "Model ilustrativ").

## Tests (verbatim)

```
........................................................................ [ 83%]
.............................                                            [100%]
173 passed in 165.21s (0:02:45)
```

Two existing tests had to change, because the scene now has eight landmarks and Turnul Alb is no longer a generated building: `tests/test_release.py` (T6 reads the base of Turnul Alb from the `landmarks` layer) and `tests/test_tiled.py` (all eight landmarks exist; each lies in the tile of its point; Casa and Biserica stay in tile 2_2).

## Measured

| Landmark | Triangles | Cap | Highest point | Tile | fid | Terrain relief under the outline |
|---|---|---|---|---|---|---|
| Casa Sfatului | 896 | 5,000 | 58.0 m | 2_2 | 5624 | 0.59 m |
| Biserica Neagră | 1,108 | 5,000 | 65.0 m | 2_2 | 5630 | 3.02 m |
| Turnul Alb | 200 | 1,500 | 17.0 m | 2_2 | 5604 | 3.35 m |
| Turnul Negru | 30 | 1,500 | 13.9 m | 1_2 | 266 | 2.20 m |
| Poarta Ecaterinei | 514 | 1,500 | 25.0 m | 2_3 | 19 | 0.62 m |
| Bastionul Țesătorilor | 450 | 1,500 | 23.0 m | 2_3 | 15 | **10.26 m** |
| Biserica Sfântul Nicolae | 990 | 1,500 | 46.5 m | 1_3 | 4631 | 3.04 m |
| Poarta Șchei | 348 | 1,500 | 12.0 m | 2_3 | 20 | 0.45 m |
| **Total** | **4,536** | 6,000 (layer 10,000) | | | | |

Tile sizes (raw bytes, before the brief to after; only four tiles change):

| Tile | Before | After | Change | Gzip before to after |
|---|---|---|---|---|
| 1_2 (Turnul Negru) | 790,676 | 793,328 | +2,652 | 259,488 to 260,253 |
| 2_2 (Casa, Biserica, Turnul Alb) | 1,586,588 | 1,627,668 | +41,080 | 452,364 to 457,558 |
| 1_3 (Sfântul Nicolae) | 1,541,820 | 1,614,180 | +72,360 | 432,781 to 441,707 |
| 2_3 (Ecaterinei, Bastion, Șchei) | 903,068 | 1,035,880 | +132,812 | 301,401 to 319,227 |
| All 25 tiles | 26,271,936 | 26,520,840 | +248,904 (+0.9 %) | 8,389,132 to 8,421,843 (+32.7 kB) |

The first view (overview, `buildings.json`, tile 2_2) grows by about 5 kB gzip. Bytes per added triangle: about 101 (spec estimate 102).

Sibiu hashes, before and after (identical):
- `scene.glb` `eb8983842c5859f9bb55c0a8708f9544b2745983c318879a3d1901c9686cf23e`
- `buildings.json` `8cf31dc7f73e6511a80098950d40dba619862c10d42375f10cca1902f0149d01`

Frame angles in the live build: Poarta Ecaterinei −66.06° (table −66.03°), Bastionul Țesătorilor 45.57° (45.69°), Poarta Șchei −57.82° (−57.79°). The guard passes (limit 1°). With `axis_fold` the build takes the angle nearest to the table for the three almost square outlines.

## Renders and viewer shots

- Pipeline renders (each landmark alone from the four sides, above and oblique; in the scene from two bearings): `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-12/renders/` (64 files, `<key>-s|w|n|e|top|obl|scene-<bearing>.png`, side = the side the camera stands on). Script: `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-12/shots.py`.
- Viewer shots (Playwright, `viewer/scripts/views.mjs`, SwiftShader): `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-12/shots/` (29 files). Two bearings for each landmark (`<key>-b<bearing>.png`), close views of Sfântul Nicolae and the bastion, and `sel-<key>.png` (selected by OSM reference, card open).

## Recognition points (seen = in a picture I opened)

Casa Sfatului (§2.3)
- WSW wing with the curved gable and four arches, tower behind: **seen**, arches now round (`casa-w`, `casa-obl`, viewer `casa-b065`).
- ENE tower as one shaft from the ground: **seen** (viewer `casa-b245`; the pipeline render `casa-e` I did not open).
- NNW and SSE tall two-stage roof with dormers: **seen** on `casa-obl` (dormers on two slopes). I did not open `casa-n` and `casa-s`.
- Tower top in order pyramid, lantern, onion, spike: **seen**. The onion is now lighter than the lantern and has a step (`casa-w`).

Biserica Neagră (§3.3)
- N and NE long flank with buttresses, two roofs, choir lower, spire at the west end: **seen** (viewer `biserica-b180`, `biserica-b270`).
- E apse with pinnacled buttresses and a cone roof, nave hip behind: **seen** (`biserica-e`, `biserica-top`; the apse is a smooth half-cone, 8 buttresses on the OSM vertices).
- S tower at the left with the blue clock, long flank: **seen** (`biserica-s`). W triangular hip, tower at the right with the second clock: **seen** (`biserica-w`).

Turnul Alb (§9.3): flat face to the town with a crenellated rim and one small red-roofed box: **seen** (viewer `alb-b307`). Round back with three red-roofed bartizans under the rim: **seen** (`alb-b127`). D-shaped plan, grey roof inside a white rim from above: **seen** (`alb-top`). The rim is a solid band; the merlon teeth are left out (spec).

Turnul Negru (§10.3): small square grey tapered stone tower, light glass lid with wide eaves, same from every side: **seen** (`negru-obl`, viewer `negru-b270`).

Poarta Ecaterinei (§11.3): from the west a white square tower with a dark stone base and an arch, four round corner turrets with pointed tiled cones, a tall central spire (five points): **seen** (`ecaterinei-w`, viewer `ecaterinei-b090`). From the town: the same crown, larger east arch: **seen** (`ecaterinei-obl`, viewer `ecaterinei-b270`). From above: five spikes: **seen** (`ecaterinei-obl`; I did not open `-top`).

Bastionul Țesătorilor (§12.4)
- From above: a ring of red roof around an open courtyard: **seen** after the fix below (`bastion-top`, viewer `bastion-close-top`).
- From the N and NE: white fortress block with a red ring roof and square towers with pyramids: **partly seen**. The towers and the ring roof read. The NE wall is mostly under the terrain (the ground rises 10 m under the outline), so little white wall shows (viewer `bastion-b225`, `bastion-close-b225`).
- From the W and S: curved side with the lower outer wall and its tiled ledge, tall tower at the S corner: **seen** on the renders (`bastion-obl`); in the viewer at SW (`bastion-b045`) the shape is small and I could not separate the tall tower well.

Biserica Sfântul Nicolae (§13.3)
- From the west: clock tower in front of the main tower, two dark needle spires, the rear one higher and to the north, four small spires round it, two small spires at the front corners: **seen** (`nicolae-w`, viewer `nicolae-close-b090`).
- Long white church with a red tiled roof, dark spires at the west end, red tiled cones on the chapels and at the east end: **seen** (`nicolae-obl`, `nicolae-top`).
- Highest point of Șchei as a dark needle above the roofs (about 900 m): **seen** as a needle in the wide view (viewer `nicolae-b090`); not checked from the old town.

Poarta Șchei (§14.3): broad ochre gate with three arches, the central one large, flat attic on top: **seen** (`schei-w`, `schei-obl`). From the town side the same: **seen** (viewer `schei-b225`). At 300 m a low ochre block with a dark central arch: **seen** (viewer `schei-b045`).

No part is rotated by 90°, mirrored, on the wrong corner, floating over its walls, or dark from inverted normals (the renderer culls back faces; the viewer also uses `FrontSide` for the landmark layer). Hillside check in the viewer (Turnul Alb, Turnul Negru, Bastionul Țesătorilor): the walls reach 0.5 m below the lowest terrain value and no gap shows. On the high side the walls are buried (Turnul Alb up to 3.4 m, Bastion up to 10.3 m).

## Hard

- **Bastion: covered courtyard.** TS1 (prism of S) and TS2 (frustum S to M) as written are solid and have caps. They fill the courtyard up to 7.0 and 8.2 m, in tile colour, so that from above the ring reads as a flat red plate. See Decided.
- **Coplanar faces on the bastion.** A first fix (TS1 with the courtyard C as a hole) put the TS1 wall in the plane of the gallery wall TS4: hatching from z-fighting. TS1 now has the hole C77. The S and E tower faces lay in the plane of the ring wall (hatching in the tile band at 9.5 to 13 m); see Decided.
- **Sfântul Nicolae stands outside its mapped outline.** The OSM outline is rounded at the west tip: at v ±2.4 the outline is at u −23.1, but the clock tower box (NI5) starts at u −24.3. Measured distance from the outline: NI6 squinch 1.54 m, NI7 clock panel 1.24 m, NI5 1.22 m, NI4 N chapel roof 1.00 m, NI3 apse roof 0.93 m. I kept the spec values.
- Spec §7.4 gives `arch` without `parts` (to collect the meshes), without the thickness of the dark panel and without the foot height. I added these three parameters and the value `dark=None` (no dark panel; used by Casa Sfatului C8).
- The NI3 and B5 `cone` closing triangle lies in the plane of the neighbouring gable end (hidden, as in 04b). Both faces stay in the mesh.

## Decided

- **Bastion courtyard open (deviation from §12.3).** `open_courtyard: true` in the YAML: TS1 is the prism of S with the hole C77, TS2 is `loft [(S, 7.0), (M, 8.2), (M, 7.0)]` (a tube without caps). Reason: the spec asks to keep the courtyard open and calls this the main view; the literal parts close it. The literal build stays one switch away (`open_courtyard: false`). Cost: the courtyard floor is the terrain (not a floor at 8.2 m); +74 triangles (450 against 376).
- **Bastion towers 0.1 m proud.** S tower `s [-0.1, 6.0]`, E tower `d [0, 5.1]`. Reason: z-fighting with the ring wall band. The corners stay plain YAML (`towers:` in `bastionul_tesatorilor`); the layout is unverified (spec §12.1) and changes by one line.
- **Turnul Negru:** the shaft frustum starts from the measured ring of the spec (YAML `ring`, vertex order of the top ring), at the foot h −0.5, not from the live outline. A test checks that the ring matches the live outline (Hausdorff below 0.1 m). Reason: a frustum needs equal vertex order, and the order of the live ring is not fixed.
- **Turnul Alb:** AL1 and AL2 use the live outline; the inset ring (hole of AL2, AL3) is YAML.
- **Part-name test rules:** the footprint test accepts 2.5 m for B6, B8, AL4, AL5 and for NI3 to NI7 (see Hard), and 1.5 m for all other parts.
- Triangle caps in tests: 5,000 for Casa and Biserica (spec 1.3), 1,500 for each new landmark, 6,000 for the eight, 10,000 for the layer.
- Casa C8 arches: `arch` with `dark=None`, `offset 0.05` (spandrel front 0.15 m, flush with the piers), colour = `pier_color`.
- Wall foot: all parts that start at 0 go down to −0.5 m (also the dark panels and the rusticated base through `arch`).

## Assumed (and not changed)

All spec values are used as written, including those the spec marks as assumed: tower layout of the bastion, bartizan positions of Turnul Alb, east arch of Poarta Ecaterinei, positions of the chapel and east turrets of Sfântul Nicolae, attic depth of Poarta Șchei, spring of the Casa arches. Colours of Biserica Neagră stay `#8A8172` and `#6B4E3E` (decision of the overseer).

## Open

- **Bastion buried by the terrain.** Relief under the outline is 10.26 m; the ring top is one level (13.0 m). On the NE side only about 3 m of wall shows. The photo (spec §12.1) says the NE wall top rises about 4 m toward the E corner. Proposal: an eave level for each edge of the ring (a higher M ring at the E corner), as the spec note says. This needs a second ring set in the YAML.
- **Sfântul Nicolae outline.** Proposal: narrow the clock tower box NI5 to the rounded west tip (for example v −1.8 … 1.8 and u −23.6 … −19.3) or accept the 1.2 to 1.5 m overhang. Not tested.
- Bastion towers (S tall, E and N small) remain the unverified layout. The first check is a top view against the INP scan (login needed; I did not use it).
- The courtyard of the bastion shows the terrain. On a steep slope the ground inside may rise over the gallery wall at the E corner; I saw no such case in the viewer.
- Viewer checks ran in headless SwiftShader at low zoom (z 3 to 6). The `e2e` suite was not run (no viewer change).
- The Casa and Biserica pipeline renders `casa-n`, `casa-s`, `casa-e` and `ecaterinei-top` were not opened.
