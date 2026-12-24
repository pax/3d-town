# Aerial detail extractor — design (draft v0, brief 35)

Status: **design only**. Nothing here is built. The contract changes in section 6 are a proposal; they are not accepted.
Evidence: `docs/briefs/reports/35-aerial-sources.md` (sources, licence quotes, samples, measurements of 2026-12-15).

Markers: **(measured)** = a number from a sample of brief 34 or 35; **(published)** = a text of the source; **(assumed)** = a
design choice or a guess that a test must confirm.

## 1. Goal and limits

The extractor reads aerial images of a town and adds details that OSM and the height chain do not give: roof colour,
roof form hints, trees, ground material, and reports on footprint errors. It runs offline in the pipeline, between
`roofs` and `scene`. It never changes a building outline or a height. It writes values with provenance, and the scene
uses a value only when the value passes its trust rule. Every value has a fallback, so a town without imagery builds
as today.

Rules that do not change:

- Only sources whose licence allows derived values in an ODbL release (section 2). No Google content, by any route.
- Classic image processing first. A local model only where it clearly wins on a measured test, with a licence that
  allows it, run on the laptop. No paid API without the owner's yes.
- Two builds of the same pinned inputs give the same bytes. The image windows are pinned with sha256, like the other
  sources.

## 2. Sources the extractor may use

| Source | Observed detail | Licence for derived values | Use |
|---|---|---|---|
| MApN/AIGA `Ortofoto/RGBS42S70` display service | about 0.5 m (measured), all nine towns (measured), "2017 - 2020" (published, web map snippet) | CC BY 4.0, by the data.gov.ro dataset that lists the service's web map as its resource (published); the service states no licence | **primary** |
| MApN/AIGA INSPIRE `OI_View` and the GeoTIFF zips | 1.5 m, hazy, blue cast (measured, brief 34); another flight than the 0.5 m service (measured: other shadows) | CC BY 4.0 (published) | second view for checks (section 5) |
| OpenAerialMap | 5 cm drone images; one record in our nine scenes (Tâmpa slope, no roofs) (measured) | per image; this one CC BY 4.0 (published) | local only |
| Sentinel-2 L2A, ESA WorldCover | 10 m | open (published, `docs/data-sources.md`) | apron only |
| Esri, Bing, Mapbox, Copernicus VHR 2021, Google | — | no automated extraction (published; quotes in report 35) | **not used** |

CC BY 4.0 allows adapted material and database extraction (Sections 2(a)(1)(B) and 4, quoted in report 35). The release
keeps the credit line in `manifest.sources`. The ODbL licence of the release does not stop a recipient from giving that
credit, which Section 3(a)(4) requires.

## 3. Common stage (all modules)

1. **Fetch.** One `export` request for each window of at most 4096 × 4096 px (service limit, measured), EPSG:3844, PNG.
   A 2.5 km scene at 0.5 m is 5000 px a side: 2 × 2 requests. Generic client name, one request at a time.
   Size (measured): 4.7 MB of PNG for 500 m at 0.25 m; at 0.5 m about 1.2 MB per 0.25 km² (assumed from the same
   sample), so about 30 MB for Brașov and 110 MB for all nine towns.
2. **Pin.** Write the window under `sources/aerial/<town>/` and register it through `fetch.pin` (URL, date, sha256,
   licence). The build reads only the pinned file.
3. **Align.** The fit uses the building outlines as they are before the landmark, sign and mesh replacements (brief 129), so that a model edit does not move it. The lightness ranks and the neighbour votes of the roof colour use the same buildings. Fit one shift (east, north) for each 500 m tile: move the OSM outlines over a grid of ±5 m in 0.25 m steps
   and keep the shift with the strongest mean image gradient along the outlines (method of brief 34). Measured on the
   0.5 m service: Brașov +1.75 m east, -0.75 m north (gradient ratio 1.19 against no shift). Cluj: the fit is flat
   (ratio 1.04); the overlay shows the outlines on the roofs at zero shift within 1 to 2 m by eye. **Trust rule:** use
   the shift when the ratio is ≥ 1.05, or (brief 50) when the peak score is ≥ 1.08 times the mean score of the search cells 3 m or more from the peak; else use zero and log it. Measured: real fits have a sharpness of 1.10 to 1.38; outlines moved by 90 to 220 m have 1.01 to 1.03. The 5% rule alone cannot accept a true shift under 1 m.
