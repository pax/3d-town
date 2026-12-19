# Landmarks of Hunedoara: towers of Corvin Castle

Status: draft, 2026-12-19 (overseer). Evidence: `docs/research/corvin-castle-facts.md` (published facts, Commons files), `docs/research/corvin-castle-heights.md` (photo measures of brief 76, roof colours of brief 78). Photos: `/Volumes/geana/NAS-devbox/3d-cities/research/corvin-76/` (photo A = `panorama3.jpg`, from the access bridge, looking south; photo C = `img4249.jpg`, from the west).

## 1. Why a model, and why only towers

Briefs 76 and 78 gave the 17 castle outlines reviewed heights and tile colours. The generated roofs read well for the halls and the round towers. Two towers do not read, because their character is above the eave: a stone shaft, an overhanging timber gallery, and a tall spire. The generated roof cannot make these. The gate tower outline also has a notch, so no single apex fits it (brief 78).

The model therefore covers two towers only. Every other castle outline stays a generated building with its override (briefs 76 and 78).

## 2. The family: `castle_towers`

One landmark record lists towers. Each tower binds to one OSM outline and uses the `tower()` part of `pipeline/pipeline/fortified.py` (walls, gallery that overhangs by `overhang`, roof, finial), with one change:

- **Roof base.** The roof stands on the convex hull of the gallery polygon (`roof_base: hull`), so that a notched outline gets one apex. The walls and the gallery keep the outline (the notch stays visible below the gallery).

Rules:

- Frame: metres in scene coordinates; no rotation needed (the parts follow the outlines).
- Heights are above `base` = the lowest terrain under the outline; walls reach down to `base − foot` (0.5 m), as in Viscri.
- Guard: area of each outline within 2 % of the `expect_area_m2` below; else stop and report (OSM changed).
- Suppress: each tower outline. Its entry in `overrides/heights.json` is removed in the same change (the landmark replaces the generated building).
- Selection: one landmark record for each tower, so that each tower keeps its own card and link (`way/…`). If the landmark code allows only one record for each landmark entry, use one entry for each tower with the same model.

## 3. Values

Labels: **published**, **photo** (±15 %, brief 76 method), **assumed**.

| tower | outline | area m² | wall_h | gallery_top | overhang | roof_top | finial | source |
|---|---|---|---|---|---|---|---|---|
| New gate tower (Turnul nou de piatră) | way/253868802 | 172.0 | 18.0 | 22.0 | 0.6 | 34.0 | 1.5 | gallery top = the published 22 m wall top; gallery 4 m (photo A: 90 px at 22.7 px/m); roof top photo A |
| Nebojsza (Turnul Neboișa) | way/253898599 | 110 (read the live area) | 18.0 | 20.0 | 0.4 | 28.0 | 1.0 | eave 20 m and top 28 m photo (brief 76, photos A and C); the gallery band is **assumed** until photo C confirms it; without it, set `gallery_top` = `wall_h` + 0.01 and `overhang` 0 |

Colours (photo A; brief 78 for the tile):

| key | colour | note |
|---|---|---|
| wall | `#B9AE9C` | sunlit stone, photo A (measure the median of a wall box; replace this value) |
| timber | `#5B4130` | gallery boards, photo A (measure) |
| roof | `#CD8864` | tile, brief 78 median |
| finial | `#5C5A55` | as Viscri |

## 4. What a visitor must recognise

From the castle view (`b30 p50 z3.0 c=-606,245`) and from the north (photo A): the gate tower is the tallest spire of the castle, with a dark band under its roof, and it stands above the Buzdugan cone by about 3 m.

## 5. Omit

Windows and bay windows of the gallery, the drawbridge, the bridge piers, crenellations, the Buzdugan corbel band, painted decoration.

## 6. Budget

Each tower under 500 triangles. No new texture.

## 7. Open points

- The bridge on piers (4 or 5 piers; no length or height published) is the next missing part.
- Crenellations and the corbel band of Buzdugan: a part type for a crenellated parapet does not exist yet.
