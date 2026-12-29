# Data sources for 3D town maps of Romania

Research document · 11 December 2026 · Brief 10

This document lists every data source that we found for rotatable 3D maps of Romanian town centres. For each source, it gives what the source contains, where it covers Romania, the licence, and how to get it. A matrix then measures the coverage of 66 towns. Use it to choose the next towns and to decide which institutions to ask for data.

**How to read the labels.** Each value has one of these labels:

- **measured**: a script of this project computed it on 11 December 2026. The scripts and their output are in git (see *Method*).
- **published**: a page or a file that we fetched on 10 or 11 December 2026 states it. The URL is next to the value.
- **assumed**: our judgement. We say why.
- **not verified**: we could not confirm it. We give the reason (for example, the host did not answer).

**Terms used in this document.**

- **OSM**: OpenStreetMap, the open map that people edit.
- **EUBUCCO**: the European building stock database, release v0.2. It gives a footprint and an estimated height for each building.
- **Footprint**: the outline of a building, seen from above.
- **DTM**: digital terrain model, the ground without buildings and trees. **DSM**: digital surface model, the top of everything, roofs and trees included.
- **LiDAR**: laser scanning from an aircraft. It gives a DTM and a DSM at 0.5 to 2 m.
- **ANCPI**: Agenția Națională de Cadastru și Publicitate Imobiliară, the national cadastre and mapping agency.
- **INP**: Institutul Național al Patrimoniului, the national heritage institute.
- **LMI**: Lista Monumentelor Istorice, the official list of historic monuments.
- **Urban Atlas**: the Copernicus land products for European cities, made per functional urban area (**FUA**: a city and its commuting zone).
- **ODbL**: Open Database License. You can use the data commercially. You must give credit, and a database that you derive must stay under ODbL.
- **CC BY 4.0**: you can use the data for anything, with credit. **CC BY-NC**: non-commercial use only. **SA**: share-alike.
- **Window**: the 1 × 1 km square around a town centre that the matrix measures.

## 1. Summary

- **Thirteen towns are ready now** for the current pipeline, by the rule in section 2. Besides Brașov and Sibiu: **Sighișoara**, **Cluj-Napoca**, Sebeș, Hunedoara, Gherla, Târgu Jiu, Slatina, Piatra-Neamț, Constanța, Râșnov and Arad (measured). 27 towns need one step and 26 are blocked.
- **EUBUCCO is mostly Microsoft footprints in Romania.** 84.8 % of its 12.6 million Romanian buildings have a Microsoft footprint, not an OSM one, and 99.7 % of the heights are machine-learning estimates (measured). Where a town centre uses Microsoft shapes, the one-to-one match with OSM fails. This is the cause of the Oradea problem (311 of 565 EUBUCCO buildings in the window are Microsoft footprints).
- **An area-weighted height transfer would unblock most "blocked" towns.** In Oradea, 76 % of the untagged OSM outlines are at least half covered by EUBUCCO polygons, against 27 % that match one to one (measured). The same rule would raise Giurgiu from 30 % to 76 %, Roman from 39 % to 84 % and Galați from 41 % to 87 % of buildings with a height. It is a pipeline change, not a data request.
- **The heritage institute already publishes Brașov landmark scans under CC BY 4.0.** 35 downloadable models on Sketchfab, among them Casa Sfatului, Biserica Neagră and Turnul Alb (measured and published). No other town has such models.
- **Urban Atlas Building Block Height 2021 covers 34 Romanian cities** at 10 m, with data from 2020–2022 (measured from the Copernicus catalogue). It is the best open candidate for an independent check of the EUBUCCO estimates (assumed). It needs a free account.
- **Better terrain exists but cannot be downloaded.** ANCPI holds a 1 m terrain model of Brașov city (2008–2009, published in its licence) and LiDAR for parts of 14 counties (LAKI II and LAKI III). The ANCPI download host does not exist in DNS (measured). Ask ANCPI.
- **No Romanian city publishes buildings with heights under an open licence** (published, municipal search). Oradea has one public layer of 275 historic buildings with a height-regime field. Brașov plans a digital twin of its centre (tender in preparation).
- **Google: open datasets yes, Google products by owner decision.** Open datasets that Google publishes under an open licence (Open Buildings) are allowed as a source. They do not cover Romania. Maps imagery, Street View and Photorealistic 3D Tiles: the terms forbid derived data. The owner's decision of 2026-12-18 allows a use only with the owner's yes for that use, with the derived data kept separable (`CLAUDE.md`). The project has fetched nothing from these products (as of report 35).

## 2. Readiness ranking

**Rule** (set after a test on Brașov, Sibiu and Oradea and before the full run; calibrated on the two towns that build today):

- **Ready now**: at least 150 OSM buildings in the window, **height-ready share ≥ 90 %**, and **EUBUCCO footprint area missing in OSM ≤ 5 %**. Brașov (97 %, 0.4 %) and Sibiu (97 %, 1.6 %) pass.
- **One step**: height-ready share ≥ 60 % and missing area ≤ 15 %. The step is one of these: accept the documented default (3 m per level, 8 m without levels) for the buildings without a height, or map the missing outlines in OSM.
- **Blocked**: the rest. Two different causes: too few heights (the match fails), or too many buildings missing in OSM.

The height-ready share is the share of OSM buildings that get a tagged height, a floor count or a one-to-one EUBUCCO match. The window is 1 × 1 km around the centre. All values are measured.

**Ready now (13).** Gherla (100 %), Hunedoara (100 %), Sebeș (100 %), **Sighișoara** (100 %), Târgu Jiu (99 %), Slatina (99 %), **Brașov** (97 %), Piatra-Neamț (97 %), **Sibiu** (97 %), Constanța (94 %), Râșnov (94 %), **Cluj-Napoca** (93 %), Arad (91 %).

**One step (27).**
- Missing outlines between 5 % and 15 % of the area, heights fine: Miercurea Ciuc, Bistrița, Curtea de Argeș, Târgu Mureș, Sighetu Marmației, Botoșani, Odorheiu Secuiesc, Focșani, Târgoviște, Orăștie, Turda, Craiova, Suceava, Alba Iulia.
- Height share between 60 % and 90 %: Iași (90 %), Satu Mare (90 %), Buzău (90 %), Ploiești (89 %), Pitești (88 %), Râmnicu Vâlcea (87 %), Bacău (86 %), București (86 %), Dej (86 %), Timișoara (83 %), Sinaia (81 %), Câmpulung (80 %), Făgăraș (76 %).

**Blocked (26).**
- Many outlines missing in OSM (more than 15 % of the area), heights fine: Câmpulung Moldovenesc, Mediaș, Aiud, Drobeta-Turnu Severin, Zalău, Tulcea, Blaj, Rădăuți, Slobozia, Călărași, Vaslui, Bârlad, Brăila, Alexandria, Cisnădie. Caransebeș and Lugoj have fewer than 150 OSM buildings in the window (OSM is nearly empty there; EUBUCCO has 738 and 550).
- The one-to-one match fails (height share below 60 %): Sfântu Gheorghe, Buftea, Baia Mare, Reșița, Deva, Galați, Roman, Giurgiu, **Oradea** (26 %).

> **Update, 11 December 2026 (brief 14, measured).** The area-weighted transfer is built. In Oradea it gives a height to 51 of 382 unmatched outlines, not the upper bound below: 169 outlines sit under merged EUBUCCO blocks more than twice their size, and the EUBUCCO model grows heights with footprint (those blocks gave a median of 34 m against 17 m for matched buildings). With the transfer and the fill, 61 % of the Oradea scene still has a default height. Read the upper bounds in point 1 as ceilings that the data does not reach.

**What would change the ranking.**

1. **Area-weighted height transfer** (pipeline change): give an untagged OSM outline the EUBUCCO height when EUBUCCO polygons cover at least half of it. Upper bound from the "Half covered" column: Oradea 26 % → 73 %, Giurgiu 30 % → 76 %, Sfântu Gheorghe 59 % → 99 %, București 86 % → 95 %, Iași 90 % → 97 %. The heights would be less certain; store the rule in the provenance.
2. **EUBUCCO footprints where OSM has none** (pipeline change): add EUBUCCO buildings that overlap no OSM building, as plain volumes. It would unblock Mediaș, Câmpulung Moldovenesc, Aiud and the other towns of the first blocked group. These footprints are Microsoft ML outlines (ODbL inside EUBUCCO). They look rougher than OSM outlines.
3. **Landmarks.** Every town needs its landmarks modelled by hand. Only Brașov has open scans (INP). Sighișoara, the best new candidate, has none.

**Suggested next towns (assumed: data readiness plus a recognisable historic centre).** Sighișoara (1,650 buildings, 100 %, UNESCO centre, no FUA and no INP models), Cluj-Napoca (93 %, Urban Atlas 2021, 1,001 buildings), then Sebeș or Târgu Mureș. Oradea stays the hard case; it needs change 1 first.

## 3. All sources at a glance

Status in this project: **in use** (the pipeline uses it), **tested** (we measured it), **candidate** (open and useful, not tested), **request** (it exists, but only an institution can give it), **rejected** (licence or quality blocks it), **unreachable** (the host did not answer).

