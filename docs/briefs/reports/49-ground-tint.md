# Report 49: ground tint (paved and bare classes) and a cleaner yard green mask

Code: `pipeline/pipeline/aerial_green.py` (`close_yard`, `ground_classes`, `render_tint` with classes, `fit_layers`), `build.py` (`aerial_green_step`). Tests: `test_ground_classes_are_calm_patches_of_paved_and_bare` (new). Picture script: `viewer/scripts/ground49-pics.mjs`. Scratch: `/Volumes/geana/NAS-devbox/3d-cities/work/ground-49/` (`pics/`, `eye/`, `parta/` = releases with part A only, `dbg/` = mask dumps).

## Result in short

- Part A (closing of the yard mask): done, on for every town with `yard_green`. The meadow reads as one surface. Green kept grows 8 to 11 %.
- Part B (paved and bare classes): built, switch `aerial: {ground_tint: true}`, **left off in all five towns**. The pictures are not clearly better (reasons below). The switch works and is tested. The overseer can turn it on per town.

## Part A: yard mask

- Rule: closing with a disc of 1.5 m radius (a gap up to 3 m closes) and a fill of holes up to 60 m2. Green grows only on unmapped ground that is not a pitch zone and not a roof (`free & ~zone & ~roof`), so it cannot grow onto roads, squares, water, OSM green or footprints. The 3 x 3 opening and the 25 m2 minimum stay.
- Choice of the gap size: I tried radius 2, 3, 4 px (1, 1.5, 2 m) with holes 40, 60, 80 m2 on Brașov. Green m2 on the mask (before 1 000 380): 1 043 121, 1 066 246, 1 091 490. Radius 3 closes the mottling in the meadow and keeps the 3 m wide earth path through it bare. Radius 4 started to close the path. This is an eye choice on two crops, not a measured optimum.
- Green kept (m2, after the 25 m2 filter, simplify and budget). Before = brief 48 release; after = part A. Same `trees` and budget code.

| Town | before | after | change |
|---|---|---|---|
| Sibiu | 37 252 | 41 408 | +11.2 % |
| Oradea | 45 456 | 49 536 | +9.0 % |
| Cluj | 280 365 | 303 814 | +8.4 % |
| Timișoara | 278 035 | 302 034 | +8.6 % |
| Brașov | 957 480 | 1 042 696 | +8.9 % |

- The mask before closing (new stat `green_m2_before_closing`): Sibiu 41 764, Oradea 50 379, Cluj 295 408, Timișoara 292 068, Brașov 1 000 380.
- Pictures (`pics/brasov-hill-{main,parta}.png`, montage `m-brasov-hill.png`): before, the meadow beside the wall is mottled with bare gaps; after, it is one green surface and the earth path stays visible. Better. Old-town yard block (`brasov-yards-*`): almost no change (few open lawns there); no green on roofs or roads that I can see. Dark patches under big crowns stay bare (they are shadow, not a gap).
- Bytes: PNG per town A against brief 48: Sibiu 9 527 (9 415), Oradea 10 831 (10 652), Cluj 46 619 (47 513), Timișoara 52 644 (53 088), Brașov 135 388 (140 999). Total gzip of all GLB files changes by -0.1 to +0.1 % against brief 48.

## Part B: ground classes (switch off)

Rules, on unmapped ground only (not road, square, water, footprint, OSM green or forest; not yard green or vegetation; not under a detected crown disc; not in a pitch or water zone; not on a roof-like pixel). Image smoothed with sigma 1 px (as the vegetation index). L = luminance, sat = (max - min) / (L + 10), warm = (R - B) / (L + 10), gex = (G - R) / (L + 10).

- **unknown:** L below 70 (deep shadow), or B - G at least 12 with L below 100 (blue shadow cast). Keeps the terrain colour.
- **paved:** sat below 0.16, gex below 0.07, warm below 0.10.
- **bare:** warm at least 0.10, sat at least 0.12, gex between -0.06 and 0.12, L above 100.
- Smoothing: per class, at least 50 % of the ground pixels in a 4.5 m window agree; then the closing and the hole fill (holes up to 100 m2) as for the yard; 3 x 3 opening; no patch below 20 m2. Outlines are simplified as the yard outlines are and cut with the mapped surfaces and the footprints.
- Palette: texel = class colour / terrain base, so no channel is above the base. Paved (146, 146, 130), bare (156, 148, 118); the terrain base is (158, 162, 134). A test checks this. PNG palette index 2 and 3; the yard green is drawn over them. With the switch off the PNG has the two-colour palette as before.
- Switch needs `yard_green` (and so `roof_colour`). Stats: `manifest.stats.aerial.ground_tint` = `{unclassified_m2, paved_m2_candidates, paved_m2_kept, bare_m2_candidates, bare_m2_kept}`. `unclassified_m2` is the ground that was offered to the classifier.

