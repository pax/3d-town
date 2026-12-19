# Landmarks: the fortified-church family, first instance Viscri

Status: proposed 2026-12-19 (overseer, session 3dro-1812-2). The build is brief 73. Labels: **published** (a source gives the number), **plan** (read from the Fabini plan, scaled), **photo** (estimated from a photo, ±15 %), **assumed** (no source; a plausible value). The common rules of `landmarks.md` §1 (frame, suppression, primitives, output) and §18.2 (guard) apply.

## 1. Evidence

- Facts and sources: `docs/research/viscri-church-facts.md` (research agent, 2026-12-19). Main source for dimensions: burgenwelt.org (2019), citing Fabini 2002 and Amlacher 2002. Heritage code: ensemble BV-II-a-A-11843 (.01 church, .02 inner wall with towers, .03 outer wall).
- **Plan:** `File:Grundriss der Kirchenburg.jpg` (Commons, CC BY-SA 4.0, Biserica Evanghelică C.A. Viscri; 1016 × 982 px). North is up (tower 5 is labelled north, 4 east, 3 south). It is a drawing without a scale bar.
- **Drawing:** `File:Zeichnung der Kirchenburg.jpg` (Commons, CC BY-SA 4.0; Hermann and Alida Fabini, 1991), a bird's-eye view from the south-east.
- **Photos looked at by the overseer:** `File:Wehrkirche Deutsch Weisskirch Frontansicht.JPG` (the gate side from the south-east: gate tower, south fighting house, low outer wall), `File:Wide Viscri incinta.jpg` (inside, the south side of the church, the keep, the lean-to roof, the west tower), `File:Fortified Church at Viscri (26588076389).jpg` (from the keep: a wall tower and the lean-to roof over the rooms along the ring).
- **Aerial photo:** the pinned MApN orthophoto of Viscri. The overseer's crop (60 m around the church node) shows the towers of the plan at the bulges of the OSM ring outline.

## 2. The family

A Saxon fortified church: a hall church with a choir; a keep (bell tower) joined to one end of the nave; an inner ring wall with a band of rooms under a lean-to roof; wall towers and fighting houses ("Kampfhaus") on the ring; a gate tower; an optional low outer wall. Every part is optional and each instance lists its parts in `overrides/landmarks.yaml` with the model name `fortified_church`. Later instances (Biertan, Prejmer, Saschiz) reuse the part types below; this spec gives the values of Viscri only.

Part types:

| Type | Geometry | Notes |
|---|---|---|
| `hall` | the OSM church outline minus the keep box, extruded to the eave; a roof of fixed pitch over the outline by the straight skeleton (in the worker, as for buildings); a hip at the choir end | the choir apse is part of the OSM outline |
| `keep` | a box inside the hall outline at one end; walls to the gallery base; a timber gallery (a box that overhangs the walls by `overhang`); a pyramid roof over the gallery; a finial | stone colour, not white |
| `ring` | the OSM ring outline (a band). Outer face: a wall to `wall_h`. Inside: a lean-to roof from the outer edge at `wall_h` down to `eave_h` at the inner edge of the band. Tower footprints are cut out of the band | see §4 for the height rule |
| `tower` | a box on the ring (square or rectangle), walls to `wall_h`, optional gallery, a pyramid roof (or two side by side, or a hip), optional finial | |
| `gate` | a `tower` whose footprint is an OSM outline; one painted arch opening on the outer face | |
| `low_wall` | OSM `barrier=wall` lines that lie within `low_wall.max_m` of the ring outline: a wall of `h` and `t` with a tile cap | the walls stage ignores `barrier=wall`; this part draws them |

## 3. Viscri: frames and parts

Frame (§1.1): the frame part is the church outline `way/342740064` (measured by the overseer on the pinned crop: 257 m², minimum rectangle 29.7 × 10.0 m, long axis east–west, centroid 1.4 m east and 0.4 m north of the church node `node/441159206`). `u` points east (to the choir), `v` north. The brief measures the exact `expect` values.

OSM outlines used:

| Way | Tags | Measured | Use |
|---|---|---|---|
| 342740064 | `building=yes` | 29.7 × 10.0 m | `hall` and `keep` |
| 342740069 | `building=yes` | 9.5 × 9.0 m, 16 m south-south-east of the church | `gate` (plan tower 2 lies there) |
| 342740062 | `building=yes`, `historic=castle`, name "Zid fortificat" | band 5 to 10 m wide, 779 m², 2A/P 5.16 m, opening on the east side | `ring` |
| 973245408 and neighbours | `barrier=wall` | open lines | `low_wall`, the part within 25 m of the ring |

Suppress: these three ways, and any building whose representative point lies inside the convex hull of the ring outline buffered by 2 m. The brief lists what that removes.

