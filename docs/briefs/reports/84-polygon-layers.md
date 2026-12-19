# Report 84: polygon layers as lines on the terrain (contract v2.27)

Branch `brief-84` (from local `main`). No merge, no push, no upload. Builds are in `/Volumes/geana/NAS-devbox/3d-cities/work/layers-84/`. Screenshots are in `.../layers-84/shots/` (not in git).

## What changed

- `pipeline/pipeline/layers.py`: `POLYGON_LAYERS` (`uat-ancpi`, `protected-areas`, `neighbourhoods`), `polygon_record`, `polygon_layer`. The boundary of each polygon is clipped to the town box (the box edge is not a boundary), simplified to 2 m, sampled every 5 m or less, draped at terrain + 1.5 m. A polygon that holds the whole box and has no line goes to `around`. `label` is the representative point of the clipped polygon when it lies more than 30 m inside the box. The simplification grows to 5 m when the lines of a layer exceed 100 KB gzip (never needed here). A Point feature in `neighbourhoods` is skipped and counted in the log; a non-polygon feature in the two other layers stops the build.
- Per-layer `changes` text in `manifest.sources` (message of the coordinator): `point_changes` names only the join rules that a feature can use; polygon layers say "Contururi decupate la oraș, simplificate la 2 m și așezate pe teren". Licence strings are unchanged. Unit test added.
- `viewer/src/layers.ts`: lines (`LineSegments2`, 3 px), text tags (DOM, one per `label`), card on a tag click (same card as a pin; no "poziție" line), "în: ..." line in the switch. A polygon feature gets `xz`/`y` from its label (else first vertex) at load, so the search and the camera work without a change in `main.ts` or `search.ts`.
- `viewer/scripts/e2e.mjs` (layers section): the pin limit check skips polygon layers; new checks for segments, no fid/point, `în:` line, tag click and card, console errors.
- `towns/brasov/town.yaml`, `towns/sibiu/town.yaml`: the three ids added to `layers:`. `pipeline/sources.lock.json`: pins for the three layers (extent `ro`). The main checkout's lock file has the same sha256 before and after `layers-pin` (I could not run `git -C` on it: the tool refuses git outside the worktree; I compared `shasum`).

## Numbers (pinned `ro` files; town box = scene square with buffer)

| Town | Layer | Features with lines | In `around` | Line vertices | Labels | Lines gzip (own) |
|---|---|---|---|---|---|---|
| Brașov | uat-ancpi | 0 | 1 (Brașov, SIRUTA 40198) | 0 | 0 | 22 B |
| Brașov | protected-areas | 3 | 0 | 1743 | 3 | 10 134 B |
| Brașov | neighbourhoods | 10 | 0 | 3262 | 10 | 30 285 B |
| Sibiu | uat-ancpi | 0 | 1 (Sibiu, 143450) | 0 | 0 | 22 B |
| Sibiu | protected-areas | 0 | 0 | 0 | 0 | 22 B |
| Sibiu | neighbourhoods | 2 | 0 | 371 | 2 | 3 221 B |

UAT boundaries that cross a town box: none for either town. Each box lies inside its own UAT (listed in `around`). So `uat-ancpi` draws nothing at both towns; it shows only the "în: Brașov" / "în: Sibiu" line. Brașov protected areas: Muntele Tâmpa nature reserve (RONPA0272) and the Natura 2000 site Muntele Tâmpa (ROSAC0120) share the same outline in the box; Stejerișul Mare (RONPA0273) is a second reserve. 1328 Point features of `neighbourhoods` skipped at each town.

`layers.json` size (main build vs this branch; the point layers are byte-identical to main, checked as JSON):

| Town | Raw | Gzip |
|---|---|---|
| Brașov | 718 502 -> 837 407 B (+118 905) | 162 797 -> 204 931 B (+42 134) |
| Sibiu | 322 001 -> 331 035 B (+9 034) | 71 201 -> 75 240 B (+4 039) |

All layers are far under the 100 KB gzip budget for a 2.5 km town: the 5 m fallback did not trigger.

## Anti-flicker choice

A height offset of 1.5 m in the data (terrain + 1.5 m at each sampled vertex, 5 m spacing), with the depth test on and `depthWrite` off. Why: `polygonOffset` does not apply to WebGL lines; a drawing order without a depth test would draw the lines over the roofs (the spec says under the roofs); the offset is one number and costs no code. Looked at: Tâmpa foot from tilt 15 and 20, no gaps or flicker in the screenshots; the line follows the slope and goes behind tree crowns and roofs. I did not measure the gap between the line and the coarser overview terrain, and I did not look at a moving camera.

