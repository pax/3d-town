# Report 91 — layer points in a building join the building card (`join: "within"`)

Branch `brief-91`. Contract entry v2.30 (proposed; brief 90 took v2.29 on `main`; no rebase, the overseer merges the changelog).

## Join rule as built
After `osm`, `lmi`, `inside`: a feature of any `coord_quality` whose point lies in a non-context outline joins the smallest such outline (ties: lowest fid) with `join: "within"`. No LMI or name guard. Guard added by the overseer: `precision_m` above `WITHIN_MAX_PRECISION_M = 50.0` (assumed value, module constant in `layers.py`) never joins by `within`. `xz`/`y` are the building's representative point and top, as for other joins; `src_xz` keeps the source point. The building gets no name, no LMI, no search title. `osm`, `lmi`, `inside` code paths are unchanged.

## Join counts, Brașov (before -> after)
| layer | free | osm | lmi | inside | within |
|---|---|---|---|---|---|
| lmi (294) | 280 -> 75 | 14 -> 14 | 0 | 0 | 0 -> 205 |
| overture-places (1612) | 1612 -> 944 | 0 | 0 | 0 | 0 -> 668 |
| osm-water (14), cismele-mymaps (5), protected-areas (3), neighbourhoods (10) | all free, unchanged | | | | 0 |

Largest number of `within` rows on one building: 33 (fid 3362; 542 buildings hold rows). Viscri: overture-places 26 free -> 21 free + 5 within; lmi 6 free (unchanged).
`precision_m` in pinned layers today: only Brașov `lmi`, 5 features, range 110 to 1430 m. They stay free (hence 75 free, not 72). No other pinned layer has it.

## Viewer
Owner change 2026-12-21: no circle on any building. A feature with a `fid` (any join, `osm`/`lmi`/`inside`/`within`) is not drawn; only free features keep a circle (`g.shown` takes `fid === undefined`). The roof pin of v2.25 is no longer drawn; `xz`, `y`, `src_xz` stay in `layers.json`. Identity joins stay under "Straturi de informații". The card (and the group card, same fid list) shows "În această clădire (poziție aproximativă)", grouped by layer, 8 rows, then "Arată toate (n)". A row expands to the feature body plus credit. Layer switch applies (the card redraws on a switch). Menu counts are unchanged. Search: the entry selects the building and opens that row.

## Tests
- pytest: full run 600 passed, 31 skipped, 1 failed (`test_wide_brasov_is_tiled_stable...`, hit solver timeouts under load); the same test alone passed (393 s). 14 tests in `test_layers.py` (new: within, context volume, tie, name guard, precision 450/20/absent).
- vitest 88 passed. e2e (TOWN=brasov) ALL PASSED, 198 PASS lines (199 in the first run; same checks).

## Byte checks
Brașov and Viscri rebuilt into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-91/{brasov,viscri}`. Every `.glb`, `buildings.json`, `info.json` is identical to the main-checkout release. Only `layers.json` and `manifest.json` differ (`thumb.webp` is not a build output). `sources.lock.json` was reverted after the build.

## Pictures
`/Volumes/geana/NAS-devbox/3d-cities/work/brief-91/shots/`: `before-*`, `after-*` (Piața Sfatului, all layers on), `card-*` (fid 3362, 33 rows), `card-before-*`; `-desk` 1280x800, `-phone` 390x844. Seen: after, the circles over roofs are gone (many orange Overture circles on the east and south rows); circles on the square and in streets remain (free points). The 8-row part reads clearly on desktop; on phone rows are tall but legible and "Arată toate (33)" is visible. A pin on the Casa Sfatului tower stays (outside an outline or a free point).

## Measured vs assumed
Measured: counts, bytes, tests. Assumed: 50 m limit; row expansion inside the card instead of the pin card (the two cards overlap on screen); `xz` of a `within` feature = building point (same as other joins). Not measured: frame cost.

## Update: no circle on any building (owner, 2026-12-21)
Circles that remain in Brașov (free features; the viewer draws at most 200 per layer at once, nearest to the view centre): lmi 75, osm-water 14, cismele-mymaps 5, overture-places 944 (200 at a time), polygon layers none (lines). Before: 1612 + 294 + 14 + 5 = 1925 point features were all drawn.
How a visitor finds the monuments of a layer without circles: the search ("Straturi" entries select the building and open the card with the row) and the building card (click a building: identity joins and `within` rows). A free monument keeps its circle. Changes: e2e no longer clicks a joined pin; it checks that a joined feature has no pin (`layers.pinShown`), keeps `xz`/`src_xz` in the file, and is listed on its building card. e2e ALL PASSED (198 PASS), vitest 88 passed. Screenshots re-taken; "before" uses the old release with the new viewer, so the 14 `osm`-joined monuments already lack circles there (the old viewer drew them). The picture of the square is otherwise unchanged from the first take: all other joined features were `within`.