Plan positions (read by the overseer from the 1016 px plan, ±5 px; x to the right, y down): keep 1 box x 318–405, y 483–575; hall axis y ≈ 520, apse end x ≈ 672; gate tower 2 centre (655, 690); south fighting house 3 x 375–525, y 700–830; east fighting house 4 x 765–860, y 425–590; north tower 5 x 400–510, y 210–290; west tower 6 x 118–195, y 505–580. **Fit:** a similarity transform (scale, rotation, shift) that maps the plan's keep west face and apse end onto the ends of the OSM church outline along `u`, and the plan's tower 2 centre onto the centroid of `way/342740069`. Report the scale and the residual of tower 2. Then place towers 3 to 6 by the fit, and check that each one lies on a bulge of the OSM ring outline (within 3 m). Where an OSM outline and the plan disagree, OSM wins.

Parts and values (heights above the terrain under the part; see §4):

| Part | Values | Label |
|---|---|---|
| keep (1), west end of the hall | box 8.8 × 8.3 m (fit to the outline width if the outline is narrower); walls to 20.0 m; gallery 20.0–22.5 m, overhang 0.6 m; pyramid roof 22.5–29.5 m; finial 1.5 m | plan size published (BW); heights assumed (6 storeys: two vaulted, three timber, the bell storey) |
| hall (nave and choir) | eave 8.0 m; roof pitch 55°; hip at the choir; 7 buttresses on the choir, 1.2 × 1.5 m, to 6.5 m | 7 buttresses published; eave and pitch photo |
| ring | outer wall `wall_h` 6.0 m; lean-to down to `eave_h` 2.6 m; wall thickness 1.2 m at the outer edge | wall 5.5 to 7 m published; eave photo; thickness assumed |
| north tower (5), west tower (6) | square from the plan; walls 11.0 m; gallery 11.0–13.0 m, overhang 0.5 m; pyramid roof 13.0–19.0 m; finial 1.2 m | storeys published (5: 3, 6: 4); heights photo |
| south fighting house (3) | rectangle from the plan; walls 7.5 m; gallery 7.5–10.0 m, overhang 0.5 m; two pyramid roofs side by side 10.0–14.5 m | photo (Frontansicht) |
| east fighting house (4) | rectangle from the plan; walls 9.0 m (3 storeys); hip roof 45° | storeys and hip published; height assumed |
| gate tower (2) | OSM outline; walls 10.0 m; gallery 10.0–12.0 m, overhang 0.5 m; pyramid roof 12.0–17.5 m; finial 1.2 m; arch 3.2 m high, 2.8 m wide on the outer face | photo (Frontansicht) |
| low wall | h 1.4 m, t 0.6 m, tile cap 0.15 m | photo |

Colours: whitewash `#ECEAE3` (hall, ring wall, towers 2 to 6); keep stone `#8F8372`; timber galleries `#4A3B2E`; roof tile `#A8553A`; low wall stone `#8E8574`; finials `#5C5A55`; painted openings `#3A332C`.

## 4. Terrain

The church stands on a hill. Each part takes its own base: the minimum terrain under its footprint (GEDTM30 window, bilinear, samples every 2 m on the outline), with walls down to `base − foot_m`. The ring wall follows the terrain along its outer edge (the height of each outer vertex is its own terrain plus `wall_h`; the inner edge uses its own terrain plus `eave_h`, raised if needed so that the roof never slopes outward). Report the relief under each part.

## 5. What a visitor must recognise

From the home view of Viscri and from the village street: a white enclosure on the hill with a red lean-to roof all round; five towers and fighting houses with dark timber galleries and steep pyramid roofs; the white church with a steep red roof inside; the taller grey keep at its west end, with a gallery and a pyramid roof.

## 6. Omit

Loopholes and windows except a few painted openings on the gate side; the buttress arcades (solid blocks instead); the porches on the south side of the hall; the dance ring, the cemetery, the interior wall-walk.

## 7. Budget

About 2,000 triangles for the whole instance (keep 150, hall 400, ring 800, five towers 120 each). It must not raise the first view of Viscri by more than 50 KB gzip.

## 8. Open points

- No source gives a height for any part. The heights are photo estimates or assumed; a measured value (a survey, a scan) replaces them.
- The plan has no scale bar; the fit of §3 sets the scale.
- The overseer's aerial crop shows the large roof inside the ring about 10 m north of the OSM church outline. Relief displacement or an OSM error may cause this. The brief checks it with the photo shift of the town before it trusts the OSM positions; it changes no OSM data.
- The roof covering is red-brown tile in the photos; no source states it.

## 9. As built in brief 73

Code: `pipeline/pipeline/fortified.py` (model `fortified_church`; `apply_landmarks` calls it for an entry with that model name). Values: `towns/viscri/overrides/landmarks.yaml`. Report: `docs/briefs/reports/73-viscri-fortified-church.md`. One landmark record (the OSM way of the church, fid 2 in the build of 2026-12-19), 585 triangles. First view of Viscri: +20,086 bytes gzip (desktop 1280 x 800), +12,702 bytes (phone 390 x 844); the limit of §7 is 50 KB.

