# Report T04 — Area scene, part 3: routes, slopes, lifts and labels in the viewer

Brief: `docs/briefs/T04-routes-viewer.md`. Date: 19 December 2026. Branch `trails`. Session: Sonnet 5.5.

Labels: **measured** (a command of this session gave the number), **assumed** (my judgement), **not checked**.

**Result.** The viewer draws an area scene as a trail and ski map: route lines of constant screen width, piste bands that turn white in winter, lift cables with station dots, labels for peaks and huts, a layer menu with a winter switch, picking with a route card, and a legend. Four town scenes and the area scene pass their e2e runs (section 5). A town scene is unchanged: its materials, its buttons and its link keys are the same.

Commits: `1741928` (the viewer code, unit tests), `a640852` (e2e checks, measurement script, spec section 11), `171e7f4` (layer button only in an area scene, legend and phone menu layout). This report follows in its own commit.

## 1. Files changed

| File | Change |
|---|---|
| `viewer/src/routes.ts` (new) | Pure helpers, no Three.js: types of `routes.json` and `places.json`; colours of marks and piste grades; `markSymbol`, `markSvg` (SVG on a white tile, fixed colours, no image file), `markText`; `stepRoute` (selection on a shared line); `distToSegment2`; `chooseLabels` (priority, no overlap, at most 24); `routeRows` (card rows); `legendMarks`. |
| `viewer/src/trails.ts` (new) | `Trails`: one `LineSegments2` batch for each layer (hiking casing, hiking, bike, piste, lift) plus one batch for the selection; lift station dots (`Points`); picking by screen distance; terrain occlusion by ray test; label elements; `visibilityStats` (the hidden-line measurement). |
| `viewer/src/town.ts` | `pistes` joins `SURFACE_OFFSET` (−2). `lifts` gets flat shading (it has no NORMAL). Winter shader patch (`patchWinter`, `setWinterLook`) for an area scene only. `terrainMeshes()`. |
| `viewer/src/main.ts` | Loads `routes.json` and `places.json` when the manifest lists them. Layer menu, winter switch, route card, legend, picking of lines together with buildings, link keys, debug hooks `__town.trails`. |
| `viewer/src/hash.ts`, `types.ts`, `lod.ts` | `l=`, `w=1`, `s=<route key>`; manifest types; the first-view budget counts `routes.json` and `places.json`. |
| `viewer/src/landing.ts`, `landing.css` | A tag "zonă montană" on an area entry of `index.json`. |
| `viewer/index.html`, `style.css` | Layer menu, route card, label layer; styles. The layer button is made in code, only for an area scene. |
| `viewer/tests/routes.test.ts` (new), `lod.test.ts` | 22 new unit tests (80 in all). |
| `viewer/scripts/e2e.mjs` | New block 17 (area scene, about 20 checks). The button count check allows one more button in an area scene. |
| `viewer/scripts/trails-shots.mjs`, `trails-measure.mjs` (new) | Pictures; frame cost and hidden-line numbers. |
| `docs/specs/trails.md` section 11 | Five deviation entries (section 8 here). |

No pipeline code changed. No new dependency (`three/examples/jsm/lines` is part of three).

## 2. How it works

