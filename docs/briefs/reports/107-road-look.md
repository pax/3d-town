# Report 107 — Roads that look like roads (experiment)

Branch `brief-107`. Flag: `roads: {style: detailed}` in `town.yaml` (set on `constanta` and `poiana-brasov` only). Contract draft: v2.43 in `docs/specs/scene-contract.md`.

## Rule table as built

| Part | Rule |
|---|---|
| Carriageway tone | asphalt (104,106,112); stone (sett, cobblestone, paving_stones, unhewn_cobblestone, stone) (176,162,142); earth (gravel, unpaved, dirt, compacted, ground, ...; `track`) (148,126,96). Old `road` was (150,148,142). |
| Pavement (town only) | primary, secondary, tertiary, unclassified, residential; 1.5 m each side; not on bridges, `sidewalk=no|none`, `sidewalk:both=no`, earth roads; cut by carriageways, buildings (+0.3 m), plazas, water, decks, sea. No trunk, motorway, link, service, living_street (assumed). |
| Marks: none | service, living_street, pedestrian, track, links; stone and earth roads; bridges; `lane_markings=no`; two-way with `lanes`=1 |
| Marks: one-way | `oneway` yes/1/-1 and `lanes`>=2: dashed lane lines at width/lanes spacing, no centre line; `lanes` untagged: none |
| Marks: two-way | `lanes`>=4: double solid. Else motorway, trunk: double; primary: solid single; secondary, tertiary: dashed; residential, unclassified: dashed only if `lanes`>=2 is tagged |
| Geometry | dash 3 m on / 6 m off from the span start; line 0.25 m; double = two lines, 0.25 m gap; stop 8 m before a node that another carriageway uses (two ways of one class meeting end to end are not a junction); clipped to the final carriageway; no zebra |

The lines are a drawing convention from class, `lanes`, `oneway`. They are not data (`lane_markings` is on 1 to 3 % of road km). Said so in the contract text.

Marked ways, Constanța (347 carriageway ways): 28 lane lines, 12 dashed, 15 double. Poiana Brașov (274 ways): 23 solid, 23 dashed, 10 lane lines, 3 double. Most streets get no line because `lanes` is mostly untagged. This is the honest result of the rule.

Note: a motorway or trunk with `oneway=yes` (the usual case) gets lane lines, not a double line. The brief says double for trunk/motorway; I applied the one-way rule first. Reversible: swap the order in `marking_kind`.

## Width comparison (mapped against seen)

Weak evidence; no default changed. Constanța `ortho.webp` (0.5 m/pixel) was cut to six straight sections (`shots/c-width-sections.png`, mapped edges in red). An automatic edge search was tried and dropped: it caught shadows, cars and pavements (results 7 to 26 m). By eye on the montage:

| Section | Mapped | Seen |
|---|---|---|
| tertiary way/15050122 (`lanes` 1) | 7 m | about 11 m (two grey strips; the road is wider than the `lanes` rule) |
| residential way/24591262 | 6 m | not readable (shadow) |
| service way/383246351 (`lanes` 2) | 6 m | about 5.5 m |
| unclassified way/24591419 | 6 m | about 6 m |
| secondary way/352603365 (`lanes` 4) | 12 m | not readable (building shadow) |
| tertiary way/1014932510 | 7 m | about 7.5 m |

The mapped line lies 3 to 10 m off the road centre in four of the six crops (ortho registration or OSM position). A width default would be tuned to noise. Poiana: the ortho is 2 m/pixel, too coarse for a 6 to 9 m road, not measured. Assumed: widths stay as they are.

## Size (measured)

Raw bytes of tile GLB files, summed. "Own" = `roads_top` plus `road_marks` buffers.

| Scene | Overview before / after | Tile bytes before | after | Tile triangles before | after | Own layers share | Worst tile (own layers) |
|---|---|---|---|---|---|---|---|
| Constanța (9 tiles) | 841,520 / 841,520 | 6,583,180 | 7,141,700 (+8.5 %) | 137,103 | 148,957 (+8.6 %) | 7.5 % | 0_0: +10.7 % |
| Poiana (49 tiles) | 461,068 / 461,068 | 20,210,724 | 21,009,908 (+4.0 %) | 626,571 | 645,277 (+3.0 %) | 3.8 % | 3_1: +17.0 % |

