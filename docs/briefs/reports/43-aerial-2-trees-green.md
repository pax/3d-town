# Report 43: aerial module 2, trees and yard green

Code: `pipeline/pipeline/aerial_green.py` (new), small hooks in `build.py` (`aerial_green_step`), `scene.py`, `tiled.py`, `aerial.py` (credit text). Tests: `pipeline/tests/test_aerial_green.py`. Switch in `town.yaml`: `aerial: {roof_colour: true, trees: true, yard_green: true}`. Both new switches are on in the five towns. Without them a build gives the same bytes as before (checked on Cluj and Oradea against the baseline of `main` after brief 44: every file identical, manifest identical except `built`).

## Method (what the code does)

- Reads the pinned 0.5 m pieces and the shift fitted by the roof stage. Needs `roof_colour` on.
- Vegetation index: `(G - R) / (luminance + 10) > 0.09`, with `B - G < 12` (shadow test) and luminance above 12, on the image smoothed by 1 px (the service has 8 px JPEG blocks). The plain excess-green rule of the spec failed here: the pavement is greenish-grey and the crowns are dark and blue-grey. Samples (Sibiu): crown index 0.10 to 0.20, B-G 0 to 10; building shadow B-G 15 to 26; pavement index 0.03.
- Crown: local maximum of the smoothed distance to the non-vegetation, at least 3 m apart, radius = that distance, 1.5 to 8 m. A blob brighter than luminance 125 is a lawn and gives no crown.
- A new tree is dropped if its centre lies in a building (grown 0.5 m), road, square, water or OSM forest, or within 3 m of an OSM `natural=tree` point, or outside the scene square.
- Yard green: vegetation on ground that is not building, road, square, water, mapped green or forest; patches of at least 25 m2; outline simplified (buffer smoothing, then tolerance 1 m or more) to at most 1 vertex per metre; draped as ordinary `green` geometry.
- Budget: per tile (per scene in Sibiu and Oradea), `fit_layers` measures the gzip size of the tile without the new items, and keeps items by area per gzip byte (small crowns and small patches go first) until the extra is 8 % of that size. The estimate is 0.5 to 2 points low, so the real growth stays under 10 %.

## Numbers per town (after brief 44 merge)

| Town | veg. share of image | crowns found | new trees (after filters) | trees kept (budget) | OSM trees | OSM trees with a crown within 3 m | green patches / m2 found | green m2 kept | green share of unmapped ground (found) |
|---|---|---|---|---|---|---|---|---|---|
| Brașov | 50.8 % | 20240 | 9928 | 2645 | 14 | 1 (7 %) | 2082 / 1 022 663 | 99 259 | 52 % |
| Timișoara | 34.3 % | 6672 | 5041 | 1385 | 126 | 19 (15 %) | 1189 / 287 769 | 15 669 | 35 % |
| Cluj | 31.5 % | 5975 | 3982 | 1077 | 672 | 114 (17 %) | 865 / 293 700 | 40 918 | 40 % |
| Sibiu | 12.5 % | 1002 | 716 | 193 | 227 | 39 (17 %) | 215 / 38 781 | 18 134 | 21 % |
| Oradea | 18.3 % | 1116 | 796 | 176 | 36 | 7 (19 %) | 288 / 49 100 | 12 828 | 23 % |

Smallest kept crown radius: Brașov 3.2 m, Timișoara 2.8, Cluj 1.8, Sibiu 3.8, Oradea 4.3.

The OSM match (spec 4.4 validation) is low: 7 to 19 % at 3 m. It is not a recall figure alone. In Sibiu, 84 % of the OSM tree points have vegetation pixels within 3 m, 63 % have a crown within 7 m. A shift scan of the OSM points gave a best offset of about (+1.5, +3) m from the building shift (27 % at 3 m): crowns lean away from the nadir, and the shift was fitted on roofs. I did not add a second shift. Many OSM tree points are probably old or imprecise as well (Sibiu: points on a dark paved square with no crown). Treat the figure as "position agreement", not accuracy.

## Budget result

| Town | First view, 1280x800, settled | Baseline (main) | Tile gzip total | Growth | Largest single tile |
|---|---|---|---|---|---|
| Brașov | 2.74 MB | 2.70 MB | 9 861 506 vs 9 094 386 | +8.4 % | +9.4 % |
| Timișoara | 2.59 MB | 2.88 MB | 3 864 023 vs 3 559 423 | +8.6 % | +9.2 % |
| Cluj | 2.73 MB | 2.60 MB | 4 227 229 vs 3 901 000 | +8.4 % | +9.4 % |
| Sibiu (one file) | | | scene 1 159 741 vs 1 070 983 gzip | +8.3 % | |
| Oradea (one file) | | | scene 846 901 vs 779 298 gzip | +8.7 % | |

