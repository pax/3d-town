# Report 139: landmarks and life for Yogyakarta (2026-12-25)

Branch `brief-139`. Nothing is pushed or uploaded. Evidence and numbers for each building: `docs/specs/landmarks-ten-places.md` section 35.

## 1. Buildings

| Building | Triangles | Evidence | Verdict | Faults |
|---|---:|---|---|---|
| Tugu Pal Putih | 912 | 3 photos, published 15 m | Very good. White, gold, railed island, on the crossing. | The panels are plain frames. The turn angle of the square is assumed. |
| Bangsal Pagelaran | 1,480 | outline, 4 photos (front and 3/4) | Good. Open hall, red two-tier roof, front gable on four columns. | No green ceiling detail, no reliefs. The two rear wings are assumed. |
| Taman Sari (bathing court) | 862 | OSM pools, 3 views toward the tower | Good from above and at 45 degrees. | All photos look the same way. The outer faces and wall positions are assumed (about 2 m). |
| Benteng Vredeburg | 1,386 | OSM ring, 5 photos | Very good. Rampart, four bastions, gate house with portico. The OSM moat on the west shows. | No sentry boxes. The buildings inside are generated. |
| Balairung UGM (Gedung Pusat) | 2,400 | relation/2617237, 1 front and 2 courtyard photos | Good. The ring, the courtyards and the loggia read well. | The loggia side (north) is assumed from the outline and the OSM node "Balairung". Column count assumed. |
| Masjid Gedhe Kauman | 904 | outlines of the hall and the serambi, 3 photos | Good. Three-tier roof, serambi, gate with the clock. | No white front wall. Rear and sides assumed. |
| Stasiun Yogyakarta | 740 | outline, 3 front photos | Good. White art deco front with the clock, barrel roof. | No lettering (orange bar). Side walls and roof lantern assumed. The platform roofs stay generated. |

Left out, because Wikimedia Commons gave no photos from two sides:

- Bangsal Kencana: one exterior view only.
- Bangsal Siti Hinggil: the front only.
- Gedung Agung: five photos, all of the front.
- Gapura Agung of Taman Sari: no photo found. The search was "too busy" for each try.

The owner's own photos of a second side are enough for each of them.

## 2. Joglo and tajug

`composed` can already make them, so no piece was added. A joglo is a `mansard` skirt with a steeper `hip`. A tajug is a stack of `mansard` skirts with a `spire` and a `turned` finial.

One engine change was necessary: an entry with `area_outline: true` stands on an OSM area that is no building (Tugu island, Taman Sari, Vredeburg). Such an outline does not count as a neighbour in the party-wall test.

## 3. Trees (a proposal, nothing downloaded)

The extent has about 800 `natural=tree` nodes (796 in my count of the crop; the brief says 845). The city is much greener.

| Source | Licence | Resolution | Size (HTTP HEAD) |
|---|---|---|---|
| Meta and WRI, High Resolution Canopy Height (AWS open data), tile `310013122.tif` | CC BY 4.0 | 1 m | 206 MB for the tile; a window read is much smaller |
| ESA WorldCover 2021, tile `S09E108` | CC BY 4.0 | 10 m | 47 MB |

Recommendation: Meta canopy height. Read only the window of the scene. Keep canopy of 3 m or more, remove building footprints and roads, and write wooded **areas**. The forest layer of the viewer then plants the trees. Do not make one tree for each pixel cluster: the data does not show single trees.

Not measured: the share of canopy, the size of the window, and the date of the imagery for this place. Check the licence text on the dataset page before the first use. Set `forest.spacing_m` lower than 14 m for this scene, and check the first-view budget.

## 4. Look

- Alun-Alun Utara (`place=square`, `surface=sand`) draws as pale paving. It reads as sand, which is correct. Its two banyans come from OSM and show, but as ordinary small trees. A banyan has a much wider crown; a tree size for `species` or a small model would help.
- Alun-Alun Kidul (`leisure=park`) draws as grass with two trees. This is correct.
- Ring streets are plain grey. They are not loud.
- Kampung lanes: the residential lanes are grey and quiet. The cream footways are the loud lines, for example the circle west of Taman Sari. Proposal: draw footways of this scene in a darker tone.
- Thin grid lines of the terrain mesh show on the flat ground in all views. They make the dense quarters busy. I did not examine the cause. This is worth a task.

No change of look was made.

## 5. Labels

Today an area scene labels only the points of `places.json`. The kinds are `peak, saddle, hut, shelter, spring, viewpoint, cave, station, parking` (contract v2.31). A city has almost only `parking`, so the first view shows car parks. A building name is on the card only, and no kind exists for a sight or a quarter.

The 15 names: Tugu, Stasiun Tugu, Malioboro, Pasar Beringharjo, Benteng Vredeburg, Gedung Agung, Alun-Alun Utara, Kraton, Masjid Gedhe Kauman, Taman Sari, Alun-Alun Kidul, Prawirotaman, Kotabaru, Pakualaman, UGM.

Proposal (contract change first):

1. Add the kinds `sight` and `quarter` to `places.json`.
2. Give the list in `town.yaml` (`labels: [{name, kind, lon, lat}]`). OSM cannot give all 15: it has no `place` node for Prawirotaman or Malioboro.
3. Leave `parking` out of a city area scene.

## 6. Checks

| Check | Result |
|---|---|
| Landmark tests (all files) | 491 passed, 30 skipped |
| Other pytest files | 576 passed, 1 skipped |
| `test_landmarks_139.py` and `test_tiled.py` after the last engine change | 70 passed |
| Two builds of a 1.5 km test scene around the Kraton | same bytes, except `manifest.built` |
| Full city, against `brief-135/release-90` (92,760 buildings in each) | 7 landmark models. 3 parts removed (they are inside a model). No other building changes its height. 4 untagged buildings next to a model change roof shape or eave height, because their old neighbour is gone |
| e2e `TOWN=yogyakarta`, after the merge of `brief-135` (92b5b9d) | ALL PASSED. First view 4.13 MB, limit 4.5 MB for a dense city |

Note: `release-90` is the old build with `overview_min_area_m2` 90 (overview 4.4 MB gzip). The committed `town.yaml` has 130, and this release has an overview of 2.9 MB.

## 7. Release and pictures

- Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-139/release/yogyakarta`. The link `viewer/public/towns/yogyakarta` of this worktree points to it.
- Sheets (photos above, model below): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-139/pics/<key>-sheet.jpg`.
- Viewer pictures: `<name>-viewer-{a,b,top}.png` and `look-*.png` in the same folder.
- Commons: 78 of 80 requests, 16 MB of 40 MB.

## 8. Proposed lines

Backlog:

- `[ ]` Yogyakarta: Bangsal Kencana, Siti Hinggil, Gedung Agung, Gapura Agung need photos of a second side.
- `[ ]` Yogyakarta: canopy from Meta/WRI (CC BY 4.0) as wooded areas; read the window only.
- `[ ]` Area scenes of a city: place kinds `sight` and `quarter`; no parking labels.
- `[ ]` Yogyakarta look: footways darker; terrain grid lines visible on flat ground; wide crowns for banyans.
- `[ ]` Yogyakarta: platform roofs of the station (way/683479758) draw as one solid block.

Activity log:

- `### 2026-12-25 — Brief 139: seven landmark models in Yogyakarta. Release in work/brief-139/release, not uploaded.`
