# Building heights for the Romanian town pilot

Decision update · 10 December 2026 · Companion to the [original brief](romanian-town-maps.md) ([PDF](romanian-town-maps.pdf))

**Proceed with Brașov using estimated heights.** The missing OSM tags are real, but a second dataset supplies a useful starting value for almost every ordinary footprint tested there. Spend the first manual modelling time on Casa Sfatului and Biserica Neagră. Use Turnul Alb to demonstrate what an institutional partner could improve.

## What to keep from the reference material

The [Track A brief](reference/romania-3d-town-map-brief-track_a.md) and its Cartografia prototype propose a multi-town atlas with live transport.

Keep continuous orbit, relief, an inspectable building source, deep links, a town configuration and a later transport layer. Reuse the prototype’s controls and compare its palette on real geometry. Its scene generator creates illustrative terrain and buildings. Its coverage percentages and area-to-floor rules lack local validation. SIRUTA identifies localities. It cannot date an individual building.

Use Three.js and prebuilt GLB for the first square. Keep the projected footprints and IDs so MapLibre and PMTiles remain available for the eventual atlas. Prefer Sibiu as the second quick demonstration. Keep Oradea as a deliberate test of difficult data integration.

## What the other maps actually used

| Project | Source of vertical information |
|---|---|
| [Warsaw](https://github.com/stared/warsaw-vibe-voxel) | Polish national GUGiK laser-derived surface and ground grids. OSM helps with spires and newer structures missed by the survey. |
| [Bielsko-Biała](https://bb.jest.pro/) | GUGiK LoD2 buildings already include roof geometry. Terrain and surface grids support ground and trees. |
| [London South Bank](https://brajeshwar.com/misc/london-southbank/) | Environment Agency 2022 heights for buildings and trees, paired with OSM. |
| [Prague](https://beta.streetsofprague.com/) | IPR Praha municipal geometry and terrain, OSM and selected bespoke details. |
| [Manipur](https://manipur.oinam.com/about) | OSM, Open Buildings and Google’s separately released [Open Buildings Temporal](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1). Its listed coverage excludes Romania. Roof appearance is illustrative. |
| [MNML Bucharest](https://mnml.ro/stb) | Earlier inspection identified an OSM-derived vector basemap. Its exact height overrides and defaults remain unverified. Transit positions supply no building heights. |
| [Small SF](https://smallsf.com/about) | Google 3D geometry supplies visual relief and a depth render for movement. DataSF footprints and assessor records supply building information, including displayed heights. |
| [Seattle](https://isometricseattle.fun/), [Mini World](https://marceloeduardo.com/pixel-lora-training.html), [Tiny Rio](https://tinyrj.com/) | Google-derived imagery or 3D renders supply the visual form. Rio uses multiple headings and height-aware transitions. Their public examples provide no general right to reuse Google geometry. |

## A tested open fallback

[EUBUCCO v0.2](https://docs.eubucco.com/latest/) provides height, source and uncertainty fields. Its [licence](https://docs.eubucco.com/latest/license/) is ODbL with listed exceptions outside Romania. Retain the release, attribution and provenance. Plan for applicable database sharing obligations alongside OSM.

| Central sample | Eligible OSM outlines | Any overlap | Unique match | Match rate | Median matched height | Median interval width |
|---|---:|---:|---:|---:|---:|---:|
| Brașov | 546 | 545 | 539 | 98.7% | 12.8 m | 4.5 m |
| Sibiu | 685 | 684 | 676 | 98.7% | 9.6 m | 2.4 m |
| Oradea | 495 | 356 | 87 | 17.6% | 14.8 m | 5.4 m |

All 1,302 matches carry the source flag **estimated**. These percentages measure footprint matching in three small windows. They say nothing about height accuracy or citywide coverage. The [interval width](https://docs.eubucco.com/latest/data-format/uncertainty/) is the model’s upper bound minus lower bound. It is not a measured error. EUBUCCO itself incorporates OSM, so agreement in shape is unsurprising.

Oradea has two separate problems. 139 outlines have no positive-area overlap with a usable candidate. Another 269 overlap but fail the unique match test. Inspect split buildings, omissions, vintage and alignment before transferring values. Avoid assigning the nearest neighbour across a courtyard.

**Method.** Reuse the [original windows](evidence/osm-samples.json). Select valid closed OSM building ways with neither height nor levels and an interior representative point in the window. Exclude relations from this quick check. Compare polygons in EPSG:3035 with positive-height candidates, allowing 100 m around the window. Require intersection area divided by union area of at least 0.65 and a unique qualifying pair in both directions. The original tag audit included relations and boundary objects, so the denominators differ.

**Reproduction.** Run `python3 scripts/audit_osm.py DIRECTORY`. Save [RO11](https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=RO11/RO11.parquet) and [RO12](https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=RO12/RO12.parquet) as RO11.parquet and RO12.parquet in that directory. Run [audit_heights.py](../scripts/audit_heights.py) with the same directory using Python 3.11+, PyArrow, pyproj and Shapely 2. Compare the [results and input hashes](evidence/height-matches.json). Live OSM changes. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and EUBUCCO.

## Rules for the demo

1. Preserve mapped footprints, holes and building parts. Apply reviewed local models first. Then use reliable surveyed or tagged heights, followed by verified floor counts and an explicit conversion.
2. Fill gaps with well-matched EUBUCCO estimates. Store the source polygon ID, match score, interval, release and method. Treat a predicted total as the whole vertical budget when fitting a roof. Inspect towers separately.
3. For unresolved buildings use a local type median or a documented default. Brașov’s [noise study, p. 11](https://brasovcity.ro/file-zone/mediu/harti/zgomot/Raport%201.pdf#page=11) used 3 m per above-ground level and 8 m when levels were unknown. That is a useful last resort for ordinary housing.
4. Add a source-colour toggle and a public “estimated” label. Compare a sample against independent local evidence, including difficult roofs. Enable the viewer to swap improved records without changing the camera or rebuilding unrelated towns.

## Google and a private demonstration

Build the demo with reusable sources now. Seek a separate written licence **before** copying Google-derived measurements or geometry into the independent scene. Under the standard [EEA agreement, §3.3.2](https://cloud.google.com/terms/maps-platform/eea), extraction, caching and creating derived content are restricted. See also the [tile policies](https://developers.google.com/maps/documentation/tile/policies) and [consumer Maps terms](https://maps.google.com/help/terms_maps/). No general private-prototype exception was identified. Attribution, repainting, a closed presentation or a future sponsor do not grant those rights.

For a new project with Romanian billing, Google’s [EEA Map Tiles changes](https://developers.google.com/maps/comms/eea/map-tiles) make Photorealistic 3D Tiles unavailable under the affected standard service. For a separate live comparison, check [Google’s hosted 3D Maps](https://developers.google.com/maps/documentation/javascript/3d/overview), local coverage and display conditions. Keep that content out of the independent build. A negotiated exception would need to cover extraction, storage, transformation, public distribution, attribution and continued use after the pilot.

## What to ask the Ministry and city for

| Partner | Concrete first request |
|---|---|
| Primăria Brașov, environment and GIS teams | A small export of the residential polygons and original floor-count fields used for the strategic noise map. Ask how missing values and ground floors are encoded. Request the raw counts before acoustic defaults were applied. |
| City digital team | Ask the [ADR Centru digital twin project](https://www.adrcentru.ro/comunicare/proiecte-europene-pentru-administratii-publice-locale-mai-conectate-cu-cetatenii-din-municipiile-brasov-si-codlea-si-orasul-zarnesti/) about planned geometry deliveries and whether public derivative rights can be included in procurement. Availability remains unconfirmed. |
| Ministry of Culture and Institutul Național al Patrimoniului | Introductions, monument IDs, measured elevations, roof sections and restoration drawings for five landmarks. The heritage archive (the former link, laviitor.patrimoniu.ro, was found compromised on 2026-12-11; see [data sources](data-sources.md), section 5.6) is a starting point. Ask for a reviewer and rights-holder contacts. |
| Fundația Monumentelor Istorice Brașov | Its [2024 activity report](https://fmibv.ro/files/RAPORT_ACTIVITATE_FMI_2024.pdf#page=3) records scans of Turnul Alb and sections of the fortifications. Request a simplified exterior model or dimensions and clearance from the relevant contributors. |
| ANCPI and local survey partners | One aligned bare-earth and surface tile, acquisition date, coordinate system and vertical datum. Check actual availability and redistribution terms. |

Ask for a 500 m pilot area, a single landmark and written permission to simplify, combine, host downloadable meshes, publish screenshots and retain the result. If raw surveys cannot be released, ask for a cleared exterior shell or a table of eave and ridge heights. Keep ownership and personal records out of the request.

**Suggested Romanian introduction**

> Pregătim o hartă 3D interactivă a centrului Brașovului, pe care publicul o va putea explora din orice unghi. Pentru un prim exemplu în jurul Pieței Sfatului, ne-ar ajuta contururile clădirilor și numărul de niveluri, fără date despre proprietari. Pentru un monument, de exemplu Turnul Alb, ne-ar fi util un model exterior simplificat sau un releveu cu înălțimile principale. Ne puteți indica deținătorii datelor și condițiile în care putem adapta și publica modelele rezultate pe web, cu indicarea sursei? Putem prezenta o versiune preliminară și marca explicit înălțimile estimate.
