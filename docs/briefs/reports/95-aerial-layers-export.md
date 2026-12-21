# Report 95: export of the aerial-derived layers for GISint (Brașov)

## Command and hook

```sh
cd pipeline   # with UV_PROJECT_ENVIRONMENT, UV_CACHE_DIR, UV_NO_SYNC=1, PYTHONPATH as in CLAUDE.md
uv run python -m pipeline aerial-export ../towns/brasov/town.yaml [--out <dir>]
```

- `--out` is the folder that gets `<town>/`. Default `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-layers/`, so the files land in `.../aerial-layers/brasov/`. (Choice: the brief text, read literally, gives `aerial-layers/aerial-layers/brasov` with the default.)
- The command runs the normal build up to the aerial stages (OSM, heights, landmarks, terrain, roof colour, trees, yard green; 3 minutes on Brașov), writes the files and returns. No roofs, no scene, no release.
- Hook (the only change to existing code, 7 lines): `pipeline/pipeline/build.py` line 145 (`AERIAL_EXPORT_HOOK = None`) and lines 354-355 (after the `aerial_green_step(...)` call in `_build_town`: `if AERIAL_EXPORT_HOOK: return AERIAL_EXPORT_HOOK(cfg, e0, n0, crs, osm_src, buildings, aerial_extra)`). `pipeline/pipeline/__main__.py` line 10 (choice list) and lines 46-50 (the command). New: `pipeline/pipeline/aerial_export.py`, `pipeline/tests/test_aerial_export.py`.
- A side file `<out>/aerial-stats.<town>.json` (shift field, building outlines within 400 m) feeds the picture and contact-sheet scripts. It is not part of the three layers.
- Trees validation text: the meta of `aerial-trees` takes it from `<out>/<town>.trees-validation.txt` when that file exists.

## Files (Brașov, date 20261221, photo fetched 2026-12-15, imagery 2017-2020)

Folder: `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-layers/brasov/`

| File | Features | Bytes | bbox (lon/lat) | SHA-256 |
|---|---|---|---|---|
| `aerial-green.brasov.20261221.geojson` | 1700 polygons | 1,508,622 | 25.572852, 45.630667, 25.605154, 45.653314 | 103908e05520e72474ad2add42dd9b790c80f4e800b3056e5561d4436d5b2d35 |
| `aerial-roof-colour.brasov.20261221.geojson` | 3538 points | 1,326,761 | 25.572884, 45.630826, 25.605069, 45.653247 | 7cdaa8b4d43dc94ef433a4b01d5e47ebe07f42db5006065d544b4f29ec3e3ee9 |
| `aerial-trees.brasov.20261221.geojson` | 9044 points | 2,849,638 | 25.572929, 45.630703, 25.605114, 45.653281 | 96f59dfd521c56d5cfedc0c75e26379b2eccd08309092d9acbb6b0d5b939f00d |

Each has its `.meta.json` beside it (keys of the contract plus `bytes`). All files are far under 20 MB. Three runs gave identical SHA-256 values (ids, order and bytes are stable).

- Ids. Green: `aerial-green:<sha1[:12] of "centroid lon|lat (6 decimals)|area in m²">`. Trees: `aerial-tree:<sha1[:12] of "lon|lat (6 decimals)">`. Roof: `osm:way/<n>` or `osm:relation/<n>`.
- Roof families: brun 1885, roșu 1095, gri 552, deschis 6. The viewer has no Romanian family names, so the names are new: roșu, brun, gri, deschis. `Cod culoare` is the tone of the family at the roof's lightness rank (`ramp_colour`), not a measured colour.
- Roof points: buildings with a trusted result only and an OSM id (way or relation). One point per OSM id.
- Trees are the crowns that the build adds to the scene: not near (3 m) an OSM tree point, not on OSM buildings, roads, forest, water or pitches. 9044 of 20068 raw crowns remain.
- Green: the yard green of the build (unmapped, outside buildings, roads, OSM green and forest). Simplified by 0.5 m, parts under 20 m² dropped (the build already drops under 25 m²). Polygons, holes kept.

