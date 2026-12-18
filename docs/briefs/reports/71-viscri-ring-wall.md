# Report 71 — Viscri ring wall (stopped after step 2)

Branch `brief-71`. **Stopped**: the target way is not thin, so the brief cannot give a wall as written. Labels: measured = a command gave it.

## 1. Look (measured, `read_osm` on the pinned Viscri crop)

- `way/342740062`: `building=yes, historic=castle, name=Zid fortificat, wikidata=Q16749640`. Closed way, valid Polygon, **no hole**, 42 vertices, area 779 m2, perimeter 302 m, bounding box 60 x 53 m.
- Mean width 2A/P = **5.16 m**. `THIN_MAX_M` is 4.0, so `is_thin` is **False**. Shape: a C-shaped band (5 to 10 m wide, with corner towers and an opening on the east side), not two parallel lines with caps.
- `walls.centreline(..., max_width_m=6)` gives one 109 m open line that does not follow the ring (the outline is about 150 m round on its middle). The centreline code is made for a thin strip; it does not fit this shape.
- The five `barrier=wall` lines (no `building` tag; ways 973245408 422 m, 399416147 47 m, 973245409 12 m, 973245407 5 m, 973245406 3 m) are open ways. They are ignored today because the town has no `walls:` and they lack `barrier=city_wall`.
- Neighbours: church `way/342740064` 257 m2 (width 7.0 m), `way/342740069` 86 m2 (4.6 m, not thin).
- Picture read: `work/viscri-66/pics/church2.png` (report 66). The outline is the inner band of roofed buildings; the beige oval outside it is the outer line. I did not make an orthophoto crop.

## 2. Done

- `features.split_features(..., wall_ids=())`: a listed id is a wall when `is_thin` accepts it; a listed id that is not found, not a Polygon, or not thin raises `ValueError` naming the id. Unlisted polygons are classified as before.
- `build.py`: passes `walls.polygons` from `town.yaml`.
- Contract v2.22: the one line was added.
- Test `test_a_listed_polygon_is_a_wall_whatever_its_tags_and_a_bad_id_is_an_error` (passes with the other wall tests: 5 passed).

## 3. Not done, and why

- Steps 3 to 5 (Viscri `walls:` block, rebuild, pictures, Sibiu and Râșnov byte compares): not done. With `walls.polygons: [way/342740062]` the Viscri build would stop with the error above, which is what the brief asks for a non-thin id. No other town has `walls.polygons`, so their output cannot change; I did not rebuild them. No full pytest run (only `-k wall`).
- Height and thickness values: not researched; no value was chosen.

## 4. Decision needed (owner)

The ring is a band 5 m wide. Options:
1. A separate, wider limit for listed polygons (for example 6 m) plus a new line rule for a C-shaped band: the middle line from an inner offset of the outline, or the outer boundary. It needs a new algorithm in `walls.py`, and a check by picture. About a day of small work.
2. Draw the wall from the open way `barrier=wall` 973245408 (422 m) and leave `342740062` a building: needs a key to read `barrier=wall` near a landmark (report 66 gap 3), and the identity of that line is not checked.
3. Remove `342740062` from the buildings (an exclusion list) and draw the wall by hand in the landmark model of the fortified church (spec first).

My advice: option 3 inside the fortified-church model; a 5 m band is a rampart with rooms, not a thin wall.

## Overseer decision (2026-12-19)

Not merged: the `walls.polygons` code. No town can use it: the only candidate is not thin. The outline `way/342740062` is a band 5 to 10 m wide with corner towers. In the brief 66 picture it covers the inner ring of roofed rooms, so a roof on it is probably right in kind (not checked against photos). The wrong parts are the roof form and the missing towers. They go to the fortified-church model (spec first), option 3 of this report. The ring stays a building until then.
