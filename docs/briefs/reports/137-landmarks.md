# Report 137: landmark models, Cluj-Napoca and Iași (2026-12-25)

Branch `brief-137`, local only. No push, no upload. Spec: `docs/specs/landmarks-ten-places.md` section 33.

## Summary

- Eleven buildings have a model: seven in Cluj, four in Iași. All use `composed`. `landmarks.py`, the contract and the dependencies did not change.
- Gara Iași and Corp A of the university are left out (reasons below).
- In each town only the modelled buildings change in `buildings.json`.
- No height is surveyed. Photo heights are about ±20 %.

## Buildings

| Building | Evidence | Triangles | Height, release before → model (m) | Verdict | Known faults |
|---|---|---:|---|---|---|
| Teatrul Național și Opera, Cluj | good: front and a long side | 1,028 | 26.4 → 29 | Very recognisable: two towers, curved pediment, arched window. | Rear and stage tower assumed. Statues are grey blocks. |
| Palatul Bánffy | good: front from above, courtyard | 720 | 28.6 → 19.5 | Very good: courtyard, red roofs, central loggia. | Outer side and rear walls are blank. |
| Palatul de Justiție | good: three photos, two sides | 1,512 | 29.4 → 28.5 | Good: portico, slate dome roof, green domes. | South and east sides assumed. Columns are thin. |
| Universitatea Babeș-Bolyai | good for the front: 3 photos | 1,116 | 29.8 → 26.5 | Good. The plan and the central pavilion read well. | Courtyard walls are blank. From far it is a plain yellow block. |
| Statusului, north (Iuliu Maniu 1) | good: 4 photos | 1,060 | 12 → 27 | Very recognisable as a pair: corner drum and silver dome. | Ornament left out. Dome shape simplified. |
| Statusului, south | good: the same photos | 1,214 | 19.1 → 27 | As above. | As above. |
| Biserica Franciscană | good: front and side | 633 | 18 → 42 | Very good: tall tower with dark onion cap. | Tower height is uncertain (±20 % or more). Altar end assumed. |
| Catedrala Mitropolitană | very good: both ends, one side | 2,302 | 30 (+ four tower parts 52.9) → 53 | The best model of this brief. | Domes are simple. Which end has the arch comes from the light and the street, not from a plan. |
| Trei Ierarhi | very good: three sides | 1,526 | 12.5 → 30 | Very recognisable: two octagonal towers, dark bands. | The height 30 m is from photos only. The carved stone is not shown. |
| Teatrul Național, Iași | front, one front corner, one view from above | 1,150 | 9 → 23 | Good from the front: portico, blue mansard. From behind it is a grey block. | Rear, long sides and stage tower assumed. Weakest evidence of the eleven. |
| Palatul Braunstein | good: two street sides | 1,980 | 18 → 30.5 | Very recognisable: the rust dome on the round corner. | East end assumed. |
| Gara Iași | 4 photos, all of the street front | — | — | Left out. | Needs one photo of the platform side. |
| Corp A, Universitatea Cuza | — | — | — | Left out. | It is outside the 2,000 m scene. |

## Differences from the brief

- The pair of mirrored palaces is `relation/15427152` and `way/202367434`. The id in the brief, `relation/15427153`, is Iuliu Maniu 3, the neighbour of the north twin.
- `way/211027135` in the brief is one tower of the cathedral. The outline is `way/203149116`.

## Releases

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-137/release/{cluj,iasi}`. `thumb.webp` is a copy of the live one. The links `viewer/public/towns/{cluj,iasi}` of the worktree point to these releases.

## Checks

| Check | Result |
|---|---|
| `test_landmarks_137.py` | 45 passed |
| pytest, landmark files | 513 passed, 30 skipped |
| pytest, other files | 573 passed, 1 skipped |
| Two builds of Cluj | same bytes, except `manifest.json` (the `built` time) |
| Two builds of Iași with the final floors | not run |
| e2e | Cluj 198 PASS, Iași 210 PASS, 0 FAIL |
| First view (limit 3 MB compressed) | Cluj 2.85 MB (live about 2.75), Iași 2.66 MB (live about 2.57). The live values are estimated from the gzip size of `overview.glb`. |
| `overview.glb`, raw | Cluj 1.81 → 2.59 MB, Iași 3.10 → 3.85 MB |
| Changed records | Cluj 7, all models. Iași 3 models and the cathedral group (5 records → 1). |
| Roof colours | Three modelled Cluj buildings lose the sampled colour. No other building changes. |

## Own choices

- **Floor at the front side.** The centroid floor was up to 6.6 m above the front ground (Iași theatre), 6.0 m (university). The ground can now cover part of the lower storey on other sides.
- **Cathedral triangles.** The first model had 3,542 triangles. Domes, columns and pilasters are simpler now, under the limit of 2,500.
- **Cluj total.** The seven new models have 7,283 triangles.
- **First view.** Cluj has 0.15 MB of room left. More models in Cluj need a lighter overview form first.

## Assumed

- All window and bay counts, and all colours (by eye).
- The rear and side walls in the table above.
- The orthophoto gives roof positions in the plan, not heights.

## Downloads

80 requests to Wikimedia Commons, Wikidata and ro.wikipedia (the limit), 16.2 MB (limit 40 MB). Several searches got "search is too busy"; these count. Generic client name. Authors and licences: spec section 33.14.

## Pictures

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-137/pics/`:

- `<key>-sheet.jpg`: photos above, preview renders below.
- `viewer-cluj.jpg`, `viewer-iasi.jpg`: the models in the viewer. More views: `<name>-viewer-{a,b,top}.png`.
- `miniatures-90px.png`: from the preview renderer. `atlas-icons.mjs` was not run.

## Proposed lines

Backlog:

- `[ ]` Gara Iași (way/42729820): model it when a photo of the platform side exists (an owner photo is enough).
- `[ ]` Cluj: the first view is 2.85 MB of 3 MB.
- `[ ]` Thumbnails of Cluj and Iași: render again before an upload, if the new models must show.

Activity log:

### 2026-12-25 — Brief 137: eleven landmark models in Cluj and Iași
- **Done:** 11 `composed` models, 2 releases in `work/brief-137/release`, not uploaded. 1,086 tests pass.
- **Hard:** Commons search was often busy; Wikidata categories and the ro.wikipedia image list replaced it. GEDTM30 rises up to 6.6 m under large buildings.
- **Decided:** Gara Iași waits for a second side, because a guessed platform facade is worse than a plain block. Floors are at the front side; cost: buried lower storeys on other sides.
