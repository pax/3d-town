# Rotatable maps of Romanian towns

**Research report and build brief · 10 December 2026**

Build a miniature of central Brașov that people can turn through 360°, tilt and explore on a phone. Start at Piața Sfatului. As the viewer turns, the Black Church should pass behind the council house, the roofs should keep their shape, and the slope towards Tâmpa should explain the shape of the town.

> **Recommendation.** Generate a real 3D scene offline and draw it in the browser with Three.js. Take cues for spatial detail from Bielsko-Biała, the visual restraint from London and the colour discipline from the illustrated maps. Spend the first week on one real square.

## The brief for the team

- **Audience.** Residents, visitors and local history projects. Someone should be able to recognise a street, find a landmark and send a friend the exact view.
- **First release.** One roughly 2 × 2 km centre, with a wider, simplified terrain backdrop. Five distinctive buildings, a short walk with saved views, Romanian labels with diacritics, a compass, reset, search, sharing and visible credits.
- **Visual direction.** An orthographic tabletop view. Warm plaster, varied clay roofs, muted trees and legible shadows. Keep streets and courtyards open. Let the skyline identify the town before labels appear.
- **Accuracy promise.** Preserve street layout and mapped footprints. Distinguish surveyed, tagged, inferred and decorative details. This is an illustrated town portrait unsuitable for measurement or planning decisions.
- **Defer.** National coverage, live transit, street-level navigation, photoreal façades, accounts and an editing service. Each adds work before the core visual idea is proven.

## Three decisions that shape the project

**Rotation determines the format.** Four references present a single painted or drawn view. Rio has eight authored directions. The other five use geometry and can change bearing continuously, with different camera constraints.

**Heights determine the workload.** Only 91 of 1,944 building-tagged objects in three central samples have a height or floor count. Budget for inference, landmark modelling and local review from day one.

**Repeatability determines scale.** Allow 28–40 person-days for a public pilot and another 5–10 for a contrasting second centre. These are planning estimates. Measure the second build before committing to a national atlas.

# Five references that redraw geometry

The closest product reference is Bielsko-Biała. London is the smallest useful implementation to study. Warsaw is the clearest published example of the entire data pipeline.

## [Bielsko-Biała](https://bb.jest.pro/) · miniature city

Three.js draws a tiled city. A worker prepares local chunks, while live layers use separate feeds. Polish GUGiK supplies detailed roof geometry, terrain, surface elevations and aerial colour. OSM supplies streets and context. Trees come from surface data. Time, weather and transport sit above the base scene. The public credits explain why the roofs look convincing. Replicating the renderer alone will not recreate that input quality.

**Borrow** the opening composition, shared camera state and seasonal palette. Replace missing Polish-style roof data with Romanian templates and reviewed landmarks.

## [London South Bank](https://brajeshwar.com/misc/london-southbank/) · guided orbit

OSM geometry and Environment Agency heights feed a compact WebGL2 scene built from a single city JSON payload. A sequence of stops moves the camera through the same model. Flat surfaces, directional shadows and repeated windows give modest geometry a readable scale. **Borrow** the walk and the single-scene prototype before adding streaming.

## [Warsaw in voxels](https://p.migdal.pl/warsaw-vibe-voxel/) · free 3D

