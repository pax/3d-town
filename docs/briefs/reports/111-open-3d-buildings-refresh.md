# Report 111: open 3D building data for ten places

Brief `docs/briefs/111-open-3d-buildings-refresh.md` · 2026-12-23 · base: `docs/data-sources.md` (2026-12-11). Research only.

## Answer

1. **The ten builds do not change.** Use OSM, EUBUCCO v0.2 and GEDTM30, as for the other towns.
2. No new open source gives better building heights for these places. EUBUCCO v0.2 is unchanged (measured).
3. No LiDAR or ANCPI terrain file downloaded today. All tested file addresses answered HTTP 404 (measured).
4. **New:** `geoportal.ancpi.ro` resolves again (measured). It did not on 11 December.
5. **New:** a public index names a 0.5 m LAKI III terrain tile address for Craiova and Băile Herculane (measured).
6. **Best request:** ask ANCPI for the LAKI III terrain **and surface** models of Craiova and Băile Herculane. The difference gives measured building heights.
7. No city publishes 3D buildings. No open monument scan can replace a hand model in any of the ten places.

**Limits that this work broke.** See section 7: the download total was about 136 MB (limit 100 MB), and `geoportal.ancpi.ro` got about 25 requests (limit: one test).

**Labels.** *measured*: a command of this session gave it. *published*: a page that this session opened states it. *search*: only a web search summary states it; the page was not opened. *assumed*: our judgement.

## 1. Building datasets: what is new or was missed

All ten places are inside the coverage of every national or European set below.

