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
