# Report 35 — Aerial sources for Romania, and the extractor design

Branch: this worktree branch. No pipeline or viewer change. Spec: `docs/specs/aerial-extractor.md` (draft v0).
Scripts (pipeline venv, `PYTHONPATH=<worktree>/pipeline`): `scripts/aerial35_bbox.py`, `aerial35_sharp.py` (effective
resolution), `aerial35_georef.py` (OSM shift fit), `aerial35_overlay.py`, `aerial35_probe.py` (roof colour and edge
direction). Work files: `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-35/` (`raw/`, `terms/`, `coverage/`, pictures).
All requests: 2026-12-15, User-Agent `town-research/1.0`, no account, no token, one request at a time.

## Recommendation

**A finer open source exists.** The MApN/AIGA display service `Ortofoto/RGBS42S70` gives about **0.5 m** of real detail
(measured), with warm, clear colours, over **all nine towns** (measured). The CC BY 4.0 dataset on data.gov.ro lists this
service's web map as its own viewer resource (published). It is a different flight from the 1.5 m image of brief 34.
Build the extractor on it. First module: the common aerial stage plus roof colour (`aerial-1`, about 3 to 4 days).
Trees, ground material and a footprint report follow. Dormers, chimneys, hip roofs and road markings wait for a source
of 0.2 m or a surface model; none is open today.

The one weak point is the licence link: the service itself states no licence. The owner should decide whether the
dataset page is enough, or ask AIGA for a one-line confirmation (section "Decisions").

## Source table

| Source | Observed resolution | Year | Nine towns | Access (worked?) | Licence verdict |
|---|---|---|---|---|---|
| **MApN/AIGA `Ortofoto/RGBS42S70`** | **≈ 0.5 m** (measured; cache levels to 0.26 m) | "2017 - 2020" (published, web map snippet); no date in the service | **9 of 9** (measured) | `https://inspire.geomil.ro/network/rest/services/Ortofoto/RGBS42S70/MapServer/export` — worked | **Usable, with a caveat.** Dataset licence CC BY 4.0; the dataset lists the web map of this service as "Aplicație de vizualizare Ortoimagini". The service has no licence text. |
| MApN/AIGA INSPIRE `OI_View` + GeoTIFF zips | 1.5 m (measured, brief 34) | 2017-2020 (published) | 9 of 9 (assumed; national) | `…/INSPIRE/OI_View/MapServer/export` — worked (brief 34). Zip range read failed (below) | Usable: CC BY 4.0 (published). Second view for checks. |
| APIA INSPIRE `OI_View` | none (empty) | layer text "Orto2009WGS" | 0 | `https://inspire.apia.org.ro/network/rest/services/INSPIRE/OI_View/MapServer` — answers, but returns white or a checkerboard | Not usable: no content. WMS says Fees "no conditions apply", AccessConstraints "None". |
| ANCPI orthophoto 1:5000 (and LAKI II 20 cm) | 0.5 m (published, search snippet of the INSPIRE record) | — | — | `geoportal.ancpi.ro` does not resolve in DNS; the EU INSPIRE geoportal does not resolve either | Not reachable. The record snippet names a fee by area (published, unverified). Request only. |
| Copernicus VHR Image Mosaic 2021 | 2 m (published) | 2020-2022 (published) | all EEA (published) | EEA image services showed "Temporary disruption"; CLMS API 503 | Not usable: "Due to license restrictions … only available as a web map service" (published, search snippet); CDSE page: the general public may only **view** (published). |
| OpenAerialMap | 0.05 m (measured, one file) | 2022 | 1 image in Brașov (Tâmpa slope, no roofs); 0 in the other eight scenes (measured) | `https://api.openaerialmap.org/meta` — worked | Per image; this one CC BY 4.0 (published). Too local. |
| Sentinel-2, WorldCover | 10 m | yearly | all | known (`docs/data-sources.md`) | Open; apron only. Not sampled (coarser than 1.5 m). |
| Esri World Imagery | not fetched | — | — | terms only | **Not for the extractor.** Tracing vector data in ArcGIS apps is allowed and may be shared, even into OSM; systematic harvesting is not. |
| Bing aerial | not fetched | — | — | terms only | **No.** Tracing for OSM only; "cannot be published under open licenses"; service ends 30 June 2028. |
| Mapbox Satellite | not fetched | — | — | terms only | **No.** Tracing for OSM only; commercial derivatives need a paid "Commercial Satellite license". |
| Maxar / Vantor Open Data | not fetched | — | — | terms only | **No.** Disaster events only, CC BY-NC 4.0. |
| Google (Maps Platform, Earth, 3D Tiles) | **not fetched (rule)** | — | — | terms only | **No.** Quotes below. |
| Municipal portals (8 towns) | — | — | — | two web searches, no orthophoto service found | Not found. Cluj GIS returns 403 to scripts (data-sources 5.7). |
| JOSM and iD imagery lists | — | — | — | JOSM list: 1,627 entries, **none for Romania**; editor-layer-index has no `ro` folder (measured) | Confirms: no open Romanian aerial layer is registered for OSM editing. |
| Panoramax (street level) | photos | 2023 | 92 photos in the 2.5 km Brașov scene box (measured) | `https://api.panoramax.xyz/api/search` — worked | CC BY-SA 4.0 per photo (measured field). Reference for audits only. |
| Mapillary | — | — | — | `graph.mapillary.com` answered "Invalid OAuth 2.0 Access Token" (code 190) | Needs a token: not counted (rule). |
| KartaView | — | — | — | `api.kartaview.org/2.0/photo` answered "Restricted access!" | Not counted; licence not verified. |

