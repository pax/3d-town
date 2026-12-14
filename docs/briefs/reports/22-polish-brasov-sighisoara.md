# Report 22: polish of Brașov and Sighișoara

Branch `worktree-agent-ae4a4355494fe6b5d`. Work files: `/Volumes/geana/NAS-devbox/3d-cities/work/polish-22/`. Shots: `.../polish-22/shots/`.

## Done

1. **Brașov walls.** Per-way values in `towns/brasov/town.yaml` (`walls.ways`). Default 9.0 m high, 3.5 m thick (was 7.0 and 2.0). The two thin OSM rings get 2.5 m. Cetățuia and three `castle_wall` ways keep 7.0 m by 2.0 m (assumed, no evidence). A thin closed ring (mean width at most 4 m) is now drawn as one wall along its middle (`walls.centreline`). Before, it drew two overlapping ribbons. Wall length fell from 3075 m to 2205 m.
2. **Weak-fit scans.** Poarta Șchei corrected (see Measured). Turnul Alb and Petru și Pavel unchanged.
3. **Parish house tower** (`casa_parohiala`, way/314375353): 182 triangles, budget 200.
4. **Sighișoara towers:** six of eight changed (values below). Măcelarilor and Tăbăcarilor unchanged.
5. **Scara acoperită:** three closed parts (low board walls, gabled roof, 12 posts), 288 triangles (budget 300). Test checks every part is watertight and outward.
6. **Sign:** letter proportions changed. Height stays 5.0 m.
7. Rebuilt both towns, looked at all shots.

## Measured

| Item | Old | New | Evidence |
|---|---|---|---|
| Wall height (default) | 7.0 m | 9.0 m | Bastion scan (scale 1.082, range 1.05-1.15): S stub 9.0 m flat top, W stub 7.7 m eave and 9.6 m top. About ±0.6 m. Published 12 m is not seen in the scan stubs. |
| Wall thickness | 2.0 m | 3.5 m | Stubs 2.4 m and 4.2 m (mean 3.3, rounded). Thin rings 2.5 m (OSM width 2.1-2.3 m and the 2.4 m stub agree). |
| Poarta Șchei deck | SC1 9.4, SC2 9.4-10.4 | SC1 10.0, SC2 10.0-11.5 | Heightmap: flat deck 11.4 units = 11.9 ±0.4 m (s 1.04 ±0.03 from two OSM lengths), rim 10.2 m. Difference 1.5 m is more than 0.4 m. SC3 bar stays at 12.0. |
| Turnul Alb | 17.0 m | unchanged | Scan top 20.7 ±0.7 m above the scan foot. The 30 m DEM ground reference is about ±3 m, so the difference is not resolvable. Front wall agrees (15.9 against 16.0). Inconclusive. |
| Petru și Pavel | 39.8 m | unchanged | Scan top 36.2 against 39.8: -3.6 m inside the ±4.1 m fit range (scale 0.635-0.795). Heightmap `hm-pp.png` shows the nave, tower and apse in plan as modelled. |
| Sign letters | w 0.78, gap 0.35, stroke 0.17 | w 0.61, gap 0.10, stroke 0.21 | Commons "Braşov lettering.jpg" (CC BY-SA 4.0): 6 letters 68 by 112 px, gaps 10-14 px. Height: "Letter B at Mount Tampa.jpg" (CC BY-SA 4.0) gives 5.8 ±1.4 m. Not clearly different from 5 m, so kept. |

Sighișoara towers (photo ratios, about ±15 %; Commons licences in `towns/sighisoara/overrides/landmarks.yaml`):

| Tower | Change |
|---|---|
| Croitorilor | eave 9 to 11 m, colours; height 13 m stays |
| Cositorarilor | square body with corbels and pyramid roof to 25 m (published 25 m) instead of the octagonal top |
| Cizmarilor | height 13.5 to 15.5 m, turrets 8-10 m, apex 13.0 m |
| Fierarilor | eave 10 to 7.5 m, ridge 14 m stays |
| Cojocarilor | height 15.5 to 17.0 m |
| Frânghierilor | height 10.5 to 14.0 m, eave 7.0 to 8.5 m |

