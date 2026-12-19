# 3D Town · Project audit

18 December 2026 · Local `main` at `7396823` · 13 towns and one village

**The pipeline scales to new places. Recognition is the next question.** Four towns and Viscri added 9,011 detailed records without changes to the engine or viewer. Făgăraș is easy to pick out by its moat even with 295 default heights. Hunedoara has just nine defaults, yet its castle is hard to find from the opening view. I would test framing and landmark geometry with local readers before spending more time refining defaults.

The first audit covered nine places at `02174de`. The [activity log](../activity-log.md) records a 13-town preview upload at `9ab2362`. Viscri joined the local index later. All counts and screenshots here refer to local releases. The original implementation findings remain open.

## What the project is good at

The [pilot](../pilot-decision.md) gives a visitor a minute to recognise a square, turn it around, inspect a house and send the same view to a phone. It also gives a data partner a reason to contribute better surveys. Those goals fit together. An identifiable place gets people interested, and a building they know gives them a way to challenge the model.

The [Brașov opening view](2026-12-18-project-audit/home.jpg) works particularly well. The open square, the church, the wooded slope and the long plots give it a recognisable structure at thumbnail scale. A local still needs to judge recognition. The [index](2026-12-18-project-audit/index.jpg) reveals the difference between towns with a distinctive centre and scenes where the crop or the grey buffer dominates. I would keep the sparse design and choose a camera for each thumbnail independently of the opening camera.

The offline engine, static release and small on-demand viewer are a good fit. The scene contract, source history, isolated roof solver, selectable geometry, repeat-build tests and willingness to record negative results are worth protecting. A bigger renderer rewrite would do little for the problems below.

## What the five new places reveal

I opened the five maps at the same 1000 × 680 viewport. These are visual judgements from one reviewer. The [four-town report](../briefs/reports/64-four-towns.md) and [Viscri report](../briefs/reports/66-viscri.md) document how the scenes were built.

| Opening view | What reads clearly | First experiment |
|---|---|---|
| [Râșnov](2026-12-18-project-audit/rasnov.jpg) | The square, wooded hill and citadel fit together in one view. | Keep this view as a comparison. Check the eight buildings reported buried by more than 3 m on the hill before adding tower detail. |
| [Făgăraș](2026-12-18-project-audit/fagaras.jpg) | The moat, courtyard and square establish the place immediately. | Test whether adding the corner tower roofs improves recognition. |
| [Hunedoara](2026-12-18-project-audit/hunedoara.jpg) | The centre is visible. The castle and square are about 1.2 km apart and the camera starts between them. | Offer a castle view and a square view. Test a castle model at the same camera position. |
| [Alba Iulia](2026-12-18-project-audit/alba-iulia.jpg) | Paths trace parts of the star, but the ramparts have little visual presence. | Check the mapped fortification lines and model one bastion with adjoining walls. Inspect its silhouette from two bearings. |
| [Viscri](2026-12-18-project-audit/viscri.jpg) | Long plots line the main road. The church enclosure at lower left looks like a roofed building. | Correct the ring wall first, then compare the effect of adding the church tower. |

**Viscri exposes a classification problem.** The current record for `way/342740062`, named “Zid fortificat”, has a footprint match of 0.989 and a generated roof pitch of 40°. A good match can still give a wall a roof. Start with a reviewed override for this enclosure. Importing every garden wall would add noise.

The [deep-plot rule](../briefs/reports/61-deep-plot-ridge.md) requires shared walls on both long sides. Report 66 found zero changes in Viscri. Use its 165 candidate street-facing houses as a sampling frame for a separate test of detached gables. Have a second reader classify a sample before treating those candidates as errors.

## What the releases contain

I checked the sizes and SHA-256 digests of 152 files referenced by the 14 manifests. All matched. I counted rows in each `buildings.json`, then excluded context, then counted one selection per parent or ungrouped record. The selection count describes viewer behaviour. A census of physical buildings would need independent validation. The last three columns count detailed records before grouping.