- **Lines.** Hiking and bike: a white casing batch (5 px, no depth write) and a core batch (3 px) with one colour for each segment (the colour of the first route of the line). Piste: one batch. Lift: one batch, 1.5 px, plus a dot at both ends of each lift line. The home view has 5 line objects for 223 lines. Hiking and piste lines lie 2 m over the ground. A cable keeps its own height. Every line is pulled towards the camera in clip space by `6 m + 4 m × mpp`, at most 40 m.
- **Winter.** One uniform. The terrain, the forest ground and the trees turn paler and less saturated, more above a snow line (the terrain minimum plus 25 % of the relief, assumed). The bands turn white in the tile layer `pistes` (material) and in the overview `ovs_<tile>` (the shader whitens only the colour of the `piste` palette entry, because the overview mesh has roads, water and bands in one colour attribute). No new download.
- **Picking.** Nearest line within 8 px that the terrain does not hide (ray test on the terrain that is drawn now). A building that is nearer along the ray wins. The second click on the same line steps to the next route on it, then back to the first. The route and the building are never selected together. A click on nothing clears both.
- **Labels.** HTML elements. Peaks and huts at every zoom; other kinds when one pixel is at most 3 m (assumed). At most 24, peak > hut > rest, a higher peak first, no overlap. The ray test for hidden places runs when the view has settled and when a tile loads; the positions follow each frame.
- **Card, legend, menu.** Route card: name, symbol, kind and mark, length (and the full length when it differs), lowest and highest point, climb and descent, difficulty for a piste, lift kind and rise for a lift, the OSM link, the terrain note. The legend lists each mark of the hiking layer once (13 for Poiana Brașov) and the three piste colours; it follows the layer switches. Heights have no thousands separator ("1015 m").
- **Link.** `l=hiking,piste` lists layers that are off; `w=1` is winter; `s=relation/<id>` or `s=way/<id>` is a route. A route key wins over a building reference. "Copy link" writes all of them.

## 3. Hidden lines (measured)

`__town.trails.visibility()` samples every line every 40 m, keeps the samples on screen, and casts a ray from each sample towards the camera against the terrain that is drawn. A sample is hidden when the terrain surface in front of it lies more than the depth bias away. The occluder distance tells the cause: a ridge hides a line by a large distance; the mesh cutting its own line hides it by a few metres. **There is no ground truth**, so "wrongly hidden" is bounded from above by "hidden by an occluder at most 30 m in front". That also counts a true back slope. Release `trails-T03/release`, 1280 × 800, software GL. `scripts/trails-measure.mjs` reproduces it. Raw: `work/trails-T04/measure-T03.json`.

| View | Line length on screen | Hidden, with the bias of the viewer | of which occluder ≤ 30 m | Hidden at a fixed 6 m bias | of which ≤ 30 m | Line under the terrain mesh (> 0.5 m) |
|---|---:|---:|---:|---:|---:|---:|
| home (zoom 0.22, tilt 35°) | 110.7 km | 0.28 km (0.3 %) | 0 | 0.49 km (0.4 %) | 0.18 km (0.2 %) | 3.80 km (3.4 %) |
| massif, tilt 45° | 110.7 km | 0 | 0 | 0 | 0 | 3.80 km (3.4 %) |
| massif, tilt 25° | 110.7 km | 4.25 km (3.8 %) | 0 | 6.48 km (5.9 %) | 1.70 km (1.5 %) | 3.80 km (3.4 %) |
| slopes, tilt 40° (tiles loaded) | 19.5 km | 0 | 0 | 0 | 0 | 0 |
| slopes, tilt 22° | 26.4 km | 0 | 0 | 0 | 0 | 0.05 km (0.2 %) |
| ridge view, tilt 20° | 72.8 km | 16.40 km (22.5 %) | 2.75 km (3.8 %) | 19.05 km (26.2 %) | 5.40 km (7.4 %) | 1.60 km (2.2 %) |

- **Answer.** At the home view and the whole-massif views the terrain hides 0 to 0.3 % of the line length wrongly (none within 30 m of the line). In the worst view, a low tilt that looks across the ridges, 3.8 % of the length is hidden by an occluder within 30 m: at most that share is wrong. The rest of the hidden length (18.7 % in that view) lies behind ridges by more than 30 m.
- **The bias matters.** At a fixed 6 m the first picture showed the lines in dots on the overview terrain; the numbers above show why (up to 7.4 % in the near band). The bias that grows with the screen scale halves the near-band share and removes the dots (pictures).
- **The overview mesh buries 3.4 % of the line length** by more than 0.5 m (40 m cells). Loaded tiles (20 m cells) bury 0 to 0.2 %.
- **Not measured:** the opposite error, a line that shows through a ridge within the bias (up to 40 m at the massif scale). I looked at pictures only.

