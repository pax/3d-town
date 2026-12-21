# Report 90: rampart profile for town walls (Alba Carolina)

Branch `brief-90`. Code: `pipeline/pipeline/walls.py` (`rampart_mesh`, `outer_sign`), `build.py` (`wall_setup`), tests `pipeline/tests/test_rampart.py`, values in `towns/alba-iulia/town.yaml`, contract v2.29.

## Keys as built
`walls.profile: wall | rampart` (default `wall`, bytes unchanged). Rampart keys: `height_m` (face, as before), `top_m` [6], `slope_m` [10], `earth_colour` [palette green], `step_m` [6, station step, the budget lever]; `colour` is the face colour. Alba Iulia: `height_m` 8.0, `top_m` 8.0, `slope_m` 16.0, `colour` #9C8B76, `earth_colour` #789860.
Mesh: 4 points a station (outer foot, outer top, inner top, inner foot); face, top, slope; end caps on open ends; no caps and no seam on closed rings; the bottom stays open (in the ground). Stations also stand on vertices that turn more than 15 degrees, so a bastion tip stays sharp. Per-vertex colours, flat shading, no NORMAL.

## Outer side
Rule: the side away from the length-weighted centroid of all rampart lines (Alba: local (118, 185) m). The sign is decided on the uncut parent line and carried to each tile piece, so neighbouring tiles agree. OSM: `two_sided=no` on 16 of the 46 ways, `yes` on 1, no tag on 29. OSM wiki (Key:two_sided, 1 request): a one-sided feature faces the way's right side; `two_sided=yes` marks both sides. It does not say which side is "outer" for a city wall. Check against the geometry rule: the right side is the outer side for 42 of 78 pieces (63 % of the length). So the wiki convention does not hold for this fort (ways were not drawn in a fixed direction); geometry is used. The wiki does not describe `two_sided=no`.

## Bank width (measured)
Pinned MApN orthophoto `p0_0.png` (0.5 m px, 3200 x 3200), with the OSM wall lines drawn over it. Boxes in pixels (x0-x1, y0-y1): A 1500-1900, 200-600 (north bastion and ravelin); B 1000-1400, 1500-1900 (south-west); C 1480-1980... as built: 1480-1880, 1980-2380 (south). At each bastion the grass bank between a face line and the next line inside it measures 23 to 24 m at right angles (A 24, B 23 and 23, C 24 m), the shadow strip on the outer line confirms the face stands on the outer side. Total 24 m = `top_m` + `slope_m`. The split is assumed (an image from above cannot show it): top 8 m, slope 16 m (1:2 for 8 m of height). Face colour kept at #9C8B76 (the face is a thin edge in the image). Earth colour: aerial grass median is about (77,105,90); I chose #789860 by eye on the screenshots. Aerial shift (+1.5 E, -4.5 N) was not applied to the lines: the overlay offset is under 5 m, small against 24 m.
Heights: still the assumed 8.0 m.

## Budget
First view (e2e, gzip, measured): 2.83 MB of 3 MB (was 2.72). Overview 548 KB (was 530). Estimated base 2.85 vs 2.73 MB. It stays under 3 MB, so `step_m` stays at 6.

## Tests and bytes
- Full pytest, once: 606 passed, 31 skipped (20 min). New file: 7 tests (square fort both windings: face outside, top flat at ground + `height_m`, 6 m top; watertight except the ground edge; open line caps, cut end open; outer side follows the centroid; cut piece keeps the parent's side; `tile_mesh` without profile equals the old ribbon).
- Byte checks, default profile against the main releases: Alba Iulia (`profile` absent, built before the yaml change), Sighisoara, Brasov: every file identical; only `manifest.json` differs (the `built` time).
- Two Alba Iulia rampart builds: identical except `manifest.json` (`built`).
- e2e `TOWN=alba-iulia` against my build: ALL PASSED (164 checks). It needed a read-only `brasov` link for the landing test; removed.
- A first bug (found by the square test): the face winding was inward when the outer side was the left one. Fixed with a flip.

## Pictures
In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-90/shots/`: `home-before|after.png`, `A1|A2-before|after.png` (north bastion, bearings 20 and 200), `C1|C2-before|after.png` (south bastion, bearings 60 and 240).
Seen: home view: before, thin brown ribbons on green; after, a green star of banks with a brick edge, readable as a fort from above, and clearly nearer to the aerial image. Close: the vertical masonry face on the outside, a flat grassed top, a long slope inside; the star outline stays sharp at the tips. Weak points: the banks are wide, so in places they bury a small building or trees at the inner foot (the terrain is a smooth DEM; the real inner level is higher); slope planes are flat green without texture; shading between faces shows hip-like creases at convex corners (strips overlap in one plane there; the depth buffer gives the right union).

## Measured versus assumed
Measured: bank widths, first view, byte checks, tests, centroid, two_sided counts. Assumed: face height 8 m, top/slope split, earth colour, that all lines are faces (here each of the nested lines does have its bank behind it), face at the mapped line (not offset by half a thickness). Not done: `thickness_m` is unused by the rampart profile.
