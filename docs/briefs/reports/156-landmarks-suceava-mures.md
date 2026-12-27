# Report 156: more landmark models in Suceava and Târgu Mureș

Brief: `docs/briefs/156-landmarks-suceava-mures.md`. Date: 2026-12-27. Branch `brief-156`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- Four new models, two in each town. Both towns build. Nothing is pushed or uploaded.
- **Suceava:** Biserica Sfântul Gheorghe of the Sf. Ioan cel Nou monastery (glazed tile roofs, tower) and Palatul Administrativ (clock tower, gable, corner turret).
- **Târgu Mureș:** Catedrala Înălțarea Domnului (domes and four towers) and Palatul Prefecturii (tiled roofs, 67 m tower).
- Verdict (assumed, from the pictures): all four read well. Each is much closer to the photos than the generated form it replaces.
- New views: `palat-administrativ` (Suceava), `catedrala` and `prefectura` (Târgu Mureș). Suceava already had the view `sf-ioan`. `home_camera` is unchanged.
- Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-156/release/suceava` and `.../targu-mures` (built from `4158ed8`). The overseer builds again after the merge.

## 1. Models

Numbers and labels: `docs/specs/landmarks-ten-places.md` section 41. Test: `pipeline/tests/test_landmarks_156.py` (14 passed).

| Model | Height m | Triangles |
|---|---:|---:|
| Biserica Sfântul Gheorghe, Suceava | 34.0 | 4,067 |
| Palatul Administrativ, Suceava | 36.8 | 3,648 |
| Catedrala Înălțarea Domnului | 46.0 | 4,955 |
| Palatul Prefecturii | 67.0 | 3,501 |

## 2. Choices

1. **Church of the monastery first in Suceava**, then Palatul Administrativ. Biserica Mirăuți also has many photos. Palatul Administrativ stands at the main square.
2. **The Prefecture**, although brief 138 refused it. I found one photo of a side front (the 1907 pavilion). The release drew it as grey blocks without the glazed roofs.
3. **Names are Romanian only.** OSM has no `name:hu` for the cathedral or the Prefecture.
4. No change in the engine. All four are `composed` parameter sets. The YAML was written by scripts in `work/brief-156/tools/`.

## 3. Faults and what is assumed

- The east end of the Suceava church, the back of both palaces and the second side of the Prefecture are assumed.
- The tile patterns are simplified. Their counts are assumed.
- The Prefecture has only one photo of a side. The other side repeats it.
- The porch of the cathedral is assumed. No photo shows it clearly.
- The heights in Târgu Mureș follow OSM `building:part`. I did not check them against a published source.
- Târgu Mureș has 4,122 records instead of 4,185: the two models replace more of the generated part records (measured).

## 4. Checks

| Check | Result |
|---|---|
| Two builds, same bytes except `built` and `commit` | pass, both (0 solver timeouts) |
| `pytest`, landmarks of this brief | 14 passed |
| `pytest`, full | 1277 passed, 31 skipped (24 min) |
| `tsc`, Vitest | pass; 291 passed |
| `pnpm e2e` | ALL PASSED: suceava 241, targu-mures 241 |
| Scene without the thumbnail, gzip, before and after | Suceava 8.60 to 8.85 MB, Târgu Mureș 8.55 to 8.76 MB (limit 12 MB) |
| `thumb.webp` | Suceava 24,236 B, Târgu Mureș 38,568 B |

"Before" is the release of brief 143.

## 5. Downloads (measured)

| Source | Requests | Bytes | Licence |
|---|---:|---:|---|
| Wikimedia Commons, Suceava | 17 | about 4.2 MB | section 41.9; not in git |
| Wikimedia Commons, Târgu Mureș | 20 (the limit) | about 2.6 MB | section 41.9; not in git |

- Several searches answered "too busy". Two category listings in Târgu Mureș answered 429. I waited and then asked again. All of these count in the numbers above.
- No request holds a name or an address.

## 6. Time (2026-12-27, clock of the machine, approximate)

| Phase | Start | End |
|---|---|---|
| Suceava: reading, photos, two models | about 00:20 | 00:45 |
| Târgu Mureș: photos, two models | 00:45 | 01:05 |
| Views, tests, spec, builds, pictures, e2e | 01:05 | 02:00 |

## 7. Not checked

- A phone on real hardware, and the frame rate.
- Heights against a published source.
- The saved views in the running viewer, one by one.

## 8. Pictures

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-156/pics/`:

- Models alone: `r-ioan.png`, `r-pal.png`, `r-cat.png`, `r-pref.png`, `r-pref-f.png`.
- In the scene: `sh-s.png` (Suceava, four sides), `sh-t.png` (Târgu Mureș, four sides).

## 9. Proposed lines (not added: the rules keep them with the overseer)

Backlog:

- [ ] Biserica Mirăuți (Suceava): a model, the photos exist.
- [ ] Târgu Mureș: Biserica Sf. Ioan Botezătorul and the Reformed church: look for photos of two sides.

Activity log:

`### 2026-12-27 — Four landmark models in Suceava and Târgu Mureș (brief 156)` — Done: two models in each town, builds are deterministic, e2e passed. Hard: Commons search was busy and gave 429; the roofs with glazed tiles need `marks` pieces. Decided: the Prefecture gets a model on one side photo, because the release drew it without its roofs.
