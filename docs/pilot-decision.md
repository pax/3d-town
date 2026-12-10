# A Brașov demo we can build now

Decision summary · 10 December 2026

**Start with a 500 × 500 m scene around Piața Sfatului.** We have enough reusable data to show a convincing town from any direction. The first demo can also show the Ministry of Culture exactly where better surveys would make a difference.

## What changed after the first report

OpenStreetMap rarely records heights in the three centres we sampled. [EUBUCCO v0.2](https://docs.eubucco.com/latest/) supplies an estimated height for many of those same footprints. We downloaded the Romanian regional files and tested the matches.

| Central sample | Eligible outlines missing height and floors | Unique matches | Share |
|---|---:|---:|---:|
| Brașov | 546 | 539 | 98.7% |
| Sibiu | 685 | 676 | 98.7% |
| Oradea | 495 | 87 | 17.6% |

Every matched height was **estimated**. These percentages describe how often outlines matched in small neighbourhood samples. Height accuracy still needs local checks. Keep the source visible when a visitor selects a building.

Build Brașov first. Repeat in Sibiu to see how much work transfers. Use Oradea to test harder cases such as split footprints and missing geometry. This revises the order proposed in the original brief.

## What the other projects teach us

- **Warsaw and Bielsko-Biała** benefit from Polish national surveys. Warsaw combines LiDAR with OSM corrections for features such as spires. Bielsko-Biała starts with detailed building models that already include roofs.
- **London and Prague** draw on public surveying and municipal geometry. These are useful precedents for a Romanian institutional partnership.
- **Manipur** combines open building data with illustrative details. Google's separately published Open Buildings Temporal product used there does not cover Romania.
- **Small SF, Seattle, Mini World and Tiny Rio** use Google-derived visual material. Small SF also uses municipal records for building information. Their published maps do not establish permission for another project to extract geometry.
- **MNML Bucharest** is useful for transit and map navigation. Its precise building-height rules remain unverified.

## Google and the Ministry

Build the independent demo first. If Google geometry would materially improve it, seek written permission **before extraction**. The [standard EEA terms](https://cloud.google.com/terms/maps-platform/eea) restrict extraction and derived content. We found no general private-demo exception. [EEA service changes](https://developers.google.com/maps/comms/eea/map-tiles) also exclude Photorealistic 3D Tiles for affected new Romanian-billed projects.

The strongest request to the Ministry is an introduction to the holders of three specific datasets.

1. **Municipal floor counts.** Brașov's strategic noise study used residential GIS records. Ask for the original counts, including missing values, before the study applied defaults.
2. **City geometry.** Ask the funded digital twin team what it expects to deliver and whether simplified public models can be included in the reuse terms.
3. **Heritage surveys.** Ask the National Heritage Institute for elevations and roof sections. The local monuments foundation reports laser scans of Turnul Alb and sections of the fortifications. One cleared exterior model would make a strong demonstration of the improvement over an estimate.

Access and redistribution rights remain unconfirmed. The [detailed partner notes](height-sources.md#what-to-ask-the-ministry-and-city-for) include source documents and a Romanian introduction.

## What the first demo should show

Use Three.js to display a prebuilt GLB with real terrain, OSM streets and courtyards, procedural Transylvanian roofs, shadows and two hand-modelled landmarks, Casa Sfatului and Biserica Neagră. Prefer reviewed heights and floor counts, fill gaps with matched estimates, then use locally checked defaults. Honour the source licences and retain provenance.

Keep the reference prototype's orbit controls, selectable buildings and shareable camera views. Replace its synthetic geography. Save MapLibre, PMTiles and live transit for the wider atlas.

**The first review should take one minute.** Turn the square through 360°, recognise both landmarks from opposite sides, select an ordinary house to inspect its estimated height, then reopen the same view from a shared link on a phone.

## Project files

- [Full research report](romanian-town-maps.md) and [printable PDF](romanian-town-maps.pdf)
- [Height sources, licensing and partnership analysis](height-sources.md)
- [Measured results](evidence/height-matches.json) and [reproduction script](../scripts/audit_heights.py)
- [Earlier briefs and Cartografia prototype](reference/)