4. **Masks.** Inside each shrunk outline (1 m inward; 0.75 m was used in the probe), mark pixels as vegetation
   (excess green, `2G - R - B` over a threshold), shadow (luminance below the local 10th percentile and blue ratio up),
   and roof. Tall buildings lean in the image (the church tower of Cluj lies over the square; measured by eye), so a
   building over 25 m tall samples only its inner half (assumed).
5. **Record.** Each extracted value carries the provenance of section 5.

## 4. Details, one by one

For each detail: the minimum resolution, the method, the trust rule and fallback, a validation that needs no ground
truth, and where the value enters the contract. "Today" says what the 0.5 m service supports now.

### 4.1 Roof colour family, then colour

- **Minimum resolution.** A relative family (red, brown, grey): 1.5 m (measured, brief 34: 74.7% of Brașov roofs
  trusted). A stable colour: about 0.5 m, so that a 10 m² roof has ≥ 40 clean pixels (assumed). Material by texture
  (tile rows about 0.3 m apart, sheet seams): 0.1 to 0.2 m (assumed). At 0.5 m, the material comes from colour and
  smoothness only.
- **Method.** Median Lab colour of the roof pixels (vegetation and shadow masked). Family by hue angle and chroma.
  The 0.5 m service is warm, not blue: the reddest 5% of pixels in the Brașov sample have median RGB (191, 157, 134)
  against (166, 153, 162) in the 1.5 m image (measured). The chroma is still low (a* 99th percentile 11.9, measured),
  so the scene colour is the family colour of the palette, shifted toward the sample by a fixed share (assumed 50%).
  No white balance on roads is needed for this source (assumed; check in Timișoara and Ploiești, which look
  darker in the coverage check).
- **Trust rule.** ≥ 40 roof pixels at 0.5 m after masks; vegetation share < 30%; shadow share < 40%; luminance
  interquartile range below a cap fitted on Brașov (assumed start: 25). **Fallback:** the majority family of trusted
  roofs within 30 m on the same block, else the random palette. The family "dark" is never set from one image
  (shadow or bitumen cannot be told apart).
- **Validation without ground truth.** (a) Cross-flight agreement: the family from the 0.5 m service against the
  family from the 1.5 m image (another flight) for the same building; disagreement marks re-roofing or noise.
  (b) The OSM `roof:colour` tags (11 in the Brașov crop, measured in brief 34). (c) A 100-roof audit sheet that the
  owner fills from the street or from Panoramax photos (92 photos in the Brașov scene, 2023, measured).
- **Contract.** `buildings.json`: `roof_colour`, `roof_family`, `roof_source` (section 6). `COLOR_0` of the roof faces.
- **Today:** yes.

### 4.2 Flat or pitched; ridge direction; hip or gable

- **Minimum resolution.** Ridge direction: a slope of 4 to 6 m needs ≥ 4 px across: 0.5 m or finer (assumed). Hip
  against gable: the short hip faces are 3 to 5 m wide: 0.25 m or finer, or a surface model (assumed). Flat against
  pitched: 0.5 m, from the brightness split between the two halves.
- **Method.** Structure tensor of the luminance inside the roof: the dominant edge direction and its coherence. On a
  pitched roof the sunlit and shaded slopes meet at the ridge, so the dominant edge runs along the ridge. Compare it
  with the main ridge of the generated roof (`roofs.md`). A hip shows two diagonal edge directions at the short ends.