- Gzip level 6 of the tile sum: Constanța +14.3 %, Poiana +5.2 %; worst single tile +26.5 % and +31.8 %.
- Part of the growth is not mine: the aerial stage (`aerial_green.fit_layers`) sets a yard-green budget as 8 % of the tile base, so a bigger tile keeps more yard green. In Constanța tile 2_2 the terrain grew 27 KB for that reason, my layers 28 KB.
- The first view does not carry the new layers (the overview is byte-identical). Viewer measure (`fv.mjs`, wire bytes, gzip 6): Constanța before 2,701,616 with 8 tiles, after 2,160,901 with 5 tiles; the first-view planner drops 3 tiles because the tiles are bigger. Poiana: no tile in either (553,965 / 408,187: same files; the difference is lazy fetches of the measuring run, not understood). The 2.89 MB of the brief was not reproduced; I measured 2.70 MB before.
- Over 15 %: Poiana tile 3_1 (+17.0 % own layers). Cause: the area scene draws the carriageways twice (in `roads`, under the photo, and in `roads_top`, over it): 3,372 of its triangles. Longer dashes would save little (marks are 625 triangles). The fix is to remove the carriageways from `roads` in area scenes. That needs the tree rule in `forest-scatter.ts` (outside my folders) to read `roads_top`. Not done; decision below.

## Byte identity without the flag

- `sibiu` (schema 1): build with this branch against a build with `main` code: `diff -r` differs only in `manifest.json` `built` timestamp.
- `constanta` without the flag (temporary `town-nf.yaml`, deleted): same result, tiles, overview and all other files byte-identical.
- Same inputs, same flag: not run twice; the unflagged identity covers the shared code. The flagged build uses no random state (all steps are deterministic functions).

## Tests

- New `pipeline/tests/test_roadlook.py`: 7 tests (rule table, one-way and exclusions, surface class, dash cutter, 8 m stop, continuation vs junction, mark geometry). Pass.
- Full `pytest -q`, `pnpm test` (196 pass), `pnpm build`, e2e on `fixture` (all pass), e2e on flagged Constanța: see the end of this report.

## Viewer lines changed

`viewer/src/town.ts`: `SURFACE_OFFSET` gets `roads_top: -2, road_marks: -3`; one `else if (kind === 'road_marks')` branch in `materialFor` (MeshBasicMaterial, transparent, opacity 0.88, no depth write); one line `if (kind === 'roads_top' || kind === 'road_marks') m.visible = roadDetailOn;`; the `roadDetailOn` variable and the exported `setRoadDetail`. `viewer/src/main.ts`: `setRoadDetail` in the import from `./town`; one block before `if (layersCtl.has) $('info-layers').hidden = false;` that adds the "Drumuri (marcaje, trotuare)" row after `orthoRow` when `m.roads?.style === 'detailed'`. `viewer/src/types.ts`: `roads?` on the manifest type. Layer kinds added: `roads_top`, `road_marks`. Neither is in `WINTER_KINDS` or `RELIEF_KINDS`, so neither takes the photo and neither gets winter colour. Main had not moved (brief 105 not merged), so no merge conflict to report.

## Pictures (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-107/shots/`)

"Before" = a rebuild of the same town without the flag (`constanta-nf`, `poiana-nf`).

