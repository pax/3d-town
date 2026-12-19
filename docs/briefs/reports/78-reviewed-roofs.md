# Report 78: reviewed roofs in `overrides/heights.json`; Corvin Castle first

Branch `brief-78`. Date 2026-12-19. Details of the values: `docs/research/corvin-castle-heights.md`, section "Roofs, brief 78". Spec: `docs/specs/roofs.md` section 11. Contract: v2.28 (proposed; v2.27 was taken by brief 84).

## Done

- Keys on an entry of `heights.json`: `roof_shape` (cone, pyramid, hip, gable, flat), `roof_pitch_max_deg` (20 to 80), `roof_colour` (`#rrggbb`). A bad value stops the build. `height_m` may be left out (roof-only entry; the height chain runs as usual).
- Colour: wins over aerial and palette. Record gets `roof_colour`, `roof_family` (nearest palette tone in Lab), `roof_source: {method: "override"}`, `roof_palette`.
- Pitch cap: replaces the pitch of the rule row. With `eave_m` and a roof key, the generic 6 m rise cap does not apply. A colour-only entry leaves the geometry and the cap alone (test).
- Tests: 6 new (4 in `test_roofs.py` plus the fallback and colour-only cases, 1 in `test_heights.py`). Full suite: 587 passed, 31 skipped (20 min).
- Byte check: Sibiu and Brașov rebuilt into the work disk: identical to the releases in the main checkout, except `manifest.built` and `thumb.webp` (not made by the pipeline). Two Hunedoara builds: identical except `manifest.built`.

## Decisions and deviations

- Pyramid on the gate tower does not work: the outline has a notch, no single apex tiles it. The rule table builds the tower roof; the 70 deg cap lifts the tower cap, so the apex is 34 m (pitch 65.6). It reads as a steep hip. A real spire needs a landmark model. Not done (outside the brief).
- `hip` on a row or tower outline only relabels the shape (`hipped`): the skeleton already is a hip roof. My first version built a second skeleton and changed the pitch of Aripa Matia.
- Roof-only entries and colour on all 17-minus-1 outlines: the brief asks for "the castle tile colour" on towers by analogy. I also gave it to the five unidentified or hidden outlines (assumed), because the aerial stage painted them grey and the photos show tile everywhere. Reversible: delete the five entries.
- Colour value: median of all orange tile pixels of four red roofs in photo A, not of the lit half only (the lit half clips at 253 in red: pale pink). Measured.
- Viewer not touched. Follow-up needed: `labels.ts` and `colourSource` in `town.ts` treat `override` as "neighbour roofs, from the orthophoto". It should say "reviewed colour".

## Hunedoara table

| way | outline | shape | eave / apex (m) | colour | label |
|---|---|---|---|---|---|
| 253868802 gate tower | 9 vertices, notch | tower roof (pyramid wanted), cap 70 | 22 / 34 | `#cd8864` | eave published, apex photo, colour photo |
| 253875244 Buzdugan | round | cone, cap 78 (72.8 deg) | 18 / 30 | `#d29f6a` | eave photo, apex published, colour photo |
| 253875243 Sala Cavalerilor | skeleton | unchanged | 15 / 21 built | `#cd8864` | photo |
| 253876966 Aripa Matia | skeleton | hipped (label) | 10.5 / 16 | `#cd8864` | photo |
| 253898597 Galeriile Neboisa | skeleton | unchanged | 9 / 14.4 | `#cd8864` | photo |
| 253898599 Turnul Neboisa | square | pyramidal, 53.4 deg | 20 / 28 | `#cd8864` | photo |
| five round towers (253875245, -46, 253889752, 253898600, -01) | round | cone (same geometry) | unchanged | `#cd8864` | assumed (analogy) |
| five unidentified (253876968, -69, -71, 253889753, -54) | skeleton / tower | unchanged | unchanged | `#cd8864` | assumed |
| 253876970 east wall | flat | unchanged | 8 / 8 | none | |

## Changed records (16 of 2389, all castle outlines; groups and all other records identical)

225, 226, 227, 228, 229, 230, 231, 232, 234, 235, 236, 237, 244, 245, 246, 247. Geometry changed on 225 (apex 31.4 to 34.0, pitch 60 to 65.6), 227 (eave 23.57 to 18, pitch 60 to 72.8), 230 (label only), 245 (shape tower to pyramidal, pitch 59.2 to 53.4). The rest: colour, family, source, note.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-78/shots/`: `hunedoara-before-*.png` and `hunedoara-*.png` for `castle` (b30 p50 z3 c=-606,245), `castle-opposite` (b210), `north-close` (b0, p20, z7) and `north-close-180` (b180); `commons-photo-A.jpg` is the photo. Builds: `.../brief-78/hunedoara-new/` (final), `hunedoara-2/` (second build).

What reads: the castle is orange now, not grey; Buzdugan is a tall ochre cone on a short drum (before: a squat grey cone); the courtyard roofs and the round towers read as tile. What does not read: the gate tower is a steep hip, not the pyramid spire of the photo; walls are flat grey blocks with window dots, with no timber gallery under the gate roof; the two curtain-wall bastions of the photo (crenellated, brick) are plain drums with cone caps; the tile colour is light and flat compared with the photo.

## Measured versus assumed

Measured: pixel medians (colour), the drum eave of Buzdugan (photo scale 24 px/m), byte checks, test counts, the notch (triangle areas 177.5 against 172.0 m2). Assumed: the tile of the ten unphotographed outlines; the far Neboisa tower has the same tile; the roof families (`brown` for all: the colour is a light orange, nearest tone brown). Not changed: `town.yaml`, backlog, activity log, viewer.
