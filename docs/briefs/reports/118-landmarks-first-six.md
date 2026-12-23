# Report 118: landmark models for the new places, first six

2026-12-23. Branch `brief-118`. Code and releases from commit `8843f35`. Spec: `docs/specs/landmarks-ten-places.md`.

## Summary

- Five of six buildings have a model. Onești cathedral is not modelled: the brief found no photo of it.
- All five use one new generator, `composed`. A model is a list of pieces in `landmarks.yaml`. A new landmark needs no new Python.
- One check did not pass as written. Some roofs of other buildings change colour in the three rebuilt towns (see "Side effect").

## Buildings

| Building | Evidence | Triangles | Verdict |
|---|---|---|---|
| Iași, Palatul Culturii | good: OSM outline and courtyards, 4 photos; tower height from an OSM tag | 1,785 | Clearly recognisable. No ornament, no roof cresting. Dormers are flat marks. The clocks and the tower are plainer than the real ones. |
| Târgu Mureș, Palatul Culturii | good: OSM parts, 5 photos | 2,158 | Recognisable by the tiled roof and the four colour bands. Flat bays where the real ones are polygonal. The mosaic is a gold panel. No lettering. The rear is assumed. |
| Sibiu, Catedrala Evanghelică | good: published height, OSM parts, 3 photos | 2,182 | The best likeness. The spire pattern is diamonds, not the real pattern. Clock faces are plain discs. No tracery. |
| Sibiu, Turnul Sfatului | good: OSM parts and height tag, 3 photos | 606 | Recognisable. The dome profile is approximate. The gate house is schematic. |
| Iași, Turnul Goliei | good: published height 30 m, 3 photos | 752 | Recognisable. The real walls have a slight batter; the model walls are vertical. |
| Onești, Catedrala Ortodoxă | poor: no photo, unclear orthophoto | — | Left out. The release keeps the 48 m block. |

## Checks

| Check | Result |
|---|---|
| Pipeline tests | 903 passed, 31 skipped (two parts: 796 + 31 skipped, then 107 for aerial, engine24, tiled) |
| `pnpm e2e` for Iași, Târgu Mureș, Sibiu, Onești | all passed |
| First view (e2e) | Iași 2.79 MB, Târgu Mureș 2.44 MB, Sibiu 2.63 MB, Onești 2.85 MB (limit 3 MB) |
| Two builds of Sibiu | same bytes, except `built` |
| Sighișoara, old code against new code | same bytes, except `built` and `code` |
| Changes in `buildings.json` | not only the modelled buildings; see below |

## Side effect: roof colours of other buildings

The aerial stage fits the orthophoto shift on all building outlines (`aerial.apply_roof_colour`).
A landmark removes outlines (OSM parts) from that set. The shift then moves by 0 or 0.25 m in each axis, and other roofs sample other pixels.

| Town | Shift before → after (m) | Roofs with another colour family | Other changes |
|---|---|---|---|
| Iași | (0.75, −0.50) → (0.75, −0.75) | 13 of 3,872 | none |
| Târgu Mureș | (1.00, −1.00) → (0.75, −1.00) | 37 of 4,185 | the city hall part `way/585976474` changes from a flat roof to a pitched roof (`aerial_tile`) |
| Sibiu | (−0.75, −1.50) → (−0.50, −1.25) | 81 of 2,905 | none |

Many more roofs change their tone by one or two levels of a channel. No height changes. A build of Sibiu with the old code equals the present release, so the landmarks are the only cause.
The fix is in `build.py` and `aerial.py`, outside the folders of this brief. It changes bytes of other towns. A fit on the outlines before `apply_landmarks` is the likely fix (not tested).

## Downloads

57 requests to Wikimedia Commons, Wikipedia and Wikidata, 8.0 MB. One request got HTTP 429. No other source.
The requests used a generic client name.

## Files

- Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-118/release/{iasi,targu-mures,sibiu}`. Onești is unchanged (`release-2312-ten/onesti`).
- Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-118/pics/`. `*-street.png` shows two photos above two renders of the model alone. `*-viewer-*.png` are viewer pictures. `0-before-all.png` shows the old state.
- Photos and their authors: spec section 9.

## Not checked

- The viewer cannot look from the street: its lowest tilt is 20 degrees. The street-level renders come from a small renderer in the scratchpad, without terrain.
- Most heights come from OSM tags or from photos with ±10 to ±20 % error. Nobody measured them on site.
- The count of windows, arches and dormers is assumed.
- No phone or real GPU test. The e2e runs use software GL.
- The pictures of the Iași palace from above were made before the Golia commit. The palace did not change after it.

## Proposed backlog lines

- `[ ] Aerial shift fit: use the outlines before apply_landmarks, so that a new landmark does not change other roof colours.`
- `[ ] Onești cathedral: model it when there are photos from two sides.`
- `[ ] Landmark pictures: a street-level camera in the viewer or in the preview tool.`

## Proposed log entry

### 2026-12-23 — Brief 118: five landmarks and the `composed` model

**Done:** Iași Palace of Culture and Golia tower, Târgu Mureș Culture Palace, Sibiu Lutheran cathedral and Council Tower. 606 to 2,182 triangles each.
**Hard:** a new landmark moves the aerial shift by 0.25 m and changes roof colours elsewhere in the town.
**Decided:** one YAML-driven generator instead of five functions. The cost: long YAML files. Onești stays a block, because there is no photo.
