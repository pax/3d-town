# Report 44 — Roof shape from the aerial colour

Sonnet, 2026-12-17. Brief: `docs/briefs/44-roof-shape-from-colour.md`. Code: `pipeline/pipeline/roofs.py` (rule), `scene.py` and `export.py` (one field). `build.py` is not changed.

## What the rule does

A building that row 5 (levels at least 5, or area over 1,500 m2) or row 5a (tall block) makes flat gets the pitched roof of row 6 or 7 instead, when:

- `b.aerial.method == "trusted"` (not neighbour, not palette), and
- `b.aerial.family` is `red` or `brown` (`roofs.TILE_FAMILIES`), and
- the building has no `roof:shape` tag and its `building` value is not one of the flat types (garage, garages, carport, roof, industrial, warehouse, service).

The height fit of section 5.3 still applies. Heights do not change. Of the 147 changed roofs, 82 are `skeleton_cut` (flat top) and 65 are `skeleton`.

Row 5a is skipped for a trusted tile roof even when the town exempts the building (`old_core_radius_m`, `keep_pitched`, default height): those buildings are already pitched, so the rule has nothing to change. Only buildings that were flat count as changed.

The aerial stage already runs before the roof stage in `scene.py` and `tiled.py` (it needs only the footprints and `height_m`). No colour step moved and the image is sampled once. A town without `aerial.roof_colour` has no `b.aerial`, so the classification does not change.

The reason field: `buildings.json` had no roof reason field (`RoofResult.reason` was never exported). I added the optional record field `roof_reason: "aerial_tile"`, written only for a building that the rule changed. The row (`area`, `levels`, `tall_block`) is in `roofs.LAST_NOTES` (rule `aerial_tile`), not in the file. The contract needs one line (below).

## 1. Count (buildings that change from flat to pitched)

| Town | area | levels | tall block | total | trusted red | trusted brown |
|---|---|---|---|---|---|---|
| Brasov | 11 | 13 | 2 | 26 | 8 | 18 |
| Cluj | 21 | 4 | 66 | 91 | 59 | 32 |
| Oradea | 11 | 0 | 0 | 11 | 9 | 2 |
| Sibiu | 0 | 0 | 0 | 0 | 0 | 0 |
| Timisoara | 8 | 3 | 8 | 19 | 13 | 6 |
| Total | 51 | 20 | 76 | 147 | 89 | 58 |

"area" means row 5 by area only; "levels" means row 5 by levels (this row wins when both apply); "tall block" means row 5a. Sibiu changes nothing: its trusted tile roofs are not flat by these rows.

Brasov rows 5a: fid 3 Cercul Militar and fid 24 Facultatea de Psihologie. They are the two "known cost" examples of `docs/specs/roofs.md` section 10. Both now have a pitched roof.

Lists (id, name, area, levels): see the end of this file.

## 2. Comparison with the photo (my eye)

