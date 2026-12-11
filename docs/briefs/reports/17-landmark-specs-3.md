# Report 17 — Landmark specs: two Brașov churches and Sighișoara

Date: 2026-12-11 · Brief: `docs/briefs/17-landmark-specs-3.md` · Author: Opus (research only, no pipeline code)

## Output

- `docs/specs/landmarks.md`: new Part 3, §18 … §21 (Brașov). No existing section changed.
- `docs/specs/landmarks-sighisoara.md`: new file (scene, rules, four landmarks, tower list).
- Research data (not in git): `/Volumes/geana/NAS-devbox/3d-cities/research/landmarks-17/` (OSM extract, terrain window, photos with `LICENCES.txt`, the two scans, wiki pages, `verify_out.txt`). Scripts: `/private/tmp/claude-501/s/422993064509/scratchpad/lm17/`.

## Landmarks

| Landmark | OSM | Top | Source of the top | Main shapes |
|---|---|---|---|---|
| Biserica Sf. Petru și Pavel (Brașov) | way/271476824 | 39.8 m | measured (INP scan on Commons, ±3 %) | nave with gable roof 13.0/24.0 m; lower west choir 13.0/19.8 m with a polygonal half-cone; lean-tos over the sacristy and the oratory; tower 5.5 m square on the street front, silver bell cap and bulb, cross |
| Biserica Adormirea Maicii Domnului (Brașov) | way/314375354 | 33.6 m | measured (INP scan on Commons, ±3 %) | nave 6.8/13.9 m with an apse half-cone; transept hip roof inside the outline; tower 4.25 m square to 17.1 m, flared cornice, octagonal belfry, silver dome, cross |
| Turnul cu Ceas (Sighișoara) | way/264048674 | 64.0 m above its floor | published (OSM `height=64`, Wikidata, en and ro Wikipedia) | 12 × 8.2 m shaft to 30 m; gallery; skirt and steep pyramid; lantern, two onions, needle, gold ball; four corner turrets to 42.5 m; gate buildings around |
| Biserica din Deal (Sighișoara) | way/264051096 | 42.0 m above its floor | published (ro Wikipedia) | buttressed hall church 12.0/23.0 m; choir 12.0/19.5 m with an apse half-cone; west tower 11 m square to 24 m, low hip, dark lantern, red needle spire |
| Biserica Mănăstirii (Sighișoara) | way/240337345 | 29.6 m above its floor | measured (photo MA1, ±15 %) | nave 10.5/24.0 m with a steep west hip; choir 10.5/21.8 m with an apse half-cone; slim north tower with a spire |
| Scara acoperită (Sighișoara) | way/19545147 (a line) | 4.0 m above the stairs; rises 26.9 m | assumed section; rise measured (GEDTM30) | a covered timber gallery along the line: a `slab` body and a `loft` gable roof that follow the terrain profile |

Triangle budgets: Petru și Pavel 400 (budget 600), Adormirea 300 (450), Turnul cu Ceas 1,010 (1,200), Biserica din Deal 600 (800), Biserica Mănăstirii 170 (300), Scara 220 (300). Brașov with the two churches: about 5,240 of the 6,000 limit. Sighișoara: about 2,000.

## Sighișoara scene

- Centre: **lon 24.7919, lat 46.2193**, the centroid of the convex hull of the 7 city-wall ways (87,252 m², 309 × 472 m). Piața Cetății is 85 m NE.
- Measured (hull centre): 500 m → 556 buildings, relief 90 m, the citadel inside with only 10 … 15 m margin N and S. 1.5 km → 3,745 buildings, relief 136 m. Only 26 buildings have a tagged height.
- **Recommendation: tiled 1.5 km (3 × 3 tiles of 500 m).** The centre tile is the 500 m scene, so the first view costs the same. The 500 m square cuts the hill slopes and drops the lower town, from where visitors see the citadel. 3,745 buildings is 66 % of Brașov.

## Citadel towers

