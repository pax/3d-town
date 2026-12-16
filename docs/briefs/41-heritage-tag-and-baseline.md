# Brief 41 — Heritage tag key fix, with a clean baseline of `main`

**For:** Sonnet. **Folder:** `pipeline/` (one constant in `roofs.py`, tests), one report. The data disk can be detached at short notice: commit in small chunks; track each detached job and stop it fast.

## Why

`roofs.py` `HERITAGE_KEYS` holds `ref:RO:LMI`. OSM spells the key `ref:RO:lmi` (taginfo, 2026-12-15: 0 objects against 2,748). A building that has only the monument code misses the heritage roof rule (`report 40`). The fix can change roofs in the nine towns, so it needs numbers and pictures.

## Steps

1. **Baseline.** Before any change, build all nine towns from your worktree (it is `main`) into a scratch folder on the data disk. Compare each file with the releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/<id>/` (read only; they are the brief 38 builds). Ignore the `built` line of `manifest.json`. This closes the open check of report 38. Report each difference; a difference is a finding, do not hide it.
2. **Count first.** For each town, count the buildings that carry `ref:RO:lmi` and none of the other heritage keys. If the count is 0 in all nine towns, make the fix, add the test and stop after step 4 with a short report.
3. **Fix.** Accept `ref:RO:lmi`. Keep `ref:RO:LMI` too (cost: one set entry). Add a unit test.
4. **Tests.** Full `uv run pytest -q` (not beside a build or a browser test). 
5. **Rebuild** the towns where the count is above 0, into `viewer/public/towns/<id>/` of your worktree. List the buildings whose roof changed (id, name, old and new roof kind and height).
6. **Pictures.** For at most eight changed buildings, the same view before and after. Read each PNG and say what you see, including what got worse. Start your own dev server on a free port; port 5173 belongs to another session.
7. **Report** `docs/briefs/reports/41-heritage-tag.md`: counts, the changed buildings, tests, pictures, choices and why, what is not done. Proposed backlog and log lines go in the report.

## Rules

Do not change a spec. Do not edit `docs/backlog.md` or `docs/activity-log.md`. Stage only your paths. No push, no upload. Large temporary files go under `/Volumes/geana/NAS-devbox/3d-cities/work/heritage-41/`.