The [source and pipeline](https://github.com/stared/warsaw-vibe-voxel) combine Polish laser-derived surface and terrain grids, aerial colour and OSM. Python prepares multiresolution binary cells. A Vite-built TypeScript/Three.js viewer builds visible surfaces in workers. One-metre blocks create a consistent style. Thin spires still need special handling. **Borrow** its coarse first view, reproducible preprocessing and treatment of exceptions.

## [Streets of Prague](https://beta.streetsofprague.com/) · street-scale world

The credits identify Three.js, proj4, Leaflet, OSM and detailed IPR Praha municipal layers. Bespoke landmarks, vehicles and street furniture support walking and driving. **Borrow** the split between ordinary buildings and crafted exceptions. Ground-level play would require substantially more façade work and collision geometry.

## [MNML Bucharest](https://mnml.ro/stb) · transport map

A Next.js app presents live vehicles and GTFS routes. The earlier project inspection identifies MapLibre vector mapping with a Three.js layer. Bearing and pitch follow map controls. **Borrow** its geographic alignment and feed separation if transit becomes the main reason to visit.

# Five references built around images

An orthographic image has parallel edges and can look three-dimensional at every zoom. It contains no view of the wall behind a building. A depth layer can hide a passing bus, but it cannot reconstruct that wall when the camera turns.

## [Small SF](https://smallsf.com/about) · illustrated panorama

The author renders Google 3D geometry from a fixed angle, repaints overlapping tiles with an image model, then selects seams where adjacent images agree. OpenSeadragon displays a Deep Zoom image pyramid on demand. Building records, depth and animated traffic are separate layers. **Borrow** its limited palette, clickable records and convincing occlusion. Generate the share image from the same scene visitors explore.

## [Isometric Seattle](https://isometricseattle.fun/) · deep zoom and transit

The page credits a Google 3D render and image-model illustration. OpenSeadragon handles pan and zoom. A separate transit script adds motion. **Borrow** the place shortcuts and the ability to share an exact view. A moving overlay does not imply a movable camera.

## [Mini World](https://miniworld.marceloeduardo.com/) · many cities in one style

A spinning globe selects cities. Individual city illustrations use a WebGL tile viewer with separate height and water layers. The [author’s training notes](https://marceloeduardo.com/pixel-lora-training.html) describe learning a render-to-pixel-art transformation from paired examples using LoRA, a small model adaptation. **Borrow** the cross-town art direction. A trained repainting model still needs consistency checks at seams and across viewpoints.

## [Manipur](https://manipur.oinam.com/about) · illustration by rules

Imphal combines OSM, Open Buildings products and land cover with procedural buildings, vegetation and special landmarks. A Vite-built client displays the fixed view through a Deep Zoom tile pyramid. The author explicitly identifies invented details and invites corrections. **Borrow** this disclosure and the local building types. Both transfer directly to real meshes.

## [Tiny Rio](https://tinyrj.com/) · eight illustrated headings

The public client defines eight image sets, 45° apart. Its WebGL turn code uses a world mesh and neighbouring views to animate transitions. Continuous-looking motion still depends on discrete artwork. **Borrow** optional compass snaps. Eight equivalent sets mean roughly eight times the image production before reuse, with additional review when a roof changes.

**Evidence scope.** Links lead to project credits, author notes, code or public clients. Low-level viewer details also draw on the earlier inspection in `docs/reference`, especially MNML, London and Mini World. Private hosting arrangements and operating costs are unknown. See the [SF](https://news.ycombinator.com/item?id=50603589) and [Warsaw](https://news.ycombinator.com/item?id=50339221) discussions for creator context.

# What the Romanian samples show

Three live OpenStreetMap extracts cover similarly sized central windows, each about 0.6 km². The result changes the order of work. Test height inference before investing in shadows, vehicles or a national tile service.

| Centre | Objects | Height | Floors | Either | Roof shape |
|---|---:|---:|---:|---:|---:|
| [Brașov](https://api.openstreetmap.org/api/0.6/map?bbox=25.584,45.638,25.594,45.645) | 622 | 2 | 31 | 33 (5.3%) | 17 |
| [Oradea](https://api.openstreetmap.org/api/0.6/map?bbox=21.923,47.052,21.933,47.059) | 553 | 1 | 3 | 4 (0.7%) | 0 |
| [Sibiu](https://api.openstreetmap.org/api/0.6/map?bbox=24.137,45.793,24.147,45.800) | 769 | 8 | 48 | 54 (7.0%) | 13 |
| **Combined** | **1,944** | **11** | **82** | **91 (4.7%)** | **30** |

> **1,853 objects lack both height and floor count.** Even a perfect floor-to-height conversion would leave most of this sample unresolved. Roof shape is recorded on just 1.5%.

![Building footprints in the three sample windows. Grey indicates neither tag, teal indicates floors only and orange indicates an explicit height.](evidence/height-coverage.png)

## How to interpret the counts

The maps show closed outlines at a common scale. Each link returns a live XML map window in west, south, east, north order. Count ways and relations with a nonempty building tag other than “no”. Count nonempty `height`, `building:levels` and `roof:shape` independently. “Either” counts overlaps once. Parts tagged only as building parts are excluded.

The API includes boundary-crossing objects and related elements. A physical structure can have several records. A tag may be inaccurate. These counts measure tag presence in responses. They cannot establish footprint completeness, physical building counts, citywide coverage or the accuracy of other datasets.

The companion `docs/evidence/osm-samples.json` records query URLs, counts and response hashes. From the project root run `python3 scripts/audit_osm.py /tmp/town-samples` to fetch fresh extracts into an empty directory or recount cached XML. Live results can change. Raw extracts are excluded from the report. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0.

# A data stack that can travel

Start with sources that can be downloaded, versioned and rebuilt. Treat every higher-resolution layer as an upgrade with its own coverage, date and redistribution checks.

| Need | Preferred input | Fallback and failure mode |
|---|---|---|
| Streets, buildings, water, rail, parks | [Geofabrik Romania](https://download.geofabrik.de/europe/romania.html) OSM PBF. Preserve parts, holes, bridge layers and names. | Compare [Overture Buildings](https://docs.overturemaps.org/guides/buildings/) GeoParquet. It already includes OSM. Add unmatched footprints after overlap review. |
| Ground elevation | Inspect the [ANCPI terrain tile index](https://geoportal.ancpi.ro/hosted_services/rest/services/Descarcare/MNT_tiles/MapServer). Prefer a documented bare-earth grid. | [Copernicus GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) gives regional relief. It is a surface model. Smooth urban artefacts and flatten water locally. |
| Roof and tree elevations | Seek paired ground and surface grids or classified points from ANCPI or a municipality. | [Urban Atlas Building Block Height](https://land.copernicus.eu/en/products/urban-atlas/building-height-2021) is a 10 m candidate where available. Use it for block context. Narrow roofs and towers mix within pixels. |
| Roof form and landmarks | [OSM 3D tags](https://wiki.openstreetmap.org/wiki/Simple_3D_Buildings), permitted local surveys, original Blender models. | Use a few tested roof families. Keep uncertain complex roofs simple. Review skyline exceptions by hand. |
| Trees and public space | Municipal inventories where licensed, OSM trees, parks and pedestrian areas. | [WorldCover](https://esa-worldcover.org/en/data-access) supplies broad classes. Seed decorative trees outside buildings, carriageways, squares and water. |
| Identity and labels | OSM names, reviewed local names, Wikidata IDs and municipal boundaries where licensed. | Use SIRUTA as a locality identifier. A locality code supplies no building age. Keep the scenic crop independent of administrative limits. |

## Which centre should go first?

**Brașov** tests roof silhouettes, courtyards and steep terrain in one view. **Oradea** tests a river, bridges and ornate façades, with a potential regional LiDAR source. **Sibiu** is a useful alternative for testing upper and lower terraces and distinctive dormers. Only 7% of its sample has either tag.

Before expanding, audit the full proposed extent, separately sampling historic streets, housing estates and outskirts. Compare an independent permitted reference against mapped buildings in both directions. Count omissions and duplicates by district.

## The Romanian acquisition question

[ANCPI’s LAKI II description](https://www.ancpi.ro/laki2/) lists terrain and surface modelling in Arad, Bihor, Hunedoara, Alba, Mureș and Harghita. This makes Oradea worth investigating. The project description establishes acquisition objectives. A reusable pair of grids for the centre remains unverified. The terrain catalogue could not be reached directly during this review.

Request one sample tile of each product, survey date, point classes, horizontal and vertical reference, gaps, reuse terms and permission to distribute derived meshes. Check alignment on ten roofs and a bridge before integrating. A bare-earth grid alone cannot recover building heights. Keep the pilot runnable without these files.

# Choose the renderer and the reuse terms together

| Approach | What it buys | When to choose it |
|---|---|---|
| **Three.js with generated meshes** | Continuous orbit, orthographic camera, custom roofs, shadows and picking. The team owns labels and loading. | **Pilot choice.** Best fit for an authored, bounded miniature. |
| **MapLibre GL JS and Three.js** | Vector tiles, labels, geographic camera and map navigation. Custom models must share transforms, depth and terrain. | Choose first if seamless citywide browsing, street search or transit is essential. See the [integration example](https://maplibre.org/maplibre-gl-js/docs/examples/add-3d-tiles-3d-objects-and-models-using-threejs/). |
| **Voxel scene in Three.js** | Free rotation and a strong pixel style. Dense grids need levels of detail. Thin roofs lose definition. | Choose if a real-block comparison favours Warsaw’s look. Build exposed faces only. |
| **[CesiumJS and 3D Tiles](https://cesium.com/learn/cesiumjs-learn/cesiumjs-3d-tiles/)** | Georeferenced streaming, measured city models or hosted photogrammetry. More asset preparation or provider dependency. | Choose for regional flight or a licensed detailed municipal model. Verify local coverage first. |
| **Deep Zoom or multiple headings** | Very rich artwork on modest devices. Fixed images limit camera motion and raise update costs. | Use for a poster, fallback or separate illustrated edition. |

The earlier Track A brief in the project references couples a multi-city atlas to MapLibre, transit and a Next.js shell. Keep that option open by preserving projected source geometry and IDs. A small scene can use Vite and static files. [PMTiles](https://docs.protomaps.com/pmtiles/) is useful for a later vector basemap served over HTTP range requests. It does not generate pitched roofs or replace a 3D scene loader.

## Publication checks

- **OSM and Overture.** Show [OSM attribution](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines) on the map and exports. Keep [Overture source credits](https://docs.overturemaps.org/attribution/). Review downloadable geometry and combined databases under the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). Prepare the applicable derivative database or change files and offer them where required. License software and original art separately.
- **Restricted fallbacks.** [GlobalBuildingAtlas](https://github.com/zhu-xlab/GlobalBuildingAtlas) distinguishes ODbL polygons from noncommercial heights and LoD1 models. [FABDEM v1.2](https://research-information.bris.ac.uk/en/datasets/fabdem-v1-2/) also has noncommercial terms. Exclude both restricted inputs from the general build unless the intended use and combination are cleared.
- **Imagery.** Check [Google’s tile policies](https://developers.google.com/maps/documentation/tile/policies) and applicable service terms before any hosted display. Avoid basing a redistributable offline pipeline on captured tiles. Use original or expressly licensed art. Archive each product’s terms, notices and modification requirements, including Copernicus credits.

# From geographic files to a browser scene

> **Source snapshots → projected features → terrain and building meshes → static files → interactive viewer**

Keep the expensive joins and modelling on the build machine. The browser should be able to display a useful scene after one manifest and one coarse model arrive.

## 1 · Acquire and normalise offline

Use Python, osmium, GDAL/Rasterio, pyproj and Shapely. Add DuckDB Spatial for larger GeoParquet joins. Inspect samples in QGIS. Pin releases, checksums, attribution, licences and build settings. Clip with a buffer so buildings on the edge retain complete rings.

Keep WGS84 for links. Transform source coordinates with their declared datum into a common metric grid such as Stereo 70 (EPSG:3844) where appropriate. Check control points and vertical datums. Subtract a town origin before GPU upload. In Three.js use east for X, elevation for Y and negative north for Z. Test the inverse transform at a known landmark.

## 2 · Build once per town

Repair invalid rings, preserve courtyards, reconcile parts and parents, resolve heights and apply reviewed exceptions. Assign a whole building to one tile by a deterministic interior point. Include its full bounds in culling. Sample a shared terrain grid along adjacent edges. Cut roads consistently and keep bridges above water.

Export a coarse town GLB, detailed glTF binary chunks, a small searchable place index, per-feature metadata and a poster. Begin with a single detailed GLB for the square. Try 250–500 m chunks only when the full centre needs them. Use mesh compression after measuring decode time.

## 3 · Publish one immutable release

| File | Contract |
|---|---|
| `town.yaml` | ID, extent, buffer, source versions, projection, seed, palette, home camera and overrides. Build input. |
| `manifest.json` | Schema version, origin, bounds, credits, overview, tile bounds, detail levels, hashes and byte counts. |
| `tiles/*.glb` and metadata | Batched geometry with stable feature IDs mapped to source, height method and optional landmark text. |
| `places.json` and poster | Search aliases, saved cameras and an accessible fallback on devices without WebGL. |

Use static hosting with object storage and a CDN. Publish hashed assets first, validate them, then switch the short-lived manifest pointer. Keep the previous release for rollback. Rebuild only affected tiles and neighbours after local edits.

## 4 · Draw only what the camera needs

TypeScript, Vite and Three.js/WebGL2 own one camera. Load visible detail near the focus first. Cancel stale requests, evict distant assets and dispose GPU resources. Batch by material, instance repeated trees, cap pixel density and render on demand. Keep a feature lookup for picking after batching. Add worker decoding only if profiling shows stalls.

# Make incomplete data look like the town

## Choose a height and keep its history

1. **Reviewed exceptions.** Give landmark overrides priority. Record the evidence, date and editor. Model towers and attached wings separately. Suppress the underlying generated volume when a custom model replaces it.
2. **Measured or explicitly tagged.** Compare trustworthy local measurements with valid mapped heights. Parse units. For aligned surface and ground grids, subtract ground from surface inside an inset footprint, reject canopy and edge samples, and inspect robust percentiles. Flag large disagreements for review. A roof peak and an eave measure different things.
3. **Floor count.** Start with three metres per ordinary storey, tune by local type, then add a separate roof allowance when appropriate. For example, two storeys and a two-metre roof give an illustrative eight metres. If a valid total height is already eight metres, fit the roof within it. Respect raised parts and minimum heights.
4. **Context and defaults.** Calibrate block estimates against a held-out local sample. Prefer similar nearby buildings of known use. Fall back to a small reviewed set of types such as courtyard house, apartment slab and industrial shed. Never infer a precise historical date from the district.

Keep source ID, raw value, normalised metres, method, confidence, date and override reason. Show “estimated from two floors” or “illustrative height” in the selection card. Hide spurious decimals. Leave unknown historical attributes blank.

## Give the miniature a consistent visual language

**At town scale**, prioritise ridgelines, riverbanks, street widths and the five landmark silhouettes. Use a directional key light, restrained ambient fill and contact darkening. Give the simplified terrain apron a quieter colour so it recedes behind the detailed centre.

**At block scale**, follow the long axis for simple gables, use hips on suitable convex plans and retain flat roofs on slabs. Use a tested polygon roof solver only where it succeeds. Fall back to a shallow cap on difficult courtyards. Step foundations on slopes. Keep windows in a repeating material or shader.

**At landmark scale**, model Casa Sfatului, Biserica Neagră, Poarta Ecaterinei, Turnul Alb and Turnul Negru in Blender. Verify the proposed crop includes them. Align pivots, north and base elevations. Review front and rear silhouettes with a local reader. Place roof colour variation by stable feature ID so it stays fixed when turning.

## One experiment before committing to the style

Render the same 400–600 m square as plain extrusions, pitched low-poly roofs and a voxel variant. Hold camera, sun and colours constant. Capture four bearings and a phone-sized crop. Ask residents to identify the place without labels and point out the first wrong feature. Select the least expensive style that preserves recognition throughout the orbit.

# Roadmap and effort

One experienced web and geospatial developer, with access to local review and basic Blender skills. Estimates include modest landmark work. Procurement delays, commissioned detail and live feeds are outside the range. Each stage ends with a reviewable result.

| Stage | Effort | Deliverable and decision |
|---|---:|---|
| 1. Prove the inputs | 3–4 days | Freeze the Brașov crop. Acquire permitted terrain and footprints. Produce a source register, missing-data map and reference set. Switch to coarse relief if better terrain is unavailable. |
| 2. Turn one square | 5–7 days | Open a real georeferenced block on a phone. Compare three treatments, add one landmark, restore a camera link. Proceed when the square reads clearly from opposite directions. |
| 3. Build the centre | 8–12 days | Extend to roughly 4 km², generate streets, roofs and terrain, finish five landmarks and label estimates. Review seams, floating walls and missing courtyards. |
| 4. Make it usable | 7–10 days | Add touch, keyboard, place search, saved walk, picking, credits and poster. Measure loads and frame times. Introduce chunks or reduced shadows only where needed. |
| 5. Release and rehearse rollback | 5–7 days | Run local review, fix skyline errors, verify notices, publish a versioned build and restore its predecessor in staging. Record costs and limitations. |
| 6. Repeat in Oradea | 5–10 more days | Change configuration, local assets and overrides. Test river crossings and any available paired grids. Log every engine edit and manual hour. |

**Pilot total · 28–40 person-days**, roughly six to eight full-time weeks or 11–16 weeks at 2½ days per week. Two centres total 33–50 person-days. Commissioned landmark work can dominate later towns. Track it separately from automated build time.

## What it costs to operate

For budgeting, multiply sessions by transferred bytes per visit. At 10,000 cold visits averaging 12 MB across a whole session, plan for about 120 GB delivered per month. At 100,000 visits that becomes 1.2 TB. Multiply by the chosen provider’s delivery rate and add requests, storage, builds and any paid data. Cache hits reduce origin traffic.

For storage, multiply packaged size by towns and retained releases. At 150 MB per town, 20 towns and two releases need about 6 GB, excluding raw GIS inputs and backups. These are sizing examples, independent of provider pricing. Labour budget equals person-days times the agreed rate plus external artwork, data and review.

## Expansion rule

After two towns, try a smaller locality with sparse mapping and a district of apartment blocks. Publish a common quality checklist and per-town coverage notes. Move to a spatial database when shared edits or repeated national joins justify it. Add a MapLibre atlas index when users need geographic continuity between scenes.

# Release tests and first work order

Treat the numbers below as proposed acceptance targets. Record measured results with device, browser, network and build version. No production renderer has been benchmarked for this report.

## What a visitor must be able to do

- Turn through any bearing, stop between compass points, tilt from near overhead to an oblique view, pan and zoom without entering the ground. Offer visible buttons and keyboard equivalents for gestures.
- Search “Brasov” and “Brașov” interchangeably. Preserve diacritics on display. Open a building, see the basis of its height, copy a link, then recover the same selection and framing after reload.
- Reach the walk and credits without using the canvas. Respect reduced motion. Provide a labelled poster and an HTML place list if graphics fail. Keep the town usable when an optional feed is offline.

## What the team should measure

| Check | Proposed release gate |
|---|---|
| Recognition | Four of five local reviewers identify the unlabelled centre from two opposing views. Resolve all reported major skyline errors. |
| Geometry | Review eight bearings at two zooms, including tile boundaries, hills and bridges. No duplicate landmarks, sealed principal courtyards or visible terrain cracks on the walk. |
| Height evidence | Inspect 50 stratified buildings against independent permitted evidence where available. Report sample size, median and 90th-percentile absolute error by method. Without a reference, report uncertainty. Every generated building has a method. |
| Loading | On a named mid-range Android phone, cold cache, 10 Mbps and 80 ms latency, target an interactive overview within 5 s in at least 4 of 5 runs. Keep first-view transfer at or below 3 MB. |
| Movement | On the same phone, target a 95th-percentile frame time of at most 33 ms on a scripted 30-second orbit. Check mobile Safari and desktop separately. Repeat ten tours without unbounded memory growth. |
| Rebuild | A clean build from pinned inputs reproduces feature IDs and camera views. Source credits ship with each release. A failed detailed tile leaves the overview usable. |

## Next work order

**Build Piața Sfatului from real coordinates.** Reuse the reference prototype’s controls and palette experiments if useful. Its seeded buildings and synthetic terrain are a design demonstration. Replace its scene input with a real export before judging geographic quality.

Deliver one shareable orbit, one hand-built landmark, a height-source overlay, four comparison views and a phone timing trace. If the result feels generic, correct roof ridges, street space and landmark proportions first. If it is slow, reduce shadows and draw calls before simplifying the town plan.

Only then add optional life. For transport, verify each operator’s licence, route IDs and timestamps. Separate observed positions from timetable estimates and decorative traffic. Hide stale vehicles, keep secrets in a small feed proxy and leave the static scene independent.