## Samples (pinned, 22 MB in total)

Folder: `/Volumes/geana/NAS-devbox/3d-cities/sources/aerial-samples/` (one folder per source, each with `README.md` and
`SHA256SUMS`; `SOURCES.json` not touched).

- `mapn-rgbs42s70/brasov_500m_0p25.png` (sha256 `bd5b0c63…`, 4,690,453 B), 500 m at Piața Sfatului, exported at
  0.25 m. **Opened.** Seen: clay roofs read orange to brown, the Black Church roof dark brown, grey sheet roofs on the
  modern blocks, the paving grid of the square (about 3 m cells), cars and market stalls, tree crowns in the Tâmpa forest.
  A 75 m crop shows the ridge as the line between the sunlit and the shaded slope, and small dark dots along the roofs
  (roof windows or chimneys) that cannot be classified. The image is soft (JPEG cache), not hazy.
- `mapn-rgbs42s70/cluj_500m_0p25.png` (`560ae8f8…`, 5,153,513 B), 500 m at Piața Unirii. **Opened.** Seen: the hipped
  roof of St Michael's church with clear hip edges, the bright and dark halves of each slope, small white dots (skylights
  or vents), parked cars, grass and trees. The church tower leans over the square (not a true orthophoto).
- `mapn-rgbs42s70/coverage/rgb_<town>.jpg`, 200 m at the centre of Sibiu, Oradea, Sighișoara, Constanța, Iași,
  Timișoara, Ploiești. **Opened as one mosaic.** All seven have imagery. Flights differ: Constanța is bright and
  saturated, Ploiești dark and grey, Iași has strong shadows, Sibiu and Timișoara are clear.
- `apia-oi/brasov_500m_0p25.png`: every pixel (253, 253, 253). **Opened** (and an EPSG:4326 export: a checkerboard).
- `oam-tampa-2022/tampa_2022-10-16_5cm.tif` (`fa5a6b58…`, 11,721,409 B). **Opened** (1/8 preview). Seen: autumn forest,
  a hiking path in bends, grass clearings. No roofs.

## Measurements on the 0.5 m service

- **Effective resolution** (`aerial35_sharp.py`: downsample by k, upsample, RMS loss of luminance). Brașov: 1.85 at
  0.38 m, 2.16 at 0.5 m, 3.99 at 0.75 m, 5.04 at 1.0 m, 7.55 at 1.5 m. Cluj: 2.89 at 0.5 m, 5.23 at 0.75 m. The other
  seven towns show the same knee at 0.5 to 0.75 m. Detail stops near 0.5 m.
