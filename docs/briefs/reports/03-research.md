# Report 03 — Research: roofs, landmarks, terrain

Date: 2026-12-10 · Brief: `docs/briefs/03-research-roofs-landmarks-terrain.md` · Branch: `worktree-agent-a22d785e241038acd` (not pushed)

## Done

- `docs/specs/roofs.md` — row-aware straight-skeleton roofs, with measured footprint statistics, a solver proof on the real square, a fallback chain and 10 scriptable checks.
- `docs/specs/landmarks.md` — primitive decompositions of Casa Sfatului and Biserica Neagră in a frame tied to their OSM outlines; recognition and omission lists; the next three landmarks.
- `docs/specs/terrain.md` — the search for better terrain (negative for finer-than-30 m sources), the GEDTM30 recipe, and the treatment of the grid for a 500 m scene.
- Evidence and throwaway scripts, outside git: `/Volumes/geana/NAS-devbox/3d-cities/research/` (`osm/`, `terrain/`, `photos/`, `docs/`, `scripts/`, `venv/`, `uv-cache/`; about 300 MB in total, mostly the venv).

## Hard

- **The solver crashes the process.** `compas_cgal` segfaulted (exit −11) on 2 of 66 merged polygons. The cause was two courtyard holes that touch at one point. A 0.10 m shrink of such holes cured it. The spec runs the solver in a separate worker for this reason.
- **The row rule did not win by much.** I expected merged rows to give street-parallel ridges. They gave a maze of short ridges (27%). Extending each outline across its party walls gave 44%, against 41% for the v1 long-axis gable. The rule is still chosen, because it gives vertical party walls, single-slope rear wings and courtyard eaves, which v1 cannot.
- **Conflicting landmark heights.** Casa Sfatului tower: 58 m (ro.wikipedia), 49 m (Wikidata, a news site), 40 m (OSM tag). A rough photo measurement gave about 57 m ± 4 m. Black Church: published 89 × 38 m against OSM 81.3 × 25.7 m.
- **ANCPI is gone from DNS.** `geoportal.ancpi.ro` returns NXDOMAIN at the authoritative name servers; `geoportal.gov.ro` times out. Only a third-party copy of the tile index answered.
- The internal disk had about 680 MB free. I moved the venv and the uv cache to the NAS research folder after the overseer's note. No write failed with ENOSPC.

## Decided

| Decision | Rationale | Cost of the alternative |
|---|---|---|
| Roofs: straight skeleton (`compas_cgal` 0.10.0) with party walls extended 20 m; budget fit (lower the pitch to 35°, then cut flat); fallbacks: plain skeleton → directional gable → flat | 300/300 outlines solved; handles the 74% non-rectangular outlines, the 88% shared walls and the courtyards | v1 long-axis gable puts hips against neighbours and ignores courtyards |
| Solver in a long-lived worker process with a 10 s timeout | A segfault cannot be caught in process | One fork per call cost 2–3 minutes for 900 calls |
| No Douglas–Peucker on outlines | 0 failures without it; walls and roof stay closed | Simplifying roofs but not walls opens cracks |
| Landmarks follow the OSM outline, not the published overall size | The model must land on the mapped building; choir and nave lengths agree with the sources | Using 89 × 38 m would overhang the streets and neighbours |
| Casa Sfatului tower 58 m | Published value; my photo measurement agrees | 49 m would make the tower about 15% shorter |
| Terrain: GEDTM30 v1.2 window (CC BY 4.0) instead of GLO-30 | Removes the forest canopy (+7.7 m) on the hill of Turnul Alb; reachable by a 13 kB range read | GLO-30 needs a grey opening and still keeps +5.6 m there |
| No blur, no vertical exaggeration, one 10 m grid, drape by cutting along terrain triangles | Blur lifts the square by 2.3–2.8 m; exaggeration breaks landmark heights; cutting removes floating and buried roads | — |

## Measured

