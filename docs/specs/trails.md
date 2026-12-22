# Spec T — Area scenes: mountain terrain with trails, ski slopes and lifts

Status: ready for implementation · Author: session `3d-ro-1812-hiking` · 18 December 2026 · Evidence: `docs/briefs/reports/T01-trails-poiana-feasibility.md` (report T01).

Each value carries a label: **measured** (report T01), **published**, or **assumed** (my choice; an agent may propose another value with a measurement).

## 1. What an area scene is

- A scene with `kind: area` in `town.yaml`. The default is `kind: town`. An area scene uses the same folders, the same release shape (schema 2) and the same viewer as a town.
- The content of a town is its buildings. The content of an area is its routes: marked hiking routes, ski slopes, lifts, later bike trails.
- **Invariant:** every scene without `kind: area` builds to the same bytes as before. Each brief of the T series checks this on Brașov and Sibiu.
- First area: `towns/poiana-brasov/`, centre 25.558 E, 45.580 N (measured choice, report T01 §A.0).

## 2. Size, tiles, grid

| Setting | Town | Area | Reason |
|---|---|---|---|
| `size_m` / `tile_m` | 1500 or 2500 / 500 | **7000 / 1000** (49 tiles) | 500 m gives 169 tiles; 2000 m gives tiles of 4.5 to 6 MB (measured). 1000 m is not measured: brief T02 measures it. `size_m` stays an odd multiple of `tile_m`. |
| Terrain grid in tiles (`terrain.cell_m`) | 10 m | **10 or 20 m: T02 measures both and keeps 20 m if the picture holds** | The source is 30 m. A 10 m grid carries 9 nodes for each source cell. |
| Overview terrain cell | 20 m | **40 m** | The overview is 2.99 MB gzip at 6.5 km (measured). |
| Overview forest cones | yes | **no** | They are 20 times too thin to read as forest (measured). |

Targets (assumed): overview at most 1.0 MB gzip; a tile at most 0.8 MB gzip; the first view inside the 3 MB budget of contract v2.9 with at least the centre tile loaded.

## 3. Terrain

- Source: **GEDTM30**. It is bare ground. GLO-30 carries the canopy: +15.6 m median in forest; the 5 × 5 opening cuts the summit by 44 m (measured).
- **Check T1 for an area scene:** compare the medians of GEDTM30 and GLO-30 only on the cells whose centre lies outside the wooded polygons (`natural=wood`, `landuse=forest`). The limit stays ±10 m. Measured outside forest: +3.2 m. When fewer than 200 such cells exist, the check compares all cells with a limit of ±25 m and logs a warning. A town scene keeps the old T1.
- Known limits, accepted: the summit reads 1,780 m against the published 1,799 m; a ski slope has no cut in the ground. Labels show the OSM `ele` value, not the terrain value. No exaggeration of the relief.
- Check T7 (buried buildings): an area scene logs it as information. 13 of 457 buildings lie more than 3 m in the slope (measured). Not a goal of the first release.

## 4. Forest

- Far view: the wooded ground tone only (the forest layer and the overview terrain colour).
- Near view: instanced trees in each tile (`forest_trees`). Since brief T08 the tile file holds no tree: the viewer scatters them from the layers of the tile and the rule of `manifest.forest` (scene contract v2.37). Density, sizes, the cap for each tile and the cut along the bands are the rules below and in section 6. The overview terrain of an area is a height grid, not nodes of the GLB (scene contract v2.36).
- **An area scene has no release-wide tree cap.** The cap is per tile: nominal spacing (14 m), at most 6,000 instances in a 1 km tile (assumed; about 36,000 triangles). The viewer shows trees only in loaded tiles, so the tile rule of the viewer limits the drawn triangles.
- Trees and the forest ground do not cover a piste band (§6).

## 5. Routes: lines in the viewer, not meshes

**Decision.** Routes, piste centre lines and lift cables are polylines in `routes.json`. The viewer draws them as lines of constant screen width (`Line2` of Three.js, already in the dependency). They are not part of any GLB.

Reasons: a 1.5 m strip is invisible when the whole massif is on screen (1 pixel is about 5 m); a route crosses many tiles; the viewer must switch, recolour and highlight routes; the same mechanism later carries GPX tracks and the heat layer. Cost of the alternative (draped strips in tiles with `_FEATURE_ID`): routes vanish at distance, and each tile border cuts each route.

What stays a mesh: paths, tracks and steps as the earth strips of brief 29 (all 127 km, in a route or not); piste bands (§6); pylons (§7).

### 5.1 Which OSM objects

- Hiking: relations `type=route` with `route=hiking|foot`. Members: ways. Only the parts inside the scene square.
- Ski: each way with `piste:type=downhill|connection` is a line. A relation `route=ski|piste` groups its ways into one named run.
- Lifts: each way with `aerialway` in `cable_car, gondola, mixed_lift, chair_lift, drag_lift, t-bar, j-bar, platter, rope_tow, magic_carpet`.
- Bike (`route=mtb|bicycle`): read by the same rule as hiking. Poiana Brașov has none in OSM (measured).

### 5.2 Geometry

