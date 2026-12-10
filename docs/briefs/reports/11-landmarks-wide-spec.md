# Report 11 — Landmark specs for the wider scene

Brief: `docs/briefs/11-landmarks-wide-spec.md` · Date: 11 December 2026 · Author: Opus (subagent)
Branch: `worktree-agent-abb814deba0a3af29` (not pushed).

## Result

`docs/specs/landmarks.md` has a new Part 2 (§7–§16) after §6. §1–§6 are unchanged.

| § | Content |
|---|---|
| 7 | Common rules: evidence, frames and guards of the six outlines, the new key `axis_fold`, the new primitive `loft`, the composites `arch` and rotated box, the budget |
| 8 | Polish of Casa Sfatului (onion, lantern, ball, round arches) and Biserica Neagră (apse roof, apse buttresses, one more suppressed way) |
| 9–14 | Turnul Alb, Turnul Negru, Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae, Poarta Șchei: facts with labels, decomposition table, what a visitor must recognise, what to omit |
| 15 | Further candidates in the 2 × 2 km square; the INP scans of the eight landmarks |
| 16 | Sources |

| Landmark | OSM outline | Top | Source of the top | Main shapes |
|---|---|---|---|---|
| Turnul Alb | way/560348172 | 17.0 m | photo (door at the published 5.4 m as the scale); inside the published 14–20 m | D-shaped white prism, solid rim, glass lid, 3 + 1 red-roofed bartizans |
| Turnul Negru | way/270789259 | 13.9 m (masonry 11.0 m) | published 10.6 m and OSM 11 m; glass roof from the photo | tapered stone frustum, glass band, wide low glass pyramid |
| Poarta Ecaterinei | way/39201232 | 25.0 m | photo (OSM face width as the scale; the arch checks against the published 3.80 m) | white box, stone base, round arches, central spire, 4 corbelled corner turrets with cones |
| Bastionul Țesătorilor | way/37576374 | 23.0 m | photo (OSM side length as the scale), ±15 % | lower outer wall with pent roof, ring walls with galleries, ring roof (`loft`) around an open courtyard, 3 square towers with pyramids |
| Biserica Sfântul Nicolae | way/272882595 | 46.5 m | photo (person in a second photo as the scale, tilt-corrected), ±15 % | long church prism, gable roof, east half-cone, clock tower with 3 clocks, main tower with 4 pinnacles and a needle spire, 2 front turrets, 3 tiled-cone turrets |
| Poarta Șchei | way/39201270 | 12.0 m | photo (OSM width as the scale) | ochre box, low hipped roof, attic block, 3 round arches on each face |

## Measured

- Frames of the six outlines from the pinned PBF (area, angle, centroid, rectangle ratio): §7.2. The frames of Part 1 reproduce exactly (755.1 m², −65.43°; 1,803.4 m², +18.64°).
- No `building:part`, relation or other closed way inside any of the six outlines.
- The Biserica Neagră apse is a circle of r 8.67 m (residual 0.01 m), centre `u 36.43`, `v −0.36`, sides 3.73 m: about half of a 14-sided polygon, not of a 16-sided polygon.
- A new OSM way on the Black Church tower: way/1552524394 (`man_made=tower`, `height=56.5`, no `building`).
- Passages from OSM `building_passage` ways for both gates; arch positions follow them.
- Terrain relief under the outlines (GEDTM30): 0.5 … 3.5 m; Bastionul Țesătorilor is outside the window.
- Photo heights: Casa Sfatului lantern and onion; all heights of Poarta Ecaterinei, Bastionul Țesătorilor, Biserica Sfântul Nicolae, Poarta Șchei; the Turnul Alb wall top. Each with the photo, the scale and its basis in the spec.
- Bytes per landmark triangle: 102 (from report 04b numbers).

## Published

- Turnul Alb: 14–20 m, width 19.2 m, door at 5.4 m, 5 levels, 4 balconies (ro.wikipedia).
- Turnul Negru: 10.6 m, base 50 m², glass roof (ro.wikipedia).
- Poarta Ecaterinei: 9.2 × 8.3 m, arches 3.80 and 4.10 m wide, 3 levels, 4 turrets, five spires (ro/hu/de.wikipedia, Nussbächer 2009).
- Bastionul Țesătorilor: hexagonal, 1,616 m², 4 levels, two guard towers, three turrets (ro.wikipedia).
- Biserica Sfântul Nicolae: tower layout and chapels (ro/en.wikipedia, ceasuripentruromania.ro). No dimensions.
- Poarta Șchei: three arches, 1827–1828 (ro.wikipedia). No dimensions.
- No Wikidata height for any of the six.
- INP scans: all eight landmarks, CC BY 4.0, downloadable flag true (Sketchfab API, 2026-12-11).

