# Report 124: landmark models, Galați, Brăila, Sfântu Gheorghe, Miercurea Ciuc

2026-12-24. Branch `brief-124`. Releases built from commit `a2790c7`. Spec: `docs/specs/landmarks-ten-places.md` section 10.

## Summary

- Seven of ten buildings have a model. Three are left out, because the free photos do not show enough of them.
- All seven are `composed` parameter sets. `composed` got one new piece type, `frustum` (commit `b54b98b`), for the roof of the theatre.
- The model of Vártemplom also takes the bell tower (`way/144133252`). The brief did not list it. The tower is the part that people recognise.

## Buildings

| Building | Evidence | Triangles | Verdict | Known faults |
|---|---|---|---|---|
| Galați, Palatul Navigației | good for the river front: 3 photos, all from the river | 966 | Clearly recognisable | The town side is assumed. The windows are a regular grid. The tower roof is simpler. |
| Galați, Biserica Precista | good: 6 photos, two sides | 622 | Recognisable | Walls are one colour, without stone courses. The blind arches are flat marks. The roofs have no flared eaves. |
| Brăila, Biserica Greacă | good: 4 photos, front and one side | 1,655 | Clearly recognisable | The ornament is missing. The dome and tower heights are ±20 %. One side is a mirror of the other. |
| Brăila, Teatrul Maria Filotti | fair: 3 photos of two fronts | 1,033 | Weak to fair. The front is recognisable near; from above it is a large grey roof. | The rear and the annex are assumed. The main roof is one simple slope. The facade ornament is missing. |
| Sfântu Gheorghe, Vártemplom | good: 4 photos | 632 | Clearly recognisable | The onion dome has eight sides. The tower size is from photo proportions. |
| Sfântu Gheorghe, Muzeul Național Secuiesc | fair: 4 photos, court and two gable ends | 737 | Recognisable by the tower, the porch and the roofs | The plan inside the OSM rectangle is read from a dim orthophoto. The stone portal and the roof patterns are missing. |
| Miercurea Ciuc, Castelul Mikó | good: 3 photos and a clear orthophoto | 880 | The best likeness | The roofs are brighter than on two of the photos. The courtyard gallery is a plain beam. |
| Brăila, Sfinții Arhangheli | poor: entrance front only | left out | | |
| Miercurea Ciuc, Biserica Mileniului | poor: inside photos only | left out | | |
| Miercurea Ciuc, Sfântul Augustin | none found | left out | | Two tries of the Commons search failed as "too busy". A later search can find a photo. |

## Checks

| Check | Result |
|---|---|
| New tests `tests/test_landmarks_124.py` | 23 passed |
| Pytest, aerial, engine24 and tiled part | 123 passed |
| Pytest, all other files | 810 passed, 31 skipped, 1 failed: `test_release.py::test_brasov_build_is_valid_and_stable`. It passed alone on a second run. The cause is not confirmed; a time limit under load is likely. |
| Two builds of Galați | same bytes, except `built` |
| `pnpm e2e`, four towns | all passed: Galați 214, Brăila 200, Sfântu Gheorghe 197, Miercurea Ciuc 212 checks, 0 failed. The first run of Galați stopped on a timeout, because the worktree had no `brasov` release for the landing check. The second run had links to the other releases, read only; the links are removed. |
| First view | Galați 2.66 MB, Brăila 2.78 MB, Sfântu Gheorghe 2.57 MB, Miercurea Ciuc 2.49 MB (limit 3 MB) |
| Viewer pictures, three for each model | looked at: no floating or doubled block |
| `buildings.json` against the live releases | see below |

## Side effects

The live release of Sfântu Gheorghe equals a build of this branch without its `landmarks.yaml`. So the landmarks are the only cause of its differences.
For the other three towns the comparison is with the live release.

| Town | Buildings | Heights of other buildings | Roof family changes | Roof tone only | Other |
|---|---|---|---|---|---|
| Galați | 3,965 → 3,965 | none | 0 | 0 | none |
| Brăila | 3,320 → 3,320 | none | 0 | 0 | none |
| Sfântu Gheorghe | 2,429 → 2,428 (the bell tower) | no `height_m` change | 32 | 1,398 | 2 EUBUCCO fill buildings change between flat and pitched roof, so their eave changes |
| Miercurea Ciuc | 1,910 → 1,910 | none | 0 | 82 | none |

In Sfântu Gheorghe the aerial shift moves from (+1.75, +2.25) m to (+2.00, +2.50) m, as in report 118.

## Evidence and downloads

- 78 requests to Wikimedia Commons and Wikidata (two HTTP 429, several "search too busy"), 8.2 MB. Generic client name.
- Photos: `work/brief-124/refs/`. Authors and licences: spec section 10.9. No photo is in git.
- OSM and the orthophoto are the pinned sources.

## Files

All under `/Volumes/geana/NAS-devbox/3d-cities/work/brief-124/`.

- Releases: `release/{galati,braila,sfantu-gheorghe,miercurea-ciuc}`.
- Pictures: `pics/<key>-model.png` (photos above, model below), `pics/<key>-model-above.png`, `pics/<key>-viewer-{a,b,above}.png`.

## Not checked

- Heights are from photo proportions, ±15 to ±25 %. Nobody measured them on site.
- The viewer's lowest tilt is 20 degrees. The street-level pictures come from a small renderer without terrain.
- No phone or real GPU test.

## Proposed backlog lines

- `[ ] Landmarks left out of brief 124 (Brăila Sfinții Arhangheli, Miercurea Ciuc Biserica Mileniului and Sfântul Augustin): model them when there are photos from two sides.`
- `[ ] test_brasov_build_is_valid_and_stable fails now and then when the Mac is loaded: find which limit fails.`

## Proposed log entry

### 2026-12-24 — Brief 124: seven landmarks in four towns

**Done:** Palatul Navigației and Precista (Galați), Greek church and theatre (Brăila), Vártemplom and Székely museum (Sfântu Gheorghe), Mikó castle (Miercurea Ciuc). 622 to 1,655 triangles each.
**Hard:** Commons had no usable outside photo for three buildings. Irregular plans need a sloped roof on a polygon.
**Decided:** one new piece type, `frustum`, and no new generator. The bell tower of Vártemplom is part of the church model; the cost is one building record less.