## Position

The aerial stage fits the photo to the OSM outlines (scene shift, then a field of 150 m blocks) and reads crowns and green on a grid that removes this shift. So all three layers are in the OSM frame, as in the scene. The code measures no point error. The "about 2 m" in the notes is the brief's figure, not a measurement here.

## Checks

- Normal build of Brașov (`build --out .../work/brief-95/build-brasov`, 202 s) with the changed code: `overview.glb`, `buildings.json`, `layers.json`, `info.json` and all 25 tiles are byte-identical to `/Users/pax/xdev/l/3d-town/viewer/public/towns/brasov/`.
- Tests: full suite 690 passed, 31 skipped (20 min; no flake this time); new file 4 passed.

## Hand check of 100 crowns (seed 95, `random.Random(95).sample`)

Crops: 40 × 40 m of the pinned photo, centred on the shifted position (scene shift plus field), yellow circle = the crown, drawn 4 times larger. Sheets of 25 (5 × 5, numbered 1 to 100): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-95/sheet1.png` to `sheet4.png`; the picked ids are in `picked.json`; the scripts are `sheets.py` and `overview.py` in the same folder.

| Class | Sheet 1 | Sheet 2 | Sheet 3 | Sheet 4 | Total |
|---|---|---|---|---|---|
| Tree | 13 | 13 | 14 | 11 | **51** |
| Shrub or hedge | 3 | 5 | 3 | 4 | 15 |
| Grass or other green | 1 | 1 | 3 | 4 | 9 |
| Shadow or dark roof | 5 | 4 | 3 | 1 | 13 |
| Other (car park, grave field, road) | 1 | 0 | 1 | 2 | 4 |
| Unclear | 2 | 2 | 1 | 3 | 8 |

Share of trees: 51 % (unclear counted as not trees; at most 59 % if every unclear crop is a tree; 66 % to 74 % are some kind of green crown with shrubs). One person looked once at 80 × 80 px crops of a dark photo; the classes of shrub and tree are a judgement. Impression, not counted: the small circles (diameter 3 to 4 m) are mostly shrubs, shadows, roof edges and lawn; the large circles (over 6 m) are almost all trees.

## Overview picture

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-95/overview.png`: 600 m around Piața Sfatului, outlines, green polygons, crowns, roof points by family. Seen: green lies in yards, in unmapped strips along the west edge and in the large green block at the bottom right (the slope of Tâmpa, assumed); none on roofs or on streets or on the square. Roof points lie inside the outlines (the representative point; a few sit near a narrow edge). Crowns are scattered in yards and slopes; few lie in the dense old centre, as expected. Roofs are mostly brun and roșu, a few gri.

## What looks wrong

- The tree layer is 51 % trees by hand check; shadows and small shrubs make most of the rest. The meta notes say so. It is a candidate layer, not a tree register.
- 6 roofs only are "deschis"; the family looks under-used on a town with many pale roofs (not checked).
- The licence of the service stays open: the notes say the layers are not for publication until it is confirmed.

## Measured versus assumed

- Measured: the counts, bytes, SHA-256, bbox, the byte identity of the normal build, the hand-check table, three identical runs.
- Assumed: the position error of about 2 m (brief figure); the Romanian family names; that the shift-corrected position is the OSM frame (the build uses the same grid for the scene); that Brașov has a tile of the pinned photo for the whole 2.5 km (the build ran without error).
- Not done: no GISint repo change, no push, no network.

## For GISint

Copy from `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-layers/brasov/` (six files: three `.geojson` and three `.meta.json`; pin each by the SHA-256 in its meta). Code commit: ced2a08 or the commit that adds this line (see the branch head) (branch `brief-95` of `/Users/pax/xdev/l/3d-town`, worktree `.claude/worktrees/agent-aded61230b247a18a`).