## Conflicts and choices

| Item | Values | Chosen | Why |
|---|---|---|---|
| Turnul Alb width | 19.2 m (published) / 16.05 m (OSM) | OSM | the model must land on the mapped outline |
| Turnul Alb top | 14 m (OSM tag) / 14–20 m (published) / 15.7 + 0.9 m (photo) | 17.0 m | photo, inside the published range |
| Turnul Negru base | 50 m² (published) / 37.2 m² (OSM) | OSM | as above |
| Turnul Negru masonry | 10.6 m (published) / 11 m (OSM) / 13 ± 2 m (photo) | 11.0 m | two sources agree; the photo is rough |
| Poarta Ecaterinei plan | 9.2 × 8.3 m (published) / 9.54 × 9.22 m (OSM) | OSM | the photo arch width with the OSM scale matches the published arch |
| Țesătorilor area | 1,616 m² (published) / 1,315.5 m² (OSM) | OSM | as above |
| Black Church apse | 16-sided (published) / about 14-sided (OSM) | OSM in §8.2 | §3.1 keeps the published text |
| Black Church tower | 65 m (published) / 56.5 m (new OSM tag) | 65 m | Part 1 decision stays |

## Assumed

- All colours of Part 2.
- `axis_fold`, `loft`, the `arch` composite, the budget caps (6,000 for the eight; 10,000 for the layer).
- Casa Sfatului: arch spring 6.60 m; onion colour.
- Turnul Alb: positions and heights of the hill-side bartizans; a flat roof instead of the skillion.
- Poarta Ecaterinei: east arch spring; corner inset of the turrets 1.4 m.
- Bastionul Țesătorilor: which corners carry the towers (S tall; E and N small); ring depth 8 m; one eave level 13.0 m; tower heights scaled from the wall.
- Biserica Sfântul Nicolae: positions of the chapel and east turrets; one wall height; roof pitches; main tower plan 6 m and its offset 2.5 m to the north; the person height 1.75 m.
- Poarta Șchei: attic depth; town face arches the same as the Șchei face.

## Not verified

- The INP scans: the download needs a Sketchfab login (HTTP 401). I did not create an account. The public metadata has no dimensions. Only two thumbnails were looked at, for layout.
- The tower corners of Bastionul Țesătorilor. Published text says NE and SE; my reading of the photos gives S, E and N.
- Any height of Biserica Sfântul Nicolae, Bastionul Țesătorilor, Poarta Ecaterinei and Poarta Șchei against a published number (none exists).
- Terrain under Bastionul Țesătorilor and Biserica Sfântul Nicolae (outside the GEDTM30 window until brief 09 lands).
- The "Brașov" sign size: no published dimension found.
- The mapping of way/270789214 (unnamed church, 1,384.5 m²) and its relation to "Sfânta Treime – Cetate".
- Nothing was built or rendered: the spec is not tested against the code.

## Notes outside the spec

- `towns/brasov/overrides/landmarks.yaml` uses the 04b colours (`#8A8172`, `#6B4E3E`) for Biserica Neagră, not the colours of §3.2. Not changed (out of scope).
- Wrong turn: a first Sfântul Nicolae pass took the porch as 7.6 m wide and got a 53 m cross top. A person in a second photo gave 4.7 m; heights fell by about a third.
- Wrong turn: a photo of Sfântul Nicolae that is cropped gave a 64 m spire; it was dropped for heights.
- Commons downloads hit HTTP 429; a slow downloader with retries fixed it.
- Data: `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-11/` (`osm/`, `web/`, `photos/` with `LICENCES.txt`, `scripts/`).

## Decisions for the owner

1. **Bastionul Țesătorilor towers.** Accept the S / E / N layout, or check it against the INP scan first. Wrong corners are visible from Tâmpa.
2. **INP scans.** Allow a Sketchfab login (an account for the project) to download the eight scans as a check of the photo heights. The parametric models stay; replacing them with scans is an option only (0.5–3.5 M faces each against 1,500 triangles), and CC BY 4.0 needs a credit line in the viewer.
3. **New code.** Accept `axis_fold` and the `loft` primitive (each about 10 lines). Without `axis_fold`, three near-square outlines can stop the build after a small OSM edit.
4. **Heights.** Turnul Alb 17.0 m (published range 14–20 m) and Turnul Negru 11.0 m masonry (photo hint 13 m).
5. **Suppress way/1552524394** on the Black Church as a guard (no effect today).
6. **Budget.** 6,000 triangles for the eight landmarks, 10,000 for the layer (about 1 MB raw).
7. **Next candidates.** Order of §15.1; the "Brașov" sign needs a photo measurement; Cetățuia is not a building in OSM.