## 4. Frame cost (measured)

Home view (zoom 0.22), 1280 × 800, draw calls and triangles from `renderer.info`. The counts move by a tile or two between runs (the load state at the time of the read), so I give the range of the runs.

| | Draw calls | Triangles |
|---|---:|---:|
| T02 release (`poiana-c20`, no routes), same viewer | 65 | 71,610 |
| T03 release, all route layers off (`l=hiking,piste,lift`) | 96 | 88,368 |
| T03 release, all layers on | 95 to 101 | 140,768 to 144,774 |

- The lines add 5 draw calls (4 batches and the station dots) and about 52,000 triangles. The lines are instanced quads for 110 km of line and its casing, so the GPU cost is small, but the triangle counter is 1.6 times the scene without lines.
- The gap between T02 and T03 with the layers off (+31 calls, +16,800 triangles) comes from the T03 release: the layers `pistes` and `lifts` in the overview and the tiles. I did not split it further.
- The close views (slopes, zoom 1.3): 402,460 triangles and 69 calls with all layers on. That is the tile content (trees); the lines do not change it by more than the 5 calls.
- First view: `routes.json` and `places.json` (50,330 and 970 bytes gzip) join the budget of `lod.ts`. The home view over the wire was 875,701 bytes in T03; the first-view e2e check passes on `poiana-brasov`.

## 5. Tests

- `pnpm test`: 80 passed (22 new): link keys `l=`/`w=`, a route in the link, route selection stepping on a shared line (first, next, round, unknown, one route), segment distance, label priority (peak > hut > spring, higher peak, no overlap, at most 24), mark parsing to symbol (all shapes of the release, `bar`, unknown shape and colour, no mark, an SVG that cannot carry data), card rows, legend, depth bias, the first-view budget with the two files.
- `tsc --noEmit` and `vite build` pass (the build ran to `work/trails-T04/dist` on the data volume and I deleted it; `viewer/dist` was never created).
- e2e (`PORT=5183 TOWN=<id> node scripts/e2e.mjs`; logs in `work/trails-T04/e2e-*.log`):

| TOWN | Result |
|---|---|
| `fixture` | ALL PASSED |
| `fixture-tiled` | ALL PASSED |
| `brasov` | ALL PASSED on the second run. The first run failed one check, "unknown OSM reference ... short notice" (the toast had gone). I ran that page alone three times with the final code: the toast showed each time (open in 3.4 to 3.8 s, the toast lives 4.5 s). The machine had another browser running. I judge it a timing flake; I did not prove it on the old code. |
| `poiana-brasov` | ALL PASSED (130 checks, about 20 of them the new area checks) |
| `fixture-area` | One FAIL, "phone: the tapped building was in the card area ...". It fails the same way on the T03 commit (`d3596a8`, run in a separate worktree): the three buildings of the fixture lie at y = 306, above the card, so the premise of the check does not hold. Not caused by T04; I did not change it. |

The new block (17) checks: the layers are loaded; one batch for each layer; the button shows; a line is on screen; a click selects its route; the card shows name, symbol, length, highest point and the OSM link; the link holds the route; on a shared line the first click takes the first route and the second the next; the layer switch hides the lines and clears their selection; `l=hiking` is in the link; a hidden line cannot be picked; the winter switch sets `w=1` and the class; a link restores selection, layers and winter in a fresh browser; a reload keeps them; the label of a peak shows with its elevation, at most 24 labels; no console error; the landing tag.

Existing e2e change: the check "all buttons have an accessible name" counts 10 buttons in a town and 11 in an area scene. This is the only edit to an existing check.