Measured values (the pinned crop, scene metres):

- **Frame.** Church `way/342740064`: area 256.8 m², frame angle -1.21 degrees, minimum rectangle 29.74 x 9.98 m, centroid (-421.16, -60.41), which is 1.97 m east and 0.06 m north of the church node (the overseer's crop gave 1.4 m and 0.4 m). `expect` holds the area and the angle; the guard stops the build at 2 % area or 1 degree.
- **Plan fit.** Scale 0.0840 m per plan pixel (the keep west face and the apse end of the plan map onto the ends of the outline along `u`). Plan tower 2 lies 3.24 m from the centroid of `way/342740069` (spec limit for a miss: 3 m). Plan towers 3, 4, 5 and 6 lie 1.7, 1.5, 2.7 and 4.1 m from the centres of their ring bulges, and each plan rectangle touches the ring outline.
- **Relief** (GEDTM30, 10 m grid, above the lowest terrain under the church outline, which is 40.73 m above the scene origin): church 0.0 to 1.63 m; keep 1.11 to 1.63; ring -2.78 to 1.45 (4.2 m); tower 3 0.38 to 1.24; tower 4 -2.80 to -1.04; tower 5 -1.56 to -0.37; tower 6 -0.85 to 0.30; gate -0.44 to 0.95. The church stands about 573 m above sea level in this grid; the published height is 581 m (BW). The 30 m source smooths the mound: the real mound is steeper than these numbers.
- **Aerial check (§8).** The red hall roof in the orthophoto lies 11.4 m north of the centre of the OSM church outline, in the frame that the build's fitted shift (+1.5 m north) already corrects. The town's own roofs explain 1.5 m of shift for eaves near 4.5 m (so about 0.33 m of lean per metre of height, assumed). For a hall roof 8 to 15 m high that is about 2 to 3 m more. About 7 to 9 m stay unexplained. Reading: the photo shift and the relief displacement do not explain the offset; the OSM church outline (and the gate, the towers) probably lies 7 to 9 m south of the real building, or the lean is two to three times larger than the town fit implies. The ring band itself fits the photo. The model follows OSM. No OSM data changed.

Deviations from §3 (each one keeps OSM as the truth):

1. **Tower rectangles.** The five wall towers use the minimum rectangle of their ring bulge (centre, size and turn from the OSM outline), not the plan rectangle. Tower 6 missed its bulge by 4.1 m. The plan sizes differ by up to 3.5 m (tower 4: plan 8.0 x 13.9 m, OSM 6.3 x 17.4 m).
2. **Keep size.** 8.8 x 8.48 m: the length of the spec, the width of the OSM outline at that section (8.3 m in §3).
3. **Ring thickness.** The wall thickness of 1.2 m is not modelled as a separate cap. The outer edge of the lean-to is the wall top at `wall_h`. The value stays in the YAML (`thickness_m`) and nothing uses it.
4. **Ring band.** The ring is cut out by the five tower rectangles (grown by 0.25 m) and the gate. Height of each band vertex: terrain plus `eave_h`, plus `wall_h - eave_h` times (distance to the inner edge) / (distance to both edges). A triangle that rises towards the courtyard by more than 5 % is repaired: its outermost vertex goes up 0.25 m, until no triangle is left. On this terrain 9 repairs raised the outer edge by at most 1.5 m (the highest outer wall top is 7.5 m over its terrain). The build stops with `LandmarkError` after 400 repair rounds. The test proves the rule on a plane to 6 % grade and on a 7 m mound; at 12 % grade the rule fails and the build stops.
5. **Gate side.** The `gate` part is the OSM outline of `way/342740069` (8 corners, not a rectangle). The painted arch (2.8 m wide, 3.2 m high) and two loopholes stand on its edge that lies farthest from the church. The south fighting house has no loopholes.
6. **Low wall.** Brief 75: `features.split_features` keeps every `barrier=wall` way (open or closed) as `barrier_walls` and `apply_landmarks` passes them to `build_fortified`; nothing else reads them. The part draws the pieces within `low_wall.max_m` of the ring outline, 40 m, not 25 m: the nearest part of the wall is 30.9 m from the ring and the other four `barrier=wall` ways of report 71 are more than 58 m away. Two pieces are drawn (way 973245408). Brief 73 had a copy of this way in the YAML; it is removed. The glb files differ from the copy only in the wall pieces, by rounding of the copied points (0.01 m).
7. **Hall roof.** The straight skeleton runs in the worker pool (`SolverPool`), with one retry at six times the time limit as `roofs.build` does. The ridge is 7.05 m over the eave. A gable on the bounding rectangle is the fallback when the solver fails. The roof also gets a hip at the west end, where the keep hides it.
8. **Suppression.** The three ways of §3 go. The zone "inside the hull of the ring plus 2 m" removed no other building in Viscri. The record keeps the OSM id of the church, `height_m` 31.0 (the finial over the keep base, not over the model base), `eave_m` 8.0.
