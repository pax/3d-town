# Report 155: more landmark models in Baia Mare and Miercurea Ciuc

Brief: `docs/briefs/155-landmarks-baia-mare-ciuc.md`. Date: 2026-12-27. Branch `brief-155`.
**Measured** means that a command or a photo gave the number. **Assumed** means that it is my judgement.

## Summary

- **Three models, not four.** Nothing is pushed or uploaded.
- **Baia Mare, one:** Biserica Sfânta Treime (the former Jesuit church). No second candidate had photos of two sides.
- **Miercurea Ciuc, two:** Palatul Justiției / Igazságügyi Palota and Primăria / Városháza.
- Each model has a view. `home_camera` and `thumb_camera` did not change.
- Miercurea Ciuc now has `terrain.flatten: true` with `flatten_also` for the two buildings. Both stood on a false rise.
- Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-155/release/baia-mare` (built from `a0b1ab7`) and `.../release/miercurea-ciuc` (built from `1075252`).
- Verdict (my judgement): all three are recognised at once. The two palaces are the strongest.

## 1. Choice of the buildings

Numbers and reasons: `docs/specs/landmarks-ten-places.md` sections 40.1 to 40.4.

- **Bastionul Măcelarilor:** all five photos show the courtyard side. The brief says to take the next candidate. The tower is round, so the overseer can decide that one side is enough. It already has a view.
- **Orthodox cathedral of Baia Mare:** I found no photo. The request limit for Baia Mare was then used up.
- **Biserica Mileniului:** the four free photos show only the inside. **Sfântul Augustin:** no photo found.

## 2. Models (measured)

| Model | Height m | Triangles |
|---|---:|---:|
| Biserica Sfânta Treime | 39.2 | 1,678 |
| Palatul Justiției | 24.2 | 3,420 |
| Primăria Miercurea Ciuc | 24.5 | 3,702 |

The two models of Miercurea Ciuc use 7,122 triangles (limit 8,000 for the models of one brief in one town).

## 3. Checks

| Check | Result |
|---|---|
| Two builds, same bytes except `built` | pass, both towns (0 solver timeouts) |
| `pytest`, full | 1276 passed, 31 skipped in 1341.77s (0:22:21) |
| `tsc` | pass |
| `pnpm test` | 291 passed |
| `pnpm e2e` | ALL PASSED: baia-mare 231, miercurea-ciuc 228 |
| First view at most 3 MB | 2.86 MB (Baia Mare), 2.72 MB (Miercurea Ciuc) |
| Whole scene, gzip (limit 12 MB) | 9.67 MB and 6.01 MB |
| `thumb.webp` (limit 40,000 B) | 30,228 B and 39,916 B |

The flat-shaded check pictures of the builder tool (`r-*.png`) show each model from four sides. The scene pictures show the church and the two palaces from four sides.

## 4. Ground (measured)

| Building | Rise under it | Level floor over the lowest point |
|---|---|---|
| Palace of Justice | 1.8 m, after 0.1 m | 4.2 m, after 2.1 m |
| Town hall | 1.4 m, after 0.3 m | 5.0 m, after 2.6 m |

`flatten` alone found four other rises in the town and missed these two. `flatten_also` names them. The change lowered 788 terrain nodes, at most 4.4 m. It also lowers the floor of Castelul Mikó from 2.4 m to 1.0 m.

## 5. Faults

1. The town hall still shows a high base on its north side (2.6 m). This is the slope of the terrain model.
2. Stucco, statues and the lettering of the Palace of Justice are missing or simplified.
3. The west side and the south end of the Jesuit church are assumed. So are the rear fronts of the two palaces.
4. The view of the Jesuit church puts the church in the upper half of the frame.
5. The new views and `flatten` must go through the merge with brief 154. The overseer builds both towns again.

## 6. Downloads (measured)

| Town | Requests (API + pictures) | Bytes | Licences |
|---|---:|---:|---|
| Baia Mare | 20 (10 + 10) | 2,301,128 | section 40.9 |
| Miercurea Ciuc | 19 (6 + 13) | 2,688,606 | section 40.9 |

Three of the Baia Mare requests answered "too busy". Then I used category listings. The requests used a generic client name. The log is `work/brief-155/photos/requests.log`. No other source was downloaded.

## 7. Time of each phase (2026-12-27, clock of the machine)

| Phase | Start | End |
|---|---|---|
| Reading, candidates, photos | about 00:47 | 00:53 |
| Three models, tests, commits | 00:53 | 00:59 |
| Baia Mare: two builds, e2e | 00:59 | 01:12 |
| Miercurea Ciuc: two builds, e2e | 01:12 | 01:25 |
| Ground under the two palaces: two more runs | 01:25 | 01:49 |
| Checks and report | 01:49 | 02:13 |

## 8. Not checked

- A phone on real hardware, and the frame rate.
- Height accuracy against a published measure or a floor count.
- The rear sides against a photo.

## 9. Pictures

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-155/pics/`: `cmp-justitiei.png`, `cmp-primaria.png`, `cmp-treime.png` (photo beside the model; never in git), `r-just.png`, `r-prim.png`, `r-treime.png`, `s-mc.png`, `s-bm.png`.

## 10. Proposed lines (not added: the rules keep them with the overseer)

Backlog:

- [ ] Baia Mare: model of Bastionul Măcelarilor, if photos of one side are enough for a round tower.
- [ ] Baia Mare: model of the Orthodox cathedral. It needs photos.
- [ ] Miercurea Ciuc: Biserica Mileniului and Sfântul Augustin need photos of the outside.

Activity log:

`### 2026-12-27 — Three models in Baia Mare and Miercurea Ciuc (brief 155)` — Done: Jesuit church, Palace of Justice, town hall, a view for each, e2e passed. Hard: free photos are missing for most church candidates; `flatten` missed two false rises and `flatten_also` took them. Decided: one model in Baia Mare, because the other candidates have no photos of two sides.