- **Probe (measured, 0.5 m service, one 500 m window each, outlines with elongation ≥ 1.3).** The image edge direction
  lies within 15° of the long axis of the outline for 76.1% of the Brașov roofs with coherence ≥ 0.4 (n = 67), 63.1% at
  coherence ≥ 0.2 (n = 168); near 90° for 10%. Cluj: 59.8% and 24.1% at coherence ≥ 0.4 (n = 87). The probe does not say
  which answer is right: a cross ridge, a courtyard block or a street shadow all give 90°.
- **Trust rule.** Act only on a strong, repeated signal: coherence ≥ 0.4, ≥ 80 roof pixels, the same direction in both
  flights (0.5 m and 1.5 m), and the generated ridge off by ≥ 60°. Then **report**; do not change the roof shape
  automatically in the first version. **Fallback:** the generated roof.
- **Validation without ground truth.** Agreement between the two flights; agreement with OSM `roof:shape` and
  `roof:orientation` tags; a picture of each flagged roof for review.
- **Contract.** Report file only (`work/<town>/aerial/roof_flags.json`). A later version may add `roof_ridge_deg`.
- **Today:** report only.

### 4.3 Dormers, chimneys, skylights

- **Minimum resolution.** Objects of 0.6 to 1.5 m need ≥ 3 px: 0.15 to 0.25 m (assumed). At 0.5 m they show as dark
  or bright dots along the roofs (seen in the Brașov and Cluj crops) but cannot be classified.
- **Method (later).** Blob detection on the roof plane, sorted by size and shadow.
- **Today:** no. Landmarks keep their hand-made models. **Waits for:** an orthophoto of 0.2 m or a surface model
  (ANCPI 2008-2009 Brașov 1 m terrain model and LAKI II 20 cm are request-only).

### 4.4 Trees, tree rows, hedges, green cover of yards

**State after brief 43 (2026-12-17): built as `aerial-2`, on in Brașov, Timișoara, Sibiu, Oradea, Cluj.** Deviations from the text below: the vegetation index is (G − R)/(luminance + 10) with a blue shadow test (B − G < 12), because excess green flagged greenish pavement and missed dark crowns; the crown radius is the inscribed distance; a new tree may stand inside OSM green that is not forest. Weak points: only 7 to 19% of OSM tree points have a detected crown within 3 m (crowns lean and the shift was fitted on roofs); the size budget drops 70 to 80% of the trees and 85 to 95% of the green area; crowns appear on unmapped dark roofs, sports pitches and a fountain. Numbers: `docs/briefs/reports/43-aerial-2-trees-green.md`.

- **Minimum resolution.** Single crowns (4 to 12 m): 0.5 m (assumed; crowns are clear in the samples). Hedges (≥ 1 m
  wide): 0.5 m, marginal. Yard green cover: 1.5 m is enough (measured, brief 34: 54.7% of unmapped ground reads green).
- **Method.** Vegetation mask (excess green, with a shadow test), outside buildings and roads. Smooth, then local
  maxima with a minimum distance of 3 m: one tree point each, with a crown radius from the mask area. Rows: points
  along a line within 2 m. A model (for example DeepForest, MIT licence) only if the classic count is clearly worse in
  the audit (assumed: the model was trained on 0.1 m images, so 0.5 m may not suit it).
- **Trust rule.** Crown radius 1.5 to 8 m; not inside an OSM forest polygon (the forest layer already draws those);
  not on a roof. **Fallback:** today's trees (OSM `natural=tree` and forest instancing).
- **Validation without ground truth.** OSM `natural=tree` points inside the scene (share found within 3 m); the same
  count from both flights; Urban Atlas Street Tree Layer 2021 where the FUA has it.
- **Contract.** Points into the existing optional `trees` layer; count and source in `manifest.stats` (section 6).
- **Today:** yes for crowns and yard green; hedges are marginal.

### 4.5 Ground material: paved, bare, grass, sand, water edge

