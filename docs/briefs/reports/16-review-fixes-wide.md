# Report 16: review fixes, town walls, colours and the sign

Branch `worktree-agent-a584732edc19bbc9d`. Base `3bfcbaa`. Work files and screenshots: `/Volumes/geana/NAS-devbox/3d-cities/work/fixes-16/`.

## Findings

| Id | Result |
|---|---|
| M1 courtyard test blind | Fixed. The test now fails on a closed courtyard (mutation `open_courtyard: False` covers TS1, TS2). |
| M2 no tile streaming e2e | Fixed. `viewer/scripts/e2e.mjs` block 11. Passes on fixture-tiled and brasov. |
| M3 T7 fails silently in tiled builds | Reproduced (260 buildings over 3 m, 95.4 %). Fixed by the floor rule (30, 99.5 %). A T7 failure is now a warning with the count, and a test asserts the 98 % share on wide Brașov. |
| M4 bastion buried | Fixed in code (`rise`, E tower). Seen from four sides: no corner buried. |
| M5 Sf. Nicolae towers | Fixed (NI5 to NI7 moved 1.2 m east). |
| L1 pieces of one way in two tiles | Fixed: tile by the anchor (whole outline). Test added. |
| L2 gap between tiles | Fixed: 3 m inner skirt (test added). |
| L3, L4 | Fixed (T1 v 12.62; N tower d 7.28; E tower 20.0 / 23.0). |
| L5 | Report only (re-render of the bastion). Done in the screenshots. |
| L6 | Fixed: placement tests; mirror and 90 degree turn mutations fail them. |
| L7 | Fixed: sha256 check of release files. |
| L8 | Fixed: per-fid face counts, tiled against untiled. |
| L9 forest trunk at 0.2 m | Fixed (y = 0). Test added. |
| L10 EC5 turret | Fixed by my own choice: a 4.0 m square base (assumed; not checked against photo E1 in detail). |
| L11 ring roof | Fixed: outer slope, `ridge_t` 0.4 (assumed). |
| L12 registry written on every build | Fixed: written only on change. `sources.lock.json` stayed unchanged. |
| osm null link, flat roof eave row | Selection by fid already worked at runtime; `linkReference` and a test added. Eave row hidden for flat roofs (488 EUBUCCO-only flat roofs showed it). |

## Statistics, old then new

Brașov (5709 then 5710 buildings; the sign is the new record):
- T7: 95.4 % then 99.5 %. Over 3 m: 260 then 30; max burial 11.91 m then 8.91 m.
- Over 3 m by ring: inner 117 / outer 142 / centre 1, then inner 19 / outer 11.
- By tile, old: 0_0:3, 0_1:3, 0_2:14, 0_3:19, 0_4:19, 1_0:10, 1_1:30, 1_2:31, 1_3:14, 1_4:2, 2_0:25, 2_1:15, 2_2:1, 2_3:11, 2_4:5, 3_0:16, 3_1:11, 3_3:5, 4_2:24, 4_4:2. New: 0_3:1, 0_4:1, 1_1:10, 1_2:3, 1_3:2, 2_0:4, 2_1:1, 2_3:1, 3_0:1, 3_1:1, 3_3:1, 4_2:3, 4_4:1.
- Plinth over 1 m: 1918 then 1919. Over 3 m: 0 then 121. Max 2.00 then 5.00 m.
- Overview gzip 1,161,900 then 1,201,772 (raw 3,960,416 then 4,115,664). Tiles gzip 8,421,843 then 8,671,837 (raw 26,520,840 then 27,344,740). buildings.json gzip 261,134 then 261,692.
- First view gzip 1,880,592 then 1,933,766 (limit 3,145,728). Whole scene gzip 9,583,743 then 9,873,609 (limit 12,582,912).

Sibiu: T7 97.8 % (10 of 452 over 3 m, max 4.67) then 99.8 % (1 over 3 m, exactly 3.0). Plinth over 1 m: 288 then 288; over 3 m: 0 then 7 (max 3.96). Scene raw 3,446,720 then 3,446,716; gzip 1,023,212 then 1,028,612. buildings.json gzip 36,175 then 36,228.

Oradea: T7 93.0 % (11 of 158 over 3 m, max 5.29) then 100 %. Plinth over 1 m: 137 then 137; over 3 m: 0 then 9 (max 4.42). Scene raw 2,257,124 then 2,257,124; gzip 724,559 then 730,602. buildings.json gzip 18,595 then 18,659.

## New features (no spec before)