Numbers with the switch on (final rules; gzip of all GLB files incl. overview; base = brief 48 switch-off build `work/tint-48/base`):

| Town | paved m2 kept | bare m2 kept | PNG bytes (part A, on) | gzip growth part A | growth on | worst file on |
|---|---|---|---|---|---|---|
| Sibiu | 30 040 | 149 | 9 527, 20 963 | +2.7 % | +3.7 % | +3.7 % |
| Oradea | 28 652 | 3 389 | 10 831, 23 017 | +4.1 % | +5.6 % | +5.6 % |
| Cluj | 56 589 | 7 423 | 46 619, 74 659 | +2.9 % | +3.5 % | +6.0 % |
| Timișoara | 50 792 | 22 132 | 52 644, 79 505 | +3.3 % | +3.9 % | +6.3 % |
| Brașov | 132 963 | 4 902 | 135 388, 194 247 | +3.3 % | +3.8 % | +6.2 % |

Budget holds (worst file at most 6.3 %, limit 10 %). The ground classes take 0.5 to 1.5 points of release size. In Brașov the classes took budget from the yard green (kept 1 042 696 to 1 036 483 m2). Growth here counts the overview file, so the percentages are lower than the table of report 48 (which does not match exactly: I did not repeat its sum).

### Why it stays off

- Eye check (one reader, one pass, 40 random patches per class in Cluj and Timișoara, outline on the photo, `eye/<town>-<class>-{1,2}.png`). Patches are connected components of the class in the tile PNGs. Right = the class is plausible on the photo; unclear = too small or ambiguous to say.

| Town and class | right | wrong | unclear |
|---|---|---|---|
| Cluj paved | 23 | 5 | 12 |
| Cluj bare | 22 | 4 | 14 |
| Timișoara paved | 16 | 9 | 15 |
| Timișoara bare | 25 | 4 | 11 |

- Wrong cases: **flat or pale roofs of buildings that OSM does not map are classed as paved** (Timișoara 8 of 9 wrong; Cluj 4 of 5), and asphalt strips on roads are sometimes classed as bare. The roof test of brief 46 only catches roofs that look like vegetation. A better roof test (or the footprint report 4.6) is the fix; I did not build it.
- Right cases: car parks, yards, paved terraces, sand lots, gravel, earth paths. These look correct on the photo.
- Pictures (`pics/<spot>-{main,parta,ground}.png`; `ground` = switch on; montages `m-<spot>.png` with the photo crop on the left; I read all eight spots):
  - Timișoara parking lot (`timisoara-a`): the lot gets grey patches. More true than flat beige, but the patches are blotchy where cars stand and the edges are stair-steps of 1 m texels. Not clearly better.
  - Timișoara sand lot (`timisoara-bare`): brown mottling that matches the lot. Better in content, noisy in form.
  - Cluj car park and yard (`cluj-paved-a`): grey stains on the unmapped parking; blocky. Mixed.
  - Brașov yards, Brașov meadow, Sibiu hall: change is almost invisible (soft grey on the Sibiu car park). Harmless, no gain.
  - Wrong grey stains on unmapped roofs are visible near buildings in Timișoara.
- Judgement: the tint is a small gain on car parks and sand lots, and a small loss near unmapped roofs. The brief says a noisy tint is worse than none, so I leave it off. The class colours are subtle on purpose (muted, multiplier rule), so the gain is small even when right.
- Calmer variants tried and kept: window 4.5 m with 50 % agreement, closing, hole fill 100 m2 (first version: 3.5 m window, 60 %, no closing: car parks with cars came out as scattered stains).

## Byte checks

- Switch off, new code against builds of the part A code (commit dd44c95): Sibiu, Oradea, Cluj, Timișoara, Brașov: every file identical, manifest identical except `built`. (Part A itself changes the yard green, so there is no identity against brief 48 builds; that is by design.)
- Switch on, two builds: Sibiu and Cluj (final code): every file identical, manifest identical except `built`. Not run for the other towns.

