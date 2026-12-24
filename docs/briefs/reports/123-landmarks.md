# Report 123: landmark models, Onești, Băile Herculane, Craiova, Rădăuți

2026-12-24. Branch `brief-123`. Releases built from commit `a36b730`. Spec: `docs/specs/landmarks-ten-places.md` sections 10 to 19.

## Summary

- Eight of nine buildings have a model. Pavilionul 4 is not modelled: there is one photo of its front and no second side.
- All models use `composed`. `landmarks.py` did not change.
- One check is not clean: the first view of Onești is at the 3 MB limit and its result depends on timing (see "Checks").

## Buildings

| Building | Evidence | Triangles | Verdict | Known faults |
|---|---|---|---|---|
| Onești, Catedrala Ortodoxă | good: 4 photos of the owner, OSM outline and height | 2,491 | The best likeness with the palace and the synagogue. | The east end is assumed. The mosaic is coloured panels. The stair is higher than the real one. |
| Herculane, Băile Imperiale | fair: 5 photos, OSM rectangle | 1,549 | Recognisable by the long symmetric row, the rust roofs and the curved central dome. | Much plainer than the real building: no balustrades, no ornament. The pavilion roofs are simple mansards. Their places are ±5 m. The rear is assumed. |
| Craiova, Palatul Constantin Mihail | good for the front and two corners | 964 | Clearly recognisable. | No sculpture or ornament. The rear is assumed. |
| Craiova, Biserica Madona Dudu | fair: 3 photos of the west front and one side | 1,710 | Recognisable by the arched mosaic gable, the red portal and the domes. | The positions of the two east drums are assumed. The side walls are plain. |
| Craiova, Teatrul Marin Sorescu | fair: 3 photos, orthophoto | 1,316 | Recognisable by the flat slab roof and the ribbed fly tower. | From above it is mostly a grey slab. The north and east sides are assumed. No lettering. |
| Rădăuți, Mânăstirea Bogdana | good: 4 photos | 642 | Recognisable by the one steep dark roof and the buttresses. | No eave flare. Window places are assumed. |
| Rădăuți, Biserica Pogorârea | good: drone photo and 3 street photos | 2,142 | Recognisable: two front towers, green main dome, many small domes. | The belfries are not open. The roof junctions are rough. |
| Rădăuți, Templul evreiesc | good: 4 photos | 748 | Very recognisable. | No tracery or cornice friezes. The east side is assumed. |
| Herculane, Pavilionul 4 | poor: 1 photo | — | Left out. | — |

## Checks

| Check | Result |
|---|---|
| Landmark tests, with the new `test_landmarks_123.py` (32 tests) | 373 passed, 30 skipped |
| Full pytest, two parts | 820 passed, 31 skipped; aerial, engine24, tiled: 123 passed. Run before the floor and colour corrections; the landmark tests ran again after them |
| Two builds of Onești | same bytes, except the `built` line |
| `pnpm e2e` | Herculane 199 passed, Craiova 199, Rădăuți 196; Onești 198 + 1 failed, then 199 passed (see below) |
| First view (limit 3 MB) | Herculane 2.82 MB, Craiova 2.67 MB, Rădăuți 2.90 MB; Onești 3.23 and 2.62 MB (see below) |
| Pictures | one sheet for each building, looked at |

The e2e needs the Brașov release for the landing page. The run linked the releases of the main checkout into the worktree, read only, and removed the links.

**Onești first view.** The number of tiles that load before the first idle changes from run to run.

| Run | e2e | First view | Tiles |
|---|---|---|---|
| New release, run 1 | 198 passed, 1 failed | 3.23 MB (over) | 9 |
| New release, run 2 | 199 passed | 2.62 MB | 7 |
| Same code, no landmarks | passed | 2.85 MB | 8 |

With all 9 tiles the build without landmarks is about 3.14 MB (calculated from the file sizes, not run), so it is over the limit too.
The cathedral adds about 0.09 MB (`overview.glb` +43 KB, tile `1_2` +43 KB). I did not reduce it: that does not bring 9 tiles under 3 MB.

## Side effects

Measured against a build of the same code without the four `landmarks.yaml` files.

- Only the modelled buildings change in `buildings.json`. Craiova also loses `way/1408831351`, the porch of the palace, which the model includes (2,741 → 2,740 buildings).
- The aerial shift does not move in any town. The roof colour counts differ only by the replaced buildings. Pixels were not compared.
- More aerial trees fit in two towns, because the tree budget is a share of the base size: Onești 2,983 → 3,116, Rădăuți 4,242 → 4,624. Herculane and Craiova: no change.

## Own choices

- Fixed `floor_m` for four models where the terrain model has bumps or a slope: Onești 1.5, Băile Imperiale 2.0, theatre 2.6, Pogorârea 2.3 m. With the centroid rule the theatre stood 9 m too high.
- The dark roofs of the newer photos for Onești, not the copper ones.
- The YAML files were written by a generator script in the session scratchpad. The YAML is the source now.

## Downloads

64 requests to Wikimedia Commons (limit 80), 12.9 MB (limit 40). Some got HTTP 429; the client waited and tried again. Generic client name. Authors and licences: spec section 19.

## Files

- Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-123/release/{onesti,herculane,craiova,radauti}`.
- Sheets (photos, model, viewer): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-123/pics/<model>-sheet.jpg`.
- Viewer pictures: `pics/<model>-viewer-{a,b,top}.png`.

## Not checked

- Heights are photo ratios (±10 to ±20 %). Nobody measured them on site.
- The orthophoto shift of the plan against each building was not corrected.
- No phone or real GPU test. The e2e runs use software GL.

## Proposed backlog lines

- `[ ] Onești first view is at the 3 MB limit: make the number of prefetched tiles stable, or shrink the data.`
- `[ ] Terrain under large buildings (Craiova theatre: 9 m bump in GEDTM30): flatten under footprints.`
- `[ ] Herculane Pavilionul 4: model it when there is a second side.`

## Proposed log entry

### 2026-12-24 — Brief 123: eight landmarks in four towns

**Done:** Onești cathedral, Băile Imperiale, Palatul Mihail, Madona Dudu, theatre in Craiova, Bogdana, Pogorârea and the synagogue in Rădăuți. 642 to 2,491 triangles.
**Hard:** the terrain model has bumps under large buildings, so a centroid floor is wrong there.
**Decided:** `composed` without new Python; fixed floors where needed. The cost: long YAML files and four numbers to keep.
