# Brief 160: one viewer, several sites (2026-12-30)

## Summary

- Part A works. `site.json` hides layers and adds extra layer files. With the public file, the menu, search results, credits, footer and link of Brașov are equal to `main` at 1280 px (menu and link also at 390 px).
- Part B works. `layers-extra` makes an extra file from a release. The joins equal the release for `lmi` and `schools` on Brașov and Iași: 616 of 616 (100 %).
- No contract change was needed. No release was changed. Nothing was pushed, merged or uploaded.

## Part A

- `viewer/src/site.ts` reads `site.json`, merges the layers and reads the extra files. `hide` applies once, in `mergeLayers`, and once for `photos`.
- The first view does not wait for `site.json`. The layers and the photos wait for it.
- A hidden layer keeps its colour place. A link key of a hidden layer goes away from the address.
- `scripts/deploy.sh` refuses `dist/extra` and a `dist/site.json` with `extra`. Local dry run with a plain path: public passed, `extra/` refused, `extra` in `site.json` refused.
- `scripts/htaccess.template` needs no change: `no-cache` is the default, and no immutable rule matches `site.json` or `extra/<set>/<town>.json`.

## Part B

- `python -m pipeline layers-extra <release> --from <folder> --layers a,b --set <slug> --out <folder>` (`pipeline/pipeline/layers_extra.py`).
- `build_layers` now calls `make_layer`, so the command and the build share one record builder. Old and new `build_layers` give the same text for the 11 layers of Brașov and of Iași (buildings read from the releases).

### Measured against `layers.json` of the same release

| Town | Layer | Features | Equal joins | Largest height difference |
|---|---|---|---|---|
| Brașov | lmi | 294 | 294 | 0.01 m |
| Brașov | schools | 15 | 15 | 0 m |
| Iași | lmi | 277 | 277 | 0.01 m |
| Iași | schools | 30 | 30 | 0 m |

More public layers, not asked: `overture-places` (Brașov 1,608 of 1,612; Iași 1,454 of 1,454), `hospitals`, `stops`, `osm-water` (all equal). The `neighbourhoods` polygons are identical. The 4 differences are points on a wall between two buildings.

No feature of these layers joined by `lmi` code. A test on the fixtures covers that rule; no measurement on a real town does.

## Checks

- Vitest: 301 passed. `tsc`: passed. New: `viewer/tests/site.test.ts`.
- pytest, all: 1,382 passed, 31 skipped (23.5 minutes). New: `pipeline/tests/test_layers_extra.py`.
- e2e `fixture`: one failure, "country map: each place has one pin". The worktree links few releases.
- e2e `brasov`: 300 checks passed, the same "country map" failure, then a timeout at the jump to `brasov-mare` (`e2e.mjs` line 1816). `main` gives the same result in the same setup. The checks after that line did not run for Brașov.
- Headless pictures and texts: `work/brief-160/pics/` (`sheet-1280.png`, `sheet-390.png`: public, hide, extra, all hidden).

## Behaviour to know

- When a site hides all layers of a town, the "Straturi" button shows until `layers.json` arrives, then goes away.
- The layers show when `layers.json` and all extra files have answered. A slow extra file delays the release layers.
- A stale extra file puts a joined feature at its source point (`src_xz`). The height stays as in the file.
- A wrong value in a known key of `site.json` gives the public behaviour. On a LAN site, the hidden layers then show.
- An extra file names its input files under `inputs`. Each visitor of that site can read the names.

## Assumed

- A set, a town and a layer id hold small letters, digits and `-`.
- An `extra` entry needs both `set` and `towns`.
- The terrain cell is the median extent of the terrain triangles.
- The building outline is the plan union of its triangles. A roof overhang would make it larger.

## Not checked

- An area release or a schema 1 release of a real town (fixtures only).
- A real server on a LAN, and Apache headers on a live host.
- A real phone.

## Requests and time

No download. Licences: no new source. Start about 12:50, end about 13:55 (local). Most of it is e2e runs and pytest.
