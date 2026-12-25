# Report 140: no false hill under a large building (2026-12-25)

Branch `brief-140`, local only. No push, no upload, no download.

## Summary

- `terrain.flatten: true` is on in twelve towns. The rule is in `docs/specs/terrain.md` section 13 and in contract v2.61.
- The rule flattens 108 groups. The largest rise that stays in a flattened group is 2.2 m (Cluj, former BCR, 7.4 m before). Iași, Palatul Culturii, goes from 10.9 m to 1.6 m.
- One threshold differs from the brief: the ring may have an RMS of 2.0 m, not 1.5 m.
- Real relief in the examples (citadels, castle, fortress, terraces) does not pass the gate. Those towns or groups do not change there.
- Some rises that look false stay, because the gate is careful.

## Measurement

Thirty-one town releases; groups of 1,500 m² or more; rise = median ground inside minus the plane of the ring 20 to 60 m outside. All records: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-140/measure.json` (script `measure.py` beside it).

Looked at against the relief (18 cases, pictures `pics/relief-*.png`):

| Case | Rise | Ring RMS | Plane slope | Judgement |
|---|---:|---:|---:|---|
| Ploiești, Palatul Culturii | 7.1 | 1.47 | 0.4 % | false: an isolated dome |
| Craiova, theatre | 5.4 | 1.81 | 4.8 % | false |
| Iași, Palatul Culturii | 10.9 | 1.94 | 5.3 % | false |
| Timișoara, way/194413226 | 5.1 | 1.80 | 1.4 % | false |
| Cluj, Multiplex Leul | 6.1 | 0.88 | 1.3 % | false |
| Galați, EuroMall | 7.1 | 0.89 | 0.7 % | false |
| Râșnov, citadel | 22.5 | 9.3 | 6.1 % | real |
| Hunedoara, Sala Cavalerilor | 11.8 | 3.73 | 11.9 % | real |
| Sighișoara, citadel | 8.0 | 2.19 | 21.5 % | real |
| Suceava, fortress | 6.0 | 3.55 | 15.1 % | real |
| Sinaia, casino | 6.3 | 2.08 | 10.6 % | real (slope) |
| Sibiu, parish church | 7.6 | 3.57 | 5.2 % | unsure: terrace edge |
| Constanța, Ten Colonadelor | 7.5 | 2.31 | 14.7 % | real (cliff) |
| Alba Iulia, relation/19974211 | 4.6 | 2.14 | 3.6 % | unsure |
| Sibiu, Primăria | 6.1 | 2.19 | 1.7 % | unsure |
| Oradea, Vulturul Negru | 6.6 | 2.64 | 1.5 % | unsure |
| Brașov, way/272866826 | 6.0 | 3.52 | 2.5 % | real (Tâmpa side) |
| Cluj, Hotel Belvedere | 6.2 | 3.07 | 9.1 % | real (Cetățuia) |

## Rule and thresholds

A group is flattened when the rise is over 2.5 m, the ring RMS is at most 2.0 m and the plane slopes at most 6 %. The nodes within 30 m get a harmonic surface. A node never goes up. Water nodes, mesh reliefs and ramparts stay.

- RMS 1.5 m (the brief) rejects the Craiova theatre and the Iași palace.
- Slope 6 %: all false domes above have at most 5.3 %.
- Rise 2.5 m: rises of 2.5 to 4 m are common under large buildings, and hollows of that size are rare.

## Per town

Rise in metres. "Stay" counts groups over 2.5 m that the gate rejects.

| Town | Groups flattened | Largest rise before -> after | Largest rise after, any flattened group | Nodes lowered / most | Stay |
|---|---:|---|---:|---|---|
| braila | 7 | 4.4 -> 0.0 | 0.8 | 743 / 5.8 m | 3 (max 4.1) |
| cluj | 18 | 7.4 -> 2.2 | 2.2 | 2511 / 10.8 m | 3 (max 6.2) |
| craiova | 10 | 5.8 -> 0.1 | 0.7 | 1308 / 10.3 m | 2 (max 5.7) |
| fagaras-combinat | 4 | 5.7 -> 0.5 | 0.8 | 528 / 7.4 m | 0 |
| galati | 7 | 7.1 -> 0.6 | 0.6 | 1025 / 10.7 m | 2 (max 3.2) |
| hunedoara | 2 | 4.7 -> 0.7 | 0.7 | 327 / 6.9 m | 2 (max 11.8, castle) |
| iasi | 17 | 10.9 -> 1.6 | 1.6 | 2234 / 12.5 m | 4 (max 4.8) |
| onesti | 2 | 3.3 -> 0.3 | 0.3 | 318 / 5.6 m | 0 |
| oradea | 6 | 6.3 -> 0.2 | 0.6 | 1100 / 8.6 m | 4 (max 6.6) |
| ploiesti | 9 | 7.1 -> 0.2 | 0.6 | 1612 / 11.2 m | 0 |
| sibiu | 11 | 6.1 -> 0.2 | 0.6 | 2132 / 7.5 m | 9 (max 7.6) |
| timisoara | 15 | 5.1 -> 0.4 | 1.0 | 2306 / 8.8 m | 2 (max 5.1) |

`origin.elevation` changes in two towns: Iași 67.95 -> 67.32 m, Hunedoara 239.04 -> 237.79 m. Saved links keep their place; the heights above the origin move.

The floor rule does not get worse in any town. Buildings buried over 3 m: Ploiești 3 -> 0, Timișoara 3 -> 0, Craiova 3 -> 1, Iași 9 -> 6; the others are equal. Plinths of 1 m or more are fewer in all twelve.

## Floors

| Town | Model | `floor_m` before -> after |
|---|---|---|
| Cluj | Bánffy, Statusului north and south | 0.7, 1.0, 1.7 -> centroid |
| Craiova | theatre | 2.6 -> centroid |
| Galați | Prefectura | 1.5 -> centroid |
| Iași | theatre | 0.8 -> 0 (the front is at the lowest ground) |
| Oradea | Primăria | 3.5 -> 2.1 (front side) |
| Ploiești | Halele Centrale, Palatul Culturii | 3.0, 6.0 -> centroid |
| Sibiu | Brukenthal, Turnul Archebuzierilor | 2.0, 0.6 -> centroid |
| Timișoara | theatre | 7.0 -> centroid |

Iași Palatul Culturii already had `centroid`. The other models stand on ground that did not change, or changed little.

## Releases

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-140/release/<id>`, each with a copy of the earlier `thumb.webp`. Braila, fagaras-combinat, hunedoara and onesti are built from commit `c7b4984`; the other eight from `388ee3f` (the floors). The links in `viewer/public/towns/` of the worktree point to them.

## Checks

| Check | Result |
|---|---|
| `tests/test_flatten.py` | 9 passed |
| `pytest` | 1178 passed, 31 skipped |
| A town without the key (Bârlad, base code and new code) | same bytes; `manifest.json` differs only in `built` and `code` |
| Two builds of Ploiești | same bytes; `manifest.json` differs only in `built` and `code` |
| Pictures before and after | 13 models, two bearings, high and low camera: `pics/sheet-*.png`, `pics/low-sheet-*.png` |
| `pnpm e2e`, twelve towns, own port | ten towns 0 FAIL (194 to 226 PASS); `hunedoara` 5 FAIL and `fagaras-combinat` 1 FAIL, the same lines as on the earlier release of each town |

## Assumed

- The judgement "real" or "false" comes from the terrain pictures and local knowledge, not from a survey.
- The new `floor_m` values come from the ground, not from photos.

## Not checked

- Roads, walls and bridges at the margin were not measured. They follow the terrain function, and no float shows in the pictures.
- The thumbnails were not rendered again.
- Luxembourg (GLO-30, a surface model) was measured and not switched on.
- Buildings without a model on flattened ground were not inspected one by one.
- A group under 1,500 m² keeps its rise.
