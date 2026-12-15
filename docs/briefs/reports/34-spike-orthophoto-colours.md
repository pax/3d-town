# Report 34 — Spike: roof and ground colours from the MApN orthophoto

Branch: this worktree branch. No pipeline, viewer or spec change. Scripts: `scripts/spike34_common.py`, `spike34_geo.py`, `spike34_sample.py`, `spike34_pics.py`, `spike34_ground.py` (run with the pipeline venv and `PYTHONPATH=<worktree>/pipeline`, order: geo, sample, pics, ground).

## Recommendation

**Use for roofs, as a relative signal with a fallback. Use for ground as a tint at low weight.** The photo is pale and hazy (blue cast), so it does not give true colours. It does separate red, brown and grey roofs and it shows tree cover. 75 % of the buildings get a trusted sample. The rest keep the random palette. Cost is small (see national run). The owner should judge from the pictures whether the "enhanced" colours look better than the random palette; the numbers alone cannot tell.

## Done

- Found the dataset resources and the INSPIRE view service. Fetched the Brașov window (2.8 × 2.8 km) from the view service: 2 images, 8.65 MB. No zip file downloaded.
- Measured the georeference against OSM building outlines at five places.
- Sampled one colour per building (outline shrunk by 1 m, median of pixel centres inside).
- Made three side-by-side pictures and a `fid → colour` JSON (not committed, on the volume).

## Access facts (measured 2026-12-15)

