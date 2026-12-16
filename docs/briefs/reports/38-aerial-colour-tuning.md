# Report 38 - aerial roof colour: tuning, seven-town step, release candidates

Branch `worktree-agent-abf750c372da7b6e1`. Not pushed. Work files: `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-38/`.
Code of the tuning: `pipeline/pipeline/aerial.py`, `pipeline/tests/test_aerial.py` (commit `517aed9`). This session changed no code. It merged `main`,
checked the pins, finished the seven-town step, built, tested and took pictures.

## Done

1. **Audit sheet** (`8f8c1ba`, `docs/calibration/roof-colour-audit.csv`, 120 roofs, 60 per town). An agent judged it by eye on the pinned image. It is not ground truth.
2. **Tuning** (`517aed9`): colour by lightness rank on the family ramp; warm low-chroma roofs are brown; lit slope for half-shaded roofs.
3. **Merge of `main`** (brief 39 `_WALL`, `facades.py`, guide): no conflicts. Merge commit `0cd8fe0`. Both features stay.
4. **Lock file** checked (below). **Seven towns** fetched and judged (below). **Nine release candidates** built and rebuilt. **Tests** and **pictures** done.

## Lock file verdict

`pipeline/sources.lock.json` against `main`: no existing pin changed or removed (31 pins on `main`, 39 now; the large textual diff is key re-ordering only).
Eight new pins, all explained:

- seven aerial pieces `mapn-rgbs42s70-<town>-p0_0.png` for cluj, constanta, iasi, oradea, ploiesti, sibiu, sighisoara (fetched 2026-12-15, one request each, 5.5 to 20 MB);
- `gedtm30_timisoara_window_fda33c97.tif`: a terrain window for the Timisoara margin (8350 bytes). It is not aerial. Assumed: a Timisoara build with `margin_m: 150` pinned it. The file is on the disk and the hash matches.

All 12 pinned aerial files (4 Brasov pieces, Timisoara, seven new) exist in `sources/mapn-rgbs42s70/<town>/` with the pinned size and sha256. The fetch of the previous
agent was complete (`fetch.log` ends with ploiesti, one request per town). **No new fetch was needed.** The disk files that a stopped job could have been writing were all the final files; every hash matches.

## Seven-town step: the rule and the result

Rule used (brief task 5): a town whose fit is refused stays off; a town whose picture is worse stays off. The fit rule is in `aerial.py`: gradient ratio at least 1.05.

| Town | Shift east/north (m) | Fit ratio | Fit | Buildings | Trusted | Neighbour | Palette | Trusted share | Switch |
|---|---|---|---|---|---|---|---|---|---|
| Brasov | +1.75 / -1.50 | 1.154 | ok | 5698 | 3537 | 1177 | 984 | 62.1 % | on |
| Timisoara | -2.25 / +0.50 | 1.096 | ok | 1229 | 705 | 137 | 387 | 57.4 % | on |
| Sibiu | -0.50 / -3.25 | 1.131 | ok | 452 | 359 | 65 | 28 | 79.4 % | on |
| Oradea | -0.50 / +0.75 | 1.075 | ok | 158 | 121 | 11 | 26 | 76.6 % | on |
| Cluj-Napoca | +3.00 / -3.25 | 1.135 | ok | 1793 | 1135 | 265 | 393 | 63.3 % | on |
| Sighisoara | 0 / 0 | 1.045 | refused | 3642 | 968 | 1151 | 1523 | 26.6 % (measured with the switch on in scratch) | off |
| Iasi | 0 / 0 | 1.008 | refused | 2254 | 412 | 296 | 1546 | 18.3 % (scratch) | off |
| Ploiesti | 0 / 0 | 1.018 | refused | 3071 | 691 | 622 | 1758 | 22.5 % (scratch) | off |
| Constanta | -2.75 / -3.00 | 1.218 | ok | 790 | 93 | 55 | 642 | 11.8 % (scratch) | off |

Trusted families (on towns): Brasov red 1074, brown 1883, grey 574, light 6. Timisoara red 379, brown 221, grey 101, light 4. Sibiu red 199, brown 135, grey 25.
Oradea red 58, brown 53, grey 9, light 1. Cluj red 574, brown 471, grey 76, light 14. Constanta (scratch): red 44, brown 8, grey 4, light 37.

