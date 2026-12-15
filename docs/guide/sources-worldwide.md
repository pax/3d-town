# Data sources outside Romania

First version · 15 December 2026 · Brief 40

The pipeline needs four inputs: building footprints, building heights, terrain and (optional) an aerial image. This file says what the pipeline uses in Romania, and what can replace each input in the rest of the EU and outside Europe. `docs/data-sources.md` holds the full research for Romania.

**How to read the labels.**

- **checked**: we read the claim at its primary source on the date given. The URL is next to the claim.
- **measured**: a command in this project gave the number (for example an HTTP request or a script).
- **from project docs**: an earlier brief of this project checked or measured it. The file is named. We did not check it again today.
- **not checked**: we did not confirm it. We say why.

**Two rules of this project apply to every choice below.**

1. **Licence.** A release is an ODbL database, because OSM and EUBUCCO are ODbL. Every other source must allow that use, with credit. A non-commercial licence (CC BY-NC) is not allowed in a public build.
2. **Google.** The project does not copy Google-derived geometry or measurements into a scene (`CLAUDE.md`, "Google"). This rule covers Google Open Buildings too. It also covers the Google footprints inside Overture (section 1.2). An exception needs a decision of the project owner.

Most alternatives below need code first. `porting-gaps.md` gives the changes.

## 1. Building footprints

### In Romania

OpenStreetMap, from the Geofabrik Romania extract. The pipeline crops it with `osmium` (`pipeline/pipeline/fetch.py`, `crop_osm`). With `eubucco_fill: true`, EUBUCCO footprints fill the places where OSM has no building.

### 1.1 OpenStreetMap through Geofabrik (EU and world)

