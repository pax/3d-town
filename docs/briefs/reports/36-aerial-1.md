# Report 36 — `aerial-1`: aerial stage and roof colour from the 0.5 m orthophoto

Branch: this worktree branch (`worktree-agent-af94df88c8ceead1c`). Not pushed. Code: `pipeline/pipeline/aerial.py` (new), small edits in `build.py`,
`scene.py`, `tiled.py`, `export.py`, `__main__.py`; viewer label in `viewer/src/labels.ts`, `types.ts`; tests `pipeline/tests/test_aerial.py`,
`viewer/tests/labels.test.ts`. Switch: `aerial: {roof_colour: true}` in `town.yaml` (on in Brașov and Timișoara only; Timișoara has `margin_m: 150`).
Work files, shots and scripts: `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-36/` (`x/` holds the exploration scripts, `shots/` the pictures).

## Recommendation

**Change it first, then turn it on for more towns. Keep it on in Brașov and Timișoara.** Colours stay inside their family (no pink, purple or
olive roof in any picture), the switch-off proof is byte-exact, and size and time cost are small. But the share of roofs with a trusted own sample is
59 % (Brașov) and 54 % (Timișoara), under the 70 % assumption; cross-flight family agreement is 51 % exact (68 % warm against neutral), under 70 %; and the
result is browner and paler than the photo in some places (old centres). Before it goes to all towns: (1) fix the brown/red balance with a
labelled audit of about 100 roofs (spec 4.1 validation (c)); (2) decide what a shaded neutral roof is (15 % of Brașov roofs); (3) accept that
the family colour is a palette tone moved toward the sample, not the photo colour. Do not turn it on for a town before its fetch and a look at
the pictures: Ploiești and Constanța flights have other colour balance (report 35).

## Done

1. **Baseline.** Nine towns built unchanged to `work/aerial-36/base/`; sha256 of every file except `manifest.json` in `base/<town>.sha`.
2. **Fetch** (`python -m pipeline aerial-fetch towns/<id>/town.yaml`, the only networked step). Pieces of at most 4096 px at 0.5 m, EPSG:3844, PNG, one request
   at a time with 3 s pause, User-Agent `town-pipeline/1.0`. Pinned in `/Volumes/geana/NAS-devbox/3d-cities/sources/mapn-rgbs42s70/<town>/`
   (`p<r>_<c>.png`, `index.json`, `SHA256SUMS`, `README.md` with address, date, credit and the licence caveat) and in `SOURCES.json` and
   `pipeline/sources.lock.json` (`mapn-rgbs42s70-<town>-<file>`, five entries). A build reads the pinned files, checks sha256 and fails with the fetch command
   when they are missing. Brașov window 2600 m (scene 2500 + 50 m margin each side): 4 pieces, 40,351,560 bytes. Timișoara 1800 m (1500 + 150 m margin): 1 piece, 21,598,182 bytes.
3. **Alignment.** One shift per town; gradient method of brief 34 (coarse 0.5 m grid over ±5 m, refined at 0.25 m), refused when the gain over zero shift is
   under 5 % or the best shift lies on the search border (then zero shift and a log line).
4. **Roof colour** (`aerial.py`): masks (vegetation by excess green, shadow by relative and absolute luminance), sunlit-half median, family from the Lab colour of
   the reddest third of the clean pixels, trust rule, neighbour fallback, palette fallback, scene colour. Tiles and overview use the same function (`scene.building_roof_color`).
5. **Contract fields and viewer label.** See "Contract changes".
6. **Tests and builds.** See "Test results".

## Alignment per town (measured)

| Town | shift east / north (m) | gradient ratio | trusted |
|---|---|---|---|
| Brașov | +1.75 / -1.50 | 1.154 | yes (60,000 outline points) |
| Timișoara | -2.00 / +1.25 | 1.098 | yes |