Method: for up to 12 changed buildings per town (evenly spaced in the list sorted by row), one picture with the pinned photo (`sources/mapn-rgbs42s70/<town>/`, 60 m around the building, cyan ring = a point inside the building, photo shifted by the stage's own fit), the scene before (baseline of `main`) and the scene after (oblique, bearing 30). I read every picture. The judgement is mine, not a measurement. "Right": the photo shows a pitched roof. "Unclear": shadow, trees or a mixed roof hides the shape. "Wrong": the photo shows a flat roof.

| Town | pictured | right | unclear | wrong |
|---|---|---|---|---|
| Brasov | 12 of 26 | 12 | 0 | 0 |
| Cluj | 12 of 91 | 11 | 1 | 0 |
| Oradea | 11 of 11 | 9 | 2 | 0 |
| Timisoara | 12 of 19 | 10 | 2 | 0 |
| Sibiu | 0 | - | - | - |

No town has more than one wrong in five, so the loose rule ships. Unclear cases: Oradea fid 450 and 458 (dark, brown, shaded); Timisoara fid 339 (grey-yellow surface in the photo, small tile area) and fid 1234 (shade); Cluj fid 1769 (a dark slate-like centre inside a tile-coloured rim; the roof is pitched either way). Cluj fid 623 has a grey centre roof next to tile roofs: the shape is right, the colour sample is red.

Pictures (scratch, may be cleared):

- `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/brasov/` (`sheet1.png` to `sheet4.png`, `<fid>.png`)
- `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/cluj/`
- `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/oradea/`
- `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/timisoara/`

Weak points I saw (not wrong shapes):

- Small "levels" houses in Brasov (5 levels, 300 to 450 m2, 15 m): the pitched roof is right. The levels tag (5 or more) was probably wrong or a block tag on a house.
- Where the colour is trusted but the roof is partly flat inside a complex (courtyard annexes), the whole building gets one pitched roof. This is the usual cost of one roof per outline.
- The sampled colour of a mixed roof (Cluj fid 623, 1769) is a median; the shape rule only needs the family.

## 3. Byte checks

- Two builds: Cluj and Brasov built twice from the same inputs; every file is identical (manifest compared without the `built` line).
- Sibiu: identical to the baseline of `main` (0 changed buildings).
- Sighisoara, Constanta, Iasi, Ploiesti (no aerial stage): identical to the baseline of `main` (all files, manifest without `built`).
- Oradea, Timisoara, Cluj, Brasov: `buildings.json` differs only in the changed records (new `roof_reason`, `roof_shape`, `roof_pitch_deg`, `eave_m`); no other record differs; `height_m` of the changed records is unchanged.

## 4. Tests

- `uv run pytest -q`: 504 passed, 30 skipped (about 6 min under load). Ten new tests in `pipeline/tests/test_roofs.py` (three rows, four colour cases that do not count, two flat types and a flat tag).
- `pnpm e2e` (TOWN=sibiu, cluj, brasov; `node_modules` of the main checkout linked, link removed after): all three exit 0, ALL PASSED (87, 91 and 91 checks).

## 5. Proposed spec text

For `docs/specs/roofs.md`, after the row 5a limits in section 10:

> **Tile colour hint (brief 44).** A building that row 5 (`building:levels` at least 5, or area over 1,500 m2) or row 5a makes flat gets the pitched roof of row 6 or 7 when the aerial stage gave it a trusted roof colour (`roof_source.method` `roof_colour/1:trusted`) of the family `red` or `brown`, it has no `roof:shape` tag, and its `building` value is not a flat type of row 5 (garage, garages, carport, roof, industrial, warehouse, service). A neighbour colour or a palette colour does not count. The height fit of section 5.3 applies; the wall keeps the old total height. `buildings.json` has `roof_reason: "aerial_tile"` for such a building. A town without the aerial stage is not affected. Measured (eye check against the photo, 47 of 147 changed buildings): 42 right, 5 unclear, 0 wrong. The aerial family is a colour reading, not a shape reading: a flat bitumen or painted roof that reads red or brown is still drawn pitched.

For `docs/specs/scene-contract.md` (v2.11): "`buildings.json` record, optional: `roof_reason` = `aerial_tile` when the roof stage kept a pitched roof for a building that row 5 or 5a would make flat because of its trusted tile roof colour (roofs.md section 10)."

Section 10 "Known cost" can drop the Brasov examples Cercul Militar and Facultatea de Psihologie where the aerial stage is on.

Backlog line: `[x] Brief 44: a trusted red or brown aerial roof colour is not flat by area, levels or tall block (147 buildings in five towns; eye check 0 wrong of 47).`

Log entry (Done / Hard / Decided): Done: rule in `roofs._classify` and `_one`, field `roof_reason`, ten tests, five towns built. Hard: a first run script without an `if __name__ == "__main__":` guard made the spawned solver worker re-run the build; it ran for 12 minutes before I stopped it (the roofs docstring warns about this). Decided: the hint applies to rows 5 (levels, area) and 5a only, not to flat types or tags; colour is the only evidence, so a wrong colour reading gives a pitched roof on a flat one (eye check found none in 47 samples).

## 6. Choices and why

- `roof_reason` is a new optional record field. The brief says "existing roof reason field", but none is exported. Alternative: a new `roof_shape` value. Rejected: the viewer and the stats group by `roof_shape`, and the shape is still `skeleton` or `skeleton_cut`.
- Only the aerial result `trusted` counts (the brief rule). Neighbour colours would add roofs without own evidence.
- The tall-block exemption (core radius, `keep_pitched`, default height) is untouched: it only matters when the rule would not change a roof.
- Heights are not recomputed. `heights.is_flat` still sees these buildings as flat when it picks the height method; the eave conversion for a pitched roof uses the old total height. The fit gives `skeleton_cut` for 82 of 147 (a flat top on a large roof), as the brief expects.

## 7. Not done or not verified

- Only 47 of 147 buildings were compared with the photo; the rest follow the same rule. Cluj has 91 changed buildings and 12 pictures: its tall-block share (66) is the least checked group.
- The viewer was not changed. It ignores `roof_reason`; the card does not show it.
- No push, no upload.

## Lists of changed buildings

### oradea (11)

Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/oradea/sheetN.png` (three buildings each: photo, before, after) and one `<fid>.png` per building. Full list: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/oradea/changed.json`.

| fid | OSM id | name | row | area m2 | levels | h m | family | roof now |
|---|---|---|---|---|---|---|---|---|
| 17 | way/421787874 | - | area | 2645 | - | 33.5 | red | skeleton_cut |
| 74 | way/423122958 | - | area | 1761 | - | 22.9 | red | skeleton_cut |
| 79 | way/423122964 | - | area | 11953 | - | 37.8 | red | skeleton_cut |
| 114 | way/1374968255 | Liceul Greco-Catolic Iuliu Maniu | area | 3311 | - | 25.0 | red | skeleton_cut |
| 450 | way/1534824827 | - | area | 2095 | - | 19.0 | brown | skeleton_cut |
| 458 | relation/6481078 | Primăria Oradea | area | 3433 | - | 38.4 | brown | skeleton |
| 462 | relation/6481082 | - | area | 1608 | - | 36.1 | red | skeleton_cut |
| 463 | relation/6481083 | - | area | 3030 | - | 38.3 | red | skeleton_cut |
| 471 | relation/19826329 | Palatul Vulturul Negru | area | 5881 | - | 37.8 | red | skeleton_cut |
| 472 | relation/21013733 | Compania de Apă Oradea SA | area | 1835 | - | 36.2 | red | skeleton |
| 486 | relation/21059343 | - | area | 2178 | - | 19.0 | red | skeleton_cut |

### timisoara (19)

Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/timisoara/sheetN.png` (three buildings each: photo, before, after) and one `<fid>.png` per building. Full list: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/timisoara/changed.json`.

| fid | OSM id | name | row | area m2 | levels | h m | family | roof now |
|---|---|---|---|---|---|---|---|---|
| 82 | way/109543222 | Căminul 1-2 | area | 1616 | - | 20.5 | red | skeleton_cut |
| 91 | way/109543242 | - | area | 2367 | - | 19.2 | red | skeleton_cut |
| 242 | way/192361665 | Fostul Liceul de Arte Plastice | area | 2109 | - | 20.2 | red | skeleton |
| 452 | way/195276808 | - | area | 2385 | - | 19.6 | red | skeleton |
| 544 | way/195574946 | Oficiul Poștal nr. 1 | area | 1602 | - | 18.7 | brown | skeleton_cut |
| 1157 | relation/2544863 | Facultatea de Muzică | area | 1694 | - | 20.5 | red | skeleton_cut |
| 1221 | relation/2607422 | - | area | 1723 | - | 22.2 | brown | skeleton_cut |
| 1234 | relation/2631205 | Palatul Poștelor | area | 1593 | - | 20.6 | brown | skeleton_cut |
| 34 | way/100394853 | - | levels | 350 | 6 | 18.0 | red | skeleton |
| 64 | way/106796153 | - | levels | 278 | 10 | 40.0 | brown | skeleton |
| 570 | way/195605948 | Grădinița cu program prelungit nr. 19 | levels | 323 | 5 | 15.0 | brown | skeleton |
| 200 | way/187362585 | - | tall_block | 989 | - | 18.2 | red | skeleton |
| 287 | way/193290801 | - | tall_block | 868 | - | 18.4 | red | skeleton_cut |
| 308 | way/194447764 | Palatul Szever Pápáfy | tall_block | 915 | - | 19.7 | brown | skeleton_cut |
| 788 | way/218907844 | - | tall_block | 1272 | - | 19.7 | red | skeleton_cut |
| 1180 | relation/2561068 | - | tall_block | 832 | - | 21.7 | red | skeleton_cut |
| 1193 | relation/2602619 | - | tall_block | 593 | - | 19.0 | red | skeleton |
| 1212 | relation/2607378 | - | tall_block | 683 | - | 18.0 | red | skeleton_cut |
| 1238 | relation/21745444 | - | tall_block | 1049 | - | 19.6 | red | skeleton_cut |

### cluj (91)

Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/cluj/sheetN.png` (three buildings each: photo, before, after) and one `<fid>.png` per building. Full list: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/cluj/changed.json`.

| fid | OSM id | name | row | area m2 | levels | h m | family | roof now |
|---|---|---|---|---|---|---|---|---|
| 35 | way/108493882 | UBB Facultatea de Drept | area | 1575 | - | 23.1 | red | skeleton_cut |
| 48 | way/194350315 | - | area | 3528 | - | 29.9 | red | skeleton_cut |
| 226 | way/202369149 | Consulatul General al Ungariei la Cluj-Napoca | area | 1505 | - | 11.7 | red | skeleton_cut |
| 407 | way/242460401 | - | area | 3044 | - | 27.6 | red | skeleton_cut |
| 409 | way/243261477 | - | area | 2926 | - | 28.9 | brown | skeleton_cut |
| 416 | way/243261487 | UBB Teatru și Televiziune | area | 1553 | - | 25.6 | red | skeleton_cut |
| 417 | way/243261489 | - | area | 1917 | - | 27.5 | brown | skeleton_cut |
| 495 | way/258769798 | - | area | 3314 | - | 26.9 | brown | skeleton_cut |
| 571 | way/275080545 | Colegiul Universitar Reformat Apafi Mihály | area | 1573 | - | 24.7 | red | skeleton_cut |
| 576 | way/275080551 | - | area | 3009 | - | 29.4 | red | skeleton_cut |
| 951 | way/276162729 | - | area | 1607 | - | 27.3 | red | skeleton |
| 1071 | way/276472333 | - | area | 1672 | - | 26.5 | red | skeleton_cut |
| 1270 | way/276704872 | - | area | 1834 | 2 | 6.0 | red | skeleton_cut |
| 1695 | way/1338939218 | Casa Parohială Romano-Catolică | area | 1597 | 2 | 6.0 | red | skeleton_cut |
| 1763 | relation/3672603 | Palatul Poștei | area | 1564 | - | 24.4 | brown | skeleton |
| 1764 | relation/3672604 | Palatul Blau Ullmann | area | 1731 | - | 27.0 | brown | skeleton |
| 1769 | relation/3680165 | Centrul Cultural German din Cluj | area | 2577 | 2 | 6.0 | red | skeleton_cut |
| 1770 | relation/3765284 | Primăria Municipiului Cluj-Napoca | area | 2112 | - | 27.9 | brown | skeleton |
| 1779 | relation/9392910 | - | area | 2990 | - | 26.8 | red | skeleton_cut |
| 1783 | relation/15353072 | - | area | 2996 | - | 26.2 | brown | skeleton |
| 1790 | relation/15427149 | Palatul Bánffy | area | 2384 | - | 28.6 | red | skeleton |
| 335 | way/207476635 | - | levels | 2293 | 6 | 18.0 | red | skeleton_cut |
| 352 | way/207479939 | - | levels | 325 | 5 | 15.0 | red | skeleton |
| 1749 | relation/2717239 | Palatul Sebestyén | levels | 1074 | 5 | 15.0 | red | skeleton |
| 1785 | relation/15410723 | Palatul Sebestyén | levels | 1204 | 5 | 15.0 | brown | skeleton |
| 114 | way/202294658 | - | tall_block | 1138 | - | 25.8 | red | skeleton |
| 136 | way/202294702 | - | tall_block | 441 | - | 18.6 | red | skeleton_cut |
| 137 | way/202294703 | - | tall_block | 517 | - | 19.9 | red | skeleton |
| 177 | way/202367433 | - | tall_block | 642 | - | 18.5 | red | skeleton_cut |
| 276 | way/202393334 | - | tall_block | 552 | - | 19.3 | brown | skeleton |
| 296 | way/202393373 | Banca Națională a României | tall_block | 782 | - | 18.6 | red | skeleton_cut |
| 298 | way/202393378 | - | tall_block | 452 | - | 18.9 | red | skeleton |
| 299 | way/202393379 | - | tall_block | 620 | - | 20.3 | brown | skeleton_cut |
| 302 | way/202394679 | - | tall_block | 721 | - | 22.5 | red | skeleton |
| 303 | way/202394681 | - | tall_block | 431 | - | 19.8 | red | skeleton_cut |
| 309 | way/202394694 | Universitatea Babeș-Bolyai | tall_block | 1114 | - | 24.7 | red | skeleton_cut |
| 317 | way/202394715 | - | tall_block | 537 | - | 21.1 | brown | skeleton_cut |
| 340 | way/207477605 | - | tall_block | 1007 | - | 21.6 | red | skeleton |
| 365 | way/207484274 | - | tall_block | 495 | - | 18.1 | red | skeleton |
| 374 | way/217979489 | - | tall_block | 539 | - | 18.0 | brown | skeleton_cut |
| 419 | way/244010712 | - | tall_block | 701 | - | 23.7 | brown | skeleton_cut |
| 420 | way/244010713 | - | tall_block | 460 | - | 19.8 | red | skeleton_cut |
| 422 | way/244010715 | - | tall_block | 636 | - | 20.1 | red | skeleton_cut |
| 423 | way/244010716 | - | tall_block | 1020 | - | 24.9 | brown | skeleton_cut |
| 430 | way/244012650 | - | tall_block | 518 | - | 20.9 | red | skeleton |
| 473 | way/247586358 | - | tall_block | 880 | - | 20.0 | brown | skeleton |
| 474 | way/247586359 | - | tall_block | 1249 | - | 23.6 | red | skeleton |
| 475 | way/247586360 | - | tall_block | 1157 | - | 21.6 | brown | skeleton_cut |
| 510 | way/275054501 | - | tall_block | 682 | - | 18.0 | red | skeleton_cut |
| 529 | way/275059061 | - | tall_block | 464 | - | 18.4 | red | skeleton |
| 532 | way/275059068 | - | tall_block | 477 | - | 19.1 | red | skeleton_cut |
| 538 | way/275062913 | - | tall_block | 447 | - | 18.2 | brown | skeleton_cut |
| 582 | way/275140953 | - | tall_block | 526 | - | 19.3 | red | skeleton_cut |
| 612 | way/275140986 | - | tall_block | 1076 | - | 24.2 | brown | skeleton_cut |
| 618 | way/275140995 | Eparhia Reformată din Ardeal | tall_block | 970 | - | 24.6 | red | skeleton_cut |
| 621 | way/275140998 | - | tall_block | 1139 | - | 25.5 | brown | skeleton |
| 622 | way/275140999 | - | tall_block | 410 | - | 18.4 | brown | skeleton |
| 623 | way/275141000 | - | tall_block | 864 | - | 23.5 | red | skeleton_cut |
| 624 | way/275141001 | - | tall_block | 468 | - | 19.2 | brown | skeleton_cut |
| 625 | way/275141002 | - | tall_block | 546 | - | 19.3 | red | skeleton |
| 626 | way/275141003 | - | tall_block | 1122 | - | 23.5 | brown | skeleton |
| 628 | way/275141005 | - | tall_block | 1469 | - | 25.2 | red | skeleton_cut |
| 686 | way/275141071 | - | tall_block | 493 | - | 20.0 | red | skeleton |
| 715 | way/275141104 | - | tall_block | 664 | - | 18.6 | red | skeleton_cut |
| 726 | way/275141115 | - | tall_block | 566 | - | 18.1 | brown | skeleton_cut |
| 761 | way/275145888 | - | tall_block | 573 | - | 19.7 | red | skeleton_cut |
| 762 | way/275145890 | - | tall_block | 938 | - | 18.7 | brown | skeleton |
| 787 | way/275147010 | - | tall_block | 728 | - | 20.2 | red | skeleton |
| 792 | way/275147017 | - | tall_block | 822 | - | 19.1 | red | skeleton_cut |
| 825 | way/275161890 | - | tall_block | 1240 | - | 23.1 | red | skeleton |
| 847 | way/275176393 | - | tall_block | 863 | - | 21.2 | red | skeleton |
| 859 | way/275176405 | - | tall_block | 864 | - | 20.9 | red | skeleton |
| 912 | way/275179713 | - | tall_block | 676 | - | 18.9 | red | skeleton |
| 938 | way/276162648 | - | tall_block | 874 | - | 24.2 | brown | skeleton |
| 959 | way/276163283 | - | tall_block | 1023 | - | 21.6 | red | skeleton |
| 969 | way/276163306 | - | tall_block | 1167 | - | 22.0 | brown | skeleton |
| 1062 | way/276472304 | - | tall_block | 745 | - | 19.5 | brown | skeleton |
| 1063 | way/276472305 | - | tall_block | 783 | - | 20.0 | red | skeleton |
| 1066 | way/276472315 | - | tall_block | 658 | - | 18.6 | red | skeleton |
| 1068 | way/276472319 | - | tall_block | 868 | - | 21.7 | red | skeleton |
| 1211 | way/276703646 | - | tall_block | 749 | - | 20.4 | brown | skeleton |
| 1213 | way/276703669 | - | tall_block | 864 | - | 20.1 | red | skeleton |
| 1440 | way/310403858 | - | tall_block | 861 | - | 20.0 | red | skeleton_cut |
| 1442 | way/314755264 | Eparhia Greco-Catolică Cluj-Gherla | tall_block | 857 | - | 23.8 | red | skeleton_cut |
| 1589 | way/1200784362 | - | tall_block | 672 | - | 20.9 | brown | skeleton |
| 1602 | way/1225777976 | - | tall_block | 741 | - | 18.3 | brown | skeleton_cut |
| 1614 | way/1233249248 | Direcția Generală Poliția Locală | tall_block | 1009 | - | 18.9 | brown | skeleton_cut |
| 1751 | relation/3660742 | - | tall_block | 810 | - | 19.8 | red | skeleton |
| 1757 | relation/3661514 | - | tall_block | 1370 | - | 25.5 | red | skeleton |
| 1758 | relation/3661516 | - | tall_block | 1066 | - | 24.6 | red | skeleton_cut |
| 1768 | relation/3677126 | - | tall_block | 1109 | - | 19.5 | brown | skeleton |

### brasov (26)

Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/brasov/sheetN.png` (three buildings each: photo, before, after) and one `<fid>.png` per building. Full list: `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/shots/brasov/changed.json`.

| fid | OSM id | name | row | area m2 | levels | h m | family | roof now |
|---|---|---|---|---|---|---|---|---|
| 48 | way/167235873 | - | area | 1596 | - | 17.5 | brown | skeleton |
| 119 | way/235735083 | Spitalul clinic de ginecologie Dr. Ioan Aurel Sbârcea - Brașov | area | 2502 | - | 17.1 | red | skeleton_cut |
| 120 | way/243045371 | - | area | 1593 | - | 15.3 | brown | skeleton |
| 255 | way/270789247 | - | area | 2177 | - | 17.9 | brown | skeleton_cut |
| 430 | way/271103802 | - | area | 1635 | - | 20.0 | brown | skeleton |
| 684 | way/271447727 | - | area | 1508 | - | 15.8 | brown | skeleton |
| 708 | way/271473116 | - | area | 2747 | - | 17.1 | brown | skeleton_cut |
| 1016 | way/272752197 | - | area | 1633 | - | 16.8 | red | skeleton_cut |
| 5571 | way/314123034 | Universitatea Transilvania Corp N | area | 1958 | 4 | 12.0 | brown | skeleton |
| 5704 | relation/3624935 | Colegiul Național "Andrei Șaguna" | area | 2643 | 2 | 6.0 | red | skeleton_cut |
| 5709 | relation/4012597 | - | area | 1588 | - | 17.3 | brown | skeleton_cut |
| 454 | way/271115332 | - | levels | 300 | 5 | 15.0 | brown | skeleton |
| 456 | way/271115340 | - | levels | 311 | 5 | 15.0 | red | skeleton_cut |
| 458 | way/271115349 | - | levels | 355 | 5 | 15.0 | red | skeleton_cut |
| 461 | way/271115355 | - | levels | 299 | 5 | 15.0 | red | skeleton |
| 462 | way/271115356 | - | levels | 356 | 5 | 15.0 | brown | skeleton_cut |
| 468 | way/271115366 | - | levels | 323 | 5 | 15.0 | red | skeleton_cut |
| 470 | way/271115370 | - | levels | 629 | 5 | 15.0 | brown | skeleton |
| 471 | way/271115371 | - | levels | 368 | 9 | 27.0 | brown | skeleton |
| 2215 | way/272864606 | - | levels | 411 | 5 | 15.0 | brown | skeleton_cut |
| 2413 | way/272865334 | - | levels | 389 | 5 | 15.0 | red | skeleton |
| 2432 | way/272865387 | - | levels | 411 | 5 | 15.0 | brown | skeleton_cut |
| 2534 | way/272865721 | - | levels | 369 | 5 | 15.0 | brown | skeleton |
| 5614 | way/689940128 | - | levels | 453 | 6 | 18.0 | brown | skeleton |
| 3 | way/24830895 | Cercul Militar | tall_block | 1418 | - | 18.1 | brown | skeleton_cut |
| 24 | way/167226023 | Facultatea de Psihologie și Științele Educației | tall_block | 1363 | - | 18.3 | brown | skeleton_cut |
