# 3D town maps for Romania — research report and brief

Dec 10, 2026 · @Alex Popescu

## TL;DR

Build a procedural three.js diorama from open data (OSM + GlobalBuildingAtlas heights + ANCPI terrain), tiled per 1 km and meshed in Web Workers, the way bb.jest.pro and Warsaw-in-voxels do. It is the only approach among the ten that is truly rotatable, legally clean, and repeatable across many Romanian towns.

- **Challenge to the brief: most of the examples do not rotate.** Small SF, Isometric Seattle, Manipur and Mini World are fixed-angle 2D image pyramids (Deep Zoom tiles in OpenSeadragon or a custom WebGL pan/zoom). They look illustrated because an image model repainted every tile. Pretty and rotatable pull against each other; tinyrj fakes rotation by pre-rendering 8 separate maps, one per 45° heading, which multiplies the image cost by 8.
- **The Google 3D Tiles route is legally weak.** The illustrated maps start from Google Photorealistic 3D Tiles rendered offline. Google's Map Tiles policies forbid pre-fetching, caching and extracting content outside the service. For a civic project under gov2.ro, that is a risk you should not carry.
- **Romania's data gap is building heights, not footprints.** OSM footprints are good in county seats; heights are sparse. GlobalBuildingAtlas fills them (3 m raster, LoD1, RMSE 1.5–8.9 m). ANCPI LiDAR (0.5–1 m) exists only for some counties.
- **Recommended first target:** one compact historic centre in a county with ANCPI LAKI II LiDAR (Sighișoara, Târgu Mureș or Oradea), roughly 3 × 3 km, shipped as a static site on Cloudflare Pages + R2, in 6–8 weeks of part-time work. Then templatise the pipeline so each extra town is a config file.

## Teardown of the ten examples

Inspected live in the browser on 10 Dec 2026 (loaded scripts, globals, canvases, network requests), plus each project's write-up or repo where one exists. Five render real 3D you can rotate. Four are fixed-angle image maps. One (tinyrj) is a hybrid.