| Source | Gives | Resolution or accuracy | Coverage in Romania | Licence; can we publish a derived mesh? | Access | Status |
|---|---|---|---|---|---|---|
| OpenStreetMap | footprints, parts, `height`, `building:levels`, `roof:*`, names, Wikidata links, LMI codes | surveyed or traced by volunteers | whole country; 2,826,569 ways with a `building` tag (measured) | ODbL; yes, with credit and share-alike for the database | open download (Geofabrik PBF) | **in use** |
| EUBUCCO v0.2 | footprints, height, floors, type | ML estimate; 95 % interval per building | whole country, 8 region files, 12.6 M buildings (measured) | ODbL; yes | open download, 1 parquet per region | **in use** |
| Overture Maps buildings | footprints (OSM, Microsoft, Esri), `height`, `num_floors`, `roof_shape` | as the source | whole country; heights only where OSM has them | ODbL; yes | open cloud bucket (GeoParquet) | tested (by query) |
| Microsoft Global ML Building Footprints | footprints | ML from imagery 2014–2024 | whole country (107 tiles); heights −1 in the tile tested | CDLA Permissive 2.0; yes | open download per tile | candidate (EUBUCCO already holds most of it) |
| Google Open Buildings v3 and 2.5D Temporal | footprints, heights | 4 m height raster | **no Romania** (Africa, Asia, Latin America only) | CC BY 4.0 or ODbL (v3 page, read 2026-12-19); allowed by the owner decision of 2026-12-18; confirm the licence on the dataset page before first use | — | unusable here (no coverage of Europe) |
| GlobalBuildingAtlas (GBA) | footprints, 3 m height raster, LoD1 models | Europe LoD1 height RMSE 4.1 m (published) | global aim; Romania not verified | heights and LoD1: **CC BY-NC 4.0**; ODbL polygons have no height | download (Hugging Face, mediaTUM) | rejected for heights (non-commercial) |
| 3D-GloBFP | footprints with height (2020) | RMSE 1.9–14.6 m by region (published) | archive "Portugal_Romania_San_Marino" (1.47 GB) | CC BY 4.0; yes | open download (Zenodo) | candidate (second height opinion) |
| GHS-BUILT-H R2023A | average building height | 100 m grid, 2018 | global | reuse with acknowledgement | open download | rejected for buildings (too coarse) |
| WSF3D (DLR) | average height, volume | 90 m grid | global | CC BY 4.0 | open download | rejected for buildings (too coarse) |
| Urban Atlas Building Block Height 2021 | building height raster | 10 m; data 2020–2022 | 34 Romanian FUAs (measured from the catalogue) | Copernicus free and open, with credit; yes | free account (Copernicus Data Space) | **candidate** |
| Urban Atlas Building Height 2012 | building height raster | 10 m; vertical 3 m (published) | Romanian cities not verified | Copernicus free and open | portal down | unreachable |
| Copernicus DEM GLO-30, GLO-90 | DSM | 30 m, 90 m; < 4 m absolute (90 %) | whole country | free licence with a fixed notice; yes | open bucket, no account | **in use** (fallback) |
| Copernicus DEM EEA-10 | DSM | 10 m | Europe | restricted to public bodies and EU projects | restricted | rejected (not eligible) |
| GEDTM30 v1.2 | DTM | 30 m; RMSE 10.7 m against GNSS (global) | global | CC BY 4.0 ("testing purposes only" note); yes | open, HTTP range reads | **in use** |
| FABDEM v1-2 | DTM (GLO-30 without buildings and trees) | 30 m | global | **CC BY-NC-SA 4.0** | Hugging Face mirror; Bristol host unstable | rejected (non-commercial) |
| FathomDEM | DTM | 30 m | Eurasia | CC BY-NC-SA 4.0, restricted access | request | rejected |
| EU-DEM v1.1 | DSM | 25 m | Europe | not verified | portal down | unreachable |
| SRTM GL1 v3 | DSM | 30 m, year 2000 | whole country (assumed: 60° N to 56° S) | not stated on the page fetched | OpenTopography | rejected (older than GLO-30) |
| ALOS AW3D30 | DSM | 30 m, 2006–2011 | global | not verified | OpenTopography, sign-in for bulk | rejected (older, licence unclear) |
| ANCPI national terrain model (MNT) | DTM | 5 m national; 1 m to 2 m in some areas; Brașov city 1 m (2008–2009) | whole country | OGL ROU 1.0: copy, adapt, commercial use allowed; yes | download host **does not exist in DNS** | unreachable → request |
| MApN terrain model 1:100,000 | DTM | 25 m, 2003–2005 | whole country | CC BY 4.0; yes | data.gov.ro | candidate (coarser than needed) |
| ANCPI LiDAR LAKI II | DTM, DSM, 20 cm orthophoto | 1 m (published products) | Arad, Bihor, Hunedoara, part of Alba | not verified | host dead | request |
| ANCPI LiDAR LAKI III | DTM, DSM | 0.5 m (Zone A) | Zone A: Caraș-Severin, Gorj, Mehedinți, Dolj; Zone B: Suceava, Neamț, Bacău, Vrancea | not verified | host dead | request |
| ANCPI orthophotos | imagery | 20 cm (LAKI II area); 0.5 m for the 1:5000 orthophoto (INSPIRE record snippet; fee by area) | not verified | not verified; fee by area (report 35, snippet) | no public download found; `geoportal.ancpi.ro` does not resolve (as of report 35) | request |
| MApN orthophoto 1:5000 | imagery | 1.5 m, 2017–2020 | whole country | CC BY 4.0; yes | data.gov.ro, INSPIRE view service | candidate (ground texture) |
| MApN/AIGA `Ortofoto/RGBS42S70` (display service) | imagery | about 0.5 m measured; cache to 0.26 m; "2017 - 2020" | 9 of 9 scenes (report 35) | CC BY 4.0 by the dataset page, which lists its web map; **the service states no licence**; AIGA confirmation pending | ArcGIS `export`, no account | **in use** (roof colour, private pilot; `aerial-1`) |
| APIA INSPIRE `OI_View` | imagery | none: white or checkerboard | 0 | WMS: fees and access constraints "none" (report 35) | `inspire.apia.org.ro` ArcGIS service answers | unusable (no content) |
| Copernicus VHR Image Mosaic 2021 | imagery | 2 m | all EEA | the general public may only view (CDSE page, as of report 35) | EEA services down; CLMS API 503 (as of report 35) | rejected (view only) |
| OpenAerialMap | imagery | 0.05 m (one file) | 1 image in the nine scenes: Tâmpa, no roofs (report 35) | per image; this one CC BY 4.0 | `api.openaerialmap.org/meta` | tested (too local) |
| GISint point layers (`lmi`, `osm-water`, `cismele-mymaps`, `overture-places`) | points | — | pinned for all 14 towns | per layer in the GISint meta file; a layer with no licence or with a permission needs `approval` before a deploy (contract v2.23) | local files from the GISint project, pinned by sha256 | **in use** (viewer menu "Straturi") |
| Sentinel-2 L2A | imagery | 10 m, every few days | whole country | free, full and open (Copernicus) | open bucket and STAC | candidate (apron texture only) |
| EOX Sentinel-2 cloudless | imagery mosaic | 10 m | whole country | CC BY-NC-SA (commercial needs a licence) | open tiles | rejected for public commercial use |
| Esri World Imagery, Bing aerial | imagery | sub-metre | whole country | tracing for OSM only | — | rejected |
| ESA WorldCover 2021 | land cover, 11 classes | 10 m; 76.7 % accuracy | whole country (tile N45E024 holds Brașov and Sibiu) | CC BY 4.0; yes | open bucket | candidate (trees outside the square) |
| Copernicus Tree Cover Density | tree cover % | 10 m | Europe (assumed) | not verified | portal down | unreachable |
| Urban Atlas Street Tree Layer 2021 | tree polygons in cities | ≥ 500 m² patches (snippet, not verified) | 35 Romanian FUAs (measured from the catalogue) | Copernicus free and open | free account | candidate |
| Meta/WRI canopy height | tree height | sub-metre | global (Brașov tile 120320320 exists) | CC BY 4.0 (AWS registry) | open bucket, 517 MB per tile | candidate |
| ETH Global Canopy Height 2020 | tree height | 10 m | global | CC BY 4.0 | Earth Engine, download | candidate |
| Mapillary | street photos | — | not measured | CC BY-SA; logo required for derived data | API with a token | candidate (reference only) |
| KartaView | street photos | — | not verified | not verified | public API answers "Restricted access!" without a key (report 35) | not usable without a key |
| Panoramax | street photos | — | Brașov: 92 photos, all 2023, in the 2.5 km scene box (report 35); 188 photos 2023–2026 in a small box of an earlier search (box not recorded); Sibiu 2 | CC BY-SA 4.0 | open API | candidate (reference only) |
| Google Maps imagery, Street View, Photorealistic 3D Tiles | imagery, 3D meshes | — | Romania | terms forbid derived data (EEA terms §3.3.2; section 5.8). Owner decision 2026-12-18: each use needs the owner's yes; keep derived data separable and credited | API (closed to new EEA projects for 3D Tiles) | **not fetched**; no use approved |
| INP models on Sketchfab | photogrammetry of monuments | 0.8–8.6 M faces | Brașov: 35 models (measured); few elsewhere | **CC BY 4.0, downloadable**; yes | open download | **candidate (landmarks)** |
| Lista Monumentelor Istorice (LMI 2015) | monument codes, addresses | — | whole country | no licence stated | PDF per county | candidate (identity) |
| Wikidata | landmark facts, LMI code (P1770), coordinates, heights | — | 30,247 items with an LMI code; about 30 with a height | CC0; yes | open API | candidate (identity, a few heights) |
| Wikimedia Commons | photos and plans of monuments | — | whole country | per file (CC0, CC BY, CC BY-SA; listed in each landmark spec) | open API | **in use** (proportions for landmark specs; no geometry or texture copied) |
| Repertoriul Arheologic Național (RAN) | archaeological sites | — | 29,298 sites | OGL ROU 1.0 on data.gov.ro | CSV, XML | not needed for town scenes |
| Municipal GIS portals | varies | — | see the matrix; almost none open | mostly not stated | mostly viewers only | request |
| Oradea ArcGIS layer `Cladiri_IMEA_view` | 275 historic buildings with a height-regime field and roof material | — | central Oradea | no licence stated | public REST query | candidate after permission |
| data.gov.ro | national open-data catalogue | — | — | per dataset | open API | tested (no buildings, no LiDAR) |
| ANCPI cadastre, INSPIRE buildings | building outlines from e-Terra | — | not verified | not verified | host dead | not verified |
| SIRUTA (INS) | locality codes | — | whole country | CC BY 4.0 | data.gov.ro CSV | candidate (identity) |

## 4. City coverage matrix

One row for each town: the 40 county seats, Buftea for Ilfov (our choice), București, and 24 other towns with a historic centre (Sighișoara, Mediaș, Făgăraș, Sinaia, Câmpulung Moldovenesc and others; our choice). Rows are sorted by readiness, then by height-ready share. Source: `docs/evidence/coverage-matrix.json`.

