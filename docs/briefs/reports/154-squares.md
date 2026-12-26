# Report 154: squares that are not blank (2026-12-27)

## Summary

- **Viewer.** With the ground photo on, the plazas now take it as the terrain does (shader only, all towns, no rebuild). The viewer knows a plaza by its vertex colour.
- **Important for the overseer: the maps open in "Rețea", and the brief keeps "Rețea" as it is. So the opening view of a town does not change.** The change shows in the look "Normal". To put it in "Rețea" too is one line (`viewer/src/town.ts`, `setLook`). Try it with `?orthoplaza=mesh`; `?orthoplaza=0` switches the photo off.
- **Pipeline.** A detected crown may stand on a plaza. Bârlad +55 crowns, Buzău +77. No crown or patch was removed. All other layers and files are identical; only `manifest.json` differs.
- Both squares are less blank. Bârlad's Piața Victoriei now reads as a garden with trees. Buzău's Piața Dacia shows its planters and only a few trees.

## The rules

- Plaza in the viewer: same strength and saturation as the terrain. "Rețea", "Lut", photo off and towns without a photo: unchanged.
- Crown on a plaza: the existing crown detection, and it must pass both parts of the existing roof score (index at least 0.13 and texture at least 9.0). Elsewhere one part is enough. No limit was lowered.
- No crown centre within 0.5 m of a road, rail, tram track or water, or within 4 m of a mapped monument or memorial. Buildings as before.
- The plaza crowns are added after the gzip budget choice, so no other crown changes. No `town.yaml` key. Contract v2.67.
- A plaza also includes footways and paths (same colour and same list in the build).

## Numbers

| | Bârlad | Buzău |
|---|---|---|
| Crowns found on plazas and kept | 55 | 77 |
| Other crowns added / removed | 0 / 0 | 0 / 0 |
| Gzip of all GLB files | +484 bytes | +595 bytes |
| Largest growth of one tile | 0.07 % | 0.08 % |

- **Brașov frame time** (headless software GL, view of Piața Sfatului, "Normal", median of 48 orbit steps, 3 runs each): plain plaza 300, 324, 284 ms; photo 333, 319, 283 ms. No clear difference; the noise is as large as the change.
- **Brașov first view bytes:** the data is the same (no rebuild). The built scripts and styles grow from 271,821 to 271,905 bytes gzip (+84).
- **Checks:** `tsc` clean; Vitest 291 passed (before the last debug-flag edit, `tsc` after it); pytest 1,264 passed, 31 skipped (27 min); e2e `fixture` 174, `barlad` 227, `brasov` 334, no FAIL. Two builds of Bârlad: same bytes (only `built` in the manifest differs).

## Faults and what looks worse

- **Timișoara:** the paths in Piața Libertății/Unirii and the narrow pedestrian streets lose contrast. They were crisp beige strips; now they are pale grey (`timisoara-na-main.png`). This is the one case that looks worse. A width limit needs the geometry, not the viewer colour.
- **Leaned images and shadows of tall buildings** show on the squares: Cluj, beside the tower of St. Michael (`cluj-na-close.png`); Baia Mare, east of Turnul Ștefan (`baia-mare-na-close.png`). The model also casts its own shadow, so there are two.
- **Brașov** Piața Sfatului and **Sibiu** Piața Mare are better than the flat beige: paving, the ring of the fountain, tents and parked cars. Brașov stays pale and faint. No limit added.
- Cars show in Cluj, Sibiu and Miercurea Ciuc, as the brief accepts.

## Assumed

- "Monument" = `historic=monument|memorial`, `tourism=artwork`, `man_made=obelisk`. A monument that OSM does not map gets no protection.
- A crown on a footway is acceptable (a crown over a path).

## Not checked

- Towns with `trees: canopy_height` get no plaza crowns: that map has no detection score.
- Area scenes and other towns were not rebuilt. They get plaza crowns at their next build.
- No check on a real GPU or a phone. No check of a joined scene by picture.

## Releases, pictures, time

- Releases (built from a clean commit of this branch): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-154/release/{barlad,buzau}`. `thumb.webp` is a copy of the previous one.
- Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-154/pics/`. Names: `<town>-<variant>-<view>.png`. `nb`/`na` = "Normal" before/after; `rb`/`ra` = "Rețea" before and with `?orthoplaza=mesh`; `ob`/`oa` = opening view.
- No download, no request to an outside service, no new source or licence.
- Time (local, 2026-12-27): start 00:47; viewer and pictures to 00:57; builds 00:57 to 01:12 (two rounds, with a wait for another agent); tests 01:13 to 01:40; second build and frame time to 01:52.