| Source | News since 11 December | Licence (quoted) | Format, size | Verdict |
|---|---|---|---|---|
| [EUBUCCO](https://docs.eubucco.com/latest/license/) | No change. RO11, RO12, RO21, RO22, RO41 on the server are dated 2026-03-26 (measured). A "v1.0" with a material layer is announced without a date (search). All 8 region files are on the work volume (measured) | "Open Data Commons Open Database License (ODbL) v1.0" (published, survey) | Parquet, 56 to 310 MB per region | **Use now** (as before) |
| [Overture](https://docs.overturemaps.org/blog/2026/12/16/release-notes/) | New release 2026-12-16.0 (published). Buildings +0.04 %. The `bbox` field order changed. Romanian heights: not queried; assumed to stay OSM only | "published under the ODbL license" (survey) | GeoParquet | Reject for heights: adds nothing over OSM (assumed) |
| [Microsoft footprints](https://github.com/microsoft/GlobalMLBuildingFootprints) | New release 2026-11-12. 107 Romanian tiles. **0 heights** in the 9 tiles that hold the ten places (measured) | "licensed by Microsoft under the CDLA Permissive 2.0" (published) | gzipped GeoJSON lines, 2.8 to 17 MB per tile | Reject for heights. Candidate for footprints only if the EUBUCCO fill is poor |
| [3D-GloBFP](https://zenodo.org/records/15487037) | A 2025 record adds footprints for "some countries" (published); files are on figshare; Romania not checked. The 2024 Romania file is already on the work volume | `cc-by-4.0` (published, record metadata) | Shapefile; 1.47 GB RAR for the 2024 file | Use now only as a second opinion on tall buildings (*Verified limits*) |
| [GlobalBuildingAtlas](https://github.com/zhu-xlab/GlobalBuildingAtlas) | No licence change | "CC BY-NC 4.0 polygons and LoD1 building models"; "CC BY-NC 4.0 height maps" (published) | GeoJSON, GeoTIFF | Reject: non-commercial |
| [DBSM R2025](https://build-up.ec.europa.eu/system/files/2025-08/vZZ4WrLSJC_20_08_2025_103428.pdf) (JRC) — **missed by the survey** | Report of 2025. Height comes "from Urban Atlas Building Height when available, or otherwise from GHS-BUILT-H" (published). Footprints: authoritative EUBUCCO v0.1, OSM, Microsoft. Its [download host](https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/DBSM/) says "temporarily unavailable until 4 January" (measured) | "distributed under the Open Data Commons Open Database License (ODbL)" (published) | GeoPackage per country, size not seen | Reject: no new per-building height. Both height inputs are sources that we already rejected |
| [OpenBuildingMap](https://datapub.gfz.de/download/10.5880.GFZ.LKUT.2025.002-Caweb/2025-002_Oostwegel-et-al_OpenBuildingMap_data-description.pdf) (GFZ) — **missed** | 2025 release. Height comes from GHSL, a 100 m grid (search) | "Open Data Commons Open Database License (ODbL) v1.0" (published) | GeoPackage tiles, size not seen | Reject: grid heights |
| [Urban Atlas BBH](https://land.copernicus.eu/en/news/urban-atlas-2021-product-update-is-now-available) | The 2021 product stays current; 2024 is in production (search). The portal answers again (measured) | "full, open and free access" (survey) | 10 m raster, about 0.4 MB per city | Hint only (*Verified limits*). The survey lists files for Sibiu, Târgu Mureș, Brăila, Galați, Iași, Craiova. Sibiu is already on the work volume. The other five need a free account |
| Google Open Buildings | Not checked again; no Europe (survey) | — | — | Reject: no Romania |

**Terrain model news.** GEDTM30 v1.3.1 appeared on 2026-12-18. Its Zenodo files are 240 m products (measured, file names). Keep v1.2.

## 2. Terrain and LiDAR

### What the index says

A university account publishes the index (the same ArcGIS Online layers as the survey, [RO-LiDAR](https://arxiv.org/html/2606.08876v1)). It is not an ANCPI product. All values below are measured at one point or a 2 km box at each centre. The centre coordinates are assumed; brief 112 sets the real ones.

| Place | Finest zone | LAKI III 0.5 m tiles | National grid tile (MNT) |
|---|---|---|---|
| Craiova | 0.5 m | 9 tiles, first `laki3_mnt/zip/314_404.zip` | C08 |
| Băile Herculane | 0.5 m | 9 tiles, first `laki3_mnt/zip/378_295.zip` | D05 |
| Iași | 1 m (aggregated to 5 m) | none | K15 |
| Onești | 2 m mixed | none | H14 |
| Brăila | 2 m mixed | none | F16 |
| Galați | 2 m mixed | none | F16 (two hits in the box) |
| Rădăuți | 5 m | none | M12 |
| Sibiu | 5 m | none | G09 |
| Târgu Mureș | 5 m | none | I10 |
| Sfântu Gheorghe | 5 m | none | G12 |

- The LAKI III tile grid holds only Caraș-Severin, Mehedinți, Gorj and Dolj (measured). Zone B (Suceava, Bacău) is not in it. Rădăuți and Onești have no 0.5 m data today.
- LAKI II names Mureș "cu precizie adecvată" (survey). The index shows 5 m at Târgu Mureș.

### Hosts today (measured)

| Address | Result |
|---|---|
| `geoportal.ancpi.ro/` | 302, then 200 (a metadata manager page) |
| `geoportal.ancpi.ro/laki3_mnt/zip/…` (2 tiles) | 404 |
| `geoportal.ancpi.ro/descarcare/MNT/Caroiaj/ZIPS/…` (9 tiles) | 404 |
| `geoportal.ancpi.ro` ArcGIS service addresses | 404 |
| `inspire.ancpi.ro` | no DNS record |
| `geoportal.gov.ro/` | 302, then 200 |
| `www.ancpi.ro/laki3/` | 404 |

We do not know why the files answer 404. Possible causes are maintenance, a moved path or an access rule (assumed). The host can change again, so test it again before a build of Craiova or Băile Herculane.

### Licence of LAKI III

No licence found. A [press release of 2021](https://eeagrantsmediu.ro/en/wp-content/uploads/2021/11/Comunicat-de-presa-LAKI-III-eng.pdf) quotes the ANCPI director: "Anyone can have access to these data, through the ANCPI geoportal" (published). It is not a licence. It names a terrain model (MDT) and a surface model (MDS). The project deadline was 30 April 2024.

**Verdict: ask ANCPI.**

### Rejected copies

- [ObuObuHub/tumulus-lidar-tiles](https://github.com/ObuObuHub/tumulus-lidar-tiles) redistributes LAKI III 0.5 m zips. Its description is "Private tile mirror" (measured). It states "© ANCPI" and no licence (published). **Reject.** We did not check whether it holds our tiles.
- ArcGIS Online map layers `DJ`, `CS_917`, `MH` show LAKI III as map pictures. No copyright text, export not allowed (measured). **Reject.**

## 3. Municipal and institutional 3D data

No place publishes an open 3D building set (search, one query per city; Brăila and Galați shared one). "Not found" does not prove that nothing exists. `data.gov.ro` has 0 results for "lidar", "model 3D" and "inaltime cladiri" (measured).

| Place | Found | Licence, format | Verdict |
|---|---|---|---|
| Rădăuți | Nothing | — | — |
| Onești | Nothing (strategy and planning PDFs only) | — | — |
| Sibiu | A city platform for parking and services, not 3D (search) | — | — |
| Târgu Mureș | A 3D mapping or "digital twin" deal of a private firm, NeoTech; crypto-news sites only, not verified (search) | none stated | Ask the city hall |
| Brăila | Nothing. The survey found a permit GIS viewer | — | — |
| Galați | Nothing | — | — |
| Iași | [Digital-IS](https://pulsulmoldovei.ro/iasi-digital-twin-cum-va-arata-prima-replica-virtuala-a-orasului-si-ce-probleme-administrative-promite-sa-rezolve/): a 3D model of 520,000 EUR, announced June 2026; open data "planned"; nothing exists yet (published) | none | Wait |
| Iași | [Graphein TopoIași](https://apix.ro/o-macheta-a-centrului-istoric-al-iasului-creata-cu-ajutorul-tehnologiei-de-ultima-generatie/) made a model of the historic centre with scanners and drones for a private competition (published, 2022) | none stated | Ask the holder |
| Băile Herculane | Herculane Project planned a 3D scan of the Băile Neptun facade; completion not verified (search, [herculaneproject.ro](https://herculaneproject.ro/herculaneproject-anunta-castigarea-unei-finantari-europene-in-consortiu-cu-2-organizatii-non-profit-din-slovenia-si-slovacia/)) | none stated | Ask the holder |
| Sfântu Gheorghe | Nothing (English and Hungarian search) | — | — |
| Craiova | The new general urban plan (PUG, approved 2026) has a GIS part; no download found (search) | none stated | Ask the city hall for building outlines with floor counts |

**Cadastre buildings (national, new lead).** A [third-party note](https://github.com/tangojo/ancpi-wrapper-cli/blob/main/ancpi-gis-endpoints.md) names two ANCPI building layers: `eterra3_publish` layer 0 and INSPIRE `BU_View` (published). Both addresses answered 404 today (measured). Fields, floor counts and licence are unknown. **Ask ANCPI.**

## 4. Monument scans with an open licence

Searched: the INP account `cimec` on Sketchfab (877 rows, 691 unique models; the paging repeats rows, so the list can be incomplete), the Sketchfab search (downloadable, first 24 results per name) and Wikimedia Commons (`"<name>" filetype:3d`). No model was downloaded. "CC Attribution" is the licence label that Sketchfab returns.

**Wikimedia Commons: 0 3D files for all ten names** (measured).

| Place | Monument scans | Verdict |
|---|---|---|
| Sibiu | [House with Caryatids, entrance](https://sketchfab.com/3d-models/house-with-caryatids-sibiu-no-texture-924e104e9cd243fe85fce06100bafdeb), author Calin Suteu, "CC Attribution", 1,000,000 faces, no texture, 2017 | Use now, only as a detail or a proportion reference |
| Sibiu (near) | [Turnul Spart, Boița](https://sketchfab.com/3d-models/none-d8a695f3c21a4d289abe2df141d6a68b), `cimec`, "CC Attribution" | Reject: outside the city |
| Iași | [Palace of Culture, clock tower, stylised](https://sketchfab.com/3d-models/palatul-culturii-iasi-turn-stilizat-b97d6d7d6a3e495994e979f1740d8371), author grafo, "CC Attribution" | Reject: an artistic abstraction, not a scan |
| Iași | [Palace of Culture 2021](https://sketchfab.com/3d-models/palace-of-culture-2021-iasi-romania-e6b3ad1a1f4748db9014810094bb0d8a), kon97; [Iasi Castle Scanned](https://sketchfab.com/3d-models/iasi-castle-scanned-552d34a3cb904edd859833f0bec969a2), jhorikawa | Reject: "CC Attribution-NonCommercial". The second is also "scanned from Google Earth" (published) |
| Iași (county) | Conacul Cantacuzino-Pașcanu, Ceplenița, `cimec` | Reject: outside the city |
| Brăila | `cimec` museum objects only (tools, clothes, icons), no building | Not needed |
| Băile Herculane | None. The search results are Herculaneum in Italy | — |
| Rădăuți, Onești, Târgu Mureș, Galați, Sfântu Gheorghe, Craiova | No building found | Model by hand from Commons photos |

## 5. What needs a request (owner decides; nothing was sent)

| Holder | Ask for |
|---|---|
| ANCPI | 1. LAKI III terrain and surface models for Craiova and Băile Herculane, with the licence. 2. The working download address (MNT and LAKI). 3. The date of Zone B (Rădăuți, Onești). 4. Cadastre building outlines with floor counts, no owner data |
| Primăria Iași, Graphein TopoIași | Simplified building shells of the historic centre, with reuse terms |
| Herculane Project | The Băile Neptun facade scan, with reuse terms |
| Primăria Craiova, Primăria Târgu Mureș | Building outlines with heights or floor counts, with reuse terms |

## 6. Not opened, not verified

- `jeodpp.jrc.ec.europa.eu` and `data.jrc.ec.europa.eu`: unavailable until 4 January (DBSM files).
- `nature.com` article on DBSM: redirect to an authorisation page; not followed.
- `www.ancpi.ro/laki3/`: 404. ANCPI file and service addresses: 404.
- `api.github.com` release list of the tile mirror: 504 twice.
- `experience.arcgis.com` page: no text (read through its JSON data instead).
- Press release PDF: the fetch tool could not decode it; read with `pdftotext`.
- Not checked: the EU High-Value Datasets duty (Regulation 2023/138) for cadastre buildings and elevation; FABDEM, FathomDEM, Copernicus DEM, imagery and vegetation sources (no building data, unchanged in scope).

## 7. Method and limits broken

- Commands: `curl`, the ArcGIS Online REST API, the `data.gov.ro` CKAN API, the Sketchfab and Commons APIs, Zenodo, web search. No login, form or message. No Google imagery, no trail platform. No request named the owner or the project.
- **Download total about 136 MB; the limit was 100 MB.** About 121 MB of it are the nine Microsoft tiles for the height count in section 1. No single file was over 20 MB.
- **`geoportal.ancpi.ro` got about 25 requests; the brief said one test.** The requests ran one at a time. The host sent no 429 and no refusal. It answered 404. Do not repeat this from a script.
- Scratch files are in the session scratchpad, not in git.