Columns:

- **Centre**: the main square from OSM, or the OSM place node when the script has no square for the town or OSM does not have it (measured).
- **OSM buildings**: buildings in the 1 km window (measured).
- **Tagged height or levels**: share of those buildings with `height` or `building:levels` (measured).
- **EUBUCCO match**: one-to-one matches ÷ untagged OSM outlines, by the project rule (measured).
- **Half covered**: share of untagged OSM outlines that EUBUCCO polygons cover by at least half (measured; not a pipeline rule).
- **Height-ready**: share of OSM buildings with a tag or a match (measured).
- **EUBUCCO area missing in OSM**: EUBUCCO building area that OSM lacks, ÷ OSM building area (measured; a proxy for incomplete OSM).
- **EUBUCCO file**: the region file that holds the window. Every file has a height for every building (measured).
- **LiDAR index**: the finest zone of the university index that touches the window (measured on the index; the index is not official). "1 m (agg.)" is the layer `Ro_1m_Agregare5m`.
- **ANCPI MNT tile**: the tile name in the MNT index (measured). The download link does not work.
- **Urban Atlas BBH 2021**: the FUA code when a 2021 building height file exists (measured from the catalogue).
- **INP 3D models**: models of the heritage institute on Sketchfab with the town name (measured). We checked the matches by hand: only Brașov has models of buildings in the centre. "Other" marks museum objects or county-level matches.
- **Municipal data**: what the town's own portals publish (published; search of 11 December 2026). "Not checked" means that we did not search for that town.

| City | Centre | OSM buildings | Tagged height or levels | EUBUCCO match | Half covered | Height-ready | EUBUCCO area missing in OSM | EUBUCCO file | LiDAR index (finest) | ANCPI MNT tile | Urban Atlas BBH 2021 | INP 3D models | Municipal data | Readiness |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---:|---|---|
| Gherla | place node | 1007 | 1 % | 996/996 | 100 % | 100 % | 3 % | RO11 | 5 m | J08 | no | 0 | not checked | **ready** |
| Hunedoara | place node | 587 | 84 % | 92/94 | 100 % | 100 % | 2 % | RO42 | 1 m | G06 | no | 0 | none found (homepage scan) | **ready** |
| Sebeș | place node | 1781 | 4 % | 1694/1703 | 100 % | 100 % | 4 % | RO12 | 2 m | G08_c | no | 0 | not checked | **ready** |
| Sighișoara | Piața Cetății | 1650 | 2 % | 1617/1625 | 100 % | 100 % | 2 % | RO12 | 5 m | H10 | no | 0 | none found (homepage scan) | **ready** |
| Târgu Jiu | place node | 573 | 2 % | 555/557 | 100 % | 99 % | 3 % | RO41 | 0.5 m | E07 | RO016 | 0 | not checked | **ready** |
| Slatina | place node | 699 | 24 % | 520/528 | 99 % | 99 % | 3 % | RO41 | 1 m (agg.) | C09 | RO019 | 0 | none found (homepage scan) | **ready** |
| Brașov | Piața Sfatului | 833 | 4 % | 771/778 | 100 % | 97 % | 0 % | RO12 | 2 m (part) | F12, G12 | RO504 | 35 | map viewers on brasovcity.ro; no download found; digital twin planned | **ready** |
| Piatra-Neamț | place node | 928 | 28 % | 635/663 | 97 % | 97 % | 3 % | RO21 | 5 m | J13 | RO011 | 0 | none found (homepage scan) | **ready** |
| Sibiu | Piața Mare | 1313 | 38 % | 765/806 | 96 % | 97 % | 2 % | RO12 | 5 m | G09 | RO009 | 0 | green-space register (map + PDF) | **ready** |
| Constanța | Piața Ovidiu | 499 | 62 % | 160/188 | 90 % | 94 % | 4 % | RO22 | 2 m | C18 | RO501 | 0 | none found | **ready** |
| Râșnov | place node | 1133 | 0 % | 1058/1129 | 95 % | 94 % | 4 % | RO12 | 5 m | F11 | no | 0 | not checked | **ready** |
| Cluj-Napoca | Piața Unirii | 1001 | 10 % | 828/878 | 99 % | 93 % | 1 % | RO11 | 5 m | J08 | RO002 | 0 | GIS viewer (403 to scripts); data.gov.ro tables, no geometry | **ready** |
| Arad | place node | 470 | 41 % | 232/270 | 92 % | 91 % | 4 % | RO42 | 1 m | H03 | RO008 | 0 | GIS viewer behind a login | **ready** |
| Miercurea Ciuc | place node | 670 | 59 % | 276/276 | 100 % | 100 % | 7 % | RO12 | 5 m | H12, I12 | no | 0 | not checked | one step |
| Bistrița | place node | 614 | 3 % | 590/592 | 100 % | 100 % | 14 % | RO11 | 5 m | K10 | RO022 | 0 | not checked | one step |
| Curtea de Argeș | place node | 600 | 4 % | 575/577 | 100 % | 100 % | 9 % | RO31 | 1 m (agg.) | E10 | no | 0 | not checked | one step |
| Târgu Mureș | place node | 1372 | 41 % | 802/807 | 100 % | 99 % | 7 % | RO12 | 5 m | I10 | RO010 | 0 | none found | one step |
| Sighetu Marmației | place node | 1103 | 0 % | 1091/1096 | 100 % | 99 % | 6 % | RO11 | 5 m | M08 | no | 0 | not checked | one step |
| Botoșani | place node | 494 | 48 % | 254/258 | 100 % | 99 % | 7 % | RO21 | 1 m (agg.) | L14 | RO510 | 0 | none found (homepage scan) | one step |
| Odorheiu Secuiesc | place node | 906 | 0 % | 896/898 | 100 % | 99 % | 6 % | RO12 | 5 m | H11 | no | 0 | not checked | one step |
| Focșani | place node | 638 | 77 % | 138/146 | 97 % | 99 % | 14 % | RO22 | 1 m (agg.) | G15 | RO015 | 0 | not checked | one step |
| Târgoviște | place node | 616 | 6 % | 566/577 | 99 % | 98 % | 6 % | RO31 | 2 m | E11 | RO018 | 0 | none found (homepage scan) | one step |
| Orăștie | place node | 748 | 1 % | 721/735 | 99 % | 98 % | 12 % | RO42 | 1 m | G07 | no | 0 | not checked | one step |
| Turda | place node | 790 | 0 % | 763/789 | 98 % | 97 % | 14 % | RO11 | 5 m | I08 | no | 0 | not checked | one step |
| Craiova | place node | 763 | 50 % | 348/385 | 96 % | 95 % | 11 % | RO41 | 0.5 m | C08 | RO004 | 0 | none with geodata | one step |
| Suceava | place node | 1124 | 84 % | 113/176 | 82 % | 94 % | 9 % | RO21 | 2 m | L13 | RO512 | 0 | PUG map viewer, green-space register | one step |
| Alba Iulia | place node | 606 | 5 % | 527/572 | 97 % | 92 % | 9 % | RO12 | 2 m | H08 | RO014 | 0 | urbanism portal (layers not read) | one step |
| Iași | Piața Unirii | 771 | 16 % | 566/639 | 97 % | 90 % | 5 % | RO21 | 1 m (agg.) | K15 | RO502 | 0 (1 other) | open-data portal (15 sets, no buildings) | one step |
| Satu Mare | place node | 486 | 4 % | 419/469 | 98 % | 90 % | 7 % | RO11 | 5 m | M07 | RO509 | 0 | not checked | one step |
| Buzău | place node | 1871 | 6 % | 1567/1761 | 96 % | 90 % | 5 % | RO22 | 2 m | E14 | RO508 | 0 (1 other) | none found (homepage scan) | one step |
| Ploiești | place node | 986 | 4 % | 842/948 | 95 % | 89 % | 3 % | RO31 | 2 m | E13 | RO505 | 0 | none found (homepage scan) | one step |
| Pitești | place node | 657 | 34 % | 356/435 | 89 % | 88 % | 10 % | RO31 | 1 m (agg.) | D10 | RO506 | 0 | not checked | one step |
| Râmnicu Vâlcea | place node | 641 | 28 % | 375/459 | 87 % | 87 % | 3 % | RO41 | 1 m (agg.) | E09 | RO511 | 0 | map viewer, green-space register | one step |
| Bacău | place node | 334 | 16 % | 233/276 | 93 % | 86 % | 5 % | RO21 | 2 m | I14 | RO007 | 0 | not checked | one step |
| București | place node | 872 | 30 % | 484/589 | 96 % | 86 % | 2 % | RO32 | 1 m (agg.) | C13 | RO001 | 0 | none live; open-data platform in procurement | one step |
| Dej | place node | 920 | 60 % | 241/371 | 87 % | 86 % | 4 % | RO11 | 5 m | K08 | no | 0 | not checked | one step |
| Timișoara | Piața Unirii | 505 | 29 % | 275/292 | 98 % | 83 % | 1 % | RO42 | 5 m | G03 | RO003 | 0 | none found | one step |
| Sinaia | place node | 603 | 3 % | 473/585 | 90 % | 81 % | 3 % | RO31 | 2 m | F12 | no | 0 | not checked | one step |
| Câmpulung | place node | 755 | 2 % | 588/729 | 94 % | 80 % | 10 % | RO31 | 2 m | E11 | no | 0 (1 other) | not checked | one step |
| Făgăraș | place node | 1052 | 8 % | 726/973 | 88 % | 76 % | 6 % | RO12 | 5 m | G10 | no | 0 | not checked | one step |
| Câmpulung Moldovenesc | place node | 795 | 71 % | 227/227 | 100 % | 100 % | 15 % | RO21 | 5 m | L12 | no | 0 | not checked | blocked |
| Mediaș | place node | 453 | 1 % | 447/448 | 100 % | 100 % | 27 % | RO12 | 5 m | H09 | no | 0 | none found (homepage scan) | blocked |
| Aiud | place node | 340 | 1 % | 337/338 | 100 % | 100 % | 45 % | RO12 | 2 m | H08 | no | 0 | not checked | blocked |
| Drobeta-Turnu Severin | place node | 451 | 72 % | 121/124 | 100 % | 99 % | 96 % | RO41 | 0.5 m | D06 | RO513 | 0 | not checked | blocked |
| Caransebeș | place node | 144 | 2 % | 140/140 | 100 % | 99 % | 249 % | RO42 | 0.5 m | F05 | no | 0 | not checked | blocked |
| Zalău | place node | 244 | 8 % | 219/224 | 98 % | 98 % | 90 % | RO11 | 5 m | K07 | no | 0 (9 other) | not checked | blocked |
| Lugoj | place node | 70 | 33 % | 42/47 | 96 % | 93 % | 482 % | RO42 | 2 m | G04 | no | 0 | not checked | blocked |
| Tulcea | place node | 191 | 9 % | 160/174 | 95 % | 93 % | 120 % | RO22 | 5 m | E18 | no | 0 | green-space register viewer | blocked |
| Blaj | place node | 248 | 2 % | 212/243 | 98 % | 88 % | 67 % | RO12 | 2 m | H08 | no | 0 | not checked | blocked |
| Rădăuți | place node | 355 | 1 % | 291/353 | 90 % | 82 % | 73 % | RO21 | 5 m | M12 | no | 0 | not checked | blocked |
| Slobozia | place node | 505 | 61 % | 106/196 | 80 % | 82 % | 29 % | RO31 | 5 m | D15 | no | 0 | none found (homepage scan) | blocked |
| Călărași | place node | 162 | 19 % | 101/130 | 93 % | 82 % | 177 % | RO31 | 5 m | C15 | RO012 | 0 | data.gov.ro tables, no geometry | blocked |
| Vaslui | place node | 391 | 0 % | 300/389 | 96 % | 77 % | 18 % | RO21 | 1 m (agg.) | I16 | no | 0 | green-space register viewer | blocked |
| Bârlad | place node | 568 | 0 % | 425/565 | 91 % | 75 % | 25 % | RO21 | 1 m (agg.) | H16 | RO020 | 0 | not checked | blocked |
| Brăila | place node | 891 | 40 % | 197/535 | 80 % | 62 % | 20 % | RO22 | 2 m | F16 | RO005 | 0 | GIS viewer for permits | blocked |
| Alexandria | place node | 701 | 1 % | 424/692 | 88 % | 62 % | 21 % | RO31 | 2 m | B11 | no | 0 | not checked | blocked |
| Cisnădie | place node | 845 | 2 % | 495/826 | 89 % | 61 % | 20 % | RO12 | 5 m | G09 | no | 0 | not checked | blocked |
| Sfântu Gheorghe | place node | 756 | 9 % | 382/688 | 98 % | 60 % | 5 % | RO12 | 5 m | G12 | no | 0 | not checked | blocked |
| Buftea | place node | 703 | 7 % | 352/654 | 91 % | 57 % | 34 % | RO32 | 1 m (agg.) (part) | C12, D12 | no | 0 | not checked | blocked |
| Baia Mare | Piața Libertății | 743 | 0 % | 405/741 | 89 % | 55 % | 58 % | RO11 | 5 m | L08 | RO507 | 0 | none found (homepage scan) | blocked |
| Reșița | place node | 215 | 1 % | 114/212 | 85 % | 54 % | 55 % | RO42 | 0.5 m | F04 | no | 0 | none found (homepage scan) | blocked |
| Deva | place node | 650 | 6 % | 301/612 | 73 % | 52 % | 9 % | RO42 | 1 m | G06 | no | 0 | green-space map on ArcGIS Online (not checked) | blocked |
| Galați | place node | 500 | 12 % | 147/440 | 85 % | 41 % | 31 % | RO22 | 2 m | F16 | RO503 | 0 | none found (homepage scan) | blocked |
| Roman | place node | 802 | 5 % | 267/759 | 83 % | 39 % | 5 % | RO21 | 2 m | J14 | RO021 | 0 (1 other) | not checked | blocked |
| Giurgiu | place node | 1011 | 11 % | 192/892 | 73 % | 30 % | 7 % | RO31 | 2 m | B12 | RO013 | 0 | map viewer (streets) | blocked |
| Oradea | Piața Unirii | 873 | 1 % | 222/834 | 76 % | 26 % | 3 % | RO11 | 1 m | K05 | RO006 | 0 | ArcGIS layer `Cladiri_IMEA_view`: 275 historic buildings, `RegimDeInaltime` | blocked |