| Example | Rotates? | Renderer | Base geometry | Look comes from | Serving |
| --- | --- | --- | --- | --- | --- |
| [Small SF](https://smallsf.com/about) | No (fixed 45° iso) | OpenSeadragon 5 + vanilla JS layers (transit, traffic, boats, fog) | Google Photorealistic 3D Tiles, rendered orthographic in a headless browser, 2048 px tiles | GPT Image 2 repaints each tile (2880 px), seams cut along the path where neighbours agree | Deep Zoom WebP pyramid on tiles.smallsf.com; \~9.8 gigapixels; depth render for occlusion of vehicles |
| [Isometric Seattle](https://isometricseattle.fun/) | No | OpenSeadragon + transit.js | Google 3D Tiles (credited ©Google) | Image-model illustration | One DZI of 131,008 × 77,184 px; depth.pack for occlusion; sprites.webp for buses |
| [Mini World](https://miniworld.marceloeduardo.com/) | No | Custom WebGL engine (engine.js, shaders.js); three.js r160 only for the globe | Google Map Tiles 3D renders | Pixel-art repaint; Codex first, then image-to-image LoRAs on FLUX.2 klein 4B trained on 220 → 1,959 render/painting pairs ([write-up](https://marceloeduardo.com/pixel-lora-training.html)) | DZI per city + heights.dzi + water.dzi on tiles.themini.world |
| [tinyrj](https://tinyrj.com/) | Yes, in 45° steps | Custom WebGL2 (turn.js, \~130 KB) | Google 3D renders × 8 headings | Illustrated tiles per heading | While turning, each heading's tiles are draped over a world mesh and cross-faded; at rest it shows the 2D map for that heading |
| [Manipur](https://manipur.oinam.com/) | No | Vite bundle, DZI pyramid | OSM, Google Open Buildings + 2.5D Temporal, ESA WorldCover ([about](https://manipur.oinam.com/about)) | Drawn by code: procedural roofs, trees, paddies; hand-coded landmarks | manipur-tiles.oinam.com (Cloudflare); live flights, Open-Meteo weather |
| [Warsaw in voxels](https://github.com/stared/warsaw-vibe-voxel) | Yes, free | three.js r186 + postprocessing + N8AO, TypeScript, Vite | GUGiK LiDAR DSM 0.5 m + DTM 1 m, OSM, city tree inventory | 1 m voxels in a MagicaVoxel style; windows procedural in the shader | Quadtree of 128² tiles at 1/2/4/8 m, \~15 MB gzipped .bin; meshed in Web Workers; Python + uv pipeline (\~11 GB raw, 26 GB RAM peak) |
| [Bielsko-Biała](https://bb.jest.pro/) | Yes, free (`a=` in URL) | three.js r170, Vite, tileworker | 19 × 24 tiles of 1 km in PL-1992 metres; 105,665 buildings, 1,085,797 trees (counts from manifest.json) | Low-poly procedural, real sun position, seasons, snow | Static JSON + .bin (cars, people, traffic, graves); live buses and weather via /api |
| [London South Bank](https://brajeshwar.com/misc/london-southbank/) | Yes, free | Raw WebGL2, no library (draw.js, 47 KB): shadow map + sky-visibility AO | OSM + Environment Agency LIDAR 2022 heights | Flat-shaded, windows computed along each wall | One delta-encoded city.json (2.4 MB) → one mesh |
| [Streets of Prague](https://beta.streetsofprague.com/) | Yes (a game) | three.js r187, Vite, many code-split modules | OSM + IPR Praha city data | Procedural facades from texture atlas; GLB cars, trams, figures | Static assets + data.streetsofprague.com; Open-Meteo weather |
| [mnml.ro/stb](https://mnml.ro/stb) | Yes (map pitch/bearing) | Next.js + MapLibre GL, three.js r186 layer | OpenFreeMap vector tiles (OSM) | Standard 3D-extruded basemap | Live STB vehicles through its own /api |

Two patterns hold across all ten. The live layers (transit, weather, planes) are what make people stay, and every project leans on a depth or height map so moving objects sit on the right surface and hide behind buildings.

## Three build archetypes

Archetype A wins on rotation, licensing and the cost of adding towns. B wins on charm. C exists to get B's look with some rotation, and it is the most expensive of the three.

|  | A. Procedural 3D (recommended) | B. AI-illustrated image map | C. Hybrid: N headings draped on a mesh |
| --- | --- | --- | --- |
| Examples | Bielsko-Biała, Warsaw, Prague, London | Small SF, Seattle, Mini World, Manipur\* | tinyrj |
| Rotation | Free orbit, tilt, zoom | None, fixed angle | 4 or 8 snapped headings |
| Look | Stylised low-poly, voxel or flat; set by shaders | Hand-painted, the strongest wow | Same as B |
| Geometry source | Open data: footprints, heights, DEM | Google 3D Tiles render, in practice | Google 3D Tiles × N |
| Licensing | ODbL + OGL ROU / CC BY: clean | Google ToS forbids caching and extraction | Same as B |
| Cost per town | Compute only, about €0 | Image API: \~$0.07/frame on a Codex plan; Small SF needed 2,925 tiles for one city | B × N headings |
| Adding town #2 | Config file + rerun the pipeline | Repaint everything | Repaint × N |
| Live layers | Native 3D: real occlusion and lighting | 2D sprites plus a depth map | Hard |
| Main difficulty | Making it beautiful; roofs and facades from sparse data | Seams, style drift, hallucinations (open water) | All of B, plus blending between headings |

\*Manipur is a B-style fixed map drawn by code from open data, not by an image model. That variant is legally clean and reproducible, but still not rotatable.

A middle road worth keeping open: ship A first, then add a B-style illustrated layer later for the hero view only, rendered from your own procedural scene instead of Google's. A Flux/Qwen img2img LoRA, as Mini World did, can repaint those renders without the licensing problem.

## Data options for Romanian towns

Footprints and terrain are solved nationwide. Building heights are the weak layer: use real LiDAR where ANCPI has flown it and GlobalBuildingAtlas everywhere else, and record the source of each building's height.

| Layer | Source | Resolution / quality | Licence | Notes |
| --- | --- | --- | --- | --- |
| Footprints, roads, rail, water, POIs, building:levels, roof:shape | OpenStreetMap (Geofabrik Romania extract) | Good in county seats, patchy in villages | ODbL | building:levels is sparse; roof tags are rarer still |
| Building heights, nationwide | [GlobalBuildingAtlas](https://essd.copernicus.org/articles/17/6647/2025/) (TUM, 2025) | 3 × 3 m height raster + LoD1 polygons; RMSE 1.5–8.9 m depending on continent | Open (check per-layer terms; an ODbL polygon variant exists) | Imagery from 2019; good enough for blocks, too coarse for spires |
| Terrain, nationwide | [ANCPI DTM](https://help.emd.dk/mediawiki/index.php/Romania_Elevation_Model) | 5 m, 10 m, 26.5 m grids, Stereo70 (EPSG:3844) | OGL ROU 1.0 | Fine for a 3 km diorama; smooth river banks, no retaining walls |
| Terrain + surface, high-res | ANCPI LAKI II ([project](https://www.ancpi.ro/laki2/)) | 1 m; Arad, Bihor, Hunedoara, Alba, Mureș, Harghita | Published for reuse; exact licence to confirm | DSM minus DTM gives real building and tree heights |
| Terrain, high-res | ANCPI LAKI III ([project](https://ancpi.ro/laki3/en)) | 0.5 m DTM; Caraș-Severin, Gorj, Mehedinți, Dolj; Suceava, Neamț, Bacău, Vrancea still pending | Same | Open DSM or point-cloud release is not confirmed ([review](https://arxiv.org/html/2606.08876v1)) |
| Land cover, trees | ESA WorldCover 10 m; Sentinel-2 | 10 m | CC BY 4.0 | Scatter procedural trees by class; use OSM natural=tree where it exists |
| Labels, ranking | Wikidata + Wikipedia RO pageviews | n/a | CC0 / CC BY-SA | The Warsaw approach: rank which landmarks get a label |
| Landmarks | Hand-modelled GLB (Blender) or OSM 3D building parts | n/a | Your own | 10–20 per town carry most of the recognisability |
| Live layers | Local transit GTFS / GTFS-RT where published; Open-Meteo; ADS-B; real sun position | Varies | Varies | Brașov RATBV, Cluj CTP and Bucharest STB need to be checked one by one |
| Photoreal 3D | Google Photorealistic 3D Tiles | Highest | ToS forbids [caching or extraction](https://developers.google.com/maps/documentation/tile/policies) | Only usable live through a renderer such as CesiumJS; not as a source for derived art |

**Implication for picking the first town.** LAKI II covers Sighișoara, Târgu Mureș, Alba Iulia, Oradea, Arad and Deva. If ANCPI releases its DSM, those towns get real roof and tree heights, so they are the safest place to start. Brașov and Sibiu fall outside LAKI as far as found, so they would rely on GlobalBuildingAtlas plus OSM levels, which means flatter roofs and guessed towers.

## Proposed architecture and stack

The design is fully static: a Python pipeline bakes each town into versioned binary tiles, and a three.js viewer streams them. Nothing runs server-side except an optional proxy for live data. That keeps hosting close to €0 and makes every town a reproducible build.

&#91;embedded content: architecture · offline pipeline, static tiles, browser viewer\]

Everything left of the store runs offline. A new town is a new town.yaml plus one pipeline run.

**Stack choices and why**

- **Viewer: three.js + TypeScript + Vite.** Four of the five rotatable examples use it (r170–r187), and it fits your JS stack. Raw WebGL2, as London does, is leaner but slower to build. MapLibre + a three.js layer (mnml.ro) is the fastest start and gives a real basemap, but it looks like a map, not a diorama. Keep it as the fallback for a "town atlas" index page.
- **Geometry format: custom quantised .bin per tile** (Warsaw, Bielsko-Biała), or glTF + meshopt if you want tooling. Custom binaries give the smallest payloads; glTF lets you open tiles in Blender to debug.
- **Style: low-poly with flat shading, a real-sun shadow map and SSAO (N8AO).** Hip roofs inferred from footprint shape, a facade palette per town (Brașov pastels, Sibiu red roofs), and windows drawn in the shader from floor height. Voxels are the cheaper way to look good, but they make heights from a 3 m raster look blocky.
- **Pipeline: Python + uv**, with GeoPandas/shapely, rasterio, pyproj and DuckDB-spatial for the OSM joins. Reproject Stereo70 and WGS84 into a local metric grid per town.
- **Hosting: Cloudflare Pages for the app, R2 for tiles**, the same setup as Manipur and Small SF. A Worker proxies and caches live feeds so you never leak API keys.
- **Where Claude Code helps most:** every example's author credits heavy agent use (Small SF's about page is literally written as "I (Claude)"). The pipeline scripts, the shaders and the pre-commit visual regression (Warsaw's `pnpm shot`) all suit agentic iteration.

## Roadmap

Town one takes about 8 part-time weeks. The pipeline MVP (phase 1) is the critical path: once tiles stream, the look and the live layers can move in parallel.

&#91;embedded content: roadmap · 5 phases, 4 gates, part-time estimate\]

The estimates assume one senior developer working with Claude Code, part-time. Phase 2 is where projects like these usually overrun, because beauty is iterative. Time-box it and lean on screenshot diffs.

## Brief, risks and open questions

**Product brief (draft)**

- **What:** an open, rotatable 3D diorama of Romanian town centres, one shared engine and one page per town, with an atlas index. Working title under gov2.ro.
- **For whom:** locals and diaspora (nostalgia and sharing), tourists, urbanism and heritage people (it links to the PUZ finder and monographs work), journalists.
- **Experience:** opens on a postcard view of the centre at the real time of day. Drag to orbit, scroll to zoom, click a building for name, year and use where known. Share a link to any view.
- **Scope of v1:** one town, about 3 × 3 km, desktop and mobile web, RO + EN UI, no accounts, no backend beyond a cache Worker.
- **Non-goals for v1:** photoreal rendering, whole-country coverage, interiors, an editing UI, a native app.
- **Success:** loads in under 5 s on 4G, holds 60 fps on a 2022 mid-range laptop, and gets shared organically (the HN pattern across all ten examples).
- **Principles:** open data only, every source credited on screen, reproducible build per town, the code under MIT and derived data under ODbL.

**Risks**

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Building heights look wrong (GBA error up to \~9 m, flat church towers) | High | Start in a LAKI II town; hand-model landmarks; overrides.json; show height source in the info card |
| It looks like a generic grey extrusion map | High | Budget phase 2 properly; one strong palette and lighting preset per town; study the Bielsko-Biała and London shaders |
| ANCPI licence or DSM availability unclear | Medium | Ask early (phase 0); GBA fallback keeps the project unblocked |
| Pressure to add the illustrated look via Google 3D Tiles | Medium | Decide now that it is out; use img2img on your own renders instead |
| Mobile performance with 100k+ buildings | Medium | Quadtree LOD, merged meshes per tile, instancing for trees, worker meshing, a memory cap as Warsaw does |
| No real-time transit feed for the chosen town | Medium | Simulated traffic on OSM roads, as Small SF and Warsaw do; add live feeds town by town |

**Open questions**

- Which first town? The data favours Sighișoara, Târgu Mureș, Oradea or Alba Iulia (LAKI II LiDAR). Brașov is home, but it has weaker height data.
- Is the LAKI II DSM (or point cloud) actually downloadable, and under which licence? Needs a request to ANCPI.
- Do Brașov, Cluj or Bucharest city halls publish their own 3D city models or LiDAR? Not verified.
- Style choice: low-poly flat, voxel, or a stylised "tilt-shift diorama"? Worth a one-day bake-off in phase 1.
- Should the gov2.ro design system cover the UI chrome?

**Sources**

Pages inspected in the browser or read directly: [Small SF about](https://smallsf.com/about), [Warsaw voxel repo](https://github.com/stared/warsaw-vibe-voxel), [Mini World LoRA write-up](https://marceloeduardo.com/pixel-lora-training.html), [Manipur about](https://manipur.oinam.com/about), [tinyrj](https://tinyrj.com/), [Isometric Seattle](https://isometricseattle.fun/), [bb.jest.pro](https://bb.jest.pro/), [London South Bank](https://brajeshwar.com/misc/london-southbank/), [Streets of Prague](https://beta.streetsofprague.com/), [mnml.ro/stb](https://mnml.ro/stb). Data: [Google Map Tiles policies](https://developers.google.com/maps/documentation/tile/policies), [GlobalBuildingAtlas](https://essd.copernicus.org/articles/17/6647/2025/), [ANCPI DTM summary](https://help.emd.dk/mediawiki/index.php/Romania_Elevation_Model), [LAKI III](https://ancpi.ro/laki3/en), [Romanian LiDAR review](https://arxiv.org/html/2606.08876v1). The Manipur GitHub repo could not be read: the fetch service rate-limited it twice.
