# Spec C — Terrain source and treatment for the 500 m scene

Status: ready for implementation · Author: brief 03 research · 10 December 2026

Each value carries a label: **measured** (in this session), **published** (a source states it), or **assumed** (my choice).

## 1. Decision

**No open terrain source finer than 30 m is reachable for Brașov or Sibiu today.** The ANCPI national terrain model (5 m grid, open licence) has a tile index, but its download host does not exist in DNS, and its main portal times out. No public LiDAR covers either town.

For v2, use **GEDTM30 v1.2** (30 m, a bare-earth terrain model, CC BY 4.0) instead of Copernicus GLO-30 (30 m, a surface model). A script reads only the Brașov window from the cloud file (about 13 kB). In the square, GLO-30 lies on average 7.7 m higher than GEDTM30 on the forested hill below Turnul Alb, and 1.4 m higher in the built-up cells. Keep GLO-30 as the fallback, with a 5 × 5 grey opening and no blur.

Do not exaggerate the relief. Do not blur the grid. Resample it once to a 10 m grid in EPSG:3844 and drape every layer on that one surface.

## 2. What I tried

| Source | Resolution | Reachable from this Mac on 2026-12-10? | Licence | Verdict |
|---|---|---|---|---|
| ANCPI MNT tile service `https://geoportal.ancpi.ro/hosted_services/rest/services/Descarcare/MNT_tiles/MapServer` (the brief's URL) | — | **No.** `geoportal.ancpi.ro` returns **NXDOMAIN** from the authoritative Cloudflare name servers of `ancpi.ro` (`iris`/`yahir.ns.cloudflare.com`) and from 1.1.1.1 | — | Not reachable. |
| ANCPI national MNT, tile index (ArcGIS Online copy) `https://services9.arcgis.com/Q2Kmg0bQDn3rySgn/arcgis/rest/services/ANCPI_MNT/FeatureServer/0` | 5 m (also 10 m and 26.5 m by county, published by EMD) | Index **yes**. It names tile **G12** for Brașov and **G09** for Sibiu, with download links `https://geoportal.ancpi.ro/descarcare/MNT/Caroiaj/ZIPS/G12.zip` and `…/G09.zip`. The links fail (same NXDOMAIN). | Open Government Licence OGL ROU 1.0, adapted for the MNT: copy, adapt, redistribute, commercial use allowed; attribution "Date realizate de ANCPI" and `www.geoportal.gov.ro` (published, licence PDF) | Licence fits. File not reachable. Built from 1:50,000 contours of the 1995 topographic map; stated vertical accuracy 5 m in hilly areas (published, EMD). |
| ANCPI geoportal `https://geoportal.gov.ro/` (195.138.192.9) | — | **No.** TCP 80 and 443 time out after 30 s | — | Not reachable. It may block foreign networks; I did not test from a Romanian network. |
| ANCPI LiDAR LAKI II / LAKI III | 1 m / 0.5 m | Coverage index yes (RO-LiDAR GeoQuickView, West University of Timișoara). Brașov (25.589, 45.642) and Sibiu (24.152, 45.797) fall only in the **5 m** zone; the 2 m, 1 m and 0.5 m zones return no feature there (measured query) | — | **No LiDAR for either town.** LAKI II covers Arad, Bihor, Hunedoara, part of Alba; LAKI III zone A covers Caraș-Severin, Gorj, Mehedinți, Dolj (published, arXiv 2606.08876). |
| Copernicus DEM EEA-10 | 10 m | Not tried: access is limited to eligible public users (published, Copernicus Data Space) | restricted | Not usable. |
| Copernicus DEM GLO-30 (the v1 source, already in `sources/`) | 30 m, **surface** model | yes | free; redistribution with the notice of §6 (published, licence PDF) | Fallback. |
| FABDEM v1-2 (GLO-30 with buildings and forest removed) | 30 m | **No.** `data.bris.ac.uk` timed out (60 s) twice | CC BY-NC-SA 4.0 per the GEE community catalogue (secondary source) | Not reached; the non-commercial clause would need the owner's decision anyway. |
| **GEDTM30 v1.2** (OpenGeoHub, Zenodo concept 10.5281/zenodo.14900180) | 30 m (1 arc-second), **terrain** model | **yes**, by HTTP range reads of a Cloud-Optimised GeoTIFF | **CC BY 4.0** (Zenodo record 18887460) | **Chosen.** The record says "Use for testing purposes only" and "provided as is" (a disclaimer, not a licence term). Published accuracy against GNSS stations: RMSE 10.69 m, mean error 7.34 m (PeerJ 10.7717/peerj.19673; global, not local). |
| EU-DEM v1.1 | 25 m | not tried | — | Superseded by the Copernicus DEM; a surface model as well. |

## 3. Measurements in the square (measured)

Window: lon 25.577…25.601, lat 45.633…45.651 (65 × 86 cells). Same grid in both files (transforms equal). Building cover per cell from the OSM outlines of `square.osm`.

| Quantity | GLO-30 | GEDTM30 |
|---|---|---|
| Elevation in the 500 m square: min / mean / max | 585.0 / 597.4 / 652.4 m | 584.4 / 595.1 / 645.4 m |
| Cell at the origin (Piața Sfatului) | 585.5 m | 586.0 m |
| Plane fit over the square: slope east / north | −5.9 / +2.1 m per 100 m | −4.8 / +1.5 m per 100 m |
| Residual relief after the plane fit (std / max) | 10.1 / 38.1 m | 8.8 / 36.7 m |
| Roughness: std of the Laplacian, built-up cells / forest cells | 4.9 / 8.4 | 3.2 / 6.5 |

GLO-30 minus GEDTM30, by building cover of the cell (OSM box, 875 cells):

| Building cover | Cells | Mean | Median | 90th percentile |
|---|---|---|---|---|
| < 5% | 274 | +5.9 m | +5.6 m | +12.4 m |
| 5–30% | 122 | +2.5 m | +2.2 m | +6.7 m |
| 30–60% | 296 | +1.6 m | +1.3 m | +3.4 m |
| ≥ 60% | 183 | +1.6 m | +1.4 m | +3.3 m |

On the forested hill in the north-west of the square (50 cells): GLO-30 is **+7.7 m** above GEDTM30 on average. This is the slope of Turnul Alb. On GLO-30, a building base set to the lowest terrain value would still sit on the tree canopy there.

Processing options for GLO-30, compared with GEDTM30:

| Processing of GLO-30 | Forest hill bias | Town bias | 90th percentile of the absolute difference | Origin cell |
|---|---|---|---|---|
| raw | +7.7 m | +1.4 m | 5.9 m | 585.5 m |
| Gaussian σ = 1 cell | +6.8 m | +1.3 m | 6.0 m | **588.3 m** |
| grey opening 3 × 3, then Gaussian σ = 1 | +6.0 m | +0.4 m | 5.3 m | 588.0 m |
| grey opening 5 × 5, then Gaussian σ = 1 | +4.7 m | −0.4 m | 4.5 m | 587.8 m |
| grey opening 3 × 3, no blur | +6.9 m | +0.4 m | 5.3 m | 585.5 m |
| **grey opening 5 × 5, no blur** (fallback) | +5.6 m | −0.4 m | 5.3 m | 585.5 m |

The blur lifts the square by 2.3–2.8 m, because the square lies in a hollow. Hence: no blur.

I have no independent ground truth. GEDTM30 itself uses GLO-30 as one input, so the two are not independent. The values above show differences, not errors.

Scripts and files (not in git): `/Volumes/geana/NAS-devbox/3d-cities/research/scripts/terrain_cmp.py`; crops `/Volumes/geana/NAS-devbox/3d-cities/research/terrain/gedtm30_brasov_crop.tif` (sha256 `b23341f2758dede3…`) and `glo30_brasov_crop.tif`.

## 4. Download recipe (GEDTM30)

The file is one global COG of 432,407,644,715 bytes (HTTP `Content-Length`). Never download it whole. Read a window:

```python
# Python 3.12, rasterio 1.5.2 (GDAL 3.12.2 in the wheel), measured on macOS arm64.
import rasterio
from rasterio.windows import from_bounds

URL = ("/vsicurl/https://s3.opengeohub.org/global/dtm/v1.2/"
       "gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif")
BOUNDS = (lon_min, lat_min, lon_max, lat_max)   # square + buffer + 100 m margin, in EPSG:4326

with rasterio.Env(GDAL_HTTP_TIMEOUT=60, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
    with rasterio.open(URL) as src:
        win = from_bounds(*BOUNDS, transform=src.transform).round_offsets().round_lengths()
        dem = src.read(1, window=win).astype("float64")     # metres, see the note
        transform = src.window_transform(win)
```

- **Units (measured):** the raw values are metres (origin cell 586.0 m; GLO-30 585.5 m). The file carries a scale tag of 0.1. Do **not** apply it. Assert that the median of the window is within ±10 m of the GLO-30 median of the same window; stop if not.
- **NoData:** 3.4028235e38. Stop if a NoData cell falls inside the window.
- **Pinning:** the object changed after the Zenodo release (HTTP `Last-Modified: Wed, 23 Sep 2026 14:42:14 GMT`, `ETag "8bf9b35f45e9befaa9b91d877bf230d7-3107"`). Save the window as a GeoTIFF in `/Volumes/geana/NAS-devbox/3d-cities/sources/`. Record in `SOURCES.json` the URL, the window bounds, the ETag, the `Last-Modified` value, the sha256 of the saved window, the date and the licence. Later builds read the saved window, not the URL.
- Same recipe for Sibiu with its own bounds.

## 5. Treatment for the scene

1. **Grid.** Reproject the window once to EPSG:3844 with `rasterio.warp.reproject(..., resampling=Resampling.cubic_spline)` onto a grid of **10 m** cells. Align the grid nodes to the scene origin (node coordinates are multiples of 10 m from `origin.east`, `origin.north`). Cover the square, the 150 m buffer and 20 m more. For 800 m + 40 m that is 85 × 85 nodes.
2. **No blur, no exaggeration.** Vertical scale 1.0. The square already holds 61–68 m of relief (measured), and the landmark heights must stay true.
3. **Terrain mesh.** One vertex per grid node. Split each cell into two triangles along the same diagonal everywhere (from the north-west to the south-east node). 85 × 85 nodes give 7,225 vertices and 14,112 triangles: about 0.45 MB with positions, normals and colours (assumed byte count: 36 bytes per vertex plus 12 bytes per triangle).
4. **One height function.** `terrain_h(x, z)` returns the height on the mesh triangle that contains the point (barycentric interpolation). Every other layer uses this function, so nothing floats above or sinks below the visible surface.
5. **Origin elevation.** `origin.elevation = terrain_h(0, 0)`.
6. **Building bases.** Sample `terrain_h` at every outline vertex and every 2 m along each outline edge. `z_base` = the minimum. Walls start at `z_base − 0.3 m` (`roofs.md`) or `z_base − 0.5 m` (landmarks), so no gap opens on a slope.
7. **Roads, squares, green and water (drape).** Cut each polygon by the terrain triangles (`shapely.intersection` with each triangle it overlaps, through an STRtree). Triangulate each piece with `shapely.constrained_delaunay_triangles`. Lift each vertex to `terrain_h + 0.10 m` (roads, squares) or `+ 0.05 m` (green, water). Each piece is then coplanar with its terrain triangle, so the drape cannot cut into the ground. Ask the viewer to use `polygonOffset` on these layers as a second guard.
8. **Apron edge.** At the outer edge of the mesh, add a vertical skirt down to `min(terrain) − 10 m`, in the apron colour, so that the cut reads as the side of a model base (assumed style).
9. **Fallback (GLO-30).** Select it with a build option. Before step 1, apply `scipy.ndimage.grey_opening(dem, size=5)` to the GLO-30 window. No Gaussian.

## 6. Licence lines

Put them in `manifest.json` → `sources` and in the viewer credits.

- GEDTM30: `GEDTM30 v1.2 — Ho, Hengl, Parente et al., OpenGeoHub (Open-Earth-Monitor), CC BY 4.0, doi:10.5281/zenodo.14900180`.
- GEDTM30 uses the Copernicus DEM as an input. Add the Copernicus notice as well (assumed requirement, cheap to keep): `produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved`. This is the wording for modified data in the GLO-30 licence (published).
- With the GLO-30 fallback, the Copernicus notice alone.

## 7. Acceptance checks (scriptable)

| # | Check | Limit |
|---|---|---|
| T1 | The saved window has no NoData and its median is within ±10 m of the GLO-30 median. For a scene with `kind: area` the medians use open ground only (`docs/specs/trails.md` §3) | stop on failure |
| T2 | `origin.elevation` within 584 … 590 m for Brașov | stop on failure (measured 586.0 m) |
| T3 | Every building: no outline sample point lies below `z_base` minus 0.01 m, and the wall bottom lies under the terrain at every outline sample | 0 violations |
| T4 | Every draped vertex lies between `terrain_h + 0.04 m` and `terrain_h + 0.12 m` | 0 violations |
| T5 | Terrain mesh: closed except the skirt bottom; all normals with `y > 0` except the skirt | 0 violations |
| T6 | Turnul Alb (way/560348172) base: `z_base` within 5 m of the GEDTM30 value at its centroid | warn |

## 8. Open points

- **Ask ANCPI** for the current download address of the MNT tiles G12 (Brașov) and G09 (Sibiu), the vertical datum, and whether a LiDAR flight over Brașov exists or is planned. The partner table in `docs/height-sources.md` already lists ANCPI; this is the concrete question.
- **Test from a Romanian network** whether `geoportal.gov.ro` answers. I could not test this.
- The 5 m ANCPI model comes from 1:50,000 contours (10–20 m contour interval, published by EMD). It removes the canopy, but in a 500 m urban scene it may not beat GEDTM30. Compare the two on the square before switching, if the file becomes reachable.

## 9. Sources

- ANCPI tile index: `https://services9.arcgis.com/Q2Kmg0bQDn3rySgn/arcgis/rest/services/ANCPI_MNT/FeatureServer/0`; resolution zones `…/5m/FeatureServer/0`, `…/2_m/…`, `…/Ro_1m_Agregare5m/…`, `…/Ro_1m_Integral/…`, `…/0.5_m/…` (queried 2026-12-10).
- RO-LiDAR GeoQuickView web map `https://www.arcgis.com/sharing/rest/content/items/de24b3ffeeda4209b2229c2a902b6312/data?f=json`; paper `https://arxiv.org/html/2606.08876v1` (A. Hegyi).
- MNT licence (OGL ROU 1.0, MNT v2): `https://help.emd.dk/mediawiki/images/c/ca/Licen%C8%9Ba_deschisa_Modelul_numeric_al_terenului_v2_MNT.pdf`; product description `https://help.emd.dk/mediawiki/index.php/Romania_Elevation_Model`.
- LAKI II project page: `https://www.ancpi.ro/laki2/` (reachable, HTTP 200).
- Copernicus DEM access: `https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM`; licence `https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf`.
- GEDTM30: `https://zenodo.org/records/18887460` (v1.2.0, CC BY 4.0), file `https://s3.opengeohub.org/global/dtm/v1.2/gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif`, paper `https://peerj.com/articles/19673`.
- FABDEM: `https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn` (not reachable), `https://gee-community-catalog.org/projects/fabdem/` (licence, secondary).
- GLO-30 tile (v1 input): `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N45_00_E025_00_DEM/Copernicus_DSM_COG_10_N45_00_E025_00_DEM.tif` (pinned copy in `sources/`, read only, sha256 `24b51fbeb6bfa747…`).

## 10. Amendment (overseer, 2026-12-10): floor level on slopes

The rule of §5 (base at the lowest outline sample) buries the uphill side: 10 detailed and 36 context buildings in Brașov sit more than 3 m into the slope. The review (`docs/reviews/2026-12-10-opus-review.md`, question 5) proposed this rule, and it replaces the base rule:

- `z_low` = lowest outline sample. `z_floor = min(median(outline samples), z_low + 2.0 m)`.
- Measure `height_m`, `eave_m` and the roof from `z_floor`.
- Walls start at `z_low - 0.3 m`, so nothing floats. The band below `z_floor` is a plinth: wall colour × 0.8.
- T3 becomes: every outline sample lies above the wall bottom.
- T7 (new): burial (highest outline sample minus `z_floor`) is at most 3 m for at least 98% of the detailed buildings.
- Expected in Brașov (review replay, not a build): buildings over 3 m go from 46 to 14 in total, from 10 to 1 in the detailed square. 114 buildings show a plinth over 1 m, up to 2 m.
- Landmarks keep their own base rule (`landmarks.md` §1.1).
- As built (brief 07): the plinth band is drawn only when `floor_m` is at least 1.0 m, and not on context volumes. A band on every building adds 4 vertices per wall edge and took Brașov to 3.46 MB raw. T7 warns and does not stop the build.

## 11. Amendment (overseer, 2026-12-11): floor rule for steep ground

The rule of §10 caps the plinth at 2 m. On the hillsides of the wide Brașov scene (median slope 17°, median relief 5.9 m under an outline) it leaves 260 buildings more than 3 m into the slope, and T7 fails at 95.4%. The review of 2026-12-11 (question 4) measured this replacement on a replay:

- `z_high` = highest outline sample. `z_floor = max(min(median, z_low + 2.0), min(z_high - 3.0, z_low + 5.0))`.
- Effect (review replay, not a build): 260 → 30 buildings over 3 m; T7 passes at 99.5%. Cost: 121 houses show a downhill plinth of 3 to 5 m, like a walk-out basement.
- The plinth band of §10 stays (drawn from 1.0 m).
- T7 failure is a warning in the build log with the count and the share, not a silent print. A test asserts T7 on the wide Brașov build.
- The rule applies to all towns. Sibiu and the centre tile of Brașov change little (few buildings there have more than 5 m of relief); report the changed counts.

## 12. Amendment (overseer, 2026-12-15): sea and bridges (as built in brief 24)

**Sea.** Sea level is 0.0 m absolute: GEDTM30 holds a median of 0.00 m over the Black Sea at Constanța (p95 0.86 m, max 3.25 m on the harbour edge). The sea polygon comes from `natural=coastline` ways (land on the left of the way): the clipped coastline is noded with the scene border and polygonized, and each face is sea or land by the length of coastline that has it on its right or left side. The terrain nodes inside the sea polygon are set to at most sea level minus 1 m. The sea surface lies at sea level. **Shore (brief 29):** a land node within 15 m of the sea polygon is kept in [sea level + 0.05 m, sea level + 0.05 m + 0.12 × distance]. The sea surface then draws the waterline: it follows the OSM coastline and no terrain pokes through it (864 nodes at Constanța). The cost: a quay within 15 m of the sea loses up to 3 m of relief. Rivers and lakes are draped on the terrain and do not need the rule. The 15 m band and the 0.12 slope are assumptions. A scene wholly at sea gets no sea (open).

**Bridges.** A way with `bridge=*` that is at least 4 m long inside the scene gets a deck 0.6 m thick. The deck clears water and mid-span ground by 1.5 m, and a road or rail on a lower `layer` by 4.5 m. The deck grade is at most 8%. Approach ramps are solid embankments at 8%, at most 60 m long. The draped surface of the bridge way itself is removed under the deck. No piers. Open: ramps ignore buildings; a separate road under a ramp is hidden; a quay road under a river bridge raises the deck to 4.5 m.

**Draped order.** Road +0.10 m, rail +0.14 m, tram +0.16 m above the terrain.

**Trails (brief 29).** A `path`, `footway`, `steps` or `track` way that is not a bridge becomes a trail when at least 50% of its length lies inside ground polygons. In a wood (`natural=wood`, `landuse=forest`, only with `forest: true`): any surface. In a green area (park, grass, meadow, scrub): only an unpaved `surface` value, or no `surface` tag on a path, steps or track. A footway without a `surface` tag in a park stays a plain footway. A trail is 1.2 m wide (a track 2.0 m), draped at +0.09 m in `roads`, under roads and plazas; tones: forest (126,110,84), green (166,152,120). Forest trees keep 1 m clear of it. Known fault: paved stairs in a wood become an earth line.

**Rail lines (brief 29).** Ballast tone (104,96,88). Each `rail`, `light_rail` or `narrow_gauge` way gets two lines 0.3 m wide, 1.5 m apart, tone (176,172,166), at +0.17 m. Trams and bridges are unchanged. No sleepers, no switches. Widths and tones are assumptions.

## 13. Amendment (brief 140, 2026-12-25): no false hill under a large building

GEDTM30 keeps a part of the height of a large building as ground. The square, the streets and the building then stand on a hill that does not exist (Iași, Palatul Culturii: 10.9 m). `town.yaml`: `terrain.flatten: true` (contract v2.61) turns the rule on. Without the key the bytes do not change. The code is `pipeline/pipeline/flatten.py`; it runs on the absolute grid before the mesh reliefs and before `Terrain`.

1. **Groups.** The building outlines that touch make one group. The rule judges a group of at least 1,500 m².
2. **Plane.** A plane is fitted to the ground 20 to 60 m outside the group, without other large groups and without water.
3. **False rise.** The median ground inside the group lies more than 2.5 m above the plane, the root mean square distance of the ring from the plane is at most 2.0 m, and the plane slopes at most 6 %.
4. **Fill.** The nodes within 30 m of each such group get the harmonic surface between the nodes round them (Laplace, no flux through the grid edge). A node never goes up.
5. **Left as it is.** Water nodes stay. A group whose 30 m margin touches the relief of a mesh (`meshes.yaml`) or a rampart (`walls.profile: rampart`) stays whole.

**Why these limits (measured on 31 town releases, brief 140 report).**

- The false domes have rings with an RMS of 0.6 to 1.9 m and planes of 0 to 5.3 %. The RMS comes from smaller rises round the ring.
- The brief proposed 1.5 m. That limit rejects the theatre of Craiova (1.81 m) and Palatul Culturii of Iași (1.94 m), which are isolated domes.
- Real relief has an uneven ring or a steep plane: Râșnov citadel 9.3 m and 6.1 %, Hunedoara Sala Cavalerilor 3.7 m and 11.9 %, Sighișoara citadel 2.2 m and 21.5 %, Suceava fortress 3.6 m and 15.1 %.
- The limits reject some rises that may be false (Sibiu Primăria 6.1 m, Oradea Vulturul Negru 6.6 m). The rule prefers to keep real ground.

**Limits.** A group under 1,500 m² keeps its rise. A rise on a slope over 6 % stays. A building on a true small mound with level ground round it would lose the mound. `tracks`, `mtb`, `photos` and `friends` do not read flattened ground yet: they stop with an error.

### 13.1 Amendment (brief 148, 2026-12-25): a reviewed group

`terrain.flatten_also: [<osm id>, ...]` (contract v2.64) names outlines. The group that holds a named outline is flattened even when the gate of point 3 rejects it. Points 4 and 5 stay: the rule only lowers, and water and reliefs stay. An id that is not in the scene, or whose group is under 1,500 m2, stops the build. Each entry has a comment in `town.yaml` with the reason. The key needs `terrain.flatten: true`.