Croitorilor (gate, own small model), Cositorarilor (octagonal top, own small model), Cizmarilor (shared model plus two turrets), Fierarilor, Măcelarilor, Cojocarilor, Tăbăcarilor (mono-pitch), Frânghierilor (shared model). A shared model needs a YAML key `model: wall_tower`. Details in `landmarks-sighisoara.md` §7.

## Measured, published, assumed

- **Measured:** all plans and frames (OSM, pinned PBF); terrain relief and floor levels (GEDTM30); every height of the two Brașov churches (scans); the clock tower storeys (photo CT1, scale from the 12 m face); the nave and choir heights of Biserica din Deal and Biserica Mănăstirii (photos, ±15 %); the footprint check (all parts inside, 0.00 m outside).
- **Published:** clock tower 64 m, 30 + 34 m split, base 12 × 8.66 m, turrets 12.5 m, ball 1 m, dials 2.3/2.4 m; Biserica din Deal tower 11 m, 24 m, 42 m; Mănăstirii length 44.5 m; Scara 1642, 172 steps; tower shapes and Cositorarilor 25 m.
- **Assumed:** colours; roof pitches where no scan exists; the octagonal plans of caps and domes; the Mănăstirii tower position (±2 m); the clock tower gate building height and roof rectangles; the Scara section (3.2 m wide, eave 2.4 m, ridge 4.0 m); the interpretation of the 30 m "base of the roof" as the top of the masonry.

## Wrong turns and checks

- The scan units are not metres (Petru și Pavel scale 0.745, Adormirea 0.941). A first fit with all points above 3 units took low annexes outside the outline (IoU 0.80, scale 0.728). A fit on the points above 14 units gave IoU 0.865 and scale 0.745; a remaining offset of 1.6 m along `u` I removed by hand (the west ends aligned). Calibration: the Poarta Ecaterinei scan, scaled to its published plan, gives about 25 m, as §11 of Part 2.
- The first clock tower box, the Deal choir roof and one gate roof stood 0.02 … 1.8 m outside the outline. I moved them inside and ran the check again; all parts pass.
- Photos DE1 and DE2 look up steeply and give 32 … 34 m for the Biserica din Deal tower, not the published 42 m. I keep 42 m (a steep view shortens the top by about half).

## Not verified

- The Sighișoara terrain window is not pinned in `sources/` and not checked against GLO-30.
- No height was found for Petru și Pavel, Adormirea or Mănăstirii in any published source.
- The roof colour of Adormirea (no roof photo in this session).
- The Mănăstirii tower position and heights (one oblique photo).
- The positions of the gate buildings of the clock tower; the Scara section.
- The tower list heights (only Cositorarilor is published).

## Decisions for the owner

1. **INP scans on Commons need no login.** The heritage institute's Brașov scans are on Wikimedia Commons as STL, CC BY 4.0. This removes the blocker of `landmarks.md` §15.2. Should a Sonnet brief check the Part 2 photo heights against the scans (one afternoon per landmark)?
2. **Level floor instead of an eave rise per vertex.** The brief asked for an eave rise where the relief is over 3 m. For two churches and a gate tower, a rise per vertex would tilt the roofs by 8 … 9 m. I specified a level floor (`floor_m`, from the terrain at the centroid or the tower centre) and walls down to `z_base`. Accept, or ask for the rise per vertex?
3. **Two pipeline extensions** are needed for Sighișoara: `floor_m` (small) and a line anchor for the Scara (a landmark on a `highway=steps` way). A shared tower model would add a third (`model:` key). Approve before the implementation brief.
4. **Scene size:** tiled 1.5 km around lon 24.7919, lat 46.2193. Pin a GEDTM30 window for it first.
5. **The parish house tower on Piața Sfatului** (way/314375353, octagonal, rebuilt 1973) is what visitors on the square see, not the Adormirea tower behind it. A small model is a candidate.
6. **OSM omits the transept of Adormirea** (2.1 … 2.6 m on each side). Fix OSM upstream, or keep the transept inside the outline as specified.
7. **The clock tower box is my reading** of an irregular 55-vertex outline (12.0 × 8.2 m; published 12 × 8.66 m). A scan or a survey would settle it.