Brief 35 measured Brașov +1.75 / -0.75 on a 500 m window; the whole-scene fit gives -1.5 north. Per 500 m cell (diagnostic, `x/fit.py`) east is stable
(1.5 to 2.0 m) and north varies from -0.25 to -3.25 m in Brașov, and in Timișoara cells give north between -3.75 and +3.25 m with ratios 1.1 to 1.2. That
is noise from leaning walls, not a real misregistration, so I kept one shift per town (as the brief says) and did not use per-tile shifts. The
Timișoara north value depends on which buildings enter the fit (+0.75 all, -3.25 under 15 m): by eye on an overlay (`work/aerial-36/ov_tim.png`) the
all-buildings fit looks right and -3.25 looks wrong. East-west edges are stable. Residual error of 1 to 2 m remains for tall buildings; the 1 m inward shrink covers part of it.

## Measures of spec section 8 (Brașov 5698 buildings, Timișoara 1189; the generated buildings, not landmarks or context)

| Measure | Brașov | Timișoara |
|---|---|---|
| trusted (own sample) | 3368 = **59.1 %** (assumed target 70 %: **missed**) | 643 = **54.1 %** |
| fallback neighbour | 1083 = 19.0 % | 100 = 8.4 % |
| fallback palette | 1247 = 21.9 % | 446 = 37.5 % |
| trusted by family | red 1074, brown 1482, grey 806, light 6 | red 347, brown 188, grey 103, light 5 |
| aerial family share (trusted + neighbour) | brown 46.6 %, red 30.8 %, grey 22.5 % | red 53.6 %, brown 30.0 %, grey 15.7 % |
| palette family share, same buildings | red 68.7 %, brown 20.2 %, grey 10.8 % | red 62.5 %, brown 18.7 %, grey 17.0 % |
| fit time (build, switch on vs off) | +7.5 s sample/fit; whole build 59 s vs 45 s | whole build 29 s vs 24 s |

Why roofs fall out (Brașov, per cause, before the neighbour step): neutral and dark (shade, L under 50) 15 %, no family (green or violet cast) 6 %, vegetation share
over 30 % 4 %, too few clean pixels 3.5 %, luminance spread 2.6 %, shadow 0.8 %. Timișoara: vegetation 17 % (courtyard trees), neutral dark 12 %.

**Cross-flight family agreement (Brașov only).** The brief 34 class (1.5 m hazy image) against the 0.5 m family for buildings with a trusted sample, matched by OSM id, n = 3125
(`x/measure.py`): exact **51.2 %**; warm (red, brown) against neutral (grey) **68.3 %**. Both miss the 70 % assumption. The confusion matrix shows the cause is mostly the other flight, not this one:
707 roofs that the hazy image calls grey are brown here (the 1.5 m image has low chroma, report 34), 416 brown there are red here. Brown against red is the weak boundary (RED_A 8.0).

**Agreement with OSM `roof:colour`.** Brașov: 11 tags, 2 comparable, 1 agrees (too few to say anything). Timișoara: 466 tags in the crop, 200 comparable, **134 agree = 67 %** (127 of 187 for trusted roofs).
Many Timișoara tags are exact hex values, so a mapper probably took them from an image: not an independent check.

**Colour family against the palette.** The photo says more brown and more grey than the random palette (Brașov: brown 46.6 % against 20.2 %; red 30.8 % against 68.7 %). Part of it is a real change (aged clay,
sheet roofs); part is the brown/red boundary and the shade effect: see Open.

**Size.** Release gzip, before / after:

| | Brașov | Timișoara |
|---|---|---|
| overview.glb gzip | 1,531,849 / 1,533,833 | 424,027 / 424,202 |
| tiles gzip (sum) | 8,678,710 / 8,679,364 | 3,353,472 / 3,353,549 |
| tiles raw (sum) | 27,472,732 / 27,472,720 | 8,578,316 / 8,578,308 |
| buildings.json raw / gzip | 2,089,689 / 262,065 -> 2,584,453 / 321,425 | 416,301 / 51,633 -> 496,466 / 61,715 |

GLB size does not move (colours only). `buildings.json` grows by 59 KB gzip in Brașov and 10 KB in Timișoara (the three new fields; `roof_source` is compact).

## Byte-identity proofs (sha256 of every file except `manifest.json`; `manifest.json` equal except `built`)

- Seven towns with the switch off (sibiu, oradea, sighisoara, cluj, constanta, iasi, ploiesti): built with the new code twice (once in `off/`, once as the final releases); both equal the baseline.
- Brașov and Timișoara with `roof_colour: false` (copies of the town folders in `work/aerial-36/offtowns/`): equal to the baseline (27 and 11 files).
- Switch on, two builds (`on2/` and the final release): Brașov 27 files and Timișoara 11 files identical.