- 300 buildings in the square: 2.0% relations, 2.0% with holes, 17.7% near-rectangular (≥ 0.90), 87.7% with a shared wall, 68 rows (largest 26), 2.0% with `roof:shape`.
- Skeleton: 300/300 solved in 0.68 s; 20 hardest listed in `roofs.md` §4.1. Merged rows: 2/66 crashes before sanitising, 0/66 after. Chosen rule: 3/293 to fallback 1, 0 further.
- Budget fit at 50° with EUBUCCO heights: 38% full pitch, 53% lowered, 8% cut flat; eave median 7.0 m, roof median 6.3 m.
- EUBUCCO match in the OSM box: 560 of 585 outlines; median height in the square 13.1–13.2 m.
- Landmark outlines, frames, part coordinates (OSM); Casa Sfatului eave, ridge, tower shaft, lantern, clock height (photo, ±10%).
- Terrain: GLO-30 vs GEDTM30 differences by building cover; effect of blur and grey opening; GEDTM30 units, ETag and size.
- ANCPI: DNS and TCP results; tile names G12 (Brașov), G09 (Sibiu); no LiDAR zone at either town.

## Assumed

- Roof pitches: 50° houses, 55° churches, 60° towers, 30° small outbuildings, 35° minimum. No source gives Brașov town-house pitches.
- Budget: roof at most half the total height; eave at least 2.5 m. EUBUCCO height = total height.
- Party-wall extension 20 m; holes under 4 m² dropped; parapet 0.3 m on flat roofs.
- Ridges parallel to the street are the local norm (seen in photos of the square, not checked in side streets).
- Black Church: 44 m = top of the tower masonry; split of the tower top (49 / 53 / 64 m); buttress sizes and positions on the straight walls.
- Casa Sfatului: two-stage hipped roof (60° then 36.9°); gable outline; colours of both landmarks.
- GEDTM30 needs the Copernicus notice too.

## Open

- I could not test `geoportal.gov.ro` from a Romanian network, and I could not reach FABDEM.
- I did not verify the street rule or the pitches against local evidence.
- The cause of one run that lost 14 buildings in the merged-row variant is unknown (the chosen rule did not use merging).

## Contract and brief changes proposed (not made)

1. **Landmarks in the buffer ring.** Turnul Negru (12 m outside) and Poarta Ecaterinei (27 m outside) fall in the buffer ring, where the contract allows only plain `context` volumes. Proposal: allow `kind: landmark` models in the buffer ring, in the `landmarks` layer.
2. **Terrain source in `town.yaml`.** Add `terrain: {source: gedtm30 | glo30}`. Brief 01 lists GLO-30 as the only terrain source and tells the implementer to stop for any other source.
3. **`height_source` for landmarks.** Allow `{"dataset": "docs/specs/landmarks.md", "id": "<landmark id>"}`; the current example is EUBUCCO-shaped.
4. **`roof_shape` values.** Enumerate them: `skeleton`, `skeleton_cut`, `skeleton_single`, `gabled_fallback`, `flat`, `landmark`, or an OSM tag value.
5. **Dependencies.** `compas_cgal==0.10.0` (pulls `compas`, `networkx`, `scipy`, `jsonschema`) and `rasterio` (for the range read). Both have macOS arm64 wheels for Python 3.12 (measured install).

## Decisions that need the owner

- **GEDTM30 as the terrain of the demo.** CC BY 4.0, but its record says "use for testing purposes only". I chose it; GLO-30 stays as a one-flag fallback.
- **Casa Sfatului tower 58 m or 49 m.** I chose 58 m. A local reader or the museum can settle it.
- **A local review of roof pitches and ridge directions** on about ten houses, before the pitch table is final.
- **Write to ANCPI** for the new MNT download address (tiles G12 and G09) and for any LiDAR plans over Brașov. This fits the partner request already in `docs/height-sources.md`.
- **Contract changes 1–3** above.
