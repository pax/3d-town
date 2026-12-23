# Report 114, group C: Brăila, Galați, Rădăuți, Onești

Brief: `docs/briefs/114-ten-places-build.md`. Date: 2026-12-23. Branch `brief-114-c`.
Releases, pictures and logs: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-114/<id>/`. Scripts: `.../brief-114/tools-c/`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## 1. Deviations from the brief

- Brăila and Galați use `tile_m: 400` (5 x 5 tiles). The engine needs an odd number of tiles.
- No place lists `overture-places`. GISint has no file for these towns.
- `forest: true` in Brăila (wood 5.8 % of the window) and Onești (5.1 %). Galați 0.0 %, Rădăuți 0.3 %.
- No centre moved. No `walls` key: Brăila has one `barrier=city_wall` way, which I did not draw.

## 2. Numbers (measured)

| | Brăila | Galați | Rădăuți | Onești |
|---|---:|---:|---:|---:|
| Size / tiles | 2000 / 25 | 2000 / 25 | 1500 / 9 | 1500 / 9 |
| Buildings | 3320 | 3965 | 2742 | 1331 |
| Fill buildings (share) | 588 (17.7 %) | 1758 (44.3 %) | 1769 (64.5 %) | 362 (27.2 %) |
| `eubucco_estimate` / `eubucco_area` | 1072 / 319 | 2354 / 513 | 2252 / 167 | 550 / 222 |
| `osm_levels` / `osm_height` | 1393 / 0 | 134 / 1 | 5 / 0 | 249 / 1 |
| Default heights | 536 (16.1 %) | 963 (24.3 %) | 318 (11.6 %) | 309 (23.2 %) |
| Roofs flat / pitched | 292 / 3028 | 506 / 3459 | 355 / 2387 | 137 / 1194 |
| Fill buildings with a flat roof (irregular outline) | 137 | 389 | 338 | 36 |
| Fill outlines dropped: on water / by id | 75 / 8 | 29 / 11 | 0 / 1 | 0 / 8 |
| Solver calls / errors | 2648 / 2 | 3470 / 15 | 2405 / 19 | 1191 / 0 |
| T7 burial over 3 m / max | 1 / 4.41 m | 1 / 5.99 m | 0 / 3.00 m | 0 / 3.00 m |
| Plinth over 1 m / over 3 m | 219 / 3 | 263 / 7 | 67 / 1 | 101 / 0 |
| T1 GEDTM30 minus GLO-30 | -0.7 m | -1.4 m | -2.9 m | -1.3 m |
| Roof colour: photo / neighbour / palette | 450 / 399 / 2471 | 416 / 496 / 3053 | 345 / 223 / 2174 | 263 / 189 / 879 |
| Photo shift E, N | -2.25, -2.75 | +0.5, -1.0 | 0, 0 (**fit not trusted**) | -1.25, -1.25 |
| Trees kept / yard green m² | 6139 / 889,264 | 6060 / 1,273,260 | 4242 / 969,936 | 2983 / 969,708 |
| First view (limit 3 MB) | 2.85 MB | 2.82 MB | 2.77 MB | 2.85 MB |
| Whole scene, gzip (limit 12 MB) | 5.75 MB | 6.27 MB | 3.38 MB | 2.84 MB |
| Release on disk | 18.6 MB | 19.7 MB | 11.9 MB | 8.0 MB |

## 3. Network (measured)

| Place | Orthophoto | GLO-30 tile | GEDTM30 window file |
|---|---|---:|---:|
| Brăila | 4 requests, 29,406,647 B | 45,518,380 B | 13,624 B |
| Galați | 4 requests, 29,070,693 B | 45,189,125 B | 15,248 B |
| Rădăuți | 1 request, 18,759,713 B | 42,483,575 B | 8,246 B |
| Onești | 1 request, 18,784,402 B | 43,252,860 B | 8,698 B |

I did not count the range requests of the GEDTM30 window read (assumed under 5). `layers-pin` copies local GISint files.

## 4. Fill outlines on open ground

`tools-c/fill.py` lists the fill outlines that lie at least half on an OSM square, pedestrian area, road area (also the drawn road strips), park, garden, playground or marketplace. I looked at each on the orthophoto (contact sheets `fill-open-0.png`).

| | Brăila | Galați | Rădăuți | Onești |
|---|---:|---:|---:|---:|
| On open ground | 13 | 28 | 12 | 13 |
| Dropped | 8 | 11 | 1 | 8 |
| Kept | 5 | 17 | 11 | 5 |

- The reason for each dropped outline is in `town.yaml`. The choice is **assumed** from a 0.5 m photo.
- Brăila: one dropped outline of 547 m² is the monument on Piața Traian with its paving.
- Galați: five dropped outlines are yellow market stall canopies. More canopies can remain off the open ground. I did not check them.
- The sheets in the work folder show the state after the second run of the script (kept outlines only). `fill-open-before.json` holds the first list.
- This test does not find tents or cars in yards.

## 5. Flat roofs against the orthophoto (assumed, one crop for each place)

- Brăila and Galați: the photo shows mainly pitched roofs of grey or white sheet metal. The scene shows mainly red roofs. Flat grey roofs are on large blocks, and some of those are pitched on the photo.
- Rădăuți: the centre has orange and red roofs, which agrees. Some large flat grey blocks are pitched on the photo.
- Onești: the flat grey blocks in the centre agree with the photo.
- The larger error is the roof colour, not the roof form: 66 % to 79 % of the roofs take the palette colour.

## 6. Verdicts and faults, ranked (assumed, from the pictures)

**Brăila: good.** The radial plan, Piața Traian, the parks and the Danube read well.
1. Roof colour: red where the photo shows grey metal.
2. No landmark reads. The theatre is a flat grey block, and the churches have no tower.
3. Large fill outlines (78 over 400 m²) stay flat blocks.
4. 16 % default heights.

**Galați: fair to good.** A dense town with its park, the river front and the piers.
1. Roof colour: red where the photo shows grey metal. A blue glass dome reads as an orange roof.
2. 44 % of the buildings are machine outlines, and 24 % of the heights are defaults.
3. The Precista church is a small low house, and the Navigation Palace is a plain red-roofed block.
4. 136 irregular fill outlines over 400 m² stay flat.
5. The Episcopal Cathedral is outside the window (report 112).

**Rădăuți: fair.** The squares, the park and the low houses read as a small town.
1. 64.5 % of the buildings are machine outlines. Positions and forms are approximate.
2. Only 5 buildings have an OSM floor count.
3. No church has a tower or a dome. The Pogorârea church has red roofs only.
4. The photo fit is not trusted, so the roof colours can come from a neighbour roof.

**Onești: fair to good.** The difference between the block district and the house district is clear, and the wood, the pond and the rivers read well.
1. The cathedral is a 48 m flat prism: the `height` tag covers the full outline. This is the worst fault.
2. The cathedral is 50 m from the south edge. The scene edge shows behind it.
3. 23 % default heights.
4. The Primăria is a flat slab of 30 m without its real form.

## 7. Missed landmarks (input for models)

| Brăila | Galați | Rădăuți | Onești |
|---|---|---|---|
| Teatrul Maria Filotti `way/586666594` | Biserica Precista `way/685047508` | Mânăstirea Bogdana `way/328014654` | Catedrala Ortodoxă `way/1145644476` |
| Biserica Sf. Arhangheli `way/494572983` | Palatul Navigației `way/42505464` | Biserica Pogorârea `way/328023037` | Casa de Cultură `way/212284149` |
| Palatul Agriculturii `way/92732261` | Teatrul Fani Tardini `way/30641872` | Templul evreiesc `way/328034869` | Primăria `way/350890439` |
| Biserica Greacă `way/586672572` | Biserica Schimbarea la Față `way/735343093` | Biserica Romano-Catolică `way/328023032` | Biserica Sf. Nicolae `way/224936622` |
| Gara fluvială `way/210260493` | Palatul Gheorghiu `way/525299228` | Primăria `way/328014676` | Biserica Sf. Apostoli `way/1145644475` |

## 8. Pictures (in `<id>/pics/`)

`home.png`, `far.png`, `top.png`, `landmark1.png`, `landmark2.png`, `street.png`, `overlay.png` (height source), `crop.png` with `ortho-crop.png`, and `cmp.png`, `sheet1.png`, `sheet2.png`. Also `river.png` (Brăila, Galați, Onești), `theatre.png` (Brăila), `precista.png` (Galați), `market.png` (Rădăuți). The thumbnail is `release/thumb.webp`.

## 9. Checks (measured)

- Two builds of Onești are identical; only the `built` line of `manifest.json` differs.
- `TOWN=<id> pnpm e2e` on port 5189: ALL PASSED for the four places, at the first run. The "Error creating WebGL context" line in the log belongs to the test without WebGL.
- `pnpm test`: 201 passed.
- Not run: full `pytest` (brief). No pytest file names these four places.

## 10. Proposed backlog lines

- [ ] Brăila and Galați roof colour: 74 % and 77 % palette, and the default is red. Test `aerial.grade` or a grey default for these towns.
- [ ] EUBUCCO fill on open ground: add a rule, instead of id lists. Groups A and C found the same trap.
- [ ] Onești cathedral: the `height=48` tag covers the full outline. Add a model or parts.
- [ ] Rădăuți: the aerial fit is not trusted. Set the shift or widen the search.
- [ ] Models: the landmarks of report 114 C, section 7.