## Deviations from the spec

1. **Trust rule luminance IQR cap 70, not 25.** With 25, three roofs in four fail (median 35: a roof has a lit and a shaded slope). 70 rejects 2.6 % of Brașov roofs.
2. **Family from the reddest third of the clean pixels, colour not from the median.** The median of lit pixels gave beige and grey for roofs that are orange and brown in the photo (first picture, 'pic_b1').
3. **"Dark" is never set, but a dark warm roof is brown.** Only dark neutral colours (L under 50 and chroma under 7) are untrusted (shade reads blue-grey under trees: the first try gave a grey cluster in the tree-covered district).
4. **One shift per town, not per 500 m tile** (brief decision; the per-cell fit was noisy, see above).
5. **Scene colour = family tone, moved toward the sample in lightness (±5 L) and hue (±3 degrees), chroma of the tone.** Spec said "shifted toward the sample by 50 %". Chroma is not moved: the sample is of low chroma (haze), and moving it
   made pale peach roofs. By construction no pink, purple or olive roof can come out. Consequence: the colour carries family and a little lightness and hue from the photo, no more. The brown pool has a new middle tone (148, 94, 68), "assumed".
6. **`roof_source` is compact:** `{method, px, score}` per building; dataset, service, image date, pinned files, shift and fit are once in `manifest.stats.aerial`. (Spec section 5 repeats them per record: +1 MB raw.) `check` (cross-flight) is not stored.
7. **Landmarks and context buildings are not sampled.** Neighbour votes need two trusted roofs within 30 m and a majority; "light" does not vote. A flat roof that has only a neighbour family keeps its grey palette tone.
8. Image date in the viewer label is a fixed string "2017–2020" (the service gives no date per pixel).

## Contract changes needed (for contract v2.9)

- `buildings.json` record, optional: `roof_colour` (`#rrggbb`, the colour the scene used), `roof_family` (`red`, `brown`, `grey`, `light`; `dark` never), `roof_source` = `{"method": "roof_colour/1:trusted" | "roof_colour/1:neighbour", "px"?: int, "score"?: 0..1}`.
  Absent: palette colour. A flat roof with a neighbour family, and every palette fallback, has none of the three.
- `manifest.sources[]`: `name` "MApN AIGA Ortoimagini (RGBS42S70)", `release` "2017-2020; fetched <date>; pinned <file>#sha256:<12>, ...", `licence` CC BY 4.0, `licence_url`, `credit` "Ortoimagini © Agenția de Informații Geospațiale a Apărării (MApN), CC BY 4.0", `url` (service), `changes`, and a new key `caveat` (the service states no licence).
- `manifest.stats.aerial`: `dataset`, `service`, `image_date`, `fetched`, `method`, `pinned[]`, `shift_m`, `fit {dx, dy, ratio, points, trusted, reason}`, `buildings`, `by_result {trusted, fallback_neighbour, fallback_palette}`, `trusted_by_family`.
- Viewer: building card row "Culoarea acoperișului": "din ortofoto 2017–2020" (own sample) or "după acoperișurile vecine, din ortofoto 2017–2020" (neighbour); hint says the shade is approximate. The group card leaves the row out.

## Test results

- Pipeline, one final clean run (`pytest -q`, 446 + 30 skipped, includes the 8 new tests in `tests/test_aerial.py`): `446 passed, 30 skipped in 404.41s (0:06:44)`.
- New tests: shift fit finds a known shift on a synthetic image and refuses a flat one; sampler masks vegetation and shadow; family never "dark" and never a green or violet cast; scene colour stays in the family for random samples (the failure of brief 34);
  trust rule and neighbour fallback; palette fallback and flat-roof rule; switch off equals the palette; window pieces cover the window within 4096 px.
- Viewer unit tests: `Test Files 5 passed (5)`, `Tests 50 passed (50)`. `pnpm build`: `✓ built in 578ms` (tsc clean).
- e2e (`TOWN=<t> pnpm e2e`, all exit 0, no FAIL): brasov 82 PASS, timisoara 95 PASS, fixture 67 PASS, fixture-tiled 32 PASS.