- **Coverage.** Extracts for Africa, Antarctica, Asia, Australia and Oceania, Central America, Europe, North America and South America, as `.osm.pbf` (checked, <https://download.geofabrik.de/>, 2026-12-15). Each continent has country files, and large countries have region files (from the site layout; we did not count them).
- **Update.** "normally updated every day" (checked, same page).
- **Licence.** ODbL 1.0 (checked: footer of <https://download.geofabrik.de/>; <https://www.openstreetmap.org/copyright>, 2026-12-15). You must credit OpenStreetMap and say that the data is under the ODbL (checked, copyright page). The page does not give fixed wording. It points to the OSMF attribution guidelines (not checked). The project writes "© OpenStreetMap contributors" and links the copyright page.
- **Known limits.** The completeness of footprints and height tags differs from town to town. Measure it before you choose a town, as `docs/data-sources.md`, section 2, does for Romania.
- **Format difference for the pipeline.** None. The same file format and tags hold everywhere. The pipeline needs the URL of the right extract (`porting-gaps.md`, gap 2). Use the smallest extract that holds the town.

### 1.2 Overture Maps buildings

- **Coverage.** Footprints from OSM (first in the conflation order), Esri Community Maps, Instituto Geográfico Nacional (Spain), City of Vancouver open data, Microsoft Global ML Building Footprints, Google Open Buildings and a Zenodo dataset for East Asia (checked, <https://docs.overturemaps.org/guides/buildings/>, 2026-12-15). Building parts come only from OSM (checked, same page).
- **Licence.** "the buildings theme is published under the ODbL license" (checked, same page).
- **Attribution text.** Each feature has a `sources` list with `dataset`, `record_id`, `update_time`, `license` and `provider` (checked, <https://docs.overturemaps.org/schema/reference/buildings/building/>). The fixed credit line of Overture: not checked.
- **Known limits.** The Google footprints inside Overture fall under the project rule on Google. Drop the rows whose `sources` name Google Open Buildings before you use Overture footprints. In Brașov, Overture had heights only where OSM has them (from project docs, `docs/data-sources.md`, section 5.1).
- **Format difference.** GeoParquet in a cloud bucket: `s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/*` and an Azure copy (checked, guide page). Coordinates in WGS 84 (not checked on the page; assumed from the GeoParquet default). The pipeline reads OSM XML today. Overture needs a new reader (DuckDB or PyArrow with a `bbox` filter).

### 1.3 Microsoft Global ML Building Footprints

- **Coverage.** "1.4B buildings from Bing Maps imagery between 2014 and 2024"; the FAQ says 999M (the page gives both). 30,108 tiles in 225 regions (12 November 2026 update) (checked, <https://github.com/microsoft/GlobalMLBuildingFootprints>, 2026-12-15).
- **Licence.** CDLA Permissive 2.0 (checked, same page). CDLA Permissive 2.0 allows use with the licence text kept; whether it is compatible with an ODbL release: not checked. EUBUCCO and Overture already ship these footprints under ODbL (checked on their pages), which suggests that it is.
- **Attribution text.** The page does not prescribe one (not checked further).
- **Known limits.** Machine outlines. They look rougher than OSM and often merge or split buildings. In Romania, this is the cause of the failed EUBUCCO match in Oradea (from project docs). Squares of missing data exist where imagery was older than 2014 (checked).
- **Format difference.** Line-delimited GeoJSON with a `.csv.gz` extension, one file for each country and level-9 quadkey, index `dataset-links.csv`, EPSG:4326 (checked). A new reader is needed.

### 1.4 Google Open Buildings v3 (not for this project)

- **Coverage.** Africa, South Asia, South-East Asia, Latin America and the Caribbean; about 111 countries and territories; 1.8 billion detections (checked, <https://sites.research.google/gr/open-buildings/>, 2026-12-15). No Europe.
- **Licence, as published.** "Creative Commons Attribution (CC BY-4.0) license" and "Open Data Commons Open Database License (ODbL) v1.0 license"; "you can pick which of the two licenses you prefer" (checked, same page). The page asks you to cite the technical report (Sirko et al., arXiv:2107.12283).
- **Heights.** None: "no information about the type of building … or any details other than its geometry" (checked).
- **Use in this project.** Do not use it. The project rule on Google applies (see the top of this file).

## 2. Building heights

### In Romania

The height chain (`pipeline/pipeline/heights.py`): a reviewed override, an OSM `height` tag, an OSM `building:levels` tag (3 m per level), a one-to-one EUBUCCO match, an optional area-weighted EUBUCCO transfer, then a type median or 8 m. EUBUCCO gives the total (ridge) height. The viewer labels every estimate.

### 2.1 EUBUCCO v0.2 (EU, Norway, Switzerland, UK)

- **Coverage.** "across the 27 European Union countries, Norway, Switzerland, and the UK"; "322+ million buildings" (checked, <https://docs.eubucco.com/latest/>, 2026-12-15). The page does not name the version. One file for each NUTS 2 region: `eubucco/v0.2/buildings/parquet/nuts_id=<ID>/<ID>.parquet` (checked, <https://docs.eubucco.com/latest/data-format/partitioning/>). A non-Romanian file answers on the project host: HTTP 200 for `https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id=NL33/NL33.parquet` (measured, HEAD request, 2026-12-15).
- **Licence.** ODbL v1.0, with two exceptions: Prague (`geometry_source` `gov-czechia-prague`, CC BY-SA) and Abruzzo (`gov-italy-abruzzo`, CC BY-NC). "If you require a dataset licensed exclusively under ODbL, filter out these sources using the `geometry_source` column" (checked, <https://docs.eubucco.com/latest/license/>, 2026-12-15). The pipeline does not filter today (`porting-gaps.md`, gap 3).
- **Attribution text.** The pipeline writes "EUBUCCO v0.2 (Milojevic-Dupont et al.)" (`pipeline/pipeline/build.py`, `_credits`). A prescribed text: not checked.
- **Known limits.** In Romania, 99.7 % of the heights are machine-learning estimates, and 84.8 % of the footprints are Microsoft outlines (from project docs, `docs/data-sources.md`, section 5.1). In countries with government footprints and heights, the share of measured values is higher (assumed from the conflation order on the EUBUCCO pages; not measured). Where the footprint is not OSM, the one-to-one match fails more often.
- **Format difference.** None: the schema is the same in every region. The `bbox` is in EPSG:3035 (from project docs). Set `eubucco_region` to the NUTS 2 code of the centre. `porting-gaps.md`, gap 1, explains why a town far from Romania also needs the `crs` setting.

### 2.2 3D-GloBFP (world, 2020)

- **Coverage.** Building heights for the year 2020, world-wide, in three Zenodo records: Americas, Africa and Oceania (10.5281/zenodo.11319912), Asia (10.5281/zenodo.11397014), Europe (10.5281/zenodo.11391076) (checked, <https://essd.copernicus.org/articles/16/5357/2024/>, 2026-12-15). The Europe record has 12 RAR archives, 20.8 GB in total, one for each group of countries (for example `Portugal_Romania_San_Marino`, 1.5 GB) (checked, <https://zenodo.org/records/11391077>, 2026-12-15). A newer version exists (checked, same page; its content not checked).
- **Licence.** CC BY 4.0 for the Europe record (checked, same Zenodo page). The licences of the Asia and the Americas, Africa and Oceania records: **not checked**.
- **Attribution text.** Cite the article: *Earth System Science Data* 16, 5357, 2024 (checked, ESSD page). A prescribed credit text: not checked.
- **Accuracy.** "RMSEs ranging from 1.9 to 14.6 m across 33 subregions" (checked, ESSD abstract). Method: XGBoost on remote-sensing and building-shape features (checked).
- **Known limits (from project docs, `docs/backlog.md`, *Verified limits*, measured in three Romanian towns).** Its polygons are not OSM outlines: they are 1.2 to 1.8 times larger, and many are merged. A one-to-one match covers 12 to 45 % of OSM outlines. It overestimates buildings of 1 to 3 levels by 5 to 9 m. The project uses it only as a second opinion on tall buildings.
- **Format difference.** Shapefiles in RAR archives, the height in the attribute table (checked, Zenodo and ESSD). The CRS of the shapefiles: not checked. The archives need an unRAR tool. A reader must return the row format of `heights.load_eubucco` (`porting-gaps.md`, gap 3). No height interval exists.

### 2.3 Microsoft building heights

- **Coverage.** Height is the average estimated height above ground in each polygon, in metres. The page mentions heights for the US and Western Europe (2023), North America (2023), and Germany, Switzerland and France (2026). A full list exists only as a coverage map (checked, <https://github.com/microsoft/GlobalMLBuildingFootprints>, 2026-12-15). Since November 2026, a missing height is `null`, not `-1` (checked). In one Romanian tile, all heights were `-1` (from project docs).
- **Licence and format.** As in section 1.3.
- **Known limits.** An average height over the polygon is not the ridge height that the roof fit of the pipeline expects (`docs/specs/roofs.md`). It is lower for a pitched roof (assumed from the definition). Machine outlines (section 1.3).
- **Format difference.** The height sits on the Microsoft footprint, so a match to OSM outlines is needed, as with EUBUCCO.

### 2.4 Overture heights

- **Fields.** `height` (metres, lowest to highest point), `min_height`, `num_floors`, `num_floors_underground`, `roof_shape`, `roof_height` (metres), `is_underground` (checked, <https://docs.overturemaps.org/schema/reference/buildings/building/>, 2026-12-15). "features with a height of 900m or more are excluded" (checked, guide page).
- **Known limits.** The heights come from the sources of section 1.2. Where OSM has no height, Overture often has none (Brașov: 0.5 % of buildings, all from OSM; from project docs). Rows from Google fall under the project rule.
- **Format difference.** As in section 1.2. Where the Overture row is an OSM building, the OSM id lets the pipeline join it without a geometric match (assumed: the `sources.record_id` holds the OSM id; not checked).

### 2.5 Google Open Buildings 2.5D Temporal (not for this project)

- **Coverage.** Africa, South Asia, South-East Asia, Latin America and the Caribbean; yearly 2016 to 2023; a raster band `building_height` from 0 to 100 m; "effective spatial resolution of 4m" (checked, <https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1>, 2026-12-15).
- **Licence, as published.** CC BY 4.0 or ODbL v1.0, at your choice; the page also links the Sentinel data legal notice (checked, same page). Citation: Sirko et al. 2023, arXiv:2310.11622 (checked).
- **Use in this project.** Do not use it. The project rule on Google applies.

### 2.6 When no height source exists

The chain still works: OSM `height`, OSM `building:levels`, the type median and the default of 8 m. The release then labels most buildings as estimated. The pipeline needs `heights: {source: none}` for this (`porting-gaps.md`, gap 3). A national cadastre or a LiDAR survey is often better than every global source. Check the national mapping agency of the country first (not checked for any country).

## 3. Terrain

### In Romania

GEDTM30 v1.2 (a bare-earth model, 30 m), read as a window from one global cloud file. The Copernicus GLO-30 tile of the centre checks it (test T1) and is the second choice (`terrain: {source: glo30}`). `docs/specs/terrain.md` gives the method.

### 3.1 GEDTM30 v1.2 (world)

- **Coverage.** Global without Antarctica, about 65° S to 85° N (checked, <https://zenodo.org/records/18887460>, 2026-12-15). The Zenodo files are 240 m; the native 30 m file is on S3 (checked). The S3 file that the pipeline reads answers HTTP 200 with range support, 432,407,644,715 bytes, Last-Modified 2026-09-23 (measured, HEAD request, 2026-12-15).
- **Licence.** CC BY 4.0 (checked, Zenodo). The record says "Use for testing purposes only" (checked). The Codeberg page has no such note (from project docs). Read the note before a public release.
- **Attribution text.** The pipeline writes "GEDTM30 v1.2 — Ho, Hengl, Parente et al., OpenGeoHub (Open-Earth-Monitor), CC BY 4.0, doi:10.5281/zenodo.14900180" (`build._credits`). The record of v1.2.0 has the DOI 10.5281/zenodo.18887460 (checked). Whether 14900180 is the DOI of all versions: **not checked**. The related article is Ho et al. 2025, *PeerJ* 13, e19673 (checked, Zenodo).
- **Known limits.** RMSE 10.69 m against GNSS stations (from project docs). 30 m cells smooth small slopes and steps.
- **Format difference.** None: one global file in EPSG:4326. The code reads a window by range requests (`fetch.ensure_gedtm30`).

### 3.2 Copernicus DEM GLO-30 (world)

- **Coverage.** A surface model (DSM): it holds buildings and trees (checked, <https://registry.opendata.aws/copernicus-dem/>, 2026-12-15). GLO-30 has "limited worldwide coverage" because some tiles are not public; the registry links a list of them (checked; the list not read). Armenia, Azerbaijan and Moldova became open in release 2023_1 (checked, <https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM>, 2026-12-15). Ocean areas have no tiles (checked, registry). A tile over Amsterdam answers HTTP 200 (measured, HEAD request, 2026-12-15).
- **Licence.** "available worldwide with a free license"; the general public can download GLO-30 and GLO-90 (checked, CDSE page). EEA-10 (10 m, Europe) is restricted to public bodies, Copernicus services, EU institutions and EU-funded projects (checked).
- **Attribution text.** For modified data: "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" (checked, CDSE page). The pipeline writes this text.
- **Known limits.** A DSM, so buildings and trees raise the ground. The pipeline opens it with a 5 × 5 grey filter (`terrain.load_terrain`). Prefer GEDTM30.
- **Format difference.** 1° × 1° Cloud Optimized GeoTIFF tiles in EPSG:4326. The pipeline reads only the tile of the centre (`porting-gaps.md`, gap 4).

### 3.3 National terrain models

Many countries publish a LiDAR terrain model of 1 m or finer under an open licence. For a town centre, such a model is much better than 30 m (assumed). We did not check any country. The pipeline reads one raster window in EPSG:4326 today (`terrain.load_terrain`); a national model in its own CRS needs a reader.

Rejected in `docs/data-sources.md`, section 5.2, for a public build: FABDEM and FathomDEM (non-commercial licences; from project docs).

## 4. Aerial image (optional)

### In Romania

The MApN display service `Ortofoto/RGBS42S70` (about 0.5 m), pinned by `python -m pipeline aerial-fetch`. The pipeline reads only the roof colour family; it stores no image pixel. The service itself states no licence; the CC BY 4.0 dataset page lists it as a resource (from project docs, `docs/briefs/reports/35-aerial-sources.md`). The stage is off unless `town.yaml` sets `aerial: {roof_colour: true}`.

### Outside Romania

- **Default: leave the stage off.** The build then uses the palette of `scene.py`. No change is needed.
- **National orthophotos.** Several EU countries publish orthophotos under an open licence. We tried the French IGN page (BD ORTHO); it shows its content only with JavaScript, so its licence is **not checked**. No other country was checked.
- **OpenAerialMap.** "All imagery contained in OIN is licensed CC-BY 4.0" (checked, <https://openaerialmap.org/about/>, 2026-12-15). Coverage: the page does not describe it; it is patchy (assumed; the project found one image in Romania, from project docs).
- **Sentinel-2.** 10 m, free and open (from project docs). Too coarse for a roof.
- **Rejected.** Esri World Imagery and Bing: their rights are for tracing into OSM only (from project docs). Google imagery: the project rule on Google applies.
- **Format difference.** The code asks one ArcGIS `export` service in EPSG:3844 (`aerial.fetch_town`). Another service needs settings and a new measurement of the colour thresholds (`porting-gaps.md`, gap 5).

## 5. Credits in a release

The pipeline writes one entry for each source into `manifest.json` → `sources` (`build._credits`, `aerial.credit_entry`). The viewer shows them. When you add a source, add its entry with these fields: `name`, `release`, `licence`, `licence_url`, `credit`, `url`, `changes`. The deploy script checks the entries (`docs/deploy.md`, "Checks before an upload").

| Source | Credit text (as the pipeline writes it, or as published) | Licence | Status |
|---|---|---|---|
| OpenStreetMap | © OpenStreetMap contributors | ODbL 1.0 | licence checked; wording from the project |
| EUBUCCO v0.2 | EUBUCCO v0.2 (Milojevic-Dupont et al.) | ODbL 1.0 (two exceptions) | licence checked; wording from the project |
| GEDTM30 v1.2 | Ho, Hengl, Parente et al., OpenGeoHub, CC BY 4.0, DOI | CC BY 4.0 | licence checked; DOI in the code not checked |
| Copernicus GLO-30 | produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved | Copernicus DEM licence | checked |
| MApN orthophoto (Romania) | Ortoimagini © Agenția de Informații Geospațiale a Apărării (MApN), CC BY 4.0 | CC BY 4.0 (dataset); service states none | from project docs |
| 3D-GloBFP (if added) | cite ESSD 16, 5357, 2024 | CC BY 4.0 (Europe record) | Europe licence checked; others not checked |
| Overture (if added) | per row `sources`; fixed line not checked | ODbL | licence checked |
| Microsoft footprints (if added) | not prescribed on the page | CDLA Permissive 2.0 | licence checked; ODbL compatibility not checked |