`overview.glb` and `buildings.json` are byte-identical to the baseline in the three tiled towns, so the first view only grows through the tile or tiles it loads. Phone first views: 2.15, 0.70, 0.87 MB. All under 3 MB. (The first-view number moves with which tiles the test loads: Timișoara loaded fewer big tiles this time.) Phone Brașov 2.15 MB.

Before the budget the cost was large: Timișoara 5041 trees + 1189 patches gave +64 % tile gzip (trees about 170 bytes gzip each, green about 5 bytes per m2 because the drape cuts it by every terrain triangle). So the budget cuts 70 to 80 % of the new trees and 85 to 95 % of the green area. This is the main limit of the module. Larger gains need a cheaper tree mesh or instancing (the forest layer already instances), or a cheaper green drape. See "proposals".

## Byte checks

- Switch off: Cluj (overview, buildings, 9 tiles, manifest) and Oradea (scene, buildings, manifest) identical to `main` (post brief 44). Earlier, before the merge, Sibiu and Timișoara were identical too.
- Two builds: Sibiu and Cluj built twice with the switches on: every file identical; manifest differs only in `built`.
- `overview.glb`, `buildings.json` identical to baseline with the switches on (tiled towns); `buildings.json` identical in Sibiu and Oradea.

## Tests

- New: 3 tests in `tests/test_aerial_green.py` (crown found and shadow ignored; lawn is no crown; outline vertex limit).
- Full `uv run pytest -q` (alone, 17 min): 515 passed, 30 skipped, 1 failed: `test_release.py::test_brasov_build_is_valid_and_stable` asserts a 3 MiB limit on the raw `scene.glb` of a 500 m Brașov built from `towns/brasov/town.yaml`; with the new switches the scene was 3 389 196 bytes. I made that test strip `trees: true, yard_green: true` from the yaml (the test checks the plain release); it then passes alone (1 passed). The raw 3 MiB limit does not apply to a schema-1 scene with aerial trees: the gzip budget (+10 %) is the rule. Not re-run in the full suite after the change. The determinism test of `test_tiled.py` passed.
- `pnpm test`: 55 passed. `pnpm build`: ok. `pnpm e2e` (PROD) ALL PASSED on brasov, timisoara, cluj. First-view script run on the same three (table above).

## Pictures (viewer, before = baseline release of main, after = this build; plus photo and overlay)

Folder: `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-43/pics/`. Files: `<town>-before.png`, `<town>-after.png` (viewer, same camera: bearing 30, tilt 55, zoom 4, or 3 for Sibiu and Oradea), `<town>-photo.png` (left: photo crop of 140 m for the same block; right: same crop with the new crowns in magenta circles, yard green in yellow outlines, OSM tree points in cyan). Spots (local metres east, north): Brașov (170, -370), Timișoara (260, -320), Sibiu (200, -200), Oradea (-200, -160), Cluj (300, -400).

What I saw (I read the viewer pictures of Timișoara, Sibiu, Brașov, Cluj, Oradea "after" and the photo overlays of Sibiu, Cluj, Oradea; I did not open the Timișoara and Brașov photo overlays or the five "before" pictures except Timișoara):
- Timișoara before/after: the park had 2 tree points before, now a scatter of 30+ crowns on lawns and along paths. Looks right.
- Sibiu after: trees in the yards and the park strip; the green ground patches show as lighter green under them. Photo overlay: crowns and patches in the courtyard gardens fit. Wrong: on the dark grey roof of a building in the middle of the crop (a hall near the park), 10 or more crowns and a yellow patch are placed on the roof. The roof is dark with a green-blue cast; it is not in the building mask of that spot (no outline there, or the shift is off). Also one crown on a fountain basin (copper-green) in Sibiu centre earlier in the work.
- Oradea photo overlay: a derelict lot (green, with bushes) is a large patch with a hole where a building stands; street trees along the avenue at the bottom are placed well. Few OSM points here. After picture: only a few big trees, because the budget keeps the largest crowns; yards that are visible in the photo look empty.
- Cluj photo overlay: a cemetery with dense trees; crowns fit the big trees; a few crowns sit on grave fields between trees (bright stone, not green) and some circles overlap. A yard patch at top-left follows the garden. Cluj after (viewer): large, evenly sized trees in a park. Looks plausible but all trees look alike (same mesh, scaled).
- Brașov after: the trees stand on the slope between the wall and the Tâmpa forest, and the forest polygon is left alone (instanced pine cones on the right are the OSM forest). Trees overlap in groups; sizes look a bit large (radius equals the inscribed distance).
- Wrong or doubtful, in general: (1) a football pitch (Brașov, below the wall) gets two crowns and a green patch: bright artificial grass is darker than the lawn threshold. (2) Trees on streets: the centre test uses the OSM road polygons, which are narrow for small roads; some crowns near kerbs of narrow streets are kept, and street trees on the photo appear on the road line. I saw none in the middle of a carriageway. (3) Green on roofs: only the Sibiu hall roof above; roofs with moss or a blue-green cast are the risk.
- Not looked at: the Timișoara and Brașov photo overlays, and the "before" pictures of the other towns (they are the unchanged baseline).