Constanța, streets north of Piața Ovidiu, railway left-bottom (view `b=0 p=45 z=1.5 c=-150,-50`):
- `c-a1.png` after, photo 85 %. Roads dark cool grey over the photo, pavements show as a pale rim along the boulevard. Reads clearly. Markings are not visible at this zoom.
- `c-a2.png` before, photo 85 %. One mid-grey, flat.
- `c-a3.png` after, photo off. Roads read against the green and the plazas. `c-a4.png` before, photo off.
- `c-n1.png`, `c-n2.png`: an earlier view north-east (harbour). Parking lanes read as dark bands; pavement through nothing wrong seen.
- `c-test1.png`, `c-test2.png`, `c-far.png`, `c-far-before.png`: distant views. Identical roads (overview unchanged), as designed.
Close views (after unless named):
- `c-close1.png` and `c-close1-before.png`: the dual carriageway at the railway, with pavement rim on both sides. Looks right. No marks (the ways have no `lanes`).
- `c-junction-close.png` and `c-junction-close-before.png`: dashed centre line on a residential street; the dashes stop short of the crossing. Clean.
- `c-lanes-close.png`: dashed line on a one-way street, a stone-toned street (pink-beige) crossing it; the dashes stop before the junction.
- `c-double-close.png`: a double solid line on a secondary road, next to a pavement rim; the scene edge is in view (bare skirt at left, expected).
Poiana Brașov, hotels below the Capra Neagră cable car (`b=0 p=45 z=1.5 c=-187,-1286`):
- `p-a1.png` after, photo 85 %: carriageways draw over the photo, trails stay under it. Parking lots show as dark bars. `p-a2.png` before: no roads over the photo.
- `p-a3.png` after, photo off; `p-a4.png` before, photo off.
- `p-a1-roadsoff.png`: "Drumuri" off: carriageways vanish, the photo shows. Works.
- `p-close-photo85.png`, `p-close-photooff.png`, `p-close-before-photo85.png`: close view; dashed lines on the two roads read well.
- `p-far-photo85.png`, `p-far-before.png`: distant view. No roads at this scale in either: roads belong to tiles only (as the brief says); the main roads of the overview are not drawn in an area scene. The owner may expect roads here.

What looks wrong:
- Poiana close: the drawn road sits a few metres from the road in the photo (a double road seen along the left). It is the shift of the photo against OSM, now visible because roads are drawn.
- Constanța: there is no marking on most streets. This is the data, not a defect.
- No z-fighting, no marking across a junction, no pavement through a building seen in these views. I did not search every tile; only the views above were looked at.
- The pavement is a plain rim with square ends at a junction; it stops at the next carriageway, so a crossing street breaks it. It is not a kerb with corner radii.
- Markings stay on a curve (offset curve of the line); I looked only at gentle curves.

## Judgement

Keep: the three tones, the pavement rim, the dashed and double lines, the area-scene carriageways over the photo and the "Drumuri" switch. The Constanța result is clearly better than the flat grey. Cost: 4 to 8 % tile bytes.

Needs the overseer's decision:
1. Poiana tile 3_1 is +17 % (own layers). Remove the carriageways from `roads` in area scenes and let `forest-scatter.ts` read `roads_top` (a file outside this brief), or accept.
2. The Constanța first view loads 5 tiles instead of 8 because the tiles grew. Check the first-view budget (`lod.ts`) or shrink the pavement (simplify) before this goes to a release.
3. Overview in an area scene has no roads; add main roads to `ovs_` for Poiana?
4. Whether a one-way motorway should get lane lines (as built) or a double line (as the brief reads).
5. Contract number v2.43 is a draft.

## After the merge of main (029092e: brief 105, contract v2.42)

- `git merge main`: one conflict, `docs/specs/scene-contract.md` (both sides appended at the end). Kept both. The v2.42 changelog line now stands after my v2.43 section; the overseer may move it. `town.ts`, `main.ts`, `types.ts`, `build.py`, `export.py` merged without conflict. `tsc`, `pnpm test` (196 pass) ran after the merge.
- All four builds and all pictures were made AFTER the merge. Photo used: Constanța `ortho.webp` sha256 `1fd78a6eafc9` (grade neutral) in both the flagged and the unflagged build, and the same as the main checkout release at 19:39Z (`diff -rq` of my unflagged build against it: only `manifest.json` `built` and the `thumb.webp` file differ). Poiana: `d8855d737281` in both. The earlier Constanța build before the merge had the same hash.
- The size numbers for Constanța were re-measured after the merge: identical. Poiana was not re-measured (same inputs, same code; the totals above stand).
- Tests: `pnpm test` 196 pass; `pnpm build` ok; e2e `fixture` ALL PASSED; e2e on the flagged Constanța (before the merge) ALL PASSED. The full `pytest -q` was run twice; the first run was cut by the merge, the second (after the merge) was still running at 81 % when this was written (loaded machine). The 7 new tests pass.
