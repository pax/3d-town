conclusions into `docs/pilot-decision.md`

**We can build a convincing demo without Google Maps.** I found a substantially better source of Romanian building heights and tested it against our three sample towns.

I've added a [follow-up research report](docs/height-sources.md) covering the findings, licensing and potential institutional partnerships.

## 1. The height problem is largely solvable

[EUBUCCO v0.2](https://eubucco.com/) is a European building database that includes machine-estimated heights, floor counts, building types and confidence intervals. Its Romanian data is available under ODbL.

I downloaded the relevant regional datasets and matched their geometry against our existing OSM samples.

| Town | Buildings missing heights* | EUBUCCO matches | Coverage |
|---|---:|---:|---:|
| Brașov | 546 | 539 | **98.7%** |
| Sibiu | 685 | 676 | **98.7%** |
| Oradea | 495 | 87 | 17.6% |

*Eligible individual building outlines in the sampled areas. All matched heights are estimates. These percentages measure matching coverage, not accuracy.*

This makes **Brașov and Sibiu excellent initial candidates**. Oradea needs additional geometry reconciliation.

## 2. What the other projects used

| Project | Height source |
|---|---|
| [Warsaw](https://github.com/stared/warsaw-vibe-voxel) | Polish national LiDAR, supplemented by OSM heights |
| [Bielsko-Biała](https://bb.jest.pro/) | Government LoD2 buildings with actual roof geometry, plus LiDAR |
| [London](https://brajeshwar.com/misc/london-southbank/) | Environment Agency elevation surveys |
| [Prague](https://beta.streetsofprague.com/) | Municipal 3D geometry and terrain |
| [Manipur](https://manipur.oinam.com/about) | Google Open Buildings and estimated heights |
| [Small SF](https://smallsf.com/about) | Google 3D geometry, supplemented by municipal property records |
| Seattle, Mini World, Tiny Rio | Google-derived 3D renders |
| MNML Bucharest | OSM-derived vector mapping, exact height rules unverified |

The Polish projects benefit enormously from their national surveying infrastructure. That's the model worth pursuing institutionally.

## 3. Could we borrow from Google and ask afterwards?

I wouldn't build the demo that way.

Google's [EEA terms, section 3.3.2](https://cloud.google.com/terms/maps-platform/eea), restrict extracting, storing and creating independent datasets from Google Maps content. I found no general private-demo exemption.

There's another complication. Google has made Photorealistic 3D Tiles unavailable to affected new projects with EEA billing addresses. [Google's EEA changes](https://developers.google.com/maps/comms/eea/map-tiles).

We can still approach Google for a specific partnership or licence. Ministry involvement could strengthen that proposal. I'd approach them with an independently built, working demonstration.

## 4. The Ministry of Culture could be genuinely valuable

I found three particularly promising leads.

- **Primăria Brașov already has building floor-count data.** Its [strategic noise study](https://brasovcity.ro/file-zone/mediu/harti/zgomot/Raport%201.pdf#page=11) describes using municipal GIS records and assuming three metres per floor.
- **Brașov has a funded digital twin initiative.** [ADR Centru](https://www.adrcentru.ro/comunicare/proiecte-europene-pentru-administratii-publice-locale-mai-conectate-cu-cetatenii-din-municipiile-brasov-si-codlea-si-orasul-zarnesti/) documents the project. Its future geometry could be useful.
- **Some historical monuments have already been laser-scanned.** The [Fundația Monumentelor Istorice Brașov activity report](https://fmibv.ro/files/RAPORT_ACTIVITATE_FMI_2024.pdf#page=3) mentions Turnul Alb and sections of the fortifications.

The Ministry could facilitate access to architectural surveys, restoration drawings, monument models and institutional contacts. Reuse permissions still need confirmation.

## 5. What I'd keep from the additional specs

The two new report PDFs are identical. The Track A proposal and Cartografia prototype contain worthwhile ideas.

- Keep continuous rotation, terrain relief, procedural roofs and landmark overrides.
- Keep MapLibre and PMTiles as options for the eventual national atlas.
- Use Three.js directly for the first miniature.
- Replace the prototype's synthetic geography and unverified coverage assumptions with real data.
- Postpone live transport until the town itself looks compelling.

## Recommended next step

Build **Piața Sfatului as a 500 × 500 metre demonstration**, combining:

- OSM footprints and streets
- EUBUCCO estimated heights
- Real terrain
- Procedural Transylvanian roofs and façades
- Hand-modelled Casa Sfatului and Biserica Neagră
- Full rotation, shadows and selectable buildings

Then use that demonstration to approach the Ministry, municipalities and Google.

**We have enough data to start independently.** Institutional partnerships could subsequently improve accuracy and accelerate national coverage.

The [updated research](docs/height-sources.md), [measured results](docs/evidence/height-matches.json) and [reusable audit script](scripts/audit_heights.py) are all in the project.