## 5. Source by source

### 5.1 Buildings: footprints, heights, roofs

#### OpenStreetMap

- **What it gives.** Footprints with holes, building parts (`building:part`), `height`, `building:levels`, `roof:shape`, `roof:levels`, `min_height`, names, `wikidata` and the LMI code (`ref:RO:lmi`).
- **Data date.** Geofabrik Romania extract, replication timestamp 2026-12-09T21:20:55Z (measured, `osmium fileinfo`). File: 335,114,886 bytes, sha256 `09719ad0…` (pinned in `pipeline/sources.lock.json`).
- **National counts (measured, `osmium tags-count`, ways that carry the key).** `building` 2,826,569. `building:levels` 181,266. `height` 131,151. `roof:shape` 78,614. `roof:levels` 49,290. `building:part` 15,477. `min_height` 7,492. Objects of all types with `ref:RO:lmi`: 2,748.
- **Licence (published).** "licensed under the Open Data Commons Open Database License (ODbL)". You must credit OpenStreetMap and say that the data is under the ODbL. <https://www.openstreetmap.org/copyright>
- **Known problems.** Height tags are rare in most centres (matrix column "Tagged height or levels"). Sibiu, Hunedoara, Suceava, Focșani and Drobeta-Turnu Severin are exceptions. Footprints can be split or merged differently from other sources (Oradea, Giurgiu, Roman).
- **Recipe for one town.** The pipeline does this already: `osmium extract -b lon0,lat0,lon1,lat1 romania-latest.osm.pbf`.

#### EUBUCCO v0.2