- A **line** is one piece of an OSM way inside the scene, cut where the set of routes on it changes. Each line is stored once, also when several routes share it.
- Vertices: the way nodes, plus a sample every 10 m, each with the terrain height (`Terrain.height`) **without offset**. The viewer adds the lift above the ground.
- Simplify in 3D with a tolerance of 0.5 m. Round to 0.1 m.
- A lift cable: vertices at the stations (ground + 4 m) and at each pylon node (ground + pylon height); straight between supports; no sag. Pylon height (assumed): `cable_car` 25 m, `gondola` and `mixed_lift` 12 m, `chair_lift` 10 m, surface lifts 5 m. A way without pylon nodes gets a support every 150 m (surface lifts: every 60 m) on the terrain. Record the lowest clearance of each lift in its record; do not correct it.

### 5.3 Route records

- Hiking mark from `osmc:symbol` (`waycolour:background:foreground…`): `colour` (red, blue, yellow, …) and `shape` (stripe/bar, cross, triangle, dot, circle) from the foreground symbol; keep the raw string.
- `len_m`: length inside the scene. `len_full_m`: the whole relation, when the crop holds it complete; else absent.
- `min_m`, `max_m`: terrain heights along the route inside the scene.
- `chain`: the lines in walking order with a direction flag, when one chain covers at least 90 % of `len_m`; then also `climb_m` and `descent_m` along the chain (sum of height changes after a 50 m running mean; the terrain is a 30 m model). Else absent.
- Piste: `difficulty` (`novice, easy, intermediate, advanced, expert, freeride`, or null), colour by the European code: easy and novice blue, intermediate red, advanced and above black (published convention; assumed for Romania).
- Lift: `lift` (the `aerialway` value), `rise_m` (station to station), `clearance_min_m`.

## 6. Piste bands

- OSM maps all 44 pistes as lines, none as an area (measured). The band is the line with a flat buffer: half width 15 m for `downhill`, 5 m for `connection` (assumed; no width in OSM). A mapped piste area, when one exists, replaces the buffer.
- The union of the bands is one draped surface layer `pistes` in each tile, in the meadow tone, 0.10 m over the terrain. The viewer turns it white in the winter look.
- Subtract the bands from the wooded ground and from the tree scatter. 62 % of the piste length lies in forest polygons (measured), so this cut is what makes the slopes visible.
- A way with `piste:type` does not become an earth trail strip, also when it carries `highway=track|path` (26 ways, measured). Its route line still exists when a hiking relation holds it.

## 7. Lift hardware

- Layer `lifts` in each tile: one square prism for each support (0.8 m side for cable cars and gondolas, 0.4 m else), from the ground to the support height, grey, flat shaded, not pickable.
- Stations are ordinary buildings when OSM maps them as buildings. No station model.

## 8. Places

`places.json`: point features for labels. Kinds and their OSM tags: `peak` (`natural=peak`), `saddle`, `hut` (`tourism=alpine_hut|wilderness_hut`), `shelter`, `spring`, `viewpoint`, `cave`, `station` (lift station, named), `parking` (named only). Each with name, `ele` when tagged, position, terrain height.

## 9. Viewer

- An area scene shows a layer menu: **Trasee turistice**, **Pârtii**, **Instalații pe cablu**, **Biciclete** (only when a bike route exists), and the switch **Iarnă**. Link key `l=` lists the layers that are off; `w=1` is the winter look.
- Line look: hiking routes in the mark colour, 3 px with a white casing; piste lines in the difficulty colour, 2 px, shown with the layer Pârtii; lift cables dark grey, 1.5 px, with a dot at each station. A line with several routes takes the colour of the first route in the order of `routes.json`.
- A line must stay visible on the ground at each zoom, on the overview terrain and on a loaded tile. It must be hidden behind a ridge. Method (suggested): lift of 2 m plus a depth bias in clip space.
- Winter look: `pistes` white, the terrain and forest ground lighter and less saturated above the resort base; hiking routes dimmed. Summer look: piste lines thin and dimmed, the band in the meadow tone.
- Picking: a click near a line (8 px) selects its first route; a second click on the same line steps to the next route on it. A selected route shows all its lines highlighted. Buildings stay pickable; the nearer hit wins, and a line within 8 px wins over terrain.
- Card of a route: name, mark (drawn symbol), kind, length inside the scene (and the full length), lowest and highest point, climb and descent when present, the OSM link, the note "Înălțimi din modelul de teren de 30 m".
- Labels from `places.json`: peaks with elevation and huts always; the other kinds when near. At most 24 labels on screen; a peak wins over a hut, a hut over the rest.
- Camera: `home_camera` may carry `target: [x, z]`. The orbit target follows the terrain height under it.
- URL: `s=relation/<id>` or `s=way/<id>` selects a route.

## 10. Outside sources (owner rule, 2026-12-18)