| Place | Index count | Detailed records | Grouped selections | EUBUCCO heights | Default heights | Landmark models |
|---|---:|---:|---:|---:|---:|---:|
| Brașov | 5,710 | 5,710 | 5,706 | 5,488 | 35 | 12 |
| Sibiu | 1,077 | 452 | 310 | 96 | 11 | 0 |
| Oradea | 539 | 158 | 158 | 63 | 92 | 0 |
| Sighișoara | 3,654 | 3,654 | 3,654 | 3,583 | 34 | 12 |
| Cluj-Napoca | 1,795 | 1,795 | 1,794 | 1,552 | 75 | 2 |
| Constanța | 790 | 790 | 757 | 359 | 26 | 0 |
| Iași | 2,255 | 2,255 | 2,248 | 1,855 | 157 | 1 |
| Timișoara | 1,230 | 1,230 | 1,029 | 639 | 63 | 1 |
| Ploiești | 3,071 | 3,071 | 3,067 | 2,712 | 309 | 0 |
| Râșnov | 1,944 | 1,944 | 1,944 | 1,879 | 61 | 0 |
| Hunedoara | 2,389 | 2,389 | 2,384 | 1,974 | 9 | 0 |
| Alba Iulia | 1,765 | 1,765 | 1,659 | 1,535 | 111 | 0 |
| Făgăraș | 2,464 | 2,464 | 2,464 | 2,017 | 295 | 0 |
| Viscri | 449 | 449 | 449 | 387 | 1 | 0 |
| **Total** | **29,132** | **28,126** | **27,623** | **24,139** | **1,279** | **28** |

EUBUCCO supplies 85.8% of detailed heights through 23,812 estimates and 327 area transfers. This measures reliance on a source. Accuracy in metres still needs an independent check. Of the 1,279 defaults, 1,260 use a local type median. A change to the generic default could reach at most 19 current detailed records.