- Town walls: 19 lines, 3075 m, from OSM `barrier=city_wall`, `historic=citywalls|castle_wall` (non-building ways). No height or width tag exists. Height 7.0 m and thickness 2.0 m are assumed (published: about 12 m high, 4.3 m thick at the base, Tâmpa side); colour `#968C7C`. Numbers are in `town.yaml` under `walls`.
- Roof tones: 7 weighted tones with ±10 % brightness, chosen by `fid` and seed. The overview uses the same function, so a tile and its overview match.
- Ground colour: quieter base (158,162,134), rock tone (150,140,124) from 12 degrees to full at 30 degrees, ±6 % noise.
- Sign: OSM node/11151033893. Letters "BRAȘOV", 468 triangles, highest point 12.3 m, facing the town centre. Letter height 5 m is assumed: the only source is a weak "5-meter letters" claim (7toucans.com); Wikipedia and Commons give no size. The card shows "Model ilustrativ".
- Overview roads are chosen by `highway` class (class carried through `features.py`).

## Proposed contract text (`scene-contract.md`)

- Schema 2 tile: optional layer `walls_city` (flat shaded, no NORMAL, not pickable). Overview: optional node `ovw_<tile>` (same rules, no NORMAL).
- A building belongs to the tile of the representative point of its whole outline, also when clipping cuts it into pieces.
- A tile has a vertical skirt of 3 m on each border that has a neighbour tile (the outer skirt of the scene stays deep).
- A landmark record may carry `osm: "node/<id>"`.
- Overview road choice follows the `highway` class, not only the width.

## Proposed spec text

- `landmarks.md`: section "BRAȘOV sign": letters from boxes and slabs on posts, `brasov_sign` key in the overrides YAML (node, text, facing, letter_h 5.0 assumed, letter_w, gap, stroke, depth, lift, post, colours). Ring roof option `ridge_t`. EC5 option `base` (square side, 4.0 m).
- `terrain.md` and a new "walls" section: wall = ribbon along the OSM line, station every 6 m, top at ground + height, bottom 0.6 m under the lower side, end caps only at true ends, stretches inside building footprints are cut.

## Screenshots (in `/Volumes/geana/NAS-devbox/3d-cities/work/fixes-16/shots/`)

`final/`: `bastion-b45.png`, `bastion-b135.png`, `bastion-b225.png`, `bastion-b315.png`, `sign.png`, `walls-a.png`, `far-low.png`, `far-tampa.png`, `home.png`. `t1/`: before and after pairs (`*-brasov-before-*` is the old release): `bastion-*`, `slope-*-5129-*`, `slope-*-5516-*`, `far-*`, `home-*`.

What I saw:
- Bastion: raised eave at the E corner, ring roof sloped, courtyard open, no wall buried (b135 and b225). b315 looks uphill at the slope and shows no bastion.
- Șchei slopes: the plinths now read as a base under the wall (fids 5129 and 5516, after vs before). The plinth is up to 5 m on the steepest houses.
- Sign: seen from 25 degrees tilt it reads as a row of white block letters on posts. The letters R, A, Ș are hard to read at this resolution (block font).
- Walls: a stone ribbon along the foot of Tâmpa, visible also in the far view. The first colour was too light; it was changed to `#968C7C` after the first screenshot.
- Roofs: more tone variety at home zoom; clay stays the main tone.

## Tests

See the end of this file for the verbatim results.

## Decided

- Wall height and thickness are my own assumptions (above).
- EC5 square base 4.0 m (L10) is my own choice.
- `chooseBuilding` in `viewer/scripts/lib.mjs` now prefers a building with an OSM reference. Without it the Oradea e2e failed three link checks, because the nearest building has `osm: null`.

## Open

- Sign letter size is weak. A photo scale from Commons would settle it.
- The block font makes R, A and Ș ambiguous.
- Sibiu has 1 building at exactly 3.0 m burial and 7 plinths over 3 m; Oradea has 9 plinths over 3 m. The rule allows up to 5 m.
- L10 and L11 were not compared with the reference photos beyond the screenshots.
- No test measures the wall colour or the roof tones against the picture; only a look at screenshots does.

## Test results (verbatim)

- Pipeline, full suite, run alone: `1 failed, 207 passed, 7 skipped in 228.35s (0:03:48)`. The one failure was `tests/test_roofs.py::test_plinth_band_under_the_floor_on_a_slope` (`assert 5.0 == 2.0`): the test still expected the old 2 m plinth cap on 10 m of relief. I changed it to the new rule (5 m cap) and ran only that test again: `1 passed, 49 deselected in 3.10s`. I did not run the full suite a second time.
- Viewer unit: `Test Files  5 passed (5)`, `Tests  37 passed (37)`. `pnpm build` is clean.
- e2e: brasov `ALL PASSED` (35 PASS lines in the last 45), sibiu `ALL PASSED`, fixture `ALL PASSED`, fixture-tiled `ALL PASSED`.
- e2e oradea: the first run gave `3 FAILED` (the OSM link checks; the chosen building has `osm: null`). After the `chooseBuilding` fix: `ALL PASSED` (67 PASS lines). Fixture and fixture-tiled were run again after that fix: `ALL PASSED` both.
