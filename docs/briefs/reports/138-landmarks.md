# Report 138: landmarks of Sibiu and Târgu Mureș (2026-12-25)

Branch `brief-138`. Nothing is pushed or uploaded. Evidence and numbers: `docs/specs/landmarks-ten-places.md`, section 34.
The ids of the brief for the two Sibiu churches, Brukenthal and Turnul Pielarilor are `building:part` ways. The models use the building outlines.

## Buildings

| Building | Triangles | Evidence | Verdict | Faults |
|---|---:|---|---|---|
| Sibiu, Catedrala Ortodoxă | 2,493 | OSM parts, 4 photos (front, towers, apse) | Very good. The brick stripes, two towers and domes read at town zoom. | Arch heads are angular. Long sides between towers and side arms are assumed. |
| Sibiu, Biserica Romano-Catolică | 667 | outline, 2 photos | Fair to good. Plain but recognisable with its tower and ridge turret. | The north-west side repeats the square side. Ridge and eave from photos, not from OSM. |
| Sibiu, its clock tower (a separate outline) | 536 | outline, the same 2 photos | Good. | Faces that no photo shows repeat the others. |
| Sibiu, Palatul Brukenthal | 812 | OSM parts and relation, 3 photos | Good from Piața Mare. Modest gain from above. | Rococo ornament not modelled. Rear and side fronts assumed. |
| Sibiu, Turnul Pielarilor | 226 | outline, 3 photos | Good. | All photos are from the street side. The garden faces repeat them. |
| Sibiu, Turnul Archebuzierilor | 262 | OSM parts, 2 photos | Good. | |
| Sibiu, Turnul Dulgherilor | 262 | OSM parts, 2 photos | Good. | The covered wall walk beside it is not modelled. |
| Târgu Mureș, Bastionul Porții | 282 | outline, OSM footway, 2 photos | Good. | Which face has the stair comes from one photo and the footway. |

The four small towers are under the 600 triangles of the brief. There is nothing more to draw at this scale.

## Not modelled

| Building | Reason |
|---|---|
| Sibiu, Turnul Olarilor | Only distant views. |
| Târgu Mureș, Palatul Prefecturii | 3 photos, all from the square side. The release already draws 79 OSM parts with the spire. |
| Târgu Mureș, Biserica din Cetate | 2 photos of one long side. The release already draws the OSM parts. |
| Târgu Mureș, Catedrala Înălțarea Domnului | 1 photo. |
| Târgu Mureș, Sinagoga Mare | 2 photos, both of the front. This is the largest remaining gap: the release draws one plain block. |
| Galați bishopric, Brăila water tower and Sf. Arhangheli | No photo was fetched: the 80 requests were used. No search for the outlines. |

## Releases

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-138/release/{sibiu,targu-mures}`. `thumb.webp` is the live one.

## Checks

| Check | Result |
|---|---|
| `pytest`, landmark files | 500 passed, 30 skipped |
| `pytest`, all other files | 573 passed, 1 skipped |
| Two builds of Sibiu | same bytes, only `built` in the manifest differs. Târgu Mureș was not built twice. |
| e2e | Sibiu 222 PASS, Târgu Mureș 220 PASS, 0 FAIL |
| First view (method of e2e step 13), live to new | Sibiu 2.63 to 2.79 MB; Târgu Mureș 2.44 to 2.44 MB; limit 3 MB |
| Buildings that are not models | Sibiu: 50 part records and one stray relation record left, 2,855 common records keep height and roof colour. Târgu Mureș: 4,185 records before and after, only the bastion changed. |
| Wikimedia Commons | 80 of 80 requests, 13.6 MB of 40 MB. Six searches returned "too busy"; category lists worked. |

## Assumed

- Which OSM part group is which wall tower: OSM gives no names. North-east = Dulgherilor, middle (square) = Olarilor, south-west = Archebuzierilor, from the photos.
- Floors are fixed numbers at the front-side ground.
- The frame of Brukenthal comes from one rectangular part: the minimum rectangle of the outline changes between 43.45 and 45.56 degrees.
- The 90 px miniatures (`atlas-icons.mjs`) were not rendered.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-138/pics/`: `<key>-sheet.jpg` (photos above, model below), `before-sibiu.jpg` and `after-sibiu.jpg`, `before-tm.jpg`, `after-tm.jpg`, `gate-court-a.png`.