## Checks

- `uv run pytest -q` alone: 584 passed, 31 skipped (run before the small `changes` edit). After that edit: `tests/test_layers.py` 11 passed; the full suite was not repeated (20 minutes).
- `pnpm build`: ok (strict tsc). `pnpm test`: all passed (85 before, plus 2 new).
- Byte identity: two builds of each town (`-a`, `-b`, `-c`) differ only in `manifest.json` (`built`, and in `-c` the `changes` texts). Every `.glb`, `buildings.json` and `info.json` of Brașov and Sibiu is identical to a build from `main` (worktree of `main` built into `sibiu-main`, `brasov-main`). `manifest.json` differs from main only in `files.layers`, `sources`, `built`. A town without polygon layers has no layer change: no other town has a `layers:` line, so no `layers.json` exists to compare (not testable beyond that).
- e2e `TOWN=brasov`: 193 PASS, ALL PASSED (final build `brasov-c`, includes the new polygon checks and the first-view checks). `TOWN=fixture`: 108 PASS, ALL PASSED.

## Screenshots

`/Volumes/geana/NAS-devbox/3d-cities/work/layers-84/shots/`: `brasov-home`, `brasov-uat`, `brasov-protected`, `brasov-neigh`, `brasov-all-polygons`, `tampa-low` (c=320,350 tilt 20), `tampa-low-b` (tilt 15, line along the slope foot), `brasov-card` (card of Muntele Tâmpa), `brasov-menu`, `sibiu-neigh`, `sibiu-menu`, `brasov-card-nolayer`. All read. Notes: at the home view only the neighbourhood lines and tags show (the protected area lies out of view); the tags "Piața Sfatului" x2 are two Overture features; the short white segment at the bottom of `brasov-card` is also in `brasov-card-nolayer`, so it is not a layer.

## Problems to send to GISint

1. `uat-ancpi`: the feature title has no type ("Brașov", "Sibiu"); the field `Tip` holds it. The spec example says "Municipiul Brașov". Give a `kind_label` or a title with the type.
2. `protected-areas`: no `kind_label`; the card shows only the layer title. Two features with the same title and outline at Tâmpa (RONPA0272 reserve, ROSAC0120 Natura 2000 site), so two cards and a double line.
3. `neighbourhoods`: duplicates by title at Brașov ("Piața Unirii" x2, "Piața Sfatului" x2, micro-areas of 4 to 96 vertices). The Brașov file (8) and the Sibiu file (5) exist, but `layers-pin` picked `ro` (1961 features): the `bbox` in the town meta file is the data bbox and is a little smaller than the town box, so coverage is under 99.5 %. The result is equal or larger, so I left `pick` as it is. The `ro` file mixes 1328 Point and 633 polygon features.
4. `neighbourhoods` title for a sub-zone: "Piața Sfatului" is a square, not a neighbourhood; fine as data, odd as a label.

## Assumed or not checked

- Assumed: a polygon layer is one whose id is in `POLYGON_LAYERS`; point layers that hold polygons (via `_parts`) keep their old behaviour (byte identity with main).
- Assumed: the label (DOM tag) is hidden only behind the camera or off screen, not by buildings. A label can show through a roof.
- Pre-existing, not changed: in a schema-1 release (Sibiu) the first view never ends until an input event, so `layers.json` loads only after the first input (`main.ts`, `endFirstView`). The e2e for Sibiu would need a key press; my screenshot script presses Shift.
- Not checked: a phone viewport, a touch tap on a tag, a camera in motion (tag follows `onChange`; a frame of lag is possible), the ortho camera, link key `l=` with polygon ids in an old release (ids unknown to the release are ignored as before), polygon layers in towns other than Brașov and Sibiu, a polygon with holes (the boundary includes hole rings; not seen in this data).
- The e2e `TOWN=sibiu` was not run.

## Proposed backlog and activity lines

- Backlog: `[x] Brief 84: polygon layers as lines (v2.27) for Brașov and Sibiu` ; `[ ] Add the three polygon layers to the other towns (pin and build)`; `[ ] GISint: type in UAT title, kind_label for protected areas, duplicate neighbourhoods, town-extent bbox (report 84)`; `[ ] Viewer: first view never ends in schema 1, so layers.json loads late`.
- Activity: "Brief 84: polygon layers. Brașov +42 KB gzip, Sibiu +4 KB gzip in layers.json; 2 m simplification, 1.5 m height offset against flicker; no UAT boundary crosses either box."