- **Another flight than brief 34.** Side by side at Piața Sfatului, shadow length and direction differ, and the 1.5 m
  image is hazy and blue while this one is warm. Colour (inline check, every third pixel of each 500 m image, Lab as in `spike34_common.rgb2lab`): the reddest 5% of pixels have median
  RGB (191, 157, 134) here, (166, 153, 162) in the 1.5 m image; a* 99th percentile 11.9 against 7.3.
- **Alignment with OSM** (`aerial35_georef.py`). Brașov: +1.75 m east, -0.75 m north on a 0.25 m grid (+2.0, -1.0 on a
  0.5 m grid), gradient ratio 1.19. Cluj: no clear peak (ratio 1.02 to 1.04, best shift jumps with the grid); the overlay
  at zero shift sits on the roofs within about 1 to 2 m by eye.
- **Roof edge direction** (probe, not a validation; outlines shrunk 0.75 m). Elongated outlines with a coherent edge
  direction (coherence ≥ 0.4): the edge runs within 15° of the outline's long axis for 76.1% (Brașov, n = 67) and 59.8%
  (Cluj, n = 87). This is a plausibility signal for a ridge check, not a measured accuracy.
- **Pixels per roof.** All 289 Brașov and 336 of 339 Cluj outlines in the windows have ≥ 16 px at 0.25 m inside the
  shrunk outline.

## Access details

- MApN folders (measured): `INSPIRE/` (EL_View, GN_View, GN_Download, MNT_Download, OI_Download, OI_View), `Ortofoto/`
  (RGBS42S70), `Topografice/` (Topo25K to Topo1000K). RGBS42S70: EPSG:3844, cache to 0.2646 m (1:1000), MIXED tiles at
  JPEG quality 75, `exportTilesAllowed: false`, `export` up to 4096 px works.