Parish house tower values: facade 14.5 m, tower octagon r 2.2 m to 21.0 m, dome to 24.0 m, cross to 26.0 m. All from two Commons photos (CC BY-SA 3.0, CC BY 3.0) at about ±15 %. The spire collapse in 1940 and the rebuild in 1973 are published (en Wikipedia).

## Hash proof

Sibiu and Oradea were rebuilt after all changes. `find . -type f ! -name manifest.json | xargs shasum -a 256` matches the baseline from commit 92e6064 (`diff` empty, 2 files each). Manifests differ only in `built`.

## Budgets

| Town | First view gzip | Limit |
|---|---|---|
| Brașov | 1.93 MB (overview 1.21, centre tile 0.47, buildings 0.25) | 3 MB |
| Sighișoara | 1.39 MB | 3 MB |

Brașov landmark triangles: 5942 (Casa Sfatului 896, Biserica Neagră 1108, Turnul Alb 200, Turnul Negru 30, Poarta Ecaterinei 514, Bastion 450, Sf. Nicolae 990, Șchei 348, Petru și Pavel 364, Adormirea 280, parish house 182, sign 580). Limit 6500.

## Tests

Last full pipeline run, alone, after the final test edit: `354 passed, 30 skipped in 173.45s`. The first full run failed once: `test_wide_brasov_is_tiled_stable_and_within_the_forest_budget` lacked the new landmark name. I fixed the test and ran the full suite again. Viewer unit tests: 37 passed. `pnpm build` passed. E2E: brasov ALL PASSED, sighisoara ALL PASSED.

## Shots

Sighișoara towers, four bearings each: `shots/sig/sheet-<croit|cosit|cizm|fier|macel|cojoc|tab|frang>.png`. Stairs: `shots/stairs/`. Sign: `shots/sign/`. Parish house: `shots/ph-*.png`. Bastion and walls: `shots/bast-*.png`.

What I saw: the thin-ring wall meets the bastion east tower with no gap. Negru and Alb have no wall next to them (the nearest OSM wall is 35 m and 79 m away), so there is nothing to join. The eight towers read as distinct. The stairs read as a dark low gallery on a slope.

## Hard

- Tower shot loops through `shot-at.mjs` took too long (one page load per shot). I wrote `polish-22/fastshots.mjs`, which re-aims by hash in one page load.
- The scan has no scale. Every scan value above carries the fit range.

## Decided

- Wall default 9.0 m, not the published 12 m: the scan stubs are the only measurement, and a stub may be a ruin. Open question for the owner.
- Șchei: corrected the deck, kept the narrow SC3 bar.
- Turnul Alb and Petru și Pavel left as they are.
- Sign height kept at 5.0 m.
- Stairs use every second profile station (`step: 2`) to stay within 300 triangles.

## Spec and contract text to change

- `docs/specs/landmarks.md`: add `casa_parohiala` (parts body, roof, cornice, tower, tower.belfry, dome stack, dome.cone, cross.post, cross.bar; parameters as in `towns/brasov/overrides/landmarks.yaml`). Change the Șchei heights (SC1 10.0, SC2 10.0-11.5) and the sign proportions.
- `docs/specs/landmarks-sighisoara.md`: `scara_acoperita` is three closed parts (`SA1` board walls with `foot`, `wall_h`, `half_width`, `thickness`; `SA2` gable with `eave`, `ridge`, `soffit`, `half_width`; `SA3` posts with `size`, `top`), `step` parameter, 288 triangles. `wall_tower` may combine `corbel` and `roof: pyramid` (Cositorarilor). Update the eight tower values.
- Walls spec / `town.yaml` schema: `walls.ways` per-way `height_m` and `thickness_m`; thin-ring centreline rule (mean width 2A/P at most 4 m).
- Scene contract: no change.

## Assumed

Cetățuia and castle_wall heights (7.0 by 2.0 m); parish house roof (flat grey area behind the facade); Tăbăcarilor mono roof; Măcelarilor unchanged.

## Open

- Parish house tower is partly hidden by the Casa Sfatului tower from the square.
- Cositorarilor corbel is hard to see at tower scale.
- Stairs shots framed off-centre; the gallery detail is visible only at close zoom.
- Graft wall scan not downloaded; no Turnul Alb or Negru wall stubs exist.