- The release of the T02 to T04 briefs uses OSM only.
- A track from its author (the owner's GPX, community members, an operator) is a clean source. Record the author and the permission.
- A track from Trailforks, Komoot or a similar platform is derived data, also after simplification. Each use needs the owner's yes. It lives in a separate file (`routes-extra.json`, later brief), carries its source in each record, and is named in the credits. Agents do not fetch from these platforms.
- The owner's Strava history: own export only; a separate overlay; off in a public release by default.

## 11. Deviations

Each entry names the brief, the measurement and the reason. A line in section 2 to 9 that an entry changes carries no other edit.

- **T02: overview of an area, two rules that section 2 does not state.** (1) Each overview terrain node takes the mean colour of a 3 × 3 stencil over its cell (`tiled.OVERVIEW_SOFT_TAPS`). Reason: the land cover colour was read at the node alone, and a 40 m cell turned each forest edge into a stair of 40 m steps (picture note 6 of report T01). The edge now blends over one cell. Cost: none in bytes. (2) Water narrower than 6 m drops out of the overview (`OVERVIEW_AREA_WATER_MIN_M`): streams are 2.5 m wide, and draped on 40 m cells they broke into dashes. Measured: overview gzip 936,755 B → 790,408 B; `ovs` parts 168 KB → 45 KB (gzip of the part alone). Roads stay as before (class `tertiary` and above already).
- **T02: `zoomMin` of an area is 1.2 × tile_m / size_m** (0.171 for 7,000 / 1,000), not 0.7 × (0.1). Measured: at 0.1 the whole square filled 36 % of the screen width; at 0.171 it fills about 60 %.
- **T02: GEDTM30 window.** The pinned window of T01 covers 6.5 km. The 7 km scene needs 7.15 km. The fetch pinned a second window named by its bounds (`gedtm30_poiana-brasov_window_b27da7e9.tif`, 215,089 B, sha256 `d661e7c1…`). Both entries are in `sources.lock.json`.
- **T02: the tile cap of section 4 never binds at 14 m spacing.** The densest tile holds 5,100 trees against the cap of 6,000 (measured). The cap is code and test, and it protects a denser setting. It does not change this release.
- **T02: tile of 1,000 m, `cell_m` 20.** Measured against 10 m: tile gzip 235 to 393 KB against 626 to 882 KB (three tiles of 10 m exceed 0.8 MB); overview gzip 790 KB against 2.61 MB; build 37 s against 86 s. Pictures: ridge line, buildings and roads do not differ. The release keeps 20 m. Section 2 stays as written.
- **T03: the crop is not changed.** Report T01 says that `-S types=multipolygon` drops the route relations. This is wrong for the build crop. Measured (`osmium extract --strategy=smart -S types=multipolygon` on the pinned PBF, box 7.12 km): the crop of Poiana Brașov holds 62 relations with `type=route`, 26 of them `route=hiking`, 7 `route=ski`. The relation keeps its full member list, but only the member ways that touch the box are in the crop (E8: 10 of 1,188 member ways). `-S types=multipolygon,route` is not needed, and it would pull complete long-distance relations (measured on a 14 km × 12 km box: 24,160 ways against 9,163). `len_full_m` is written only when the crop holds every member way: 9 of 24 hiking routes here. The others have no `len_full_m`.
- **T03: a ski relation gives a line to each member way**, also to a way without `piste:type`. Measured: 3 such ways (a track and two paths, 1.2 km) in the relations Sulinar and Subteleferic. Reason: section 5.1 says that the relation groups its ways into one run, and without them the length of Sulinar is 30 % under T01 (2.76 km against 3.93 km). Only a way with `piste:type` gets a band (section 6). The release holds 47 piste lines: 44 with `piste:type` and 3 members.
- **T03: `len_m` of a line and of a route is the horizontal length** (map length, no slope). Reason: the check against the T01 table compares map lengths (all 28 relations within 0.8 %, after the point above; 26 of them within 0.3 %). The slope length is about 3 % longer on a 14° mean slope (assumed from the geometry, not measured).
- **T03: a name is required for a place.** A place without `name` is dropped. Measured in the 7 km scene: 26 places, 0 viewpoints (T01 counts 5 viewpoints, none named), 1 spring of 4. Two places of one kind with the same name within 60 m are one (a station way and its node): 7 stations remain.
- **T03: `stats.routes`.** `trees` is the number of forest trees that the piste bands removed (1,869 of 225,898 before the cut). `line_km_by_kind` is added. `by_kind` counts lines.
- **T03: where a road, a square or water crosses a piste band, the band has a gap.** Reason: `pistes` and `roads` lie at the same height (0.10 m), and the viewer cannot place one over the other. Measured: the drawn band is 513,846 m². A tree whose centre lies within 2 m of a band is removed (assumed: a crown is 2.6 to 3.8 m wide).
- **T03: a way with `piste:type` gives no earth strip** (as section 6 says). Side effect, measured: the release holds 224,029 trees after the cut, 225,719 in T02. The cut removes 1,869. The 26 piste ways that were strips no longer take trees from the scatter (+179). The tree sizes come from one random series for the whole release, so the size of every tree changes (all 49 tiles differ from T02).
- **T03: routes with several routes on one line.** Display order: a route with a mark first, then the network (`lwn`, `rwn`, `nwn`, `iwn`), then the OSM number. So E8 (no mark) comes after the local routes.
- **T03: a route has a chain only when one chain covers 90 % of its length.** Measured: 20 of 24 hiking routes have a chain. The four others leave the scene square and come back (two separate groups; the largest group holds 53 to 66 % of the length). The chain is an Euler trail of the largest group when one exists, else the longest shortest path.
- **T04: depth bias grows with the screen scale.** Section 9 suggests a lift of 2 m plus a depth bias. The viewer lifts hiking and piste lines by 2 m (a lift cable carries its own height) and pulls every line towards the camera by `6 m + 4 m × mpp` along the view direction, at most 40 m (`mpp` = metres of ground for one pixel). Reason: the overview terrain has 40 m cells and cut a line into dots at a fixed 6 m bias (picture note in report T04). Cost: at the whole-massif scale a line shows through a ridge that lies less than 40 m in front of it. Measured shares are in report T04 section 3.
- **T04: line widths.** Hiking: 3 px core and 5 px white casing (1 px of casing on each side). Piste: summer 1.5 px at 50 % opacity; winter 2.5 px at full opacity (section 9 says 2 px). Lift: 1.5 px, a station dot at both ends of each lift line. Winter look: hiking lines at 50 % opacity. The casing writes no depth, so core and casing do not fight.
- **T04: the winter look is a shader change, not new geometry.** One uniform (`uWinter`) turns the terrain, the forest ground and the trees paler and less saturated, more above a snow line. The snow line is the height of the terrain minimum plus 25 % of the relief, complete over 150 m (assumed; it matches the resort base at about 1,000 m in Poiana Brașov, not measured on the ground). The piste bands turn white everywhere: in the tile layer `pistes` by the material, in `ovs_<tile>` by the vertex colour (the overview mesh holds roads, water and bands in one colour attribute, so the shader whitens only the colour of the `piste` palette entry).
- **T04: labels.** Peaks and huts show at every zoom. The other kinds show when one pixel is at most 3 m of ground (assumed). A place hidden by terrain is hidden when the view has settled (ray test), not on each frame. Labels are HTML elements.
- **T04: picking.** The nearest line within 8 px that the terrain does not hide wins; a building that is nearer along the ray wins over the line. A click that hits nothing clears the route and the building. The route layer button and menu exist only when the release has `routes.json`; the bike row shows only when a bike route exists. An area scene therefore has 11 control buttons, a town has 10.
- **T05: lift supports are added where the cable is under the ground.** Section 5.2 says "do not correct it". Measured (report T03): Postăvarul Expres had a clearance of -0.9 m on a span of 474 m. Rule now: after the supports of section 5.2, a span with a clearance under 3 m and a length of at least 60 m gets a support at its lowest point (height of the lift kind), and the two halves are tested again. An added support is marked `added` in the code and counted in `stats.routes.supports_added`. A span under 60 m keeps its low clearance (platter lifts, 2.4 m at the lowest). Only area scenes are affected.
- **T05: winter look, wooded ground.** Winter ground and trees keep most of their colour where the albedo is dark (wooded ground): snow share x0.3 there, pale blend 0.45 instead of 0.62 on other ground, tree frost 0.2 instead of 0.5, band white 0.99. Reason: the white bands read weakly against pale ground at the massif zoom. Three variants were compared in pictures (`work/trails-T05/shots/wv1..3`). A thin darker band edge was not tried: the overview mesh has no edge data.
- **T05: line order.** Piste lines are drawn first (render order 0), then the white casing of a hiking route (1), then its core (2), then lift cables (3). A hiking route on a piste way is therefore readable in summer and in winter (before: the piste line and the hiking core had the same order, and the black winter piste line hid the hiking line).
- **T05: labels keep a margin and the marker dots.** A label box has a free margin of 3 px, and the marker dot of a placed label counts as an obstacle (before: boxes only, no margin). The test runs on each frame, so a hidden label shows again when there is room.
- **T05: framing of a selected route.** A click on a line moves the view when the route is mostly outside the free area (less than 50 % of its vertices on desktop, less than 95 % on a phone). The free area is the screen right of the route card (desktop) or above the sheet (phone). The view zooms out when the route is larger than the free area. A route that a link names does not move the view.
- **T05: elevation profile.** The card of a route with a `chain` has a profile: distance on x (map length of the chain), height on y from the line vertices in chain order. The chain covers at least 90 % of the route, so the profile can be shorter than the length in the card (Prăpastia Lupului: 5.93 km against 6.44 km).
- **T05: legend.** The legend lists the marks and piste colours of the lines that are drawn in the view now (a line has the colour of its first route). It is rebuilt when the menu opens and 250 ms after the view changes.

## 12. Own tracks as a private heat overlay (brief T06)

- **Input:** a folder of GPX files (`.gpx`, `.gpx.gz`) of the owner. The folder is outside git, for example `towns/<id>/private/tracks/` (git ignores `towns/*/private/`) or a folder on the data disk.
- **Command:** `python -m pipeline tracks <town.yaml> --gpx <folder> [--release <public release>] [--out <release with tracks>] [--trim-ends-m 200]`. A normal build never reads tracks. The release without `tracks.json` is the public release.
- **Processing:** project to the scene; keep the parts inside the square; drop points with a jump of more than 100 m between samples; simplify to 3 m; drape on the terrain; round to 0.1 m. `--trim-ends-m` cuts the first and last metres of each activity (default 200), so that a home address does not show. The activity kind comes from the GPX `<type>` (ride, hike, run, ski; else `other`).
- **`tracks.json`** (schema 1, in the release folder): `{"schema": 1, "private": true, "source": "owner GPX", "activities": N, "tracks": [{"kind": "ride", "year": 2025, "xyz": [...]}]}`. No name, no time stamp, no activity id. The command adds `files.tracks` with `private: true` to the manifest of that release.
- **Viewer:** layer **Urmele mele** in the layer menu, only when the manifest lists `files.tracks`; off by default; link key `k=1`. All tracks in one line batch, 2 px, one hot colour, low opacity with normal blending, so that repeated passes add up to a heat picture. A filter by kind when more than one kind exists.
- **Upload rule:** `scripts/deploy.sh` never sends `tracks.json`, and a release whose manifest lists `files.tracks` is refused without an explicit flag.
- Not in this step: FIT and TCX files (a new dependency), map matching to OSM ways, a count for each route.
- A second, separate layer shows popular segments to friends with a key in the link (brief 108, scene contract v2.44).

### Deviations of brief T06

- **T06: `tracks` writes a copy of the release, never into the public folder.** Section 12 says `--out <release>`. Rule now: the command reads the public release (`--release`, default `viewer/public/towns/<id>`), copies it to `--out` (default `viewer/public/towns/<id>-tracks`, which git ignores), and writes `tracks.json` and the manifest entry there. It refuses `--out` equal to the public folder. Reason: a release with tracks that sits in the public folder can reach an upload by accident. Cost: the copy (28 MB for Poiana Brașov, 2 s). The manifest `id` of the copy is the name of its folder; the manifest also carries `private: true`.
- **T06: the end trim is a circle, not a cut of the ends.** Section 12 says "cuts the first and last metres of each activity". Rule now: every point of the output lies at least `--trim-ends-m` (straight line) from the first and from the last sample of the activity. Reason: a loop that passes home in the middle, or a path that curls near the start, would otherwise show the home address. Cost: a pass near home is removed too (this is the aim). The circle polygon is widened by its sagitta and 0.1 m, so that rounding to 0.1 m cannot move a point inside.
- **T06: order of the steps.** Jump filter, then simplification to 3 m, then the trim circles, then the clip to the square, then a vertex at least every 10 m, then the drape. Reason: a chord of the simplified line must not cut across a trim circle. The 3 m is Douglas-Peucker in two dimensions.
- **T06: jump filter.** A step over 100 m that returns to the old position within 3 samples is one bad sample: it is dropped and the line goes on. Any other jump cuts the line (no segment is drawn across it). Assumed values: 100 m, 3 samples; not tuned on real tracks.
- **T06: the terrain of the drape is re-read from the pinned window.** The command loads the same GEDTM30 window and grid as the build (the T1 test is skipped; the build has passed it). Check: on the 4,355 vertices of the hiking lines of the T05 release, the height from this terrain differs from `routes.json` by 0.09 m at most (rounding).
- **T06: one record for each continuous piece.** `tracks[]` holds one record for each piece of an activity inside the scene (an activity that leaves and enters the square gives several). `activities` counts the activities with at least one piece. The records are sorted by kind, year, coordinates: the order does not depend on file names.
- **T06: opacity depends on the number of activities.** Section 12 says "low opacity". Rule now: `clamp(1.1 / sqrt(activities), 0.1, 0.5)` (5 activities 0.49, 25: 0.22, 100 and more: 0.11 to 0.1). Reason: at a fixed 0.3 the 200-activity picture saturated on every marked route (report T06, picture 200-summer/massif). Draw order 2.5: over the hiking core (2), under the lift cables (3), so that a pass along a marked route stays visible.
- **T06: `deploy.sh`.** The flag is `--allow-private`. It lets a release that lists tracks pass the check; `tracks.json` is still excluded from every rsync step.

## 13. Far view (brief T07)

Status: built, 21 December 2026. Report: `docs/briefs/reports/T07-far-view.md`. Contract: `scene-contract.md` section v2.35. Labels: **measured** (a command gave the number) or **assumed** (my choice).

**Why.** From the home view and wider, the overview showed the land cover as vertex colours on a 40 m grid: the forest edges and the piste bands were blurred, no tree was visible, and the relief was hard to read. A loaded tile showed trees on a square patch with a hard edge.

**Land cover texture (pipeline, part A).**
- The overview terrain pieces `ovt_<tile>` of an area carry one RGBA texture over the scene square: 4 m for one pixel, 1,750 px for 7 km. RGB is the ground colour that a loaded tile shows from above. Alpha is the wooded share (255 = forest ground). The vertex colour is white.
- The classes and their order are those of the tile: bare ground (`scene.ground_colour`), `green` with the piste bands, `forest`, water, then the flat overview surfaces. All water polygons enter the texture, also the streams under 6 m wide: a stream is a faint line and does not break into dashes (the 6 m rule of section 11 still applies to the overview geometry `ovs_`).
- Cost, measured: PNG 263,932 B. Overview gzip 841,663 B → 1,164,219 B (+322,556 B: the PNG and the UV of 49 pieces). This is over the target of section 2 (1.0 MB). The first-view budget of the viewer reads `gzip_bytes` of the manifest, so it accounts for it.
- Colour difference between the overview and a loaded tile, mean of 9 × 9 pixels at the screen centre, tilt 60°, zoom 0.45 against 3.5 (measured): built ground 0.2 %, wooded ground 0.4 %, meadow 0.5 %, piste band 0.4 %, water 0.3 %. Target: under 2 %.
- A town builds to the same bytes: Brașov and Sibiu rebuilt, every file equal to the T02 release (the two manifests differ in fields that other branches added: `thumb_camera`, `info`).

**Canopy grain, relief, contour lines (viewer, part B).** All of it is in the shader hook of the winter look (`patchWinter` in `town.ts`). Only an area scene is patched.
- Grain: one crown for each cell of 14 m (`forest.SPACING_M`), jittered by ±0.4 cell, crown radius 2.6 to 3.8 m (`forest.sizes`). The crown tones are three multipliers of the ground colour, from the cone palette; the ground between the crowns is darker. The overview takes the share from the texture alpha. A loaded tile takes it from the layer `forest` (all wooded); there the crowns are the cone meshes, so the shader draws only the ground between them.
- The pattern fades to its mean tone where one cell is smaller than 3.5 px, and is gone under 1.5 px (screen derivative of the world position), so that it does not shimmer. At the home view (5.5 m for one pixel) the cell is 2.5 px: the grain is faint.
- Mean tone, measured: the first constants (gap 0.62, 0.70, 0.66) gave an overview 2.5 to 3.1 % brighter than the tile with its trees. The overview gap tone is now (0.531, 0.606, 0.558) and the tile gap tone stays (0.62, 0.70, 0.66). Six wooded points spread over the scene, 160 m patch, tilt 80°: difference 0.4 to 0.9 % at 2 m for one pixel, 0.3 to 0.8 % when the grain is fully faded (zoom 0.15). Winter look: 1.6 to 2.2 % (the tile has frost on its cones).
- Patch edge: see part D below (the first version of part B matched only the mean tone; the owner saw cones end on a straight line).
- Hill shading: light from the north-west at 45°, `HILL_STRENGTH` = 0.18 at the top of the file (range ±18 % of the tone). It goes on `terrain`, `green`, `forest`, `pistes`, `roads`, `water`, `rails` and the overview surfaces, so that a band and the ground round it keep one tone.
- Contour lines: layer "Curbe de nivel", off by default, link token `contours` in `l=`. A line each 50 m, a line each 250 m stronger, from the world height plus `origin.elevation`. Part D changed the width, the strength, the colour and the fade rule.
- Winter look: the grain contrast is halved.

**Ground photo (part C, a trial).** Layer "Ortofoto", off by default, link token `ortho`. See `scene-contract.md` v2.35 for the file. The photo replaces the ground colour of every ground material (not on the skirt walls); the grain and the forest cones are off; the hill shading keeps half of its strength. Part D replaced the viewer gain of 1.25 by a colour grade and a shift in the pipeline (see below). The release file is a separate file. A build without `aerial: {ground_photo: true}` has no trace of it. The upload of `ortho.webp` needs the owner's yes: AIGA has not confirmed the licence of the service (`docs/data-sources.md`).

**Deviations from the brief.**
- The constant `tiled.OVERVIEW_SOFT_TAPS` and the 3 × 3 stencil of section 11 (T02) are gone: the texture replaces them. The overview forest tone (`forest_tone`, 0.90 and noise) no longer applies to an area.
- The skirt of the overview terrain is white (not the terrain palette colour), so that the texture does not turn it black. In the picture it is dark green, not brown as before.

**Part D: four fixes (brief T07 follow-up, 2026-12-21).** Labels: **measured** or **assumed**.
1. *Tree patch edge.* The viewer keeps a mask of the loaded tiles (`LOOK.loaded`, a 256 × 256 byte texture over the scene, filled by `setLoadedMask` each time a tile joins or leaves). Each texel in a loaded tile holds the distance to the nearest tile that is not loaded, as a share of `EDGE_FADE_M` = 180 m. A scene edge is not an edge: only an edge that borders an unloaded tile fades. The vertex shader of the instanced cones (`forest_trees`) reads the mask at the cone origin and scales the cone to nothing, staggered by a per-cone hash (no alpha blending). The ground shader of the layer `forest` reads the same mask and brings in the crown pattern of the overview over the same 180 m. Shadows of the cones do not fade (the depth material is not patched; assumed to be invisible at this distance).
   The overview crowns changed shape: a six-sided cone seen from above, darker than the ground between the crowns (as the cones are), light in the tip and on the north-west side, dark on the south-east side, with a shadow on the ground to the south-east (`CROWN` in `town.ts`). The tones were re-solved so that the mean stays: crowns 0.40 to 0.56, gap 0.60, 0.68, 0.63. Mean tone against the tile with trees, six points, 160 m patch (**measured**): 0.1 to 0.4 % at zoom 0.585, 0.2 to 0.8 % at zoom 0.15.
   The owner's link at zoom 0.585 loads no tile on a viewport of 2317 × 1290 (m per pixel 1.59, `LOAD_MPP` 1.2); the edge is judged at zoom 1.17 (1600 × 1000) and at zoom 0.8 (2317 × 1290, 1.16 m per pixel).
2. *Contour lines.* 50 m lines: about 1 px, strength 0.45, complete from 6 px between two lines, gone at 4 px. 250 m lines: about 2 px, strength 0.8, complete from 5 px, gone at 3 px. So the far view drops the 50 m lines first. The colour follows the ground luminance: light tan on dark ground (wooded), dark brown on light ground (meadow, snow). Winter needs no special colour.
3. *Skirt.* A wall of the terrain mesh (world normal y under 0.25) takes one flat dark tone (0.10, 0.14, 0.09 before the light) and no effect: no photo, no grain, no hill shading, no contour line. Summer, winter, photo: the same tone. Loaded tile and overview use the same material kind. A thin dark seam stays where the tile terrain and the overview terrain differ in height (the wall shows).
4. *Ground photo.* (a) Colour, in the pipeline (`aerial.grade_ground`): per channel `y = 255 (gain x / 255)^gamma`. Gamma comes from the wooded and the open anchor (limits 0.8 to 1.6); the gain by bisection so that the mean of the wooded ground meets the palette forest colour. The anchors come from the land cover texture (alpha 200 or more = wooded). **Measured** (Poiana Brașov): gain (2.0, 1.7, 1.4), gamma (1.6, 1.2, 1.6). Wooded mean (62, 80, 87) → (86, 120, 76); the palette is (86, 120, 76). Open ground (83, 100, 98) → (130, 155, 92); the palette is (135, 157, 119). The open blue stays low (gamma is clamped; **assumed** acceptable: the meadow reads green). The viewer gain is gone. The numbers are in `manifest.files.ortho.grade`. (b) Position: `aerial.ground_shift` fits the outlines of the OSM buildings at three places (k-means groups); the image takes the mean of the trusted fits weighted by outline points, `ground_shift_mean`; the crop starts that shift away, in whole source pixels (0.5 m). One global shift, not a field: outside the resort there are only 44 and 14 outlines, too few for a field of their own (**assumed**). The shifts are in `manifest.files.ortho.shift_m` and `.fits`.

**Part E: opacity and effects for the ground layers.** All is uniforms in the existing shader hook. No new geometry and no new file.
- Menu (area scene only; a town shows none of it): "Relief" (on by default; slider 0 to 200 %, 100 % = `HILL_STRENGTH`), "Curbe de nivel" (slider 0 to 100 %: line strength), "Ortofoto" (slider 0 to 100 %: the mix of the photo and the stylised ground; below 100 % the land cover and the grain show through; the cones shrink between 40 and 70 % and are not drawn from 70 %) and the switch "Alb-negru" (the photo in grey tones). A slider shows under its entry when the entry is on. The hill shading with the photo at 100 % keeps half of its strength; the share follows the mix.
- Keyboard: a slider is a range input with step 5, an `aria-label` and `aria-valuetext`.
- Link grammar (viewer only, not in the scene contract): in `l=`, a token is `id` or `id:percent`. `contours`, `ortho` (on when named), `relief` (on by default: only a change is written; `relief:0` = off) and `orthobw` (the grey switch, counts with `ortho`). A token without a value means 100 %. Values clamp to 0 to 100 (`relief` 0 to 200). An old link parses as before. Code: `viewer/src/hash.ts` (`encodeHash`, `decodeHash`, `FX_MAX`), tests in `viewer/tests/hash.test.ts`.
## 14. MTB trails in a private copy (owner request, 2026-12-21)

- **Input:** map responses of Trailforks that the owner saved from the browser. `scripts/mtb_trails.py` turns them into `trails.geojson` in a folder that git ignores (one smoothing pass; median shift 0.6 m, maximum 8.4 m on 14 trails). No script contacts Trailforks.
- **Command:** `python -m pipeline mtb <town.yaml> --trails <trails.geojson> --release <release> --out <private copy>`. It clips the trails to the square, drapes them on the terrain of the release, and adds them to `routes.json` of the copy as kind `bike`. It refuses `--out` equal to `--release`. A normal build never reads trails.
- **Private:** the manifest of the copy has `private: true`, so `scripts/deploy.sh` refuses it. `--allow-private` sends it, with the trails (they are in `routes.json`). Use that flag only for a host that asks for a login, with the owner's yes (given 2026-12-21 for `brasov-mtb` on lab.gov2.ro/ro3d). The manifest and the credits name Trailforks.
- **Record:** key `trailforks/<id>`; `source`, `difficulty` (`easy`, `intermediate`, `advanced`, `expert`, `access`) and `colour` (`#rrggbb`) are extra optional fields of a route. The `osm` field of such a line is empty. The grade words come from the symbols of the site; grade 8 (orange, 2 trails) has no word.
- **Table and links:** the button "Lista traseelor" shows when the release has a bike route: filter, sort by column, a click selects and frames the trail. `url` is the page of the trail at the source; the viewer accepts only `https://www.trailforks.com/trails/<slug>/`. A trail with a Trailforks id gets `https://www.trailforks.com/goto/trail/<id>` (the form of the site's own trail list, seen in the page the owner saved); a slug address from a GPX file wins. Do not build an address from the name: common names belong to other trails.
- **Deviation from section 10:** no `routes-extra.json`. The public release and the private copy are separate folders, and each record names its source, so the trails stay separable.
- **Scene:** `towns/brasov-mtb/town.yaml`, 13 × 13 km, not in `towns/index.json`.

## 15. Three massifs (brief T09)

Status: built, 22 December 2026. Report: `docs/briefs/reports/T09-three-massifs.md`. Contract: `scene-contract.md` section v2.38. Labels: **measured** (a command gave the number) or **assumed** (my choice).

- **Piatra Craiului** (`towns/piatra-craiului/`): centre 25.205 E, 45.510 N, 19 km square, 1 km tiles, 361 tiles. A 19 km square holds 97.1 % of the 199 km of local hiking-route ways that touch the ridge (21 km: 100 %; 17 km: 94.4 %) (**measured**, pinned OSM). Outside: Podu Dâmboviței and Rucăr (south), the Moieciu side, the town of Bran, the part of the E8 west of Plaiul Foii.
- **Bucegi** (`towns/bucegi/`): centre 25.440 E, 45.425 N, 19 km square, 361 tiles. It holds 88.6 % of the 197 km of such ways (21 km: 90.4 %) (**measured**). Sinaia (south-east corner) and Bușteni lie inside; the town of Bran lies 0.7 km outside the north edge, Moroeni and the south end of the route Bușteni–Padina–Pietroșița outside the south edge. A 19 km square cannot hold both Sinaia and Bran (Sinaia 45.346 N, Bran 45.516 N: 19.0 km plus the margin): Sinaia was chosen, because the route Sinaia–Omu–Râșnov (44 km) is the longest local one.
- **Munții Făgăraș** (`towns/fagaras-mountains/`): a rectangle, `size_m: [63000, 19000]`, centre 24.7075 E, 45.5975 N, 1,197 tiles. The best 63 × 19 km rectangle holds 76 % of the 610 km of ways of the 63 local routes that touch the crest; a 71 km width adds 1.6 points, a 21 km depth adds 4.5 points (**measured**). The rectangle follows scene contract v2.38.
- **T1 on rock.** The area rule of §3 compares medians on open ground. T09 also compared GEDTM30 with GLO-30 above 1,800 m, on slopes over 30° and over 40°, and at the summits (report T09, table A.3). The median of GEDTM30 lies 2 to 7 m under that of GLO-30 there, 0 to 0.5 % of the cells differ by more than 25 m. Both models read a narrow summit low (La Om −7 m, Omu −5 m, Negoiu −29 m against the OSM `ele`), so a summit label shows the OSM value (§3 holds).
- **Cover texture:** a scene wider than 32 km takes a coarser pixel (v2.38). Munții Făgăraș: 8 m for one pixel, 7,875 × 2,375 px, 3.38 MB PNG.
- **Information layers:** `protected-areas` and `uat-ancpi` give the national park border. In the large scenes they are the biggest part of `layers.json` (Făgăraș: 6.8 MB raw, 2.5 MB gzip; the viewer loads it after the first view). The simplification of 5 m of §11 (v2.27) applies.

## 16. Rectangle by the sea, and a lighter far view (brief 101, Mamaia)

- **Sea on a rectangle.** The sea stage (`sea.py`: `lower_under`, `shore_clamp`; `build.sea_setup`) uses both terrain axes of a rectangular area scene. Before brief 101 it used the x axis twice and failed with an `IndexError`. A square scene gives the same bytes as before (test `tests/test_rect.py`).
- **Photo window of a rectangle.** `aerial.window_bbox` and `aerial.pieces` take the `size_m` pair: the window is the rectangle plus the margin. A square scene gives the same window and the same piece names as before (test in `tests/test_aerial.py`; the 15 pinned windows match).
- **`aerial.source: <name>`** (optional): the name of the pinned photo set (folder and pin keys). The default is the town id. Use it when a scene changes its box and needs a second window: the first set stays pinned. Mamaia uses `mamaia-v2`.
- **`cover_mpp`** (optional, top level, area scenes only; default 4): the pixel size in metres of the land cover texture of the overview (section 13). The manifest records the real value in `files.overview_cover.mpp`; the viewer places the texture by its box and does not read the value.
- **`overview_min_area_m2`** (optional, top level, area scenes only; default 40): a building with a smaller footprint has no volume in the overview. It appears when its tile loads.
- **Measured on Mamaia (5 × 15 km, 16,292 buildings):** first view 4.80 MB with the defaults; 3.43 MB with `cover_mpp: 8` alone; 3.87 MB with `overview_min_area_m2: 150` alone; 2.64 MB with both (overview volumes 14,342 → 6,220; triangles at the home view 325,125 → 237,548). The home view looks the same. At zoom 0.6 to 0.7 the far parts (Năvodari, the edge of Constanța) are visibly sparser until their tiles load. No colour step shows between a loaded tile and the far view at 8 m.
- **Ground photo of a rectangle** (brief 100): `aerial.ground_photo` takes the `size_m` pair. The harbour uses `ground_grade: neutral`, because the palette grade (forest and meadow) turned the quays yellow-green. Contract v2.40.
- **Not done:** the tree and yard-green stage by tile (it reads the whole window and is killed on a window of 18,000 px or more).