- The web map `6ac3540f196f450d992d3afbe2373902` on `gis.geomil.ro` (title "Ortofotoimagini", snippet "Ortofotoimagini
  perioada 2017 - 2020", public, `licenseInfo` empty) has one operational layer: RGBS42S70.
- data.gov.ro `package_show` of `ortofotoplan-scara-1-5000-pentru-teritoriul-romaniei` (read 2026-12-15): licence
  `CC-BY-4.0`, author "Agenția de Informații Geospațiale a Apărării", metadata modified 2025-05-08. Resources include
  "Ortoimagini vizualizare" (the INSPIRE OI_View) and "Aplicație de vizualizare Ortoimagini" ("Aplicație destinată
  vizualizării ortoimaginilor disponibile pe Geoportalul AIGA…", the web map above).
- No terms-of-use page for `inspire.geomil.ro` or `gis.geomil.ro` was found (one web search; the English site lists only
  Law 544/2001 under legislation, published by the search summary, not opened).

## Licence clauses (as published, read 2026-12-15)

### CC BY 4.0 (MApN orthophoto, OpenAerialMap image) — <https://creativecommons.org/licenses/by/4.0/legalcode.en>

- §2(a)(1): "…to: A. reproduce and Share the Licensed Material, in whole or in part; and B. produce, reproduce, and Share
  Adapted Material."
- §3(a)(4): "If You Share Adapted Material You produce, the Adapter's License You apply must not prevent recipients of the
  Adapted Material from complying with this Public License."
- §4: "Section 2(a)(1) grants You the right to extract, reuse, reproduce, and Share all or a substantial portion of the
  contents of the database; if You include all or a substantial portion of the database contents in a database in which
  You have Sui Generis Database Rights, then the database … (but not its individual contents) is Adapted Material".
- Automated access: the licence says nothing about it; the service publishes no rate rule.
- **Verdict for the ODbL release:** derived values (colours, classes, tree points) may live in the ODbL release, with the
  credit in `manifest.sources`. The licence text allows it; no further legal reading.

### Esri World Imagery — item `10df2279f9684e4a9f6a7f08febac2a9` (modified field 1795050630000), its "use cases" PDF (item `8e90a00a0a6845a49262e0b756f57a10`), and <https://www.esri.com/content/dam/arcgisonline/docs/tou_summary.pdf>

- Use cases PDF: "Esri and its imagery contributors grant Users the non-exclusive right to use the World Imagery map to
  trace features and validate edits in the creation of vector data. Users that create vector data from the World Imagery
  map can publicly share that vector data through a GIS data clearinghouse of their own or through another open data
  site. … any vector data contributed to OSM is then governed by and released under the OpenStreetMap License (e.g.
  ODbL)." It lists ArcGIS apps (Field Maps, Pro, ArcMap, Map Viewer, Community Maps Editor).
- Terms summary, "YOU MAY NOT": "Systematically harvest basemap tiles through any method other than using Esri Content
  Packages"; "Download, redistribute or self-host any content hosted by Esri."
- **Verdict:** manual tracing in ArcGIS apps, yes; an automated extractor that downloads tiles and samples colours, no.

### Bing — <https://wiki.openstreetmap.org/wiki/Bing_Maps>

- "the only legal use of Bing maps is to use the aerial imagery layer as background to do your own OSM drawing";
  "Bing aerial imagery cannot be published under open licenses"; terms quoted there: "limited solely to aerial imagery
  use in a non-commercial online editor application of OpenStreetMap maps"; "Bing Maps will be shut down as of 30 June
  2028". **Verdict:** no.

### Mapbox — <https://docs.mapbox.com/data/tilesets/guides/imagery/>

- "Mapbox grants users a license to trace imagery for OpenStreetMap. Producing derivative vector tilesets from imagery for
  commercial purposes is only permitted under a Mapbox Commercial Satellite license." The product-terms page renders by
  JavaScript only; not read. **Verdict:** no (paid licence).

### Maxar / Vantor Open Data — <https://www.maxar.com/open-data>

- "Vantor releases before and after satellite imagery into the public domain under a Creative Commons BY-NC 4.0 license";
  only for a "sudden onset disaster". **Verdict:** no (non-commercial, events only).

### Copernicus VHR 2021 — <https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/VHR-IMAGE-2021>

- Registered Copernicus services, EU institutions, EU research projects and public authorities may download; "the
  general public" may only view. Terms: ESA User License (PDF, not read). **Verdict:** no.

### Google — no imagery, tile or 3D content was fetched

1. **Maps Platform EEA Terms**, <https://cloud.google.com/terms/maps-platform/eea>, "Last modified August 26, 2026":
   - §3.3.2(a) "No Scraping. Customer will not export, extract, or otherwise scrape Google Maps Content for use outside
     the Services. For example, Customer will not: (i) pre-fetch, index, store, reshare, or rehost Google Maps Content
     outside of the Services; (ii) bulk download Google Maps Content…"
   - §3.3.2(b) "No Caching. Customer will not cache Google Maps Content except as expressly permitted under the Maps
     Service Specific Terms."
   - §3.3.2(c) "No Creating Content From Google Maps Content. Customer will not create content based on Google Maps
     Content. For example, Customer will not: (i) trace or digitize roadways, building outlines, utility posts, or
     electrical lines from the Maps JavaScript API Satellite base map type or from Street View imagery; (ii) create 3D
     building models from 45° Imagery from Maps JavaScript API; (iii) build terrain models based on elevation values from
     the Elevation API; … or (v) use Google Maps Content to improve machine learning and artificial intelligence models,
     including to train, test, validate or fine-tune the models."
   - §3.3.1(b) Customer will not "sell, resell, sublicense, transfer, or distribute the Services".
   - Definition: "Google Maps Content" means any content provided through the Services … including map and terrain
     data, imagery…"
   - §16.12 "any amendment to the Agreement must be in writing, expressly state that it is amending this Agreement, and
     be signed by both parties."
2. **Map Tiles API policies**, <https://developers.google.com/maps/documentation/tile/policies>, "Last updated
   2026-12-09": "You may not use Map Tiles API for any non-visualization use cases, such as: Image analysis; Machine
   interpretation; Object detection or identification; Geodata extraction or resale; Offline uses, including for any of
   the above". Also: "Don't create content based on Google Maps Content. For example, don't trace or digitize features
   from satellite imagery, build 3D or terrain models…" and "Google technical support engineers can't provide legal
   advice or grant exceptions … contact Sales if your use case requires custom licensing."
3. **Map Tiles API for EEA customers**, <https://developers.google.com/maps/comms/eea/map-tiles>, "Last updated
   2026-11-19": for projects linked to an EEA billing address, "Satellite image tiles in 2D Tiles are not available.
   Photorealistic 3D tiles are not available. The Map Tiles API will throw a 403 HTTP error".
4. **EEA Service Specific Terms**, <https://cloud.google.com/terms/maps-platform/eea/maps-service-terms>, "Last modified
   December 9, 2026": §9.1 "Customer may not use Street View Tiles from the Map Tiles API With any Map."
5. **Google Earth Additional Terms**, <https://www.google.com/help/terms_maps-earth/>, "Last Modified: June 4, 2025":
   you may not "copy the content …"; "mass download or create bulk feeds of the content"; "use Google Earth to create or
   augment any other mapping-related dataset … for use in a service that is a substitute for, or a substantially
   similar service to, Google Earth".
6. **Geo permissions**, <https://www.google.com/permissions/geoguidelines/>: "You may not use output, or use third party
   tools to capture output, from Google Earth, Google Earth Pro, or Earth Studio to reconstruct 3D models or create
   similar content"; for Street View: "Creating data from Street View images, such as digitizing or tracing information
   from the imagery"; "Using applications to analyze and extract information from the Street View imagery" are
   prohibited, "These restrictions apply to all academic, nonprofit, and commercial" uses.

**What the project may do (by the text):** show Google's own map or 3D Maps product in Google's own viewer, with
attribution, and link to it. **What it may not do:** fetch, store, analyse, trace or measure Google imagery, tiles or 3D
content, or put any value derived from them into the release. In the EEA, Photorealistic 3D Tiles and satellite 2D tiles
are not even served through the Map Tiles API.

**What a permission would need (by the text, no legal advice):** a written amendment that states it amends the agreement
and that both parties sign (§16.12), reached through Google Sales ("custom licensing"). To fit this project it would have
to name the content (which imagery or 3D product), allow storage, analysis and extraction (lifting §3.3.2(a)-(c) and the
Map Tiles "non-visualization" ban), and allow publication of the derived values under ODbL to anyone, which also touches
§3.3.1(b). Support staff cannot grant it.

## What the extractor can do today, and what waits

See `docs/specs/aerial-extractor.md` section 7. Today, from the 0.5 m service: roof colour family and colour; tree
crowns and yard green; ground material as a tint and classes; a footprint report; a ridge-direction report; pitches and
car parks as a report. Waits for ≤ 0.25 m or a surface model: hip or gable, dormers, chimneys, skylights, roof material
by texture, road markings, automatic roof-shape changes.

## First module

`aerial-1`: the common aerial stage (fetch, pin, align, masks, provenance) and roof colour (spec section 8). Effort about
3 to 4 days of one Sonnet session (assumed). Test on Brașov and Timișoara (flat), with the cross-flight check against the
brief 34 classes, the OSM `roof:colour` tags and three pictures per town.

## Corrections for `docs/data-sources.md`

- **§5.3 MApN orthophoto:** add the display service `Ortofoto/RGBS42S70` (address above): about 0.5 m measured, warm
  colours, all nine towns, EPSG:3844, cache to 1:1000, linked from the CC BY 4.0 dataset as its viewer web map ("2017 -
  2020"); it is another flight than the 1.5 m files. Change "the server accepts range requests": a suffix range
  (`bytes=-65536`) was ignored and the full body started (HTTP 200), and an explicit range returned HTTP 500; the HEAD
  header `Accept-Ranges: bytes` is not reliable.
- **§5.3 ANCPI:** `geoportal.ancpi.ro` still does not resolve (2026-12-15). The INSPIRE record of the 1:5000 orthophoto
  gives 50 cm and a fee by area (published, search snippet only).
- **§5.3 new rows:** APIA INSPIRE OI view (answers, no imagery); Copernicus VHR 2021 (2 m, view-only for the public);
  OpenAerialMap (183 records over Romania; one in the nine scenes: Tâmpa, 5 cm, CC BY 4.0, no roofs); JOSM imagery list
  and editor-layer-index have no Romanian aerial entry.
- **§5.3 Esri and Bing:** add the Esri permitted-uses clause (vector tracing in ArcGIS apps may be shared, even to OSM;
  no systematic harvest) and Bing's shutdown date (30 June 2028). Add Mapbox (OSM tracing only) and Maxar (BY-NC, events).
- **§5.5 Panoramax:** 92 photos in the 2.5 km Brașov scene box, all 2023, all CC BY-SA 4.0 (measured). The current text
  says 188 photos of 2023-2026 in a small box: the two counts disagree; the box of the earlier count is not stated.
- **§5.5 KartaView:** the public API answers "Restricted access!" without a key. **Mapillary:** confirmed token error 190.
- **§5.8 Google:** add the Map Tiles "non-visualization" ban (2026-12-09), §3.3.2(c)(v) on machine learning, the Earth
  terms (2025-06-04), the geo-permissions sentence on 3D reconstruction, and §16.12 on written amendments.

## Decisions that need the owner

1. **Licence basis of the 0.5 m service.** The service has no licence text; the CC BY 4.0 dataset page lists its web map
   as the dataset's viewer. Options: (a) use it now under CC BY 4.0 with the AIGA credit, and send AIGA a one-line request
   to confirm (recommended; cost: one e-mail, no delay); (b) wait for a written confirmation before any release (cost:
   unknown delay); (c) use only the 1.5 m files (cost: brief 34 quality).
2. **Contract v2.9** (`roof_colour`, `roof_family`, `roof_source`, a credit entry, `stats.aerial`) — accept or change.
3. **Wording in the viewer:** "culoarea acoperișului: din ortofoto 2017-2020", never "real colour" — confirm.
4. **Start `aerial-1`** (3 to 4 days, Sonnet) on Brașov and Timișoara.
5. **Partner requests (optional):** ask ANCPI for the 2008-2009 1 m Brașov model and any 20 cm orthophoto of Bihor
   (Oradea, LAKI II) — the only route to hip roofs and dormers by data.
6. **Google:** the ban stays unless Google signs a written amendment; nothing to do unless the owner wants to contact
   Google Sales.

## Hard

- **A wrong download.** My first range read of the MApN zip used a suffix range. The server ignored it and sent the full
  body: 1.26 GB arrived in 60 s before the timeout stopped it. I deleted the file at once. It went to the work folder, not
  to the samples, but it broke the 200 MB budget for downloads. The next try used `--max-filesize` and got HTTP 500. Rule
  for next time: always pass a size cap with a range request.
- The EU INSPIRE geoportal and ANCPI do not resolve; EEA image services were down; the CLMS API gave 503. Their facts
  come from search snippets only.
- The Cluj shift fit has no clear peak; the gradient method needs more buildings or a lean mask for tall buildings.

## Decided

- Samples at 0.25 m export (to see the true detail) in EPSG:3844 (the service's own CRS, the scene CRS); Cluj as the
  second town (OSM crop exists); seven 200 m JPG checks for coverage instead of full samples (budget).
- No sample of Copernicus VHR or Sentinel-2: both are coarser than 1.5 m (brief rule).
- OAM sample: the whole 11.7 MB file, because it is the only open image under 0.5 m in any scene. The uploader's
  contact e-mail in the record is not copied into the README.
- Ridge and colour probes were run to ground the design, not as validations.

## Measured / Published / Assumed / Open

- Measured: resolutions, coverage, shifts, probe numbers, service structure, API answers, counts (OAM, Panoramax, JOSM).
- Published: licence texts and dates quoted above; the "2017 - 2020" period; ANCPI 50 cm and fee (snippet); VHR 2021
  access rules.
- Assumed: that the CC BY 4.0 dataset licence covers the RGBS42S70 service; the minimum resolutions in the spec; the
  effort; the size per town at 0.5 m.
- Open: capture date per town; the licence confirmation; whether ANCPI has a public service under another host.

## Not reached or not verified

`geoportal.ancpi.ro` (DNS), `inspire-geoportal.ec.europa.eu` (DNS), EEA image services (disruption page), CLMS product
API (503), Mapbox product terms (JavaScript page), ESA User License PDF (not read), KartaView licence, Mapillary
coverage (token), municipal portals of the eight other towns (no orthophoto service found in two searches; not probed
one by one), the MApN zip directory (range read failed).