- **What it gives.** For each building: footprint, `height`, `floors`, `type`, a 95 % interval for height and floors, and the source of each value. Schema: <https://docs.eubucco.com/latest/data-format/schema/> (published): `height` is "Distance in meters from ground floor to top of building".
- **Coverage (measured).** Eight region files exist for Romania: RO11, RO12, RO21, RO22, RO31, RO32, RO41, RO42. A file `RO` does not exist (HTTP 404). Together they hold **12,645,080 buildings**. All have a positive height. Files last modified 2026-03-26. Total download 1.62 GB.
- **Where the footprints come from (measured).** **84.8 % of the Romanian footprints come from Microsoft**, not from OSM (`geometry_source = msft`). The share is 59 % in București-Ilfov (RO32) and 70 % in Centru (RO12), and 92 % in Nord-Est (RO21) and Sud-Muntenia (RO31). The EUBUCCO conflation page ranks the sources: government data, then OSM, then Microsoft (published, <https://docs.eubucco.com/latest/advanced/conflation/>). Romania has no government source in v0.2.
- **Where the heights come from (measured).** 99.7 % are estimated by machine learning. Only 35,208 heights in the whole country come from OSM tags. See `docs/evidence/eubucco-romania.json`.
- **Licence (published).** "The EUBUCCO dataset is licensed under the Open Data Commons Open Database License (ODbL) v1.0". The two exceptions (Prague, Abruzzo) are outside Romania. <https://docs.eubucco.com/latest/license/>
- **Release date.** Not stated on the pages we read (not verified). The GitHub release list shows only v0.1 (2022).
- **Does the model use OSM floor counts as input?** Not verified. 19,987 buildings in RO12 copy the OSM floor count into `floors` (measured). The project review found that EUBUCCO heights behave like a total (ridge) height in Brașov (`docs/reviews/2026-12-10-opus-review.md`, question 6).
- **Known problems.** Where EUBUCCO uses a Microsoft footprint, the shape differs from the OSM outline. The one-to-one match then fails. In Oradea, 311 of the 565 EUBUCCO buildings in the window are Microsoft footprints (measured). This explains the low Oradea match rate.
- **Recipe.** `https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=RO12/RO12.parquet` (pattern: replace RO12). Filter the `bbox` column in EPSG:3035. HTTP range reads work (published by the agent test, HTTP 206), so DuckDB can read one town without the whole file.

#### Overture Maps buildings

- **What it gives (published).** Footprints from OSM first, then Esri Community Maps, Microsoft and Google ML roofprints. Fields `height`, `num_floors`, `roof_shape`, `roof_height`. "Because it includes OpenStreetMap data, the buildings theme is published under the ODbL license." <https://docs.overturemaps.org/guides/buildings/>
- **Release.** 2026-11-18.0 (published, same page).
- **Romania (measured by a DuckDB query, not in the committed script).** In a box over central Brașov (25.55–25.65 E, 45.62–45.67 N): 24,445 buildings. `height` on 133 (0.5 %), `num_floors` on 1,664 (6.8 %), `roof_shape` on 110. All 133 heights come from OSM. Sources present: OSM, Microsoft, Esri Community Maps.
- **Verdict.** Overture adds no height information beyond OSM in Romania. It could add Esri footprints where OSM and Microsoft both miss a building. Not tested.
- **Recipe.** `s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/*`, filtered by `bbox` (published path).

#### Microsoft Global ML Building Footprints

- **Licence (published).** "licensed by Microsoft under the CDLA Permissive 2.0". <https://github.com/microsoft/GlobalMLBuildingFootprints>
- **Coverage (measured).** The index `https://bfppub.blob.core.windows.net/%24web/2026-07-24/dataset-links.csv` lists 107 Romanian tiles (level-9 quadkeys). Imagery dates: "between 2014 and 2024" in one place and "between 2014 and 2021" in the FAQ (published, same page).
- **Heights (measured on one tile).** Tile 120231132 has 3,422 footprints. All have `height = -1`. Microsoft lists height estimates for the US and Western Europe only (published). So Romanian heights are absent in that tile; other tiles not verified.
- **Verdict.** EUBUCCO already contains most of these footprints, with an estimated height. Use EUBUCCO.

#### Google Open Buildings v3 and Open Buildings 2.5D Temporal

- **Coverage (published).** v3: Africa, South Asia, South-East Asia, Latin America and the Caribbean (<https://sites.research.google/gr/open-buildings/>). Temporal: "available across Africa, South Asia, South-East Asia, Latin America and the Caribbean" (<https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1>).
- **Verdict.** No Romania. The licence (CC BY 4.0 or ODbL) would allow use, but there is no data.

#### GlobalBuildingAtlas (GBA)

- **What it gives (published, <https://essd.copernicus.org/articles/17/6647/2025/>).** 2.75 billion polygons, a 3 m height raster from 2019 PlanetScope imagery, and 2.68 billion LoD1 models. Europe LoD1 height RMSE 4.1 m.
- **Licence (published, <https://raw.githubusercontent.com/zhu-xlab/GlobalBuildingAtlas/main/README.md>).** "CC BY-NC 4.0 polygons and LoD1 building models (GBA.Polygon and GBA.LoD1)"; "CC BY-NC 4.0 height maps (GBA.Height)". Only `GBA.ODbLPolygon` is ODbL, and it has no heights. Code: "MIT with Commons Clause (no commercial use allowed)".
- **Romania.** "The dataset aims at global coverage … some areas may be absent or may not have height attributes" (published). Romanian coverage not verified: the Hugging Face page returned HTTP 401.
- **Verdict.** Non-commercial. Keep it out of the general build. It could serve as a private cross-check of EUBUCCO.

#### 3D-GloBFP (building height of Europe)

- **Published.** Zenodo record 11391077 (2024-05-29) holds `Portugal_Romania_San_Marino.rar`, 1,470,544,135 bytes, licence CC BY 4.0 (<https://zenodo.org/api/records/11391077>). A newer record adds Microsoft and OSM footprints for some countries (<https://zenodo.org/records/15487006>). Height RMSE by subregion 1.9–14.6 m (<https://essd.copernicus.org/articles/16/5357/2024/>).
- **Not downloaded** (1.47 GB). Romanian completeness and accuracy not verified.
- **Verdict.** The only open, commercial-use second opinion on building heights for Romania. Worth one test on Brașov (decision for the owner, because of the size).

#### GHS-BUILT-H R2023A and WSF3D

- **GHS-BUILT-H (published, <https://developers.google.com/earth-engine/datasets/catalog/JRC_GHSL_P2023A_GHS_BUILT_H>).** "a resolution of 100 m", year 2018, band "Average building height per grid cell". "Reuse is authorised, provided the source is acknowledged."
- **WSF3D (published, <https://geoservice.dlr.de/web/datasets/wsf_3d>).** 90 m average height, volume, area and fraction; "License: CC-BY-4.0".
- **Verdict.** Both are too coarse for single buildings. They could rank towns by how tall the centre is. Not needed now.

#### Copernicus Urban Atlas Building Block Height 2021 and Building Height 2012

- **2021 product (published, archived product page <https://land.copernicus.eu/en/products/urban-atlas/building-height-2021>, read through the Wayback Machine copy of 2026-11-11 because the EEA hosts returned HTTP 503 all day).** "Urban Atlas Building Block Height 2021 (raster 10 m), Europe, 3-yearly". Temporal extent 2020–2022. Sensors WorldView-1 to 4 and GeoEye-1. Validation status: "Not yet validated". Data on the Copernicus Data Space S3 at `/eodata/CLMS/land_cover_use_in_priority_areas/urban_atlas/clms_ua_building-height_europe_10m_3yearly_v1`.
- **Romanian cities (measured, Copernicus Data Space catalogue, no login).** **34 Romanian FUAs** have a 2021 building height file (version V02_R03, 2026-02-26). They include București, Brașov, Sibiu, Oradea, Cluj-Napoca, Timișoara, Iași, Constanța, Craiova, Arad, Alba Iulia, Târgu Mureș and 22 others (matrix column "Urban Atlas BBH 2021"). Tulcea has a Street Tree Layer file but no building height file. Sighișoara, Mediaș and the small towns have no FUA.
- **Access (measured).** The catalogue answers without a login. A download without a token returns HTTP 401, so you need a free Copernicus Data Space account. The Brașov file is 396,785 bytes.
- **Licence (published, archived data policy <https://land.copernicus.eu/en/data-policy>).** "full, open and free access". You must name the source, say if you modified the data, and not imply EU endorsement. Credit line for derived work: "Generated using European Union's Copernicus Land Monitoring Service information; <DOI>". DOI of the 2021 product: <https://doi.org/10.2909/c5215520-98e9-4035-be56-d28156cd4dcd>.
- **2012 product (published, archived page).** "Urban Atlas Building Block Height 2012 (raster 10 m)", version V3, temporal extent 2011–2014, vertical accuracy 3 m, "Pre-packaged … for each functional urban area". Which Romanian cities it covers: **not verified**. The catalogue query for 2012 names returned nothing, and the portal was down.
- **Known problems (assumed).** A 10 m raster mixes narrow roofs, courtyards and towers within one pixel. It cannot replace a per-building height. It can check EUBUCCO block by block, which no other open source can do in Romania.
- **Verdict.** The best open, independent height check for 34 cities. Download the Brașov and Sibiu files and compare them with EUBUCCO (decision 2 below).

### 5.2 Terrain and surface models

The project uses GEDTM30 v1.2 today. `docs/specs/terrain.md` holds the comparison with GLO-30 in Brașov. This section re-checks each source and adds two new ones.

#### Copernicus DEM GLO-30 and GLO-90

- **Published (<https://registry.opendata.aws/copernicus-dem/>).** "The Copernicus DEM is a Digital Surface Model (DSM)". Absolute accuracy "< 4m (90% linear error)" (<https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM>). TanDEM-X data 2011–2015.
- **Licence (published, <https://docs.sentinel-hub.com/api/latest/static/files/data/dem/resources/license/License-COPDEM-30.pdf>).** Free; reproduction, distribution and modification allowed. Required notice: "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved."
- **Access (measured, HTTP HEAD).** Open bucket, no account: `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N45_00_E025_00_DEM/Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif` (Brașov, 42.5 MB). GLO-90 tile 5.2 MB.
- **EEA-10 (published, same CDSE page).** "Access to the 10m resolution instances over Europe is limited to a specific subset of users": public authorities, Copernicus services, EU institutions and EU-funded projects. The project is not eligible (assumed).

#### GEDTM30 v1.2 (in use)

- **Published.** Zenodo record 18887460, v1.2.0, published 2026-03-06, CC BY 4.0. The record says "Use for testing purposes only" and "provided 'as is'" (<https://zenodo.org/api/records/18887460>). The Codeberg page says "released under fully open license CC-BY 4.0" and has no testing note (<https://codeberg.org/openlandmap/GEDTM30>).
- **Accuracy (published, PeerJ abstract via Europe PMC).** Against GNSS stations: RMSE 10.69 m, mean error 7.34 m. It lowers the Copernicus DEM error by about 25 % in built-up areas.
- **Access (measured).** The global file still answers HTTP 200 with range support, 432 GB, Last-Modified 2026-09-23.

#### FABDEM v1-2 and FathomDEM

- **FABDEM licence (published, <https://data.bris.ac.uk/datasets/25wfy0f9ukoge2gs7a5mqpq2j7/readme.txt>).** "CC BY-NC-SA 4.0 … FABDEM may not be used for commercial purposes". The Hugging Face mirror (`links-ads/fabdem`) names a different non-commercial licence in its README. Both are non-commercial.
- **Reachability (measured).** The Bristol readme answers. The dataset page resets the connection. The Hugging Face mirror holds 19,011 tiles.
- **FathomDEM (published, <https://zenodo.org/api/records/14511570>).** CC BY-NC-SA 4.0, `access_right` restricted.
- **Verdict.** Rejected for the general build (non-commercial).

#### EU-DEM v1.1, SRTM, ALOS AW3D30

- **EU-DEM.** Not verified: the Copernicus Land portal returned HTTP 503.
- **SRTM GL1 v3 (published, <https://portal.opentopography.org/raster?opentopoID=OTSRTM.082015.4326.1>).** 30 m, February 2000, "Use License: Not Provided" on that page. A surface model.
- **ALOS AW3D30 (published, <https://portal.opentopography.org/datasetMetadata?otCollectionID=OT.112016.4326.2>).** 30 m, 2006–2011, licence "Not Provided" on that page; the JAXA site was "currently unavailable".
- **Verdict.** Older than GLO-30 and no better. Not needed.

#### ANCPI national terrain model (MNT)

- **Licence (published, <https://help.emd.dk/mediawiki/images/c/ca/Licen%C8%9Ba_deschisa_Modelul_numeric_al_terenului_v2_MNT.pdf>).** OGL ROU 1.0 adapted for the MNT. Copy, adapt and commercial use are allowed. Attribution: "Conține informații publice în baza Licenței pentru Guvernare Deschisă v1.0". Base product: 1:50,000 contours, 1995 edition. Accuracy "10 m pentru zonele muntoase, 5 m pentru zonele de deal și 1.5 m pentru zonele de șes".
- **New finding (published, same PDF, table 1).** The 2019–2020 update merged finer models received by ANCPI. Row 8: "ORAȘE: BRAȘOV, CONSTANȚA, PLOIEȘTI, TÂRGOVIȘTE, BUCUREȘTI — 2008-2009 — .ASC — 1M". So a **1 m terrain model of Brașov city** exists at ANCPI. Other rows: river basins Siret (1 m), Olt (1 m), Argeș (1 m), Ialomița-Călmățui-Mostiștea (2 m), Prut-Bârlad (5 m), Buzău (variable), LAKI II (1 m).
- **Tile index (measured).** An ArcGIS Online copy of the tile index (189 tiles) names a download URL per tile, for example `https://geoportal.ancpi.ro/descarcare/MNT/Caroiaj/ZIPS/G12.zip` for Brașov. The matrix gives the tile of each town.
- **Access (measured, 11 December 2026).** `geoportal.ancpi.ro` does not resolve in DNS. `geoportal.gov.ro` times out. `www.ancpi.ro/download/` lists only request forms. The ANCPI open-data hub lists one dataset (administrative units). **The file cannot be downloaded today.**
- **Caveat (measured).** The resolution-zone layers that the matrix uses put Brașov in the 2 m and 5 m zones, not in a 1 m zone. The licence table says 1 m. We could not open the tile to check.

#### MApN terrain model 1:100,000 (new)

- **Published (<https://data.gov.ro/dataset/modelul-numeric-al-terenului-scara-1-100000-pentru-teritoirul-romaniei>).** Publisher: Ministerul Apărării Naționale (the army geospatial agency). CC BY 4.0. "Intervalul de culegere al datelor 2003 - 2005. Datele sunt în format DTED2 și au o rezoluție de 25 m". An INSPIRE download service at `inspire.geomil.ro` answers (published by the agent test).
- **Verdict.** Open and national, but 25 m and older than GEDTM30. Not an upgrade for a 500 m scene (assumed).

#### LiDAR: LAKI II and LAKI III

- **LAKI II (published, <https://www.ancpi.ro/laki2/>).** EEA Grants 2009–2014, finished 30 April 2016. LiDAR terrain and surface models "de înaltă precizie pentru zonele cu risc mare de inundații (aproximativ 10.000 km² în județele Arad și Bihor) și cu precizie adecvată pentru aproximativ 40.000 km² din județele Arad, Bihor, Hunedoara, Alba, Mureș și Harghita". Orthophoto 20 cm over about 50,000 km².
- **LAKI III (published, <https://www.ancpi.ro/documente/proiecte/prezentare-proiect-laki-iii.pdf>).** 16.02.2020–30.04.2024, 3 million EUR. Zone A: "județele Caraș-Severin, Gorj, Mehedinți, Dolj". Zone B: "județele Suceava, Neamț, Bacău, Vrancea". Contracts signed 20.04.2023. The PDF gives no completion status, point density or licence. `www.ancpi.ro/laki3/` returns 404.
- **What is public (published, <https://arxiv.org/html/2606.08876v1>, A. Hegyi).** LAKI II 1 m for Arad, Bihor, Hunedoara and part of Alba; LAKI III Zone A 0.5 m; other areas "mostly 1-2 m, locally about 5 m"; a ~5 m national layer. "no uniform national high-resolution LiDAR survey exists yet".
- **The zone layers used by the matrix (measured).** Five polygon layers (`0.5_m`, `Ro_1m_Integral`, `Ro_1m_Agregare5m`, `2_m`, `5m`) on ArcGIS Online. The web map that uses them ("ROLiDAR") belongs to the account `student5_geografieuvt` (created 2025-03-18, changed 2026-06-09). **It is a university index, not an ANCPI product.** Treat the matrix LiDAR column as "where the index says finer data exist", not as proof.
- **Point clouds.** Not published anywhere we found.
- **Access.** All tile links point to `geoportal.ancpi.ro`, which does not resolve. Request only.

#### Copernicus Data Space and other access notes

- Copernicus Data Space catalogue (OData) answers without a login. Downloads need a free account (measured: HTTP 401 without a token).

### 5.3 Imagery

- **ANCPI orthophotos.** LAKI II made a 20 cm colour orthophoto over about 50,000 km² (published, LAKI II page). INP's map server shows "Ortofoto 2010-2012" and "Ortofoto 2014-2016" as base maps (published, <https://map.cimec.ro/Mapserver/>). No public download or licence found. Request only.
- **MApN orthophoto 1:5000 (new, published, <https://data.gov.ro/dataset/ortofotoplan-scara-1-5000-pentru-teritoriul-romaniei>).** CC BY 4.0. "Intervalul de culegere al datelor 2017 -2020 … Geotiff … rezoluție de 1,5 m … Stereo 1970". Two large zip files and an INSPIRE view service. **Measured in brief 34 (2026-12-16, Brașov):** the zip files are 10.9 GB and 9.0 GB (index 4.4 MB; **correction, brief 35:** the server does not honour range requests: a suffix range was ignored and the full body started with HTTP 200; an explicit range gave HTTP 500; the header `Accept-Ranges: bytes` is not reliable). The view service is `https://inspire.geomil.ro/network/rest/services/INSPIRE/OI_View/MapServer` (ArcGIS `export` call; native CRS EPSG:3035, not Stereo 70; at most 4096 × 4096 px; WMS GetCapabilities returns HTML; no capture date stated). A 2.5 km scene is about 7 MB. The image lies about 3.0 m east and 2.1 m south of OSM. It is hazy with a blue cast: a clay roof reads pinkish grey. 95.7% of Brașov buildings have at least 6 pixels; 74.7% pass a trust rule. It separates red, brown and grey roofs as a relative signal; it does not give true colours. The ground tint shows gardens that OSM lacks (54.7% of unmapped ground reads green) but carries hill shadows. Report: `docs/briefs/reports/34-spike-orthophoto-colours.md`.
- **MApN `Ortofoto/RGBS42S70` (measured in brief 35, 2026-12-16).** A second display service of the same publisher: `https://inspire.geomil.ro/network/rest/services/Ortofoto/RGBS42S70/MapServer/export` (EPSG:3844, at most 4096 px). About 0.5 m of real detail (the cache goes to 0.26 m), warm and clear colours, all nine towns covered; another flight than the 1.5 m image; "2017 - 2020", no date per town. Brașov: the image lies 1.75 m east and 0.75 m south of OSM. Not a true orthophoto: towers lean. **Licence caveat:** the service states no licence; the CC BY 4.0 dataset page on data.gov.ro lists its web map as a resource (assumed to cover it). Confirm with AIGA before any publication. **Use:** roof colour in Brașov and Timișoara (brief 36, contract v2.10), for the private pilot on the dataset page's licence; AIGA has not confirmed (backlog). Other sources checked in brief 35: `docs/briefs/reports/35-aerial-sources.md`.
- **ANCPI (report 35, 2026-12-15).** `geoportal.ancpi.ro` still does not resolve. The INSPIRE record of the 1:5000 orthophoto gives 50 cm and a fee by area (search snippet only).
- **APIA INSPIRE `OI_View` (report 35).** `https://inspire.apia.org.ro/network/rest/services/INSPIRE/OI_View/MapServer` answers, but every pixel is white (253, 253, 253) or a checkerboard. Layer text "Orto2009WGS". WMS: Fees "no conditions apply", AccessConstraints "None". Not usable.
- **Copernicus VHR Image Mosaic 2021 (report 35, published).** 2 m, 2020–2022, all EEA. "Due to license restrictions … only available as a web map service". The CDSE page: the general public may only view. Not usable.
- **Yogyakarta, orthoimagery (found 2026-12-29).**
  - *BIG, the Indonesian mapping agency:* `https://geoservices.big.go.id/raster/rest/services/IMAGERY/CTSRT_2015_JAWA_TENGAH/ImageServer`. Orthorectified satellite mosaic of 2013 to 2015, about 0.5 m, three bands, no token. Tested on four windows (Kraton, Grha Sabha Pramana, south-west bastion: sharp; the other requests timed out). It can export in EPSG:32749. The licence field is empty: the credit is "Badan Informasi Geospasial", the catalogue says "public", and reuse is not stated. **Owner, 2026-12-29: use it with a credit; do not ask the publisher.** The folders `ORI` and `FUCACHE` (orthophotos) need a token. The mosaic of 2022 has no image at the Kraton.
  - *OpenAerialMap:* UGM campus, drone, 2017-09-07, 4.7 cm, CC BY 4.0, 144 MB (`5de0a3410c04590006d335a9.tif`); west campus 2019, 7.5 cm, CC BY 4.0; Monjali 2023, 20 cm, CC BY 4.0. None over the old town.
- **OpenAerialMap (report 35).** 183 records over Romania; one in the nine scenes (Tâmpa, 2022, 5 cm, CC BY 4.0, no roofs). Too local.
- **Esri, Bing, Mapbox, Maxar (report 35, terms read 2026-12-15).** Esri: tracing vector data in ArcGIS apps may be shared, even into OSM; systematic harvest of tiles is not allowed. Bing: tracing for OSM only; Bing Maps shuts down on 30 June 2028. Mapbox: tracing for OSM only; commercial derivatives need a paid licence. Maxar/Vantor Open Data: CC BY-NC 4.0, disaster events only. All rejected.
- **Editor imagery lists (report 35, measured).** The JOSM list (1,627 entries) and the editor-layer-index have no Romanian aerial layer.
- **Sentinel-2 L2A (published, <https://registry.opendata.aws/sentinel-2-l2a-cogs/>).** 10 m, "free, full and open". A search at Brașov found scene `S2C_35TLL_20261125_0_L2A` with 3.65 % cloud (published by the STAC API). Useful only for the outer apron.
- **EOX Sentinel-2 cloudless (published, <https://cloudless.eox.at/documentation/license>).** Non-commercial use "CC BY-NC-SA 4.0"; commercial use needs a separate licence. Rejected for a public site.
- **Esri World Imagery and Bing (published, OSM wiki <https://wiki.openstreetmap.org/wiki/Esri>, <https://wiki.openstreetmap.org/wiki/Bing_Maps>).** Rights are for tracing into OSM. "Bing aerial imagery cannot be published under open licenses." Rejected as textures.

### 5.4 Vegetation

- **ESA WorldCover (published, <https://registry.opendata.aws/esa-worldcover-vito/>, <https://esa-worldcover.org/en/data-access>).** 10 m, 2020 (v100) and 2021 (v200, accuracy 76.7 %), CC BY 4.0. Tile `ESA_WorldCover_10m_2021_v200_N45E024_Map.tif` (78.6 MB) covers Brașov and Sibiu (measured by HEAD).
- **Copernicus Tree Cover Density, Small Woody Features.** Not verified: the portal returned HTTP 503.
- **Urban Atlas Street Tree Layer 2021 (measured, catalogue).** 35 Romanian FUAs have a file (the 34 building-height FUAs plus Tulcea). Same licence and access as the building height product.
- **Meta/WRI canopy height (published, <https://registry.opendata.aws/dataforgood-fb-forests/>).** CC BY 4.0. Brașov is in tile `120320320`, Sibiu in `120320230`; the Brașov file is 516,567,142 bytes (measured by HEAD). Range reads only.
- **ETH Global Canopy Height 2020 (published, <https://langnico.github.io/globalcanopyheight/>).** "10 m ground sampling distance", CC BY 4.0.
- **Municipal green-space registers.** Sibiu, Oradea, Tulcea, Vaslui, Suceava, Râmnicu Vâlcea and Brăila publish a register viewer or PDF (published, see the matrix). None offers a tree point layer for download with a licence.

### 5.5 Street-level imagery

- **Mapillary (published, <https://www.mapillary.com/terms>).** Images under "Creative Commons Share Alike (CC BY-SA)". Data derived through the API needs the Mapillary logo. The API needs a token: it answers "Invalid OAuth 2.0 Access Token", code 190 (report 35). No Romanian coverage figure found.
- **KartaView.** Terms page renders only by JavaScript. Licence not verified. The public API `api.kartaview.org/2.0/photo` answers "Restricted access!" without a key (report 35, 2026-12-15).
- **Panoramax (published, <https://api.panoramax.xyz/api>).** Two counts exist, for two windows. Report 35 (measured 2026-12-15): 92 photos in the 2.5 km Brașov scene box, all from 2023, all CC BY-SA 4.0. The earlier count (brief 10): 188 photos from 2023–2026 in "a small box" over Brașov; the box was not recorded, so the two counts cannot be compared. Sibiu: 2 (earlier search). Licence per photo CC BY-SA 4.0.
- **Use.** Reference for roof shapes and facades during manual modelling. Do not copy textures into the scene without checking share-alike (assumed).

### 5.6 Landmarks and heritage

- **INP models on Sketchfab (new, measured and published).** The heritage institute's account `cimec` publishes monument scans under "CC Attribution" (CC BY 4.0), marked downloadable. Brașov has **35 models** (measured): among them **Casa Sfatului** (1,812,941 faces), **Biserica Neagră** (3,505,496 faces), **Turnul Alb** (778,429 faces), Turnul Negru, Poarta Ecaterinei, Bastionul Graft and Cetățuia. Model pages, for example <https://sketchfab.com/3d-models/none-51c9ea88b31f4f21a49383b28ba147da> (Casa Sfatului). The Turnul Alb description names the project "Monumente de patrimoniu 3D ale Municipiului Brașov", co-financed by Primăria Brașov (published). Other cities have none or almost none (matrix column "INP 3D models").
- **Other Sketchfab models (published by the API).** A second Biserica Neagră model is CC BY-NC-SA (not usable commercially). Bran Castle exists as CC BY-SA and CC BY-NC. Sighișoara centre exists only as "Editorial", not downloadable.
- **Fundația Monumentelor Istorice Brașov (published, <https://fmibv.ro/files/RAPORT_ACTIVITATE_FMI_2024.pdf>).** "Scanare laser 3D a Turnului Alb, realizată de Xplorate SRL" and scans of the city wall. No model or licence published.
- **LMI 2015 (published, <https://www.cultura.ro/lista-monumentelor-istorice/>).** Order 2.828/2015, Monitorul Oficial 113 bis of 15.02.2016. One PDF per county. No coordinates and no licence stated. Mirror on <https://patrimoniu.ro/ro/articles/lista-monumentelor-istorice>.
- **Wikidata (published, <https://www.wikidata.org/wiki/Wikidata:Licensing>).** Structured data under CC0. Property P1770 is "Romania LMI code". A SPARQL query (11 December 2026) found 30,247 items with an LMI code, about 5,955 coordinate values and 31 items with a height (P2048). Examples: Biserica Neagră 65 m, Turnul cu Ceas Sighișoara 64 m, Casa Sfatului Brașov 49 m, Catedrala Evanghelică Sibiu 73 m. Wikidata is an identity link, not a height source.
- **RAN (published, <https://ran.cimec.ro>, <https://data.gov.ro/dataset/repertoriul-arheologic-national>).** 29,298 archaeological sites, OGL ROU 1.0. Not needed for town scenes.
- **Wikimedia Commons (used since the landmark briefs; licences as on each file page).** Photos and plans give proportions for landmark specs. The project reads proportions and copies no geometry or texture. Licences seen in the specs: CC0, CC BY 4.0, CC BY 3.0, CC BY-SA 3.0, 3.0 ro and 4.0, and "FAL" (Altes Rathaus, Aisano). Files are listed with their author and licence in `docs/specs/landmarks.md`, `landmarks-sighisoara.md`, `landmarks-new-towns.md` (checked 2026-12-15) and `landmarks-viscri.md` (plan and drawing, CC BY-SA 4.0). Local copies and `LICENCES.txt`: `research/` on the work volume. Not re-checked in brief 77.
- **GISint layers (contract v2.23 and v2.25, `docs/specs/scene-contract.md`).** The GISint project makes point layers (GeoJSON in EPSG:4326, one meta file each; format in its `contract-out.md`). `layers-pin` copies and pins them. Four layers in all 14 towns: `lmi` (monument points, order OSM > INP > Wikidata), `osm-water`, `cismele-mymaps` (fountains; owner decision 2026-12-19 allows public use) and `overture-places` (shops and places, approximate points). Each layer becomes a `manifest.sources` entry with its licence from the meta file. Not evaluated here.
- **Warning.** `laviitor.patrimoniu.ro`, which `docs/height-sources.md` links as the heritage archive, is compromised: its WordPress API titles pages as spam and "Hacked by …" (published by the agent fetch). `/resurse-digitale` returns 404. Do not send partners to that link.

### 5.7 Institutional and municipal sources

- **data.gov.ro (measured, CKAN API, 11 December 2026).** Searches: "cladiri" 6 results, "GIS" 26, "shapefile" 5, "LIDAR" 0, "ortofoto" 1, "MNT" 1, "cadastru" 32. No national building footprint, no height and no LiDAR. Useful: the MApN terrain model and orthophoto above, SIRUTA, administrative boundaries.
- **ANCPI cadastre and INSPIRE.** A search snippet mentions an INSPIRE buildings view service at `geoportal.ancpi.ro/inspireview/...BU_View...`. **Not verified**: the host does not resolve, and the EU INSPIRE geoportal failed in DNS. The ANCPI open-data hub lists one dataset only (published, <https://open-data-ancpi.hub.arcgis.com/api/search/v1/collections/all/items>).
- **SIRUTA (published, <https://data.gov.ro/dataset/siruta_s1-2026>).** INS, CC BY 4.0, 2026 edition, CSV.
- **2021 census.** The census site lists a "Fondul de clădiri de locuit" release for December 2023. Locality data and licence not verified.
- **Municipal portals (published, fetched 11 December 2026).** Most county seats publish viewers, not downloads. None publishes a licensed city-wide building layer with heights. Notes:
  - **Brașov.** GIS links on <https://www.brasovcity.ro/harta-site>; several return 404; the map2web viewer is JavaScript only. A digital twin of the historic and civic centre (about 500,000 EUR, ADR Centru funding, project "D.I.G.I.T.A.L." Aug 2026–Aug 2028) was announced on 10 November 2026; the tender is in preparation. No 3D data exist yet.
  - **Oradea.** The metropolitan area's ArcGIS Online account publishes `Cladiri_IMEA_view` (measured: 275 polygons, extent 21.917–21.953 E, 47.039–47.077 N, central Oradea). Fields include `RegimDeInaltime` (values 4, 8, 12, 16, 20, 40; meaning not verified) and `MaterialInvelitaoareSarpanta` (roof covering). No licence stated. <https://services.arcgis.com/MxgC1VWoHdi1aTRe/arcgis/rest/services/Cladiri_IMEA_view/FeatureServer/0>
  - **Cluj-Napoca.** GIS viewer at <https://gis.primariaclujnapoca.ro/Public/> (HTTP 403 to scripts). Open data on data.gov.ro: 16 tables, CC BY 4.0, no geometry.
  - **Iași.** Open-data portal <https://iasi.oras.digital/> with 15 datasets; none is buildings.
  - **București.** No open portal yet. A contract to update the city's urban data bank and build an open-data platform (2,947,190 RON, concluded 24.04.2025) is in progress (published, TED notice 348188-2026).
  - **Arad.** GIS viewer behind a login.
  - **Târgu Mureș.** A digital-twin contract is reported in news only; not verified.
  - **Vendors (assumed from the URLs).** map2web.eu serves Brașov, Iași, Suceava, Râmnicu Vâlcea, Giurgiu and Alba Iulia; info-design.ro serves green-space registers. Neither shows a download or a licence.

### 5.8 Google sources

The project does not put Google-derived geometry or measurements into its scenes today. This section records the terms and the rule.

**Rule (owner decision, 2026-12-18, `CLAUDE.md`; this section only describes it).**
- Open datasets that Google publishes under an open licence are allowed as a source, with attribution and provenance like any other estimate. Confirm the licence on the dataset page before the first use.
- Google Maps imagery, Street View and Photorealistic 3D Tiles: the terms forbid derived data. The owner accepts the risk, but each use needs the owner's yes for that use. Anything derived stays marked in the provenance, separable from the release, and named in the credits. Agents do not fetch such imagery on their own.
- Status (report 35): nothing was fetched from these products.

**Terms (published; the texts are the reason for the owner's "each use" rule).**

- **EEA terms §3.3.2 (published, <https://cloud.google.com/terms/maps-platform/eea>, last modified 26 August 2026).** "(a) No Scraping … will not export, extract, or otherwise scrape Google Maps Content for use outside the Services." "(c) No Creating Content From Google Maps Content … will not … (i) trace or digitize roadways, building outlines … (ii) create 3D building models from 45° Imagery … (iii) build terrain models based on elevation values from the Elevation API".
- **Photorealistic 3D Tiles (published, <https://developers.google.com/maps/comms/eea/map-tiles>).** For projects created after 8 July 2025 with an EEA billing address: "Photorealistic 3D tiles are not available. The Map Tiles API will throw a `403` HTTP error". Satellite 2D tiles are not available either.
- **Map Tiles API policies (report 35, <https://developers.google.com/maps/documentation/tile/policies>, last updated 2026-12-09).** "You may not use Map Tiles API for any non-visualization use cases, such as: Image analysis; Machine interpretation; Object detection or identification; Geodata extraction or resale; Offline uses". Support staff "can't provide legal advice or grant exceptions".
- **EEA terms §3.3.2(c)(v) (report 35).** Customer will not "use Google Maps Content to improve machine learning and artificial intelligence models, including to train, test, validate or fine-tune the models". §16.12: an amendment must be written, state that it amends the agreement, and be signed by both parties.
- **Street View (report 35, EEA Service Specific Terms of 2026-12-09, §9.1).** "Customer may not use Street View Tiles from the Map Tiles API With any Map."
- **Google Earth Additional Terms (report 35, <https://www.google.com/help/terms_maps-earth/>, last modified 2025-06-04).** No mass download or bulk feeds of the content; no use of Earth "to create or augment any other mapping-related dataset" for a substitute service.
- **Geo permissions (report 35, <https://www.google.com/permissions/geoguidelines/>).** "You may not use output … from Google Earth, Google Earth Pro, or Earth Studio to reconstruct 3D models or create similar content". Street View: creating data from the images, and using applications to extract information, are prohibited; "These restrictions apply to all academic, nonprofit, and commercial" uses.
- **Google Open Buildings (open dataset; allowed by the rule).** v3 page, read 2026-12-19: dual licence, user picks "CC BY-4.0" or "ODbL v1.0"; coverage "Africa, South Asia, South-East Asia, Latin America and the Caribbean". No Romanian data (section 5.1). The licence of the 2.5D Temporal release was not read again (as of section 5.1).
- **Verdict.** A side-by-side live view through Google's own 3D Maps product stays possible. Copying its geometry, heights or imagery into our scene needs the owner's yes for that use (rule above). By the text, a signed written amendment from Google (through Google Sales) would remove the contract risk; the owner has not asked for one (report 35, decision 6).

## 6. What to ask partners for

| Partner | What they hold | What to ask |
|---|---|---|
| **ANCPI** (Agenția Națională de Cadastru și Publicitate Imobiliară) | MNT tiles; the 1 m Brașov city model of 2008–2009; LAKI II and LAKI III terrain and surface models; orthophotos | 1. The current download address for MNT tiles G12 and F12 (Brașov) and G09 (Sibiu), since `geoportal.ancpi.ro` does not resolve. 2. The 1 m Brașov city terrain model (licence table row 8), and whether a matching surface model exists. 3. The licence of LAKI III tiles, and whether Zone B (Suceava, Neamț, Bacău, Vrancea) is delivered. 4. Whether the INSPIRE buildings service (BU) has public outlines and floor counts. |
| **INP** (Institutul Național al Patrimoniului) | 35 Brașov monument models already on Sketchfab under CC BY 4.0; LMI | 1. Confirm that CC BY 4.0 covers simplified, recoloured copies in a public web scene. 2. Ask whether the same project scanned Sibiu, Sighișoara or Oradea monuments. 3. A machine-readable LMI with coordinates, if one exists. 4. Fix or remove the compromised `laviitor.patrimoniu.ro` site. |
| **Primăria Brașov** | the digital twin tender (D.I.G.I.T.A.L.); the residential GIS with floor counts used by the noise study; the "Monumente de patrimoniu 3D" project | 1. Put a clause in the digital twin tender: simplified public models and open reuse terms (CC BY or ODbL). 2. A 500 m export of building outlines with floor counts, no owner data. |
| **Zona Metropolitană Oradea** | `Cladiri_IMEA_view` (275 historic buildings, height regime, roof material) | Written permission to reuse the layer, and the meaning of the `RegimDeInaltime` codes. |
| **Copernicus Data Space** | Urban Atlas building height and street trees for 34–35 Romanian FUAs | No request needed. Create a free account. |
| **Fundația Monumentelor Istorice Brașov** | laser scans of Turnul Alb and the city wall (2024) | Only if the INP Turnul Alb model is not enough: a simplified exterior and the reuse terms. |
| **MApN** (army geospatial agency) | 25 m terrain, 1.5 m orthophoto, both CC BY 4.0 | No request needed. |

## 7. Method and reproduction

**Matrix script.** `scripts/coverage_matrix.py`, output `docs/evidence/coverage-matrix.json` and `docs/evidence/eubucco-romania.json`. Python 3.12 through `uv` (measured versions: pyarrow 26.0.1, shapely 2.2.0, pyproj 3.8.0):

```sh
export UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-10
export UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache
uv venv $UV_PROJECT_ENVIRONMENT --python 3.12
uv pip install --python $UV_PROJECT_ENVIRONMENT/bin/python pyarrow shapely pyproj
PY=$UV_PROJECT_ENVIRONMENT/bin/python
S=/Volumes/geana/NAS-devbox/3d-cities
$PY scripts/coverage_matrix.py --pbf $S/sources/romania-latest.osm.pbf \
  --eubucco $S/sources $S/sources/eubucco \
  --work $S/research/sources-10/matrix --lidar-dir $S/research/sources-10/lidar \
  > docs/evidence/coverage-matrix.json
# Whole-file counts of the EUBUCCO region files:
$PY scripts/coverage_matrix.py --eubucco $S/sources $S/sources/eubucco --region-summary \
  > docs/evidence/eubucco-romania.json
```

It needs `osmium` (1.19). A full run took 3 min 40 s on the NAS, web queries included (measured). A second run reuses the saved web answers.

**What the script does.**

1. **Centre.** It reads the `place=city|town` nodes of the OSM file. For 13 towns, the table in the script names the main square. When OSM has that square (`place=square` or a pedestrian area) within 3 km, the script uses it. Otherwise it uses the place node. The JSON records which one, and the distance between them.
2. **Window.** A 1 × 1 km square in EPSG:3035 around the centre. The pipeline scene is 500 m plus a 150 m buffer, so the window is a little larger than one scene.
3. **OSM counts.** Buildings (closed ways and multipolygons) whose representative point lies in the window; the share with `height` or `building:levels`; `roof:shape`, `building:part`, LMI and Wikidata objects.
4. **EUBUCCO match.** The rule of `scripts/audit_heights.py`: OSM closed ways without `height` and `building:levels`, EUBUCCO candidates with a positive height up to 100 m outside the window, intersection over union ≥ 0.65, unique in both directions. The script also counts OSM outlines that are at least half covered by EUBUCCO polygons (`half_covered`). That count shows what an area-weighted transfer could reach. The pipeline does not use it.
5. **Height-ready share** = (OSM buildings with a height tag or a floor count + matched EUBUCCO heights) ÷ all OSM buildings in the window. This is the share that gets a height without a default.
6. **EUBUCCO area missing in OSM** = the area of EUBUCCO buildings that overlap OSM buildings by less than 10 %, ÷ the OSM building area. It is a proxy for footprints that OSM lacks (mostly Microsoft footprints).
7. **LiDAR index and MNT tile.** Intersection of the window with the five resolution-zone layers and the 189-tile MNT index (ArcGIS Online, see 5.2).
8. **Urban Atlas.** Romanian 2021 building height and street tree products listed in the Copernicus Data Space catalogue, matched to the town by name.
9. **INP 3D models.** Sketchfab search of the account `cimec` for the town name; a model counts when its name contains the town name (case-sensitive, "jud. X" excluded).

**Inputs and hashes.** The JSON records the sha256 of the PBF, of the eight EUBUCCO files, of the LiDAR layers and of the saved catalogue answers.

**Agreement with the earlier audit.** The earlier audit (`docs/evidence/height-matches.json`) used three small windows and found 98.7 % (Brașov), 98.7 % (Sibiu) and 17.6 % (Oradea). The 1 km windows give 99.1 % (771 of 778), 94.9 % (765 of 806) and 26.6 % (222 of 834). The windows are larger and centred on the squares, and OSM changed since then, so the denominators differ. The ranking of the three towns is the same.

**Limits.**

- The match rate measures footprint matching. It does not measure height accuracy. EUBUCCO heights are estimates.
- One window per town. A town can be good in the centre and poor outside it.
- The window centre is the place node for most towns. For a few towns the place node is not in the historic centre (Brașov's is 2 km east of Piața Sfatului; the script uses the square there). Check the centre before you build a town.
- The LiDAR column comes from a university index, not from ANCPI.
- The municipal column is a web search on one day. "None found" does not prove that nothing exists.
- Research agents fetched part of the published facts in this session; their raw notes are on the NAS in `/Volumes/geana/NAS-devbox/3d-cities/research/sources-10/agent-*/`.

## 8. Not verified and not reachable

| Item | Why |
|---|---|
| Copernicus Land portal (Urban Atlas 2012 city list, EU-DEM, Tree Cover Density, Small Woody Features) | `land.copernicus.eu`, `sdi.eea.europa.eu`, `discomap.eea.europa.eu` returned HTTP 503 ("Temporary disruption to European Environment Agency online services") all day. We used Wayback copies and the Copernicus Data Space catalogue instead. |
| ANCPI downloads (MNT, LAKI, INSPIRE) | `geoportal.ancpi.ro` and `inspire.ancpi.ro`: no DNS record. `geoportal.gov.ro`: timeout. |
| EU INSPIRE geoportal | DNS failure. |
| FABDEM dataset page (Bristol) | connection reset. |
| GlobalBuildingAtlas on Hugging Face | HTTP 401. |
| EUBUCCO paper (Nature) | redirect to a login. |
| eGISpat (INP spatial database), `lmi.cultura.ro` | no DNS record. |
| Municipal sites: oradea.ro (403), Cluj GIS (403), several county seats | see 5.7; 13 towns not checked at all. |
| KartaView terms | JavaScript only. |
| Târgu Mureș digital twin, București "harta 3D" | news only, pages returned 403. |
| SRTM licence, JAXA AW3D30 terms | NASA page 403; JAXA site unavailable. |