## Proposed lines

Backlog:

- `[ ]` Sinagoga Mare, Catedrala Înălțarea Domnului, Palatul Prefecturii (Târgu Mureș), Turnul Olarilor (Sibiu): need photos of a second side.
- `[ ]` Galați bishopric, Brăila water tower and Sf. Arhangheli: find the outlines and photos from two sides.

Activity log:

### 2026-12-25 — Landmarks of Sibiu and Târgu Mureș (brief 138)
- **Done:** 8 `composed` models, 2 releases, not uploaded. 1,073 tests pass.
- **Hard:** The brief ids were building parts. The three wall towers have no names and share one outline relation.
- **Decided:** Buildings with photos of one side stay as they are, because a guessed facade is worse than the plain or OSM-part building.

## Second part: Galați and Brăila (2026-12-25)

`main` is merged into the branch first. Brief 124 already modelled Palatul Navigației, Precista, the Greek church and Teatrul Maria Filotti. This part adds five models. It replaces the last line of "Not modelled" and the second proposed backlog line above. Spec section 34.3.

| Building | Triangles | Evidence | Verdict | Faults |
|---|---:|---|---|---|
| Galați, Prefectura | 1,116 | outline, 2 photos used for shape (front, corner), 2 more | Very good. U plan, pavilions, merlons, clock gable and portals read. | Ornament not modelled. Rear wings are plain and assumed. |
| Galați, Biserica Romano-Catolică | 577 | outline, tower parts, 4 photos | Good. The two red spires and the apse are recognisable. | The two rounded bays of the outline stand out more than in reality, possibly. No photo shows them well. |
| Galați, Biserica Sfântul Nicolae | 812 | outline, 3 photos | Very good. White and yellow, tower and brick drum. | The apse is assumed. |
| Brăila, Biserica Sfântul Nicolae | 1,165 | outline, 4 photos | Very good. Clock tower and silver dome. | Stone carving not modelled. South side and apse assumed. |
| Brăila, Castelul de Apă | 1,378 | outline, 2 photos | Very good. The largest gain: before, it was a low red-roofed block. | The height (30.6 m) is assumed from photo ratios. |

Not modelled: Galați Episcopal Cathedral (outside the window), Palatul Poștei (front only), Brăila Sfinții Arhangheli (front only), Sinagoga Mare (all photos show the front).

Releases: `work/brief-138/release/{galati,braila}`. The build writes no `thumb.webp`; it is a copy of the live one.

| Check | Result |
|---|---|
| `pytest`, landmark files | 520 passed, 30 skipped |
| `pytest`, all other files | 574 passed, 1 skipped |
| Two builds of Galați and of Brăila | same bytes, only `built` in the manifest differs |
| e2e, one town after the other | Galați 211 PASS, Brăila 210 PASS, 0 FAIL |
| First view, live to new | Galați 2.66 to 2.74 MB; Brăila 2.78 to 2.85 MB; limit 3 MB |
| Records that are not models | Galați: 3,965 to 3,963 (the two church tower parts are gone), only the 3 models changed. Brăila: 3,320 records, only the 2 models changed. Photo layer and colours stay. |
| Wikimedia Commons | 65 of 80 requests, 13.2 MB of 40 MB |

Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-138/pics/`: `s-pref.jpg`, `s-rc.jpg`, `s-nic.jpg`, `s-nicb.jpg`, `s-wt.jpg` (photos above, model below), `before.jpg`, `after1.jpg`, `after2.jpg` (viewer, final releases).

Proposed backlog line, in place of the second one above:

- `[ ]` Brăila Sfinții Arhangheli, Galați Palatul Poștei, Târgu Mureș Sinagoga Mare: need a photo of a second side.

Proposed activity entry:

### 2026-12-25 — Landmarks of Galați and Brăila (brief 138, second part)
- **Done:** 5 `composed` models, 2 releases, not uploaded.
- **Hard:** The Commons search is often busy; category lists work.
- **Decided:** Buildings with photos of the front only stay as they are.