## Shots (all opened with Read; each file is `before | after | orthophoto crop of the same place, north up`)

Same camera before and after (`viewer/scripts/ba-shots.mjs`, not committed; before = baseline release served as `<town>-base`). Folder `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-36/shots/`.
The orthophoto panel is north-up, the 3D views have bearing 30°: compare colours, not positions.

- `brasov-centre-trip.png` (Piața Sfatului): after is more varied than before. Right-hand blocks are bright orange, believable against the photo. **Left-hand blocks are pale peach and tan; the photo shows darker brown-orange roofs with shade. Too pale.** Grey roofs appear where the photo shows grey/blue-grey slate (right, centre-left). No pink, purple or olive.
- `brasov-district-trip.png` (residential, c=-750,1000): after is browner than before, which matches the photo (brown-orange under dark trees). **A cluster of about ten grey roofs at the lower left: the photo shows small roofs under tree crowns there; I cannot confirm they are grey.** Believable range, no outliers.
- `brasov-far-trip.png`: after is browner and darker in the old town than before; matches the brown-orange of the photo better than the all-red palette. No stray colours.
- `timisoara-centre-trip.png` (Piața Unirii): after keeps the red-orange of the photo in most blocks; **the lower and right blocks are a darker brown than the photo's orange-red** (shade on the photo counted as brown).
- `timisoara-district-trip.png`: residential roofs are orange, brown and a few grey; plausible against the photo (orange and brown tiles among trees). Two grey roofs (centre) match grey roofs in the photo. No outliers.
- `timisoara-far-trip.png`: the centre reads browner than the photo, which is red-orange; the outer districts match.
- Earlier rounds (colour median first, then grey L under 42) showed beige roofs, then a grey cluster: both are the reasons for deviations 2 and 3.

## Hard

- Hazy low-chroma image: the colour median of a roof is beige or grey; only the reddest third carries the family. Brown against red is not stable (shade).
- Leaning walls shift the outline by up to 3 m, so the per-tile fit was noisy and the Timișoara north shift is ambiguous.
- `fetch.pin` rewrites `sources.lock.json` with sorted keys and adds the pins of every town that a build touched. I restored the committed file and added only my five entries.
- The first Timișoara fetch used the default 50 m margin (3200 px, 17 MB) before I set 150 m. I removed those pin entries and the file and fetched again: 6 requests, 79 MB in all, 62 MB kept.

## Decided

- Tiles and overview share `scene.building_roof_color`; the aerial result lives in `Building.aerial` and the colour is resolved at scene time, because the flat/pitched shape is known only after the roof solver.
- Fit uses all buildings, not only low ones (we sample roofs, so we want the roof-edge fit).
- Per-tile shift rejected (noise). Fixed grid ±5 m.
- Landmarks keep their colours (they are not sampled).

## Measured against assumed

Measured: shifts, ratios, trust and fallback shares, family shares, cross-flight agreement, OSM tag agreement, sizes, times, byte identity. Assumed: the family thresholds (RED_A 8.0, BROWN_A 3.0, GREY_C 7, DARK_L 50, LIGHT_L 68) were set on the same two towns by eye on the pictures, not on ground truth; the tone pools and weights; the 30 m / 2 votes neighbour rule; "photo grey under trees is shade". `FAMILY_REF` values are measured medians.

## Open

1. No ground truth: the 100-roof audit sheet (spec 4.1 (c)) is the only way to set the brown/red boundary and the shade rule. Panoramax photos exist for Brașov.
2. 22 % (Brașov) and 38 % (Timișoara) of roofs still take the palette (no trusted neighbour either); shaded neutral roofs are the largest group.
3. The Timișoara centre will move 100 m south (brief 32): the window has the margin for it. Re-run the build after that merge and re-check the shift.
4. Cross-flight comparison for Timișoara and other towns is not possible (no second flight pinned).
5. The service states no licence. The caveat is in the README of the pinned files, in `manifest.sources[].caveat` and here; the owner decides whether the dataset page is enough.
6. `viewer/scripts/ba-shots.mjs` (before/after shots) is left untracked.