- **Minimum resolution.** 0.5 to 1.5 m (assumed; brief 34 separated green from paved at 1.5 m with a small margin).
- **Method.** Per-pixel classes by colour and local texture, buildings masked, smoothed to the terrain cell size (20 m
  in the overview, finer in tiles). Water edge from OSM water plus the image.
- **Trust rule.** A class only where ≥ 60% of the cell agrees; shadow cells keep the palette. **Fallback:** today's
  ground palette.
- **Validation without ground truth.** OSM landuse and surface tags as a check set (forest, park, plaza, pitch); the
  shadow share per tile.
- **Contract.** Terrain vertex colours (no new field); a `ground` entry in `manifest.stats`.
- **Today:** yes, as a tint.

### 4.6 Footprint corrections (report only)

- **Minimum resolution.** 0.5 m (assumed).
- **Method.** For each outline, the mean image gradient along each edge after the tile shift; flag edges far below the
  tile median. Flag roof-coloured blobs larger than 30 m² outside every outline (possible missing building).
- **Trust rule.** None in the scene: the result is a list for a human mapper. Nothing goes into OSM automatically.
- **Contract.** None. Report file `work/<town>/aerial/footprint_flags.geojson`.
- **Today:** yes (report).

### 4.7 Road markings, car parks, sports pitches (low priority)

- **Minimum resolution.** Markings (lines 0.1 to 0.15 m wide): 0.1 m or finer (assumed). Pitches and car parks: 0.5 m
  (cars are visible in the samples).
- **Today:** pitches and car parks as a report against OSM tags only; markings wait for a finer source.

## 5. Provenance

Every extracted value carries one record. Field names follow `height_source`.

```json
"roof_source": {
  "dataset": "MApN AIGA Ortoimagini (RGBS42S70)",
  "service": "https://inspire.geomil.ro/network/rest/services/Ortofoto/RGBS42S70/MapServer",
  "image_date": "2017-2020",
  "pinned": "aerial/brasov/c11-r07.png#sha256:…",
  "method": "roof_colour/1",
  "shift_m": [1.75, -0.75],
  "px": 212,
  "score": 0.83,
  "check": "flight2: same"
}
```

- `image_date` is the period of the service; no per-pixel date exists (measured: the service gives none).
- `score` is a 0-1 margin of the decision; each method defines it in its spec section.
- `check` holds the result of the cross-flight comparison when it ran.

## 6. Contract proposal (v2.9, not accepted)

- `buildings.json` record, optional: `roof_colour` (`#rrggbb`, the colour the scene used), `roof_family`
  (`red`, `brown`, `grey`, `dark`, `light`), `roof_source` (section 5). Absent = palette colour.
- `manifest.sources`: one entry for each image source used, with `credit`, `licence`, `licence_url`, `release`
  (service URL and fetch date).
- `manifest.stats.aerial`: counts by method and by result (`trusted`, `fallback_neighbour`, `fallback_palette`), tree
  points added.
- Viewer (label only): the building card says "culoarea acoperișului: din ortofoto 2017-2020" when `roof_source` is
  present. It never says "real colour".

## 7. What the sources support today, and what waits

| Detail | Today (0.5 m service) | Waits for |
|---|---|---|
| 4.1 roof colour family and colour | yes | material by texture: ≤ 0.2 m |
| 4.2 flat / pitched, ridge direction | report only | auto change: a second check (DSM or 0.25 m) |
| 4.2 hip or gable | no | ≤ 0.25 m or a surface model |
| 4.3 dormers, chimneys, skylights | no | ≤ 0.2 m or a surface model |
| 4.4 tree crowns, yard green | yes | — |
| 4.4 hedges | marginal | ≤ 0.25 m |
| 4.5 ground material | yes (tint and classes) | — |
| 4.6 footprint report | yes | — |
| 4.7 pitches, car parks | report | markings: ≤ 0.1 m |

## 8. First module: aerial stage and roof colour (`aerial-1`)