## Tests and checks

- Full `uv run pytest -q`, alone, after the last code change (commit 6bbaced to 625d42e; the later commit is a town.yaml revert): 520 passed, 30 skipped, **1 failed**: `test_tiled.py::test_wide_brasov_is_tiled_stable_and_within_the_forest_budget`. Run alone afterwards it passes (343 s). I did not save the failure message, so the cause is unknown; the machine was loaded. Please rerun it.
- `pnpm test`: 55 passed. `pnpm build`: ok. `PROD=1 pnpm e2e` on brasov, cluj, sibiu: ALL PASSED (includes `first view: at most 3 MB`). `node scripts/first-view.mjs` (PROD, 1280 x 800 / 390 x 844): Brașov 2.71 / 2.15 MB, Cluj 2.66 / 0.87, Sibiu 1.41 / 1.41. These are builds with the switch off (the committed state).

## Proposed contract text (v2.17)

```
## v2.17: ground classes in the tint texture (from brief 49)

- The tint palette PNG of the terrain can have two more colours: index 2 `paved` and index 3 `bare`. A release without them (two-colour palette) stays valid. The texel rule is unchanged: texel = class colour / terrain base colour in linear light, so the viewer multiplies the vertex colour by the texture. No class colour is brighter than the base colour in any channel.
- Colours (sRGB, before the ratio): paved (146, 146, 130), bare (156, 148, 118). Index 1 (yard green) is drawn over them.
- Switch `aerial.ground_tint` (default off; needs `aerial.yard_green`). `manifest.stats.aerial.ground_tint`: `unclassified_m2`, `paved_m2_candidates`, `paved_m2_kept`, `bare_m2_candidates`, `bare_m2_kept`. `stats.aerial.trees_green.green_m2_before_closing`: yard mask area before the closing of brief 49.
- Yard green: the mask is closed (disc 1.5 m) and holes up to 60 m2 fill, on unmapped ground only.
- Budget: unchanged (a tile grows by at most 10 % gzip; the classes share the PNG cost with the yard patches).
```

## Backlog and log lines (proposed)

- `[x] Yard mask: close small gaps (brief 49 part A)`; `[x] Ground tint classes built, off (brief 49 part B)`.
- `[ ] Ground tint: unmapped roofs are classed as paved (Timișoara 8 of 9 wrong patches). Needs a roof test or the footprint report 4.6 first; then decide the switch.`
- `[ ] test_wide_brasov... failed once in a full run under load; passes alone (343 s). Find the cause.`
- Log, 2026-12-17, brief 49: closing of the yard mask (disc 1.5 m, holes 60 m2): green kept +8.4 to +11.2 % in five towns, meadow reads as one surface. Ground classes paved and bare built; eye check 22 to 25 of 40 right for three of four town-class pairs, Timișoara paved 16 of 40 (unmapped roofs); pictures not clearly better; switch left off; switch-off builds identical to the part A code.

## What I did not measure or check

- Viewer frame time and GPU memory for the 4-colour texture (the size of the PNG does not change on the GPU: 500 x 500 per tile).
- Oradea and Sighișoara pictures; the overview; steep yards; the tile seam with a class patch crossing it.
- Eye check: one reader, one pass; classes judged by plausibility on the 0.5 m photo, not against ground truth. Patches below about 40 m2 were mostly "unclear". Brașov and Sibiu were not eye-checked.
- Thresholds were tuned by eye on Brașov, Sibiu, Cluj and Timișoara crops; no held-out town. Hot or very bright summer photo only.
- The "photo crop of the same place" in the montages is a 120 m square centred on the camera target; the viewer view is rotated 30 degrees and wider, so the match is approximate.
- Growth percentages include the overview file; the brief 48 figures may use another sum.
- The cause of the one pytest failure.

## Choices and why

- Texture classes through the vector patch path (not a direct raster): the budget ranking of brief 48 works unchanged. Cost: 1 m stair-steps on the edges and outlines simplified by 1 to 3 m.
- Closing radius 3 px and hole 60 m2 for yard, hole 100 m2 for the classes: eye choice, see above.
- `AERIAL_DEBUG_DIR` also dumps the masks and the photo crop as `<town>-masks.npz`, for tuning. Off unless the variable is set.
