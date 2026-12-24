# 3D Town · Project audit

24 December 2026 · Local `main` at `771362c` · [Previous audit](2026-12-18-project-audit.md)

**The project has proved it can build a Romanian 3D atlas. How convincingly do people recognise the places they know?** Keep the offline pipeline and static viewer. Fix the lost selection first, then test recognition with residents while the commissioned towns continue.

The first sections record the project audit. The [engineering and UI follow-up](#engineering-and-ui-follow-up) adds specific changes and checks after a second look at the implementation.

## What the project has become

The [original brief](../romanian-town-maps.md#L11) gives residents, visitors and local history projects a clear goal. Recognise a street, find a landmark, inspect a building and send someone the same view. The project promises an illustrated portrait with visible sources. Surveying, planning decisions, street navigation and editing remain outside that promise.

| Local releases | 18 December | 24 December |
|---|---:|---:|
| Places in the menu | 14 | 36 |
| Town and village scenes | 14 | 27 |
| Area scenes | 0 | 9 |
| Detailed town building records | 28,126 | 58,087 |
| Town landmark models | 28 | 48 |
| Town scenes with landmark models | — | 12 |

These are local releases listed in the [index](../../viewer/public/towns/index.json). Town building totals exclude context and area scenes and count records before grouping. They describe the model. A census of physical buildings would need independent validation.

I see three related products. **Town portraits** offer recognisable centres, architectural landmarks, selectable buildings and local information. **Landscape exploration** covers mountain routes, ski slopes, industrial areas and the connected coast. **Architectural studies** reconstruct individual monuments from photographs, scans and other evidence.

The expansion makes sense. Mountains and the coast show that the engine can represent places with very different spatial structures. Individual monuments give the project a distinctive identity. Coverage has grown considerably faster than independent evidence of recognition. Much of the visual judgement still comes from the people building the maps.

## What to preserve

- **Offline generation and static delivery.** Compute geometry, source matches and aerial analysis once. Rectangular mountain scenes and joined coast scenes now work within the same release architecture. Keep Three.js, the scene contract, the isolated roof solver and the tile architecture.
- **Visible evidence.** The source overlay, height cards and explicit assumptions let a visitor challenge a familiar building and give a data partner a reason to contribute better surveys.
- **Individual landmarks.** The last audit highlighted Viscri's enclosure, Hunedoara's castle and Făgăraș's fortress. All three scenes now have landmark models. Test their effect on recognition.
- **Negative results.** Keep the [rejected approaches](../backlog.md#verified-limits) and their evidence accessible. The work on general height corrections, shadow heights and roof orientation can save future contributors from repeating expensive experiments.

## Findings in priority order

### 1. Search silently loses a building on the first attempt

**Confirmed failure.** The [backlog](../backlog.md#project-audit-2026-12-24) identified the possibility by inspection. I tested three real local releases in headless desktop Chromium. Each started at its home camera with an empty layer list. I searched by name, selected the result, waited for the map to settle, repeated the search and reloaded the resulting link.

| Scene | Search | First selection | Second selection | Reload |
|---|---|---|---|---|
| Constanța Port | Poarta 1 Port | Failed | Passed | Passed |
| Mamaia | Efendi Kebab | Failed | Passed | Passed |
| Piatra Craiului | Refugiul Grind | Failed | Passed | Passed |

All three first attempts moved the camera to the right place and loaded the detail tile. The card stayed closed, the highlight was empty and the URL had no selection. There were no console errors. The second attempt selected the expected OSM way and the selection survived reload.

The [port configuration](../../towns/constanta-port/town.yaml#L19) records a sensible saving. Raising the minimum overview footprint from 150 to 300 m² reduced first-view files from 3.02 to 2.52 MB. The [pipeline](../../pipeline/pipeline/tiled.py#L395) keeps landmarks but skips small ordinary buildings in the overview. The [search index](../../viewer/src/search.ts#L54) still knows their names. [Search moves the camera and selects immediately](../../viewer/src/main.ts#L1726). [Selection clears the ID](../../viewer/src/main.ts#L639) when it cannot build a highlight from the geometry currently in memory.

I compared the vertex attribute `_FEATURE_ID` in the nine area overview GLBs with named, ungrouped, non-context records in each building file.

| Scene | Named ungrouped buildings | Absent from overview |
|---|---:|---:|
| Constanța Port | 1,520 | 307 |
| Mamaia | 1,318 | 88 |
| Brașov hiking | 981 | 9 |
| Brașov MTB | 981 | 9 |
| Poiana Brașov | 58 | 0 |
| Petromidia | 13 | 0 |
| Piatra Craiului | 103 | 4 |
| Bucegi | 376 | 8 |
| Făgăraș Mountains | 61 | 9 |
| **Total** | **5,411** | **434** |

These 434 records could take the failing path when the tile is absent. The count includes overlapping geography. Three failures were reproduced. The [existing search test](../../viewer/scripts/e2e.mjs#L1303) takes the first eligible name, which can miss this case.

Repair selection before extending neighbour loading. A visitor will increasingly interact with objects whose geometry has yet to arrive.

### 2. Overlapping scenes give different answers for the same place

**New measurement of an architectural tradeoff.** I matched unique OSM references among ungrouped, non-context records on both sides and compared exported heights.

| Scene pair | Shared references | Height differs by at least 3 m |
|---|---:|---:|
| Brașov / Brașov hiking | 5,694 | 10 |
| Constanța / Constanța Port | 665 | 21 |
| Constanța Port / Mamaia | 982 | 0 |

| Building | First scene | Second scene |
|---|---:|---:|
| Tâmpa restaurant, cable car and relay | 65.8 m | 10.8 m |
| Biserica Sfântul Nicolae | 47.5 m | 15.2 m |
| Biserica Romano-Catolică Sfinții Petru și Pavel | 39.8 m | 18.4 m |
| Ateliere, Constanța, `way/1375887355` | 12.5 m | 7.4 m |

Nine of the ten Brașov differences involve a reviewed town landmark and an ordinary building in the hiking scene. A tower and its surrounding building may represent different physical extents. A discrepancy alone cannot tell us which height is appropriate.

All 21 Constanța differences use local defaults on both sides. The industrial building above draws on 14 examples in town and 403 in the port. The [local median rule](../../pipeline/pipeline/heights.py#L252) makes the sampling window visible when visitors change maps.

Add a report comparing related releases by stable reference, method and height. Flag differences of at least 3 m and reviewed models present on one side only. Review them before sharing landmark definitions or changing the median sample. Keep scene-specific terrain placement. The [Sinaia and Bucegi brief](../briefs/126-sinaia-baia-mare.md) offers the next test.

### 3. Machine-generated footprints increasingly define the picture

**Known problem, newly measured scale.** Across 27 town scenes, 10,518 of 58,087 detailed records carry the EUBUCCO footprint marker without an OSM building.

| Place | EUBUCCO-only footprints | Share of detailed records |
|---|---:|---:|
| Șona | 314 / 336 | 93.5% |
| Făgăraș Combinat | 1,210 / 1,491 | 81.2% |
| Rădăuți | 1,769 / 2,742 | 64.5% |
| Galați | 1,758 / 3,965 | 44.3% |
| Entire town collection | 10,518 / 58,087 | 18.1% |

The previous audit found flat roofs on all 1,956 such records. Today 6,433 have generated non-flat roofs. That improves visual variety and can make a mistaken footprint more convincing.

The [four-town review](../briefs/reports/114-ten-places-c.md#L48) examined 66 suspect outlines on open ground and removed 28. Reviewers kept the other 38. A blanket rule removing everything on a square, road area or park would discard useful geometry.

Make a reusable review sheet for public squares, important views, large irregular outlines and isolated objects. Record building, canopy, monument, temporary structure or unresolved. Start with Baia Mare, where the [brief](../briefs/126-sinaia-baia-mare.md#L9) reports that 58% of EUBUCCO building area in the sampled window lacks OSM coverage. A nonexistent building in a familiar square deserves attention ahead of a slightly inaccurate roof in a back garden.

### 4. Recognition still needs independent evidence

The [original proposal](../romanian-town-maps.md#L238) asks four of five local reviewers to identify an unlabelled centre from opposing views. I found technical checks, screenshot reviews, source comparisons and owner observations, but no recorded completion of that trial.

| Height method | Detailed town records | Share |
|---|---:|---:|
| EUBUCCO estimate or area transfer | 45,942 | 79.1% |
| OSM floor conversion | 6,188 | 10.7% |
| Default | 3,876 | 6.7% |
| OSM height | 2,033 | 3.5% |
| Landmark model | 48 | 0.08% |

These numbers establish source dependence. Accuracy in metres needs independent evidence. Forty-eight exceptional models may contribute more to recognition than thousands of individually improved roofs. That hypothesis is worth testing.

### 5. The public introduction understates what exists

The [README](../../README.md) directs readers to the pilot decision and early research. [CLAUDE.md](../../CLAUDE.md) still describes Sibiu as having no landmark models and Viscri as lacking its church model. Introduce the current atlas, landscape maps and monument studies with representative links. Keep fixture instructions and explain the limits of estimates. Link historical research separately. Derive changing counts from the release index or date them.

## Next experiment

**Does a small amount of reviewed architectural detail improve recognition?** Use Brașov as a mature reference, Hunedoara for the effect of one dominant landmark, Rădăuți for generated residential fabric and Herculane for terrain and placement.

Prepare two opposing unlabelled views per place. Where possible, compare the simpler model with the reviewed landmark at the same camera. Alternate which version people see first and score recognition before revealing the location. Recruit five people familiar with each place. Ask them to identify it, locate a familiar building, point out obvious errors and share the selected view.

- At least four of five recognise the centre from the opposing views.
- At least four of five locate the requested landmark within a minute.
- Every completed selection survives opening its link in a fresh browser session.

This small trial guides priorities. If the landmark versions improve recognition, expand that programme. If people recognise the place but lose their bearings, improve cameras, saved views and search. Repeated reports of invented buildings or implausible terrain favour footprint review and slope handling. Strong results from simpler scenes support further geographic expansion. Run the trial alongside commissioned builds.

## Engineering and UI follow-up

### Keep the stack and give selection one owner

The 2,055-line [main.ts](../../viewer/src/main.ts#L247) brings together scene startup, tile scheduling, cards, links and camera movement. The important coupling is that a rendering result currently decides whether a valid selection exists.

First validate a requested ID against the building records. Keep that ID and group as the selection while geometry loads. The [tile planner and tile callbacks](../../viewer/src/main.ts#L590) already retain and redraw a selected building. The [initial link path](../../viewer/src/main.ts#L1799) already ensures a requested tile. Reuse those behaviours for search and in-page links. Extract that responsibility into a small selection module as part of the repair. Leave hit testing and rendering in Three.js.

Show the card immediately from metadata. While the highlight is unavailable, show “Se încarcă detaliile…” and offer retry on failure. A later selection or close must win over any earlier request. Test the first search from the overview, rapid A then B, close during loading, failed tile and retry, and reload of the shared link. Check the actual ID, card and highlighted faces.

### Make duplicate search results distinguishable

**New UI finding.** I ran the viewer's [index builder and search function](../../viewer/src/search.ts#L31) with the local building, group and information files. Searching for “Bloc C1” produced eight identical “Bloc C1 · Nume” rows in each scene. The results referred to different buildings.

| Scene | Exact building-name entries | With an address on the target record | Visible results |
|---|---:|---:|---:|
| Constanța Port | 15 | 14 | 8 |
| Mamaia | 14 | 14 | 8 |

Replace “Nume” on ambiguous rows with the best available address, retaining any approximation qualifier. Fall back to distance from the view centre or a location preview. Allow the visitor to reveal the remaining exact matches. Keep keyboard focus stable while optional information arrives. Verify that every exact target can be reached and distinguished. This can use data the viewer already loads.

### Give the catalogue a quick way to find a place

The [landing page](../../viewer/src/landing.ts#L44) lists 36 scenes with related links. Try a small text filter above the grid, using the existing Romanian diacritic folding. Keep the unfiltered thumbnails and lazy loading. Test “Brasov”, “Brașov” and “port”, clearing the filter and going back from a map. Time a few visitors finding a named destination before adding more navigation. This is a usability hypothesis.

### Separate aerial registration from landmark artwork

[Build order](../../pipeline/pipeline/build.py#L418) currently applies landmarks, the sign and imported meshes before aerial roof colour processing. The [backlog](../backlog.md#project-audit-2026-12-24) records 13 to 81 roof colour changes per town after landmark work. A separate [port observation](../backlog.md#L117) concerns three roofs switching shape. Its cause is still unproven.

Fit the aerial alignment from a stable snapshot of eligible source outlines before replacing buildings with models. Apply the resulting field to the final buildings. Compare two builds differing only in one landmark. Check the field and the colour and shape of unrelated roofs by stable reference. Investigate remaining changes separately. This isolates a dependency with a measurable consequence.

### Check the producer and consumer together

The [Python method list](../../pipeline/pipeline/heights.py#L32) and [viewer labels](../../viewer/src/labels.ts#L10) include `eubucco_area`. The [TypeScript union](../../viewer/src/types.ts#L2) omits it, and [the building field](../../viewer/src/types.ts#L118) accepts any string. The viewer already labels the 2,680 area-transfer records correctly. This is a gap in compile-time checking.

Keep unknown values readable at the file boundary. Require an exhaustive mapping for known methods, including label, colour and estimate status. Add a small producer-to-viewer test covering all seven methods and one future unknown value. Start here before considering broader schema generation.

### Isolate browser tests

The [end-to-end script](../../viewer/scripts/e2e.mjs#L1695) creates and removes shared scene directories. The [activity log](../activity-log.md#L1568) records two timeouts in four concurrent runs. Separate ports still share those files.

Serve synthetic fixtures through per-run Playwright request handlers or a temporary fixture root. Keep the real releases read-only. Run two copies for the same town simultaneously on separate ports and verify both finish with unchanged public files. This is a small repair with immediate value for parallel development.

## Priorities and limits

Fix lost selections and ambiguous search rows first. Isolate browser tests so both fixes can be checked reliably. Run the recognition trial, compare related releases and reuse footprint review on the next difficult town. Correct the introduction as a small independent change.

A global height correction, renderer migration, photoreal façades and national-scale streaming can wait. The owner has [deferred weaker devices and phones](../backlog.md#area-scenes-track-t-trails-ski-slopes-lifts). The desktop workflow already offers specific improvements with observable outcomes.

I inspected all 36 indexed local releases and parsed the nine area overview GLBs. TypeScript checking and 229 viewer tests passed. A production viewer bundle built in an isolated temporary copy with public asset copying disabled. The three search and reload trials used headless desktop Chromium with software WebGL. The duplicate-name check used the search functions directly with local data. The follow-up checkout at `a842bcf` differed from the audit commit only in the backlog and the Bran brief.

I did not rebuild the towns, run the full Python or browser suites, verify the deployed site, measure a physical GPU or conduct a human recognition study. The audit made no implementation changes.