**State after brief 38 (2026-12-16).** The switch is on in Brașov, Timișoara, Sibiu, Oradea and Cluj-Napoca. It is off in Sighișoara, Iași and Ploiești, because the shift fit fails the rule (gradient ratio under 1.05), and in Constanța, because only 12% of the roofs are trusted (saturated image). The colour comes from the lightness rank on the family ramp; a warm roof with low chroma is brown; a half-shaded roof takes its lit slope. Numbers: `docs/briefs/reports/38-aerial-colour-tuning.md`. Text below that names only Brașov and Timișoara is older.

**State after brief 50 (2026-12-17).** Sighișoara, Iași, Ploiești (sharpness rule) and Constanța (channel gain `aerial.grade`, against a green cast) are on. Trusted share: 29%, 19%, 23%, 51%. One scene shift drifted by 2 to 5 m across a scene, so brief 53 replaced it by a field.

**Shift field (brief 53, changed by brief 56, 2026-12-18).** The build fits a shift for each 150 m block that has at least 400 outline points. The search window is ±10 m. The best cell maximises gradient × (1 − 0.02 × distance from the scene shift in metres): without this pull the wide window finds false peaks between parallel streets (Sibiu). A block over 3 m from the median of its neighbours is refused only when no accepted neighbour agrees with it within 2 m, so both sides of a jump stay. A refused block takes the mean of the neighbours that lie within 3 m of its nearest accepted neighbour (its own side of a jump); the scene shift is the last resort. Between block centres the field is bilinear. The roof sample uses the field at the roof centroid; the tree and green stage warps its photo crop with the field. A constant shift gives no field.

Why: the photo shifts jump where two aerial frames meet (Timișoara: about 8.5 m in the north shift near y = 120 to 280 m; Cluj: 5.5 m in the east shift). The cause is assumed: roofs lean away from the frame nadir. The first field (300 m blocks, ±5 m, fill from any neighbour) copied values across the Timișoara jump. Measured against a reference of 100 m cell fits (same photo and outlines, so not independent): median distance of the field at a building, before → after: Timișoara 2.08 → 1.22 m, Cluj 1.98 → 1.71, Iași 1.57 → 1.21, Sighișoara 2.01 → 1.82, Sibiu 1.55 → 1.40, Ploiești 0.79 → 0.66, Constanța 0.54 → 0.53, Brașov 0.49 → 0.36, Oradea 0.51 → 0.36. The constant 0.02 is tuned on nine towns: 0.01 fails Sibiu and 0.03 fails Timișoara.

Why this one: it builds the common stage (fetch, pin, align, masks, provenance) that every later module needs, and the
result is visible at once in every town. Brief 34 already showed the method at 1.5 m.

**Scope.** Section 3 in full; section 4.1; contract v2.9 fields; credit in the manifest; a switch `aerial: {roof_colour:
true}` in `town.yaml` (off by default).

**Effort (assumed).** About 3 to 4 days for one Sonnet session: fetch and pin 0.5 d; alignment 0.5 d; masks, sampler,
trust rule and fallback 1 d; contract, manifest, viewer label 0.5 d; tests, pictures and the two-town check 1 d.

**Test plan.**

- Towns: **Brașov** (2.5 km, hilly, dense old centre, measured shift) and **Timișoara** (1.5 km, flat, larger blocks,
  another flight).
- Unit tests: the shift fit finds a known shift on a synthetic image; the sampler masks vegetation and shadow; the
  trust rule and the neighbour fallback on fixtures; two builds give the same bytes.
- Measures to report: share of trusted roofs; share for each fallback; cross-flight family agreement with the 1.5 m
  image (Brașov only; brief 34 classes exist); agreement with the OSM `roof:colour` tags; time and bytes per town.
- Pictures: three views per town (palette, sampled, difference), opened and described in the report.
- Acceptance (assumed thresholds): ≥ 70% trusted in Brașov; cross-flight agreement on the family ≥ 70%; no pink,
  purple or olive outliers in the pictures (the failure of brief 34).

**Next modules, in order (assumed):** trees (4.4), ground tint (4.5), footprint report (4.6), ridge report (4.2).