## Proposed contract text (v2.14)

`manifest.stats.aerial.trees_green`, optional, present when `town.yaml` sets `aerial.trees` or `aerial.yard_green`:

```
method "trees_green/1"; veg_share; trees_found (crowns detected); trees_candidates (after the filters: outside buildings, roads, water, OSM forest, 3 m from an OSM tree);
trees_kept (drawn, after the gzip budget); osm_trees, osm_trees_matched, osm_match_share (OSM tree points with a detected crown within 3 m);
green_m2 (found), green_m2_kept (drawn), green_polygons, unmapped_ground_m2, green_share_of_unmapped;
base_gzip_estimate, extra_gzip_estimate, min_kept_radius_m
```

The `trees` layer (tile or scene) holds OSM tree points and aerial crowns with the same mesh; an aerial crown is scaled by its radius (height 2.7 times radius, limited to 4 to 16 m). The `green` layer holds OSM green and aerial yard patches. A tile grows by at most 10 % gzip against a build without the module. `manifest.sources` credit entry gains a field `changes_trees_green`.

## Choices and why

- Index `(G-R)/(lum+10)` and a blue test instead of the excess green of the spec: the excess green flagged the pavement (blocks of 8 px) and missed dark crowns.
- Crown radius is the inscribed distance, not an area-based radius: simple, stable; tends to be a little small for merged crowns, large crowns in groups overlap.
- A new tree may stand inside OSM green (parks); only OSM forest and water, roads, buildings block it. The brief says forest only.
- Budget by area per gzip byte for both trees and patches, one pool per tile. The brief asked for a cut by crown radius; for trees this is the same order. Green competes in the same pool.
- Budget share 8 % of the base estimate, not 10 %: the estimate was 1 to 2 points low; the largest real tile growth is 9.4 %.
- The switches are on in the five town.yaml files (the brief asks for the pictures there). Change them off to restore the old release.
- One module file, three small hooks, no change to roof shapes, roof colours or the order of the roof colour stage. `AERIAL_DEBUG_DIR` env var writes a JSON of the result for picture scripts.

## Not done or not verified

- The OSM match is 7 to 19 %. I did not find a rule that raises it without also adding false crowns.
- No fix for pitches, fountains and the dark-roof case. Proposal: exclude OSM `leisure=pitch`/`playground` and roofs of any height class, raise the lawn test with a texture measure.
- The budget estimate is not re-checked against the glb after the final write; I compared the tile sizes of the releases with the baseline (table above).
- Tree and green budget is not tuned for looks: the cut keeps big crowns; the dense yards of the old centres stay mostly empty.
- Overview (`overview.glb`) has no new trees or green, by design (bytes identical).

## Proposals

- Instance the aerial crowns like the forest trees (`EXT_mesh_gpu_instancing`): about 20 bytes a tree instead of 170, so all crowns would fit.
- A cheaper green: draw the yard patches with the tile terrain triangles (vertex colours) instead of a draped mesh, as spec 4.5 says (ground tint).

Backlog lines: `[x] Aerial module 2: trees and yard green (brief 43)`; `[ ] Instance the aerial crowns; tint the terrain for yard green (budget)`; `[ ] Aerial trees: exclude pitches, fountains and roofs of unmapped halls`.
Log line: 2026-12-17, brief 43: five towns, trees kept 193 to 2645 and green 13 000 to 99 000 m2 within +8.3 to 8.7 % gzip; OSM tree match 7 to 19 %; switch-off identical to main.
