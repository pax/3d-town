# Report 45 — Audit of the roof hints that nobody compared with the photo

Result: the 20% rule did not fire. No code change. No rebuild.

## Method

- I took the 100 buildings of brief 44 that have no `<fid>.png` (Cluj 79, Brașov 14, Timișoara 7).
- Outlines come from the pinned OSM crops in `work/<town>/crop-*.osm`, read with `read_osm` (the polygon of the OSM id, before the pipeline repairs it).
- Photo: pinned MApN tiles, shifted by `manifest.stats.aerial.shift_m`. Each cell shows 80 m at 3 px per metre (not 4: a 6 x 4 sheet of 1440 px gives 240 px cells). The outline is cyan.
- I judged every building by eye, inside its outline. Doubtful cases were enlarged (60 m at 8 px per metre) in `zoom-<town>-<n>.png`.
- The verdicts are in `docs/calibration/roof-hint-audit.csv`.

## Tally (judged by eye)

| town | row | pitched | flat | mixed | unclear |
|---|---|---|---|---|---|
| cluj | tall_block | 48 | 0 | 8 | 1 |
| cluj | area | 16 | 0 | 2 | 0 |
| cluj | levels | 3 | 0 | 1 | 0 |
| brasov | area | 4 | 0 | 1 | 1 |
| brasov | levels | 7 | 0 | 0 | 0 |
| brasov | tall_block | 0 | 0 | 1 | 0 |
| timisoara | area | 2 | 0 | 1 | 0 |
| timisoara | levels | 0 | 1 | 0 | 0 |
| timisoara | tall_block | 3 | 0 | 0 | 0 |

Only Cluj tall_block (56 judged) and Cluj area (18 judged) reach 10 judged buildings. Flat is 0% in both. Even with mixed counted as flat, the shares are 14% and 11%, below 20%.

## Flat and mixed cases

- Flat: timisoara 64 (no name; levels row, 278 m2): a panel block tower. Its roof is flat with equipment. The outline also covers the wall. One clear case; no override added.
- Mixed (a pitched part with a flat grey or white part, or a parapet):
  - cluj 48, 409, 276, 299, 582, 626, 1211, 1213, 335 (no name)
  - cluj 309 (Universitatea Babeș-Bolyai)
  - cluj 1614 (Direcția Generală Poliția Locală)
  - brasov 430 (no name), brasov 3 (Cercul Militar)
  - timisoara 1221 (no name)
- Unclear: cluj 317 (old roofs in shadow), brasov 5709 (cluttered, shadow).

In the mixed cases the pitched part is the larger part, except cluj 276 (mostly grey flat roofs) and brasov 3 (flat middle, tile ends). A pitched roof on such a building is wrong in part, but the rule cannot tell the parts apart.

## Sheets

`/Volumes/geana/NAS-devbox/3d-cities/work/roofaudit-45/`: `cluj-tall_block-1..3.png`, `cluj-area-1.png`, `cluj-levels-1.png`, `brasov-area-1.png`, `brasov-levels-1.png`, `brasov-tall_block-1.png`, `timisoara-area-1.png`, `timisoara-levels-1.png`, `timisoara-tall_block-1.png`, and the enlargements `zoom-cluj-1..3.png`, `zoom-brasov-1.png`, `zoom-timisoara-1.png`.

## Not judged or not verified

- The verdicts are one eye, one pass. No second reader.
- Shadows and the 0.5 m pixel hide ridges; "pitched" means tile colour and slope shading, not a measured ridge.
- Some outlines are shifted by 1 to 3 m against the photo (large courtyard blocks); I judged the roof under the outline, not the outline fit.
- I used the OSM polygon, not the merged footprint of the pipeline (parts attached). Brasov 3 and a few big blocks may have parts that the outline omits.
- The 47 buildings with a `<fid>.png` in brief 44 were not re-judged.
- I did not compare the 3D model with the photo; only the photo with the outline.
