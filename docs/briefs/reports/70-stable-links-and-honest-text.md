# Report 70: stable links and honest text

Branch `brief-70`. Contract v2.22 is written and implemented.

## Change
- Pipeline: `src: "eub/<id>"` on records with `osm: null` (`export.py`); `stats.selections` (`selection_count`); the EUBUCCO `changes` text from counts (`build.eubucco_changes`, passed the final records).
- Viewer: `features.ts` indexes `src` beside the OSM reference and writes `eub/<id>`; `hash.ts` accepts `s=eub/<id>`; `landing.ts` shows `stats.selections` first; `labels.ts` adds the row "Înălțimea: Calculată din numărul de etaje: 3 m pe etaj" (hint on the roof allowance) and counts `osm_levels` as an estimate, so the card note says "estimare".
- Selections rule used: groups of kind other than context, plus loose records of kind building. Sibiu: 25 + 285 = 310 (1,077 rows; reproduces the audit). The 4 context groups are the difference to 29 groups. Landmark records without a parent are not counted, as the brief says (this undercounts towns with landmark models).

## Step 3 (aerial caveat): NOT done
The credits panel list is built in `viewer/src/main.ts` (loop over `m.sources`, prints `credit`, licence, `changes`, link). It never prints `caveat`. The fix is about 2 lines in `main.ts` (after the `changes` line: `if (s.caveat) li.append(\`Rezervă: ${s.caveat}. \`)`), which the brief forbids. The caveat text is English in the manifest; a Romanian label may be wanted. Needs the overseer or the `main.ts` owner.

## Tests
- Pipeline: `pytest -q -k "not solver_crash"`: 553 passed, 30 skipped, 1 deselected (21 min). New: `tests/test_links_credits.py` (6 tests: `src`, insert-before survival, selections incl. Sibiu 310/1,077, credit text fill off/on).
- Viewer: `pnpm test` 64 passed (6 files; new landing test, eub link tests, levels row); `pnpm build` ok; `pnpm e2e` ALL PASSED (fixture; the landing step needs the real towns, I symlinked them from the main checkout read-only, ignored by git, removed afterwards).
- An earlier full pytest run without the exclusion was started before the overseer message and killed by process id before it reached the crash test (it ran about 7 min).

## Step 4: rebuild of 14 places
Output: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-70/<id>/`. Compared with `/Users/pax/xdev/l/3d-town/viewer/public/towns/`. Every `.glb` is byte-identical (all files, including tiles and overview). Records equal the old ones apart from the new key `src`; `groups` equal. `manifest.json` differs in `built`, `sources` (EUBUCCO `changes` only), `stats.selections`, and `files.buildings` (sha, bytes) where `src` was added. `sources.lock.json` unchanged.

| Place | selections | rows | `src` added | EUBUCCO `changes` |
|---|---|---|---|---|
| Sibiu | 310 | 1,077 | no | matched 406; footprints not used |
| Oradea | 158 | 539 | yes | matched 102; area 51; added 52 |
| Brașov | 5,694 | 5,710 | no | matched 5,488; footprints not used |
| Sighișoara | 3,642 | 3,654 | no | matched 3,583; footprints not used |
| Cluj-Napoca | 1,792 | 1,795 | no | matched 1,552; footprints not used |
| Constanța | 757 | 790 | yes | matched 267; area 9; added 83 |
| Iași | 2,247 | 2,255 | yes | matched 1,556; added 299 |
| Timișoara | 1,028 | 1,230 | no | matched 639; footprints not used |
| Ploiești | 3,067 | 3,071 | yes | matched 2,076; area 127; added 509 |
| Râșnov | 1,944 | 1,944 | no | matched 1,879; footprints not used |
| Făgăraș | 2,464 | 2,464 | yes | matched 1,431; area 169; added 417 |
| Alba Iulia | 1,659 | 1,765 | yes | matched 1,268; added 267 |
| Hunedoara | 2,384 | 2,389 | yes | matched 1,645; added 329 |
| Viscri | 449 | 449 | no | matched 387; footprints not used |

Full text is "Heights matched to OSM outlines (IoU >= 0.65, unique): N; heights transferred by overlap area: N; footprints added without an OSM building: N" (zero parts left out; "the footprints are not used" only when none added). Determinism: Oradea built twice: `scene.glb`, `buildings.json` identical, `manifest.json` identical except `built`.

## Not checked / assumed
- Luxembourg (15th entry of `index.json`) was not rebuilt: the brief lists 14 places.
- "Matched" counts final records with `eubucco_estimate` and an OSM id; a landmark that replaced a matched record is not counted.
- Screenshots of the card were not taken; the levels row is covered by unit tests only.
- Tile-streaming e2e checks were skipped (fixture is a single file).
- Rebase on `main` not done; the brief says to do it only if `main` moved (not checked after the start).