**The choice to fill missing footprints now deserves a visual audit.** All 1,956 records without an OSM reference have flat roofs because [the importer assigns that shape](../../pipeline/pipeline/build.py#L132). These account for 417 of 545 flat roofs in Făgăraș, 329 of 378 in Hunedoara and 267 of 305 in Alba Iulia. Those numbers describe a modelling assumption. Sample the roofs by area and neighbourhood before inferring how many are actually pitched. Viscri already offers a comparison. Its trial added 47 flat slabs for a gap of 2.4% in footprint area, so the released scene leaves fill off.

## Priority findings and regression checks

### 1. A cached photo can move while every checksum still passes

I copied the existing Timișoara image folder, registry and lock to temporary storage and disabled networking. Running [fetch_town](../../pipeline/pipeline/aerial.py#L71) again on the current YAML left the pixels unchanged. The index's lower-left corner moved from (205979, 479166.5) to (205978.5, 479066.5). The registry kept its old bounds. The image reader accepted the new placement. The original, intentionally oversized window still covers the scene. The bug appears on refetch. In this update I checked all 17 cached image pieces across the 14 places. Their hashes and indexed bounds agree with both the source registry and the tracked lock. Those checks describe the intact cache before a refetch.

The filename depends on row and column. The fetcher reuses an existing file while assigning newly computed coordinates. Preserve the original georeferencing when reusing a covering window. Otherwise require a new key containing the requested bounds, projection, resolution and dimensions. Verify the index against the pin on read. Test the same town twice after shifting its centre, with the network disabled. Either the original world coordinates must survive or the operation must fail clearly.

### 2. A field visit could calibrate an older model

All 40 OSM references and total heights match the [sheet](../calibration/brasov-floor-counts.csv). Sixteen eaves are now higher, ten by at least 0.5 m, with a maximum change of 1.9 m. The [fit](../../scripts/fit_calibration.py#L119) reads the old eaves. No floor counts have been entered. The [refresh command](../../scripts/he21_sheet.py#L161) exists, but depends on someone remembering it.

Keep observations separate from predictions. Join by OSM reference, reject missing or ambiguous matches and record the `buildings.json` hash used for each fit. Preserve older predictions so a future model can be compared on the same observations. Keep the walk blind. Count floors as a proxy for eave height and obtain a few direct measurements if possible. The [shadow study](../briefs/reports/62-shadow-height-check.md) gives good reasons to keep the independent sample.

### 3. A correct selection can still fail the visitor

With all requests working, opening `#t=brasov&s=way/272864769` at [1000 × 750](2026-12-18-project-audit/normal-1000.jpg) selected the right record but put its roof around (1496, −519). At the default camera, 21 of the 40 sample points projected outside that viewport. At [390 × 844](2026-12-18-project-audit/normal-390.jpg), `#t=brasov&s=way/272883913` left the roof at x = −25. The card covered Share and Info. Both actions were also outside the [844 × 390 landscape view](2026-12-18-project-audit/landscape.jpg).

[Camera reveal](../../viewer/src/main.ts#L377) only pans vertically on narrow screens. Centre selection-only links before requesting tiles. For links carrying a camera, preserve it whenever possible and offer a way to locate the selection if hidden. Give the card its own Share action. Test the projected point inside the unobstructed map and hit-test the actual buttons.

A separate risk affects saved links. The five additions raised the number of records without an OSM reference from 943 to 1,956, including context. Each has a source ID unique within its current place. Their [links](../../viewer/src/features.ts#L108) use a [sequential ID](../../pipeline/pipeline/build.py#L284) that can move on rebuild. Prefer the existing source ID plus dataset edition. Scope any remaining numeric links to a release. Test a new outline inserted ahead of the target.

### 4. A transient failure permanently removes detail for that session

I intercepted just the first request for Brașov tile 2_2. After changing selection, resizing and returning home, the viewer had attempted it once. The overview stayed visible. [TileLoader](../../viewer/src/town.ts#L384) queues only idle entries and retains the failed promise. Keep the overview, clear the failed promise, retry with a delay and a cap, and let the visitor request another attempt. Test one failed response followed by success and a separate persistent failure.

### 5. Align what the viewer says with what it draws

- [Index counts](../../viewer/src/landing.ts#L16) include context and pieces. Sibiu shows 1,077 buildings for 310 grouped selections inside the detailed square. Export a separate grouped detail count. Populate the town index at release time so a single slow manifest cannot delay every card.
- The [card](../../viewer/src/labels.ts#L184) omits floor-derived heights from its estimate warning. The 1,564 detailed records derived from levels assume 3 m per level, with 1,047 allowing up to 3 m for a roof. Show the conversion in Romanian. Put technical IDs and overlap scores in expandable details.
- [Source credits](../../pipeline/pipeline/build.py#L427) simultaneously deny and describe footprint reuse in Oradea, Constanța, Iași, Ploiești, Hunedoara, Alba Iulia and Făgăraș. Generate the text from actual import counts. The viewer also omits the aerial service caveat and vegetation processing notes. Keep the project's outstanding publication checks visible in the release checklist.
- The [guide](../guide/README.md#L116) recommends Sibiu without aerial preparation, but its YAML enables imagery. Provide a tested fixture quick start in the [README](../../README.md), then one real build from an empty cache. Distinguish replaying a pinned release from deliberately updating inputs. The [fetcher](../../pipeline/pipeline/fetch.py#L75) treats the machine's registry as authoritative and can rewrite the tracked lock on a fresh machine.

## Where to invest next

1. **Protect existing evidence.** Fix the aerial cache before moving any more scene centres. Refresh the Brașov calibration predictions and fix selection links before the field walk. Add a comparison of counts, source changes and the same camera views to each release check.
2. **Measure recognition.** Run the original test with five locals per place. Hide the town name and ask whether four of five can identify the centre from opposite views. Then ask each reviewer to find a familiar building, explain which detail was estimated and share it to another screen. Compare the current view, a revised camera and one added landmark. Keep the camera fixed for the last comparison.
3. **Make a partner demonstration.** Show one block in synchronised views with identical light and camera. Compare the generated baseline with independently checked heights and roof forms. Highlight only changed buildings so a survey partner can see what their data would improve.

### Work outside the 14 releases

- **Trails.** The separate `trails` branch at `8a37dfa` records a Poiana Brașov feasibility test in report T01. The 6.5 km experiment needed 3.05 MB for first view and its building crop omitted route relations. Test route completeness and first-view transfer together before adopting the proposed 7 km scene with 1 km tiles. Keep area-specific terrain checks separate from the town tests. This branch is outside the release table.
- **Yogyakarta.** The owner deferred the build after the [feasibility study](../briefs/reports/65-villages-and-yogyakarta.md). Its dense footprint coverage came with weak height evidence. Keep that study as a test case for a future height source.
- **Source policy.** The [project guidance](../../CLAUDE.md) now distinguishes openly licensed Google datasets from Maps, Street View and 3D tiles. For a new source, record its edition, attribution and provenance. The project requires individual approval and removable, separately identified data for the latter products. A useful release test would rebuild without an optional source and check both geometry and credits.

## Verification scope

**Update at `7396823`.** I compared the branch with `02174de`, checked the 14 releases and aerial pins, and repeated the calibration comparison. I opened the index and all five new places in local Chromium, reproduced the Brașov camera, button and failed-tile findings, and reran TypeScript checking, the production build and 56 viewer unit tests. All three automated checks passed. The cache displacement was reproduced during the original audit on a temporary copy. Its implementation is unchanged.

**Original audit at `02174de`.** The Brașov end-to-end suite passed with a multi-part case skipped. The selected Python tests had 539 passes, 30 skips and six exclusions for integration and repeat builds. I did not repeat those suites for this update. [Report 66](../briefs/reports/66-viscri.md) separately records 545 Python passes, 30 skips and a passing Viscri browser suite.

I used existing local releases and headless Chromium with software rendering. I did not rebuild all places, inspect the hosted preview, measure physical phone performance, verify publication rights or conduct a local recognition study.