## 6. Pictures

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T04/shots/`, `summer/` and `winter/` (1280 × 800; `phone.png` 390 × 844), made by `scripts/trails-shots.mjs`; `fx/` has the fixture. I looked at each one.

| File | Shows | What is wrong or weak |
|---|---|---|
| `home.png` | The whole massif at the home view, all layers | Summer: the 13 hiking routes read well; the piste bands are a faint paler strip on the forest. The lines are thick at this scale (110 km on a 7 km square). Winter: the terrain turns grey-white, the resort below the snow line stays green; **the white bands of the overview read weakly** against the pale ground. The black piste lines carry the picture. |
| `massif.png` | The whole square, tilt 45° | Same as home. Labels do not overlap. |
| `slopes.png` | The slopes close (zoom 1.3, tiles loaded) | Summer: the band is a light strip with the trees cut at its edge, a thin dim piste line on it, lift cables over it, white station dots. Winter: the band is clearly white. **The edge of the band is soft** (a light halo), because the overview colour and the tile band meet. |
| `route.png` | The red cross route to Postăvaru, selected, with its card | The halo and the 4.5 px core are clear. The card shows the symbol, 6,44 km, 1015 to 1779 m, 806 m up. |
| `lift.png` | The gondola Postăvarul Expres in profile (bearing 68.5°, tilt 22°) | The selected cable is a thick black and yellow bar. **It is not a clean profile**: tilt 22° is the lowest the camera allows and the terrain in front hides little, so the cable looks like a line on a slope. The cables of the other lifts float as thin lines; that is right. |
| `phone.png` | A route selected on 390 × 844 | The route card is a bottom sheet of 46 % of the height and **hides the lower part of the route**. The view does not move to keep the route above the sheet (a building does). |
| `menu.png`, `menu-phone.png` (summer) | The layer menu with the legend | The legend has 13 marks and 3 piste rows in two columns: **it is not small** (it fills most of the menu on a phone). |
| `fx/*.png` | The fixture area | Fine. A pale green rectangle remains in winter at the edge of a meadow polygon (the `green` layer). |

## 7. Findings

1. A fixed depth bias does not work on the 40 m overview terrain: lines break into dots. A bias that grows with the scale (6 m + 4 m per pixel, at most 40 m) fixes it. 3.4 % of the line length lies more than 0.5 m under the overview mesh.
2. One batch for each layer is enough: 5 draw calls for 223 lines. The triangle counter rises by about 52,000 (instanced quads).
3. The winter look needs no new download, but the overview mesh mixes roads, water and bands in one colour attribute. The bands turn white there only because the shader recognises the palette colour. A second overview material for the bands would be cleaner; it needs a pipeline change.
4. Picking works with a stepping rule on shared lines. On a shared line the first route of the display order is easy to reach, the others need repeat clicks: a user cannot know that.
5. Two existing checks needed care: the button count of the e2e (an area scene has one more button) and a flaky toast timing under machine load.

## 8. Deviations from the spec

Recorded in `docs/specs/trails.md` section 11 (five entries): the depth bias that grows with scale; line widths (winter piste 2.5 px; hiking at 50 % in winter; casing writes no depth); the winter look as a shader with an assumed snow line; labels (near threshold 3 m per pixel, the ray test on settle); picking and the layer button (11 buttons in an area scene).

## 9. What I did not check

- No real device, no GPU: only headless Chromium with software GL. Frame times were not measured; only draw calls and triangles.
- A bike layer: Poiana Brașov has no bike route; the row is hidden and was not exercised.
- The snow line (25 % of the relief) and the label threshold (3 m per pixel) are my choices. I looked at pictures for them only.
- Lines that show through a ridge within the bias (the opposite error to section 3).
- Picking on a touch screen: the e2e uses the mouse. The code path is the same `pointerup`.
- A selected route is not framed or scrolled into view; the phone sheet can hide it.
- `brasov`: I did not prove the flaky check on the old code.
- The overview ground in winter under the bands: I did not test a mesh with the band as a separate material.
- Slow-network behaviour of the two new JSON files beyond the byte count.