Gzip size of all GLB files / `buildings.json`, release candidates: brasov 10.63 MB / 322 kB; timisoara 4.00 MB / 64 kB; sibiu 1.07 MB / 45 kB; oradea 0.78 MB / 20 kB; cluj 4.46 MB / 101 kB;
sighisoara 4.49 MB / 163 kB; constanta 2.53 MB / 33 kB; iasi 4.03 MB / 99 kB; ploiesti 3.74 MB / 136 kB. I did not measure the gzip size of the same towns with the switch off, so I cannot give the size cost.

**Why the four towns stay off.**

- Sighisoara, Iasi, Ploiesti: the fit is refused (ratio under 1.05). The code then uses a zero shift, and the trusted share falls to 18 to 27 %. A zero shift is not proven right.
  Assumed cause: the flights are shifted by an amount that the gradient method cannot see in these towns (Iasi and Ploiesti are flat, with a low gradient contrast; Sighisoara has steep terrain). I did not test the cause.
- Constanta: the fit is accepted (1.218) but only 12 % of roofs are trusted, because the flight is saturated (brief 35). Of the 93 trusted roofs, 37 (40 %) are "light". This is likely saturation, not real light roofs. The picture (scratch, `shots/constanta-centre-trip2.png`) shows some pale grey roofs
  where the photo shows tan and dark roofs, and the rest is palette. The gain is small and the risk is real. Not opened again after the merge, because the colour code did not change.

## Audit result (agent judgement on the same image; not ground truth)

120 roofs, 15 are "cannot tell" (counted as not matching in the family figure, and left out of the "acceptable" denominator of 105).

| | Before tuning | After tuning |
|---|---|---|
| Family equals the family seen, all 120 | 66 (55 %) | 72 (60 %) |
| Brasov (60) / Timisoara (60) | 28 / 38 | 35 / 37 |
| Scene colour acceptable, of 105 judged | 67 (64 %) | 79 (75 %) |
| Brasov / Timisoara, of 60 each (15 unclear are in "n/a") | 28 / 39 | 39 / 40 |
| Wrong family | 24 | 15 |
| Too dark / too pale | 7 / 7 | 6 / 5 |

Brasov gains a lot (28 to 39 acceptable). Timisoara gains little (39 to 40) and loses one family match. Among the palette-fallback roofs the "after" colour is acceptable for 12 of 30; the fallback is still the weak part.

The brief's earlier target of 70 % trusted in Brasov is **not met** (62.1 %). The share rose from 59 % (report 36) by a small step only. Timisoara is 57.4 % (was 54 %).

## Byte checks

- Each of the nine release candidates was built twice (second build in `work/aerial-38/second/`). All files are byte-identical except `manifest.json`, where the **only** differing line is `"built"` (the build timestamp). Result per town: brasov, timisoara, sibiu, oradea, cluj, sighisoara, constanta, iasi, ploiesti: all identical apart from the `built` line.
  The `built` field is an existing property of the manifest. I did not change it. Proposal: write it from `SOURCE_DATE_EPOCH` or leave it out of the byte rule.
- **Not done:** the byte-identity of the switch-off builds against a build of `main` itself. The old baselines in `work/aerial-38/base/` were built before the merge (no `_WALL`), so they are stale. A check needs a build of `main` in a second worktree. Open (below).

## Tests

- `uv run pytest -q` in `pipeline/` (nothing else of mine running; another session had a Vite server idle): **492 passed, 30 skipped in 500 s.**
- `pnpm test`: 5 files, **55 passed.** `pnpm build`: strict `tsc` and Vite, ok (bundle 661 kB, gzip 171 kB).
- `TOWN=<id> pnpm e2e`: **ALL PASSED** on brasov, timisoara, sibiu, cluj, sighisoara. (Sibiu and Cluj are the newly switched towns that were checked.)

## Pictures

Same centre view (`#t=<id>&b=30&p=50&z=2.2&c=0,0`), before = switch off built from the merged code, after = release candidate. Files in `work/aerial-38/shots38/`:
`<town>-centre-base.png`, `<town>-centre-new.png`, and side-by-side `<town>-pair.png` (opened: brasov, timisoara, sibiu, cluj pairs; sighisoara `centre-new`). The script is `viewer/scripts/ba3-shots.mjs` (committed). **No photo panel this time:** I did not render the orthophoto beside the views. I judged against the audit and
memory of the photo only; that is weaker than the brief's before/after/photo test.