- Dataset (data.gov.ro API `package_show`): organisation Ministerul Apărării Naționale, author AIGA. Licence as published: "Creative Commons Attribution 4.0" (`CC-BY-4.0`, https://creativecommons.org/licenses/by/4.0/). Text of the page: "Intervalul de culegere al datelor 2017 -2020 … Geotiff … rezoluție de 1,5 m. Proiecția datelor este Stereo 1970 (EPSG: 31700) … celule de 10 x 10 Km". Data last modified in the API: 2025-05-08.
- Resources and sizes:

| Resource | Size | How measured |
|---|---|---|
| `Index_ortofoto.zip` (cell index, shapefile) | 4,377,835 B | API size field |
| `ortofoto_part1-13_52-50_70.zip` (GeoTIFF cells 13_52 to 50_70) | 10,887,685,798 B (10.9 GB) | API size field |
| `ortofoto_part2-51_25-87_43.zip` (cells 51_25 to 87_43) | 8,990,302,751 B (9.0 GB) | HTTP HEAD, `Content-Range`; `Accept-Ranges: bytes` |

  Both zips are over 1 GB: **not downloaded** (brief rule). The server accepts byte ranges, so one could read the zip directory and one cell. Not tried.
- View service: `https://inspire.geomil.ro/network/rest/services/INSPIRE/OI_View/MapServer` (ArcGIS 10.91). Layer 3 `OI.MosaicElement` (raster), layer 2 `OI.OrthoimageCoverage`. Native CRS EPSG:3035 (not Stereo 70: the service already resampled the cells). Formats: PNG32, PNG24, JPG, TIFF, and more. Maximum image 4096 × 4096 px. Mosaic lowest pixel size 1.5 m (`LowPS`). The WMS address is `…/MapServer/WMSServer`; its GetCapabilities returned an HTML page, not XML, so I used the ArcGIS `export` call. Service `copyrightText` is empty; no separate terms found. No capture date in the service.
- Fetched: `export` PNG32 1868 × 1868 px at 1.5 m (7,272,397 B); `export` 1000 × 1000 px of 500 m (a test, 1,377,235 B); plus a few small JSON, HTML and HEAD calls (about 100 KB). About 12 requests in all, one at a time, User-Agent `spike-client/1.0`. Pinned in `/Volumes/geana/NAS-devbox/3d-cities/sources/mapn-ortho/` with README and sha256 (`fd5208cb…` for the main file). `SOURCES.json` not touched.
- Native resolution: the 0.5 m request looks blurred, like an upsample. The image is as coarse as the service says (1.5 m). PNG32 is lossless, but the service may have recompressed the source (the image shows mild JPEG-like blur).

## Georeference (measured)

Method: shift all OSM building outlines (305 to 615 buildings per window) over a ±7 m grid; keep the shift with the strongest image gradient along the outlines (`geo.json` on the volume).

| Window | Buildings | Shift east (m) | Shift north (m) |
|---|---|---|---|
| centre | 305 | +2.65 | -1.69 |
| NW | 133 | +3.00 | -2.12 |
| NE | 407 | +2.62 | -3.22 |
| SW | 615 | +3.19 | -1.84 |
| SE | 120 | +3.67 | -1.89 |

The image content lies about 3.0 m east and 2.1 m south of the OSM outlines (spread ±0.5 m east, ±0.7 m north). That is 2 px, a stable offset. I applied it to all samples. Part of it can be roof lean (the photo is not a true orthophoto for tall buildings). After the shift the outlines follow the blocks in the overlay (`dbg.png`). Without it, narrow roofs would sample the street.

## Quality

- Colour cast: strong haze, low contrast, blue tint. Median RGB of OSM road pixels is (133, 141, 153); of forest (116, 132, 146), which is bluer than green. Median roof (162, 160, 168). A real clay roof in the photo is a pinkish grey (for example 193, 180, 180).
- Big cast shadow from the Warthe hill (south-east) darkens the ground; the left side is hazier than the right. Shadows of the streets are 2 to 4 px wide and sit on the roofs of the narrow parcels.
- Capture date: not stated by the service. The leaves are on (summer to early autumn).

## Sampling (measured)

5,710 buildings of `buildings.json`; 5,709 have an outline in the pinned OSM crop (`work/brasov/crop-09719ad0-d70a24.osm`; one record missing).

| Pixels inside the shrunk outline | Buildings | Share |
|---|---|---|
| ≥ 1 | 5,651 | 99.0 % |
| ≥ 6 | 5,466 | 95.7 % |
| ≥ 10 | 5,058 | 88.6 % |
| ≥ 20 | 4,256 | 74.5 % |

Median 37 px. The 243 buildings under 6 px have a median area of 32 m².

**Classes.** A raw RGB class is useless: 88 % of the buildings come out "grey" because of the haze. I balance the colour on the road median, then use CIELAB with relative thresholds (balanced a*: green below -1.5; dark L below 55; clay red a* ≥ 6; brown 3.5 to 6; grey else). A real clay tile has a* of 30 to 40; the photo gives 6 to 11. The classes show relative order, not true colour.

| Class (n ≥ 6, 5,466) | Photo, balanced | Random palette, same buildings (true colours) |
|---|---|---|
| clay red | 16.1 % | 79.9 % |
| brown | 28.6 % | 8.3 % |
| grey | 44.2 % | 11.8 % |
| green (tree over roof) | 5.7 % | 0 |
| dark (shadow or bitumen) | 4.9 % | 0 |
| blue-grey | 0.5 % | 0 |

The two columns use different class rules, so only the direction counts: the photo gives much less clay red and more grey and brown than the palette. Pitched roofs (5,370) and the 96 flat ones differ little (grey 44 % against 65 %).

**Check against OSM tags.** The crop has 11 `roof:colour` tags; only two sit on buildings with a sample (both "red"): one came out brown, one grey. Too few to say anything; I did not measure the accuracy of the classes. This is the weakest point of the spike. A true test needs a survey of 100 roofs (assumed, not done).

**Preview colour.** "Sampled" in the pictures = balanced, L lowered by 12, a* and b* multiplied by 5, chroma capped at 45. This is a styling rule I chose, not a measurement. Its noise shows: in the district picture, a few roofs turn pink, purple or olive.

## Pictures (opened with Read)

All under `/Volumes/geana/NAS-devbox/3d-cities/work/spike-34/`:

- `pic1_centre.png`: old centre, 500 m square. Orthophoto, current random roofs, sampled roofs (grey = no trusted sample). Seen: the sampled roofs have the right pattern of orange against brown blocks and a bright roof on the long hall south of the square; the church and the large flat blocks fall to grey. Narrow strips along the shaded street sides come out brown or dark.
- `pic2_district.png`: district south-west of the centre (Schei side), 500 m square. Seen: about half the small houses are red in the photo and sampled red or orange; many are grey (no trusted sample) because gardens and trees overlap the roofs. Some pink, purple and olive roofs are noise from the 5× chroma stretch.
- `pic3_ground.png`: whole 2.5 km scene. Orthophoto, current palette ground, ortho tint (buildings masked, balanced, chroma × 2.5). Seen: the tint shows the forest on the hills, the park and the garden belts, bare slopes and the pale plaza. The palette ground has only the mapped green polygons. The tint carries the hill shadow and the haze gradient (a cold blue patch on the Warthe slope), which would double with the viewer's light.
- `dbg.png`, `crop.png`: georeference overlay and a raw crop.

## Ground (measured)

Share of ground pixels (buildings masked) that look green (balanced a* < -1.5): OSM forest 93.5 %, OSM green park 86.2 %, roads 31.8 %, plaza 48.3 %, unmapped ground 54.7 %. Roads reach 32 % because the cut is close to neutral. The photo separates green from paved but the margin on paved surfaces is small. About half of the unmapped ground (gardens, slopes, tree cover that OSM does not map) is green: the photo adds this information.

## Trust rule

Take the sample when: pixel count ≥ 6, class is not `dark` or `green`, and the luminance spread inside the roof ≤ 28. Result: 4,263 of 5,710 buildings (74.7 %) are trusted. Out of the 5,466 with ≥ 6 px, 624 fail on spread, 312 are green (tree over roof), 267 are dark. The 244 under 6 px and all the untrusted keep the random palette (fallback: a roof with the same class as the nearest trusted neighbours would be a next step; not tried). Class shares among the trusted: grey 50.9 %, brown 31.0 %, clay red 17.5 %, blue-grey 0.6 %.

Remaining limits:
- Shadow: a dark class cannot tell shadow from bitumen, so it is dropped.
- Trees: green class is dropped; roofs under trees have no sample.
- Age: photo of 2017 to 2020; re-roofed buildings are wrong, and the service gives no date.
- Colour cast: relative only; the transfer rule is a choice. Do not claim "real colour" in the interface.
- Mixing: roofs under 6 px (about 4 %) or narrower than 6 m mix with the street or a shadow, even after the 1 m shrink and the shift.

## National run (estimate)

- View service: about 0.93 MB of PNG for each km² at 1.5 m. A 4096 px image covers 6.1 km a side (about 17 MB). A 2.5 km town scene is about 6 MB. 66 towns: about 0.4 GB, about 70 to 100 requests, a few minutes. Whole country (238,000 km²): about 220 GB, 7,000 to 8,000 requests. Not needed.
- Zip files: 19.9 GB for both parts, plus unpacking; the cells are in Stereo 70 and need a reprojection to the scene frame. For the town use, the view service is simpler.
- Processing: the sampling of 5,710 buildings took under 1 minute on a laptop.
- Licence duty: CC BY 4.0 credit in the release (`sources` list of the manifest). The photo has no share-alike duty.

## Corrections for `docs/data-sources.md` 5.3

- "Two large zip files": add sizes 10.9 GB and 9.0 GB (+ 4.4 MB index); the server accepts range requests.
- "INSPIRE view service": give the address, the CRS (EPSG:3035, not Stereo 70), the layer, the 4096 px limit, and that the working call is ArcGIS `export`; WMS GetCapabilities returns HTML.
- "1.5 m is too coarse for roofs … ground texture only (assumed)": **measured**: 1.5 m gives a usable relative roof colour for about 75 % of the Brașov buildings, after a +3.0 m east, -2.1 m north shift; the photo is hazy and blue; the ground tint works but carries shadow.
- Add: no capture date in the service; licence text as in the dataset API.

## Hard

- The WMS did not return capabilities, so I used the ArcGIS `export`.
- The raw colours are pale; a simple class test gave 88 % grey. I had to balance and use relative thresholds.
- I have no ground truth for roof colour (two OSM tags only).

## Decided

- Service, not the zip files (size rule; the zips are 9 to 11 GB).
- PNG32 in EPSG:3035 at the 1.5 m grid, one image for the whole window.
- Shift of the OSM outlines (+3.0 E, -2.1 N) for all samples, from the five-window fit.
- White balance on the road median; relative Lab classes; styling stretch for pictures only.
- No viewer switch `fx=ortho`: a matplotlib preview was enough, and other agents change `viewer/src/`. The JSON `fid → #rrggbb` is at `…/work/spike-34/roof_colours.json` (4,263 trusted records, keys are fids).

## Measured / Assumed / Open

- Measured: all numbers above, in one Brașov window, one photo date.
- Assumed: the capture season (leaves on); the credit line; that a survey would confirm the classes.
- Open: accuracy against a surveyed sample; neighbour fallback for the untrusted; a flat-roof rule (the 96 flat roofs are too few to judge); whether the viewer should show the ground tint with shadow removed (for example by dividing out a smooth luminance); a check of a second town, because the cast may differ by flight.
