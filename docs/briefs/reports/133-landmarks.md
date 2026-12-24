# Report 133: landmark models, Oradea, Timișoara, Baia Mare, Ploiești

2026-12-24. Branch `brief-133`, local only. No push, no upload. Spec: `docs/specs/landmarks-ten-places.md` section 21.

## Summary

- Nine buildings have a model. The Baia Mare cathedral is left out: no free photo of it was found within the request limit.
- All models use `composed`. `landmarks.py`, the contract and the dependencies did not change.
- In each town only the modelled buildings change in `buildings.json`. No other height, roof shape or roof colour changes.

## Buildings

| Building | Evidence | Triangles | Verdict | Known faults |
|---|---|---:|---|---|
| Oradea, Primăria with tower | good: 4 photos from two sides, orthophoto | 1,110 | Clearly recognisable: red court wings, the pavilion, the clock tower. | No statues or balustrades. Rear facades are plain. |
| Oradea, Vulturul Negru | good for the front: 3 photos, orthophoto | 1,588 | Good from the square (gables, green tower). From above it is the glass passage that identifies it. | Gables are much simpler than the real ones. The roofs look like the neighbours from far. |
| Oradea, Teatrul de Stat | good for the front: 4 photos | 615 | The portico is clear. The rest is plain. | In the grey context ring, without orthophoto. Roof shapes are assumed. No statues. |
| Oradea, Biserica cu Lună | good: facade and a view from above | 751 | Very recognisable. | Side windows are assumed. The tower is half hidden by the neighbour block in some views. |
| Timișoara, Catedrala Mitropolitană | good: 6 photos, 29 OSM parts | 2,389 | The best model of this brief. | Flat brick facades. The tile pattern is only on the main cone. At the south edge of the scene. |
| Timișoara, Teatrul Național | front only: 2 photos; OSM parts | 928 | The front with the great niche is recognisable. From above it is a grey block. | Sides and rear are assumed. No relief ornament, no lettering. |
| Baia Mare, Turnul Ștefan | good: 3 photos | 1,278 | Very recognisable. | The masonry is one colour. |
| Ploiești, Halele Centrale | good: drone photo and a street photo, orthophoto | 1,491 | Very recognisable: the ribbed dome and the clock tower. | Side facades are assumed. Heights are about ±20 %. |
| Ploiești, Palatul Culturii | front only: 2 photos; orthophoto | 1,381 | Fair. The plan and the colonnade are right; it is quiet from above. | Sides and rear are assumed. Weakest model of the brief. |
| Baia Mare, Catedrala Sfânta Treime | none | — | Left out. | — |

## Releases

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-133/release/`.

| Town | Built from | Changed records | First view | e2e |
|---|---|---|---:|---|
| oradea | `06836f5` | 4 models; the tower record joins the Primăria (539 to 538) | 1.14 MB | 191 pass, 0 fail |
| timisoara | `694380f` | 2 models replace 42 part records (1,230 to 1,190) | 2.59 MB | 221 pass, 0 fail |
| baia-mare | `fe2a746` | 1 model | 2.80 MB | 210 pass, 0 fail |
| ploiesti | `06836f5` | 2 models; 3,071 to 3,069 records | 2.67 MB | 212 pass, 0 fail |

- `thumb.webp` is a copy of the live one. Make new thumbnails if the models must show on the cards.
- The live Baia Mare release is from brief 126 and did not have the stable aerial fit of brief 129. The new release has it. No roof colour differs.

## Checks

| Check | Result |
|---|---|
| `test_landmarks_133.py` (36 tests) | pass |
| Landmark tests, all files | 432 passed, 30 skipped |
| Other pytest files | 571 passed, 1 skipped |
| Two builds of Oradea | same bytes, except `manifest.built` |
| Pictures | one sheet for each building, looked at; `miniatures-90px.png` |

`atlas-icons.mjs` was not run. The 90 px pictures come from a separate preview renderer, not from the viewer.

## Own choices

- **Fixed floors.** The terrain model (GEDTM30) has false rises under large buildings, up to 11 m of relief. With the centroid rule some fronts floated 3 to 4 m. The floor is now about the terrain height on the front side. The ground can cover a part of the lower storey on other sides.
- **The Oradea theatre** is a coloured model in the grey context ring. The contract allows this (v1.1).
- **Names.** The Ploiești record `Sala Pașilor Pierduți` (a part of the palace) no longer exists as a separate selection. The new record is `Palatul Culturii Ploiești`.
- **Sheets** show photos above, two viewer pictures and one preview below.
- The YAML files were written by generator scripts in the session scratchpad. The YAML is the source now.

## Downloads

80 requests to Wikimedia Commons (the limit), 14.9 MB (limit 40 MB). Several got HTTP 429 or "search is too busy"; these count. Generic client name. Authors and licences: spec section 21.10.

## Proposed lines

Backlog:

- `[ ] Landmark model of the Baia Mare cathedral (way/443642540): needs photos from two sides.`
- `[ ] GEDTM30 has false rises under large buildings (Ploiești Palatul Culturii 11 m, Timișoara theatre 9 m). Flatten the terrain under landmarks, or use a floor rule that reads the front side.`

Activity log:

- `### 2026-12-24 — Brief 133: nine landmark models in Oradea, Timișoara, Baia Mare, Ploiești. Releases in work/brief-133/release, not uploaded.`
