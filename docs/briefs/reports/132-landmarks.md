# Report 132: landmarks of Sinaia and Alba Iulia, the station of Constanța (2026-12-24)

Branch `brief-132`. Nothing is pushed or uploaded. Evidence and numbers for each building: `docs/specs/landmarks-ten-places.md`, sections 20 to 29.

## Buildings

| Building | Triangles | Evidence | Verdict | Faults |
|---|---|---|---|---|
| Castelul Peleș | 2,488 | two OSM outlines with 44 parts, orthophoto, 5 photos | Good. It reads as Peleș from each side. | Heights of the clock tower and the octagonal tower are from photos (±15 %). Carving, paintings and terraces are not modelled. |
| Pelișor | 1,386 | outline, 6 photos | Good. | The side with the porch is assumed. Heights ±20 %. |
| Biserica nouă (Sinaia Monastery) | 1,510 | 33 OSM parts, 13 photos | Good. | Window count assumed. |
| Cazinoul Sinaia | not modelled | 2 photos, both of one side | | The brief needs two sides. |
| Catedrala Sfântul Mihail | 942 | outline, orthophoto, 3 photos | Very good. | Window count assumed. |
| Catedrala Reîntregirii | 1,257 | OSM parts, 4 photos (shared with the next two) | Good. | The porch columns look thin from some angles. |
| Its bell tower | 686 | OSM parts, 1 close photo | Fair to good. | Weak evidence: one photo of the belfry. The other faces repeat it. |
| Galleries (Arhiepiscopia) | 1,604 | outline, orthophoto, the same photos | Good in plan. | Arcades of two wings are from photos; the other faces repeat them. |
| Batthyaneum | 609 | outline, 2 photos | Fair. It replaces one flat 28 m block. | The end with the church and the place of the chimney are assumed. |
| Gate of the citadel | not modelled | 3 photos of Poarta a IV-a: one face and the passage | | No second face. |
| Gara Constanța | 1,466 | outline with 10 parts, orthophoto, 3 photos, 2 EUBUCCO footprints | Fair to good. The vault, the end tower and the platform roofs read well. | The hall is from one winter photo (±25 %). The curved glass wing is simple. No clock face is visible at town zoom. |

The station was in OSM and in the release. The release named its parts "Constanța" and drew them as plain blocks. No building had the name "Gara Constanța".

## Releases

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-132/release/{sinaia,alba-iulia,constanta-port}`. `sinaia` and `alba-iulia` are built from the commits of their models. `thumb.webp` in each is a copy of the live thumbnail; render it again before an upload if the new models must show.

## Checks

- `pytest`, all files in four parts: 1,003 passed, 31 skipped, 0 failed. (The last station commit changed YAML, `town.yaml` and the spec; `test_landmarks_132.py` ran again after it: 36 passed.)
- Two builds: Sinaia and Alba Iulia give the same bytes; only `built` in the manifest differs. The port was not built twice.
- e2e: Sinaia 227 PASS, Alba Iulia 217 PASS, port 254 PASS. 0 FAIL. The first Sinaia run had one console error on a tile while I rebuilt the release under it; the repeat run passed.
- First view: Sinaia 2.93 MB of 3 MB (about 0.1 MB more than live, estimated), Alba Iulia 2.69 MB, port 4.06 MB of 8 MB (area limit).
- Heights of the other buildings: equal in all three towns.
- Colours, Sinaia: no other building changed. Alba Iulia: no other building changed.
- Colours, port: 732 roofs differ from the live release; see fault 1.

## Faults and open points

1. **Port roof colours.** A first build without the two skipped footprints had 226 differences from live, all but 3 of them of 1 or 2 units. The likely cause is the colour code that changed after the live build (audit item 5); this is not proven. With the two footprints skipped, 732 roofs differ: most by 1 or 2 units, 137 by 3 to 8, 25 by more, 12 change family, 9 lose a colour and 1 gets one. The skip changes the set of buildings that the aerial stage ranks and fits. A small change in `build.py` (apply the skip to the drawing only) would remove this part; I did not change the engine.
2. **Two blocks left the port scene** (EUBUCCO `9c24fdfe80f54fd4-0`, `9f83362ad4bc4c39-0`). That they are platform roofs is assumed from their place and shape.
3. **Sinaia first view** has 70 kB of room left.
4. A round object about 10 m high stands in the south garden of Peleș. My model does not draw it. It is probably the OSM fountain `way/242627786`; I did not check the live release.
5. The 90 px miniatures (`atlas-icons.mjs`) were not rendered.
6. Commons: 80 of 80 requests used, 15.5 MB of 40 MB.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-132/pics/`: `<key>-sheet.jpg` (photos above, model below), `viewer-sinaia.jpg` (Pelișor and the church), `viewer-alba.jpg`, `viewer-final.jpg` (Peleș and the station).

## Proposed lines

Backlog:

- `[ ]` Cazinoul Sinaia and one gate of the Alba Carolina citadel: need photos of a second side (owner photos are enough).
- `[ ]` Port: apply `eubucco_fill_skip` for platform roofs without a change of the aerial pool (roof colours drift).
- `[ ]` Sinaia: the first view is 2.93 MB of 3 MB.
- `[ ]` Engine: an OSM `building=yes` with `height=0.4` gets the default 11.5 m (two objects in the garden of Peleș).

Activity log:

### 2026-12-24 — Landmarks of Sinaia and Alba Iulia, the station of Constanța (brief 132)
- **Done:** 9 `composed` models, 3 releases, not uploaded. 1,003 tests pass.
- **Hard:** OSM maps Peleș as two outlines; the first model left the south range standing twice. EUBUCCO extruded two platform roofs of the station to 10 and 12 m.
- **Decided:** Cazinoul and the citadel gate wait for photos, because a guessed facade is worse than a plain block. The two platform footprints go to `eubucco_fill_skip`; cost: small colour changes in the port.
