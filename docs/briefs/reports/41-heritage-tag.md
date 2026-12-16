# Report 41 — Heritage tag key fix, with a clean baseline of `main`

## Done

- `pipeline/pipeline/roofs.py`: `HERITAGE_KEYS` accepts `ref:RO:lmi` and keeps `ref:RO:LMI` (one set entry).
- `pipeline/tests/test_roofs.py`: two cases added to `test_a_tall_untagged_block_is_flat_and_keeps_its_total_height` (both spellings keep the old rule).
- Full `uv run pytest -q`, run alone: **494 passed, 30 skipped** (422 s).

## Measured

**Baseline (step 1).** Built the nine towns from this worktree (`main` at `3eccf5b` plus the fast-forward) into `/Volumes/geana/NAS-devbox/3d-cities/work/heritage-41/base/<id>/`. Compared every file (sha256; `manifest.json` without the `built` line) with the releases in the main checkout (the brief 38 builds):

| Town | Files | Result |
|---|---|---|
| sibiu, oradea | 3 | identical |
| sighisoara, cluj, constanta, iasi, timisoara, ploiesti | 12 each | identical |
| brasov | 28 | identical |

This closes the open check of report 38: `main` builds the brief 38 releases byte for byte.

**Count (step 2).** Counted ways and relations with `ref:RO:lmi` in the OSM crops of each town (crop = scene plus 60 m), and how many of them have none of the other heritage keys (`historic`, `heritage`, `wikidata`, `wikipedia`, `ref:RO:LMI`):

| Town | with `ref:RO:lmi` | monument code only |
|---|---|---|
| brasov | 12 to 13 (two crops) | 0 |
| sibiu | 2 | 0 |
| oradea | 2 | 0 |
| sighisoara | 0 | 0 |
| cluj | 3 | 0 |
| constanta | 80 | 0 |
| iasi | 2 | 0 |
| timisoara | 9 | 0 |
| ploiesti | 54 | 0 |

Every object that has the code also has `heritage=*` (the mappers add both). The count of affected buildings is 0 in all nine towns, so the fix changes no roof today. The count is on crop files, not on the final building list; the crop is a little wider than the scene, so it can only over-count.

## Decided

- **Stopped after step 4, as the brief says for a count of 0.** No rebuild, no pictures: a rebuild cannot differ, because no building depends on the changed key. I did not rebuild to prove it (cost: 9 builds; the count already proves it).
- **Keep `ref:RO:LMI`.** Costs one set entry; protects a source that uses the old spelling.
- **Count on the OSM crop, not on a rebuild with tags.** `buildings.json` has no tags, and a counting script on the crop needs no change in the pipeline.

## Not done

- Steps 5 and 6 (rebuild, changed-building list, pictures): not needed, count 0.
- The count covers ways and relations; nodes with the code are not buildings.
- The flaky determinism test did not fail.

## Proposed lines

`docs/backlog.md`: mark `[x]` the bug "`roofs.HERITAGE_KEYS` has `ref:RO:LMI`" (brief 41: fixed, no effect on the nine towns: all 2 to 80 coded buildings per town also carry `heritage=*`). Mark the report 38 baseline check done.

`docs/activity-log.md`:
```
### 2026-12-17 — Brief 41: heritage tag key, baseline of main (Sonnet)
- **Done:** `HERITAGE_KEYS` accepts `ref:RO:lmi`; test cases added; `uv run pytest -q` 494 passed, 30 skipped. Baseline: nine towns built from `main` equal the brief 38 releases byte for byte (manifest without `built`).
- **Measured:** buildings with `ref:RO:lmi` per town: brasov 12-13, sibiu 2, oradea 2, sighisoara 0, cluj 3, constanta 80, iasi 2, timisoara 9, ploiesti 54. Buildings with the code and no other heritage key: 0 in all nine.
- **Decided:** no rebuild and no pictures, because the fix changes no building today. It matters for a town where mappers add the code without `heritage=*`.
```