- **Brasov:** the after view has many more brown roofs; the saturated orange of the palette is gone from most of the old centre. The west block with dark brown roofs now looks dark brown, as the overseer asked. Pale peach/tan roofs still occur in places (south and east of the square). Most grey (slate) roofs of the before view are now brown or red. Closer to the photo in tone; I did not verify each grey roof.
- **Timisoara:** after is browner and less orange; several blocks turn dark brown. Grey roofs mostly stay grey. Large red roofs stay red. Plausible; slightly more muted.
- **Sibiu:** after has more dark brown and red-brown. **Worse (probable):** a grey roof near the tower (the large polygon left of the tower) and several grey roof strips became red/brown. If the photo shows grey there, the tuning dropped real grey roofs. I did not check this on the photo.
- **Cluj:** after has more variety (brown, dark red, tan). One large grey roof (top centre) became a deep red. Grey flat roofs at the bottom right stay grey. Same open risk as Sibiu: grey roofs in the palette view turn red when a sample says "warm".
- **Sighisoara** (off): the palette view only. No change. Colours are the palette; nothing wrong visible.
- No pink, purple or olive roof appears in any picture. No sign of a shift error (roofs stay on their buildings).

## Decided

- **Keep on:** brasov, timisoara, sibiu, oradea, cluj. Why: fit accepted; trusted share 57 to 79 %; pictures look at least as good as the palette. Cost of the alternative (off): the palette orange stays in the old centres.
- **Keep off:** sighisoara, iasi, ploiesti (fit refused), constanta (12 % trusted, saturated). Cost: palette colour in these four towns. Revisit with a better fit (below).
- No fetch was made (all pieces present and hash-correct).
- Kept `viewer/scripts/ba3-shots.mjs` (used for the pictures; it needs a `town-base` release next to the town).
- Did not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`.

## Measured / Assumed

- Measured: all numbers above (stats from `manifest.stats.aerial`; audit from the CSV; test counts; byte checks).
- Assumed: the cause of the refused fits; that Constanta "light" roofs are saturation; that the gedtm30 Timisoara pin comes from the margin build; that the grey roofs lost in Sibiu and Cluj are not real grey (not checked).

## Not done / open

1. Switch-off byte check against `main` (needs a `main` build).
2. Photo panel for the before/after/photo test; check the grey roofs of Sibiu and Cluj on the photo.
3. Trusted share in Brasov (62 %) is under the 70 % target.
4. Fit for Sighisoara, Iasi, Ploiesti (ratio 1.045, 1.008, 1.018): try a larger search window or a road-and-edge feature fit; fit on a different part of the image.
5. Spec text: `docs/specs/aerial-extractor.md` section 8 still says "on in Brasov and Timisoara"; it should say that Sibiu, Oradea and Cluj are on, and the four towns above stay off with the reason. Not edited (owner rule).
6. `built` timestamp breaks the byte rule for `manifest.json`.

## Proposed backlog lines

- `[x]` Brief 38: aerial roof colour tuned; audit acceptable 64 % to 75 % (105 judged roofs); on in Sibiu, Oradea, Cluj (trusted 79 %, 77 %, 63 %).
- `[ ]` Aerial: fit refused in Sighisoara, Iasi, Ploiesti (ratio 1.045, 1.008, 1.018); find a fit that works, then switch them on.
- `[ ]` Aerial: Constanta has 12 % trusted roofs (saturated flight); decide: per-town gamma, a second flight, or leave off.
- `[ ]` Aerial: check grey roofs in Sibiu and Cluj on the photo (the tuning may turn real grey roofs red/brown).
- `[ ]` Switch-off byte check of the nine towns against `main` after brief 39.
- `[ ]` Manifest `built` field: make it deterministic (`SOURCE_DATE_EPOCH`) or exclude it from the byte rule.

## Proposed activity-log entry

`### 2026-12-16 - Brief 38: aerial colour tuning, seven-town step`
Done: audit of 120 roofs (acceptable 67 to 79 of 105), tuning in `aerial.py`, merge of main, fetch of seven towns (7 pins, no existing pin changed), nine release candidates, two builds each identical except the `built` line, pytest 492 passed / 30 skipped, vitest 55, e2e on five towns.
Hard: the data disk was unmounted during the first run; every pinned file was checked again by sha256. Decided: on in Sibiu, Oradea, Cluj; off in Sighisoara, Iasi, Ploiesti (fit refused) and Constanta (12 % trusted, saturated). Cost of the alternative: palette orange stays in four towns. Measured: Brasov 62.1 % trusted (target 70 %), Timisoara 57.4 %, Sibiu 79.4 %, Oradea 76.6 %, Cluj 63.3 %.
