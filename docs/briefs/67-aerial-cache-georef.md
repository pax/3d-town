# Brief 67 — The aerial cache keeps its georeferencing on refetch

**For:** Sonnet. **Folders:** `pipeline/pipeline/aerial.py`, `pipeline/tests/`, one report. Check the mount of the data disk before each use.

Read first: `docs/reviews/2026-12-18-project-audit.md` finding 1; `pipeline/pipeline/aerial.py` (`window_bbox`, `pieces`, `fetch_town`, `Ortho`); `fetch.pin`.

## The defect

`fetch_town` names a piece by row and column (`p{r}_{c}.png`). When the file exists, it reuses the file but writes the newly computed bbox into `index.json`. After a change of the centre or the margin in `town.yaml`, the old pixels get new world coordinates. The registry keeps the old bbox, and `Ortho` does not compare the two. The audit measured a shift of 0.5 m east and 100 m south on a copy of Timișoara, with all checksums passing.

## Work

1. **Fail or keep, never move.** When a piece file exists, compare the requested bbox and size with the pinned entry (`bbox_epsg3844`, `size_px` in `SOURCES.json`). If they differ, choose one of:
   - (a) the existing window still covers the new scene window: keep the old `index.json` and its bboxes unchanged, and log that the pinned window is reused; or
   - (b) it does not cover: stop with a clear error that names the town, the old and new bbox, and the command to move the old folder aside.
   Pick (a) or (b) per case as above. Do not add a new folder key or a migration.
2. **Check on read.** In `Ortho.__init__`, compare each piece's `bbox`, `w`, `h` with the registry entry (`bbox_epsg3844`, `size_px`). A difference is an error, like a sha256 mismatch.
3. **Tests, no network.** In a temporary folder (monkeypatch `source_dir` and the registry paths; block `requests.get`): fetch a town once with fake PNG pieces, then shift its centre by 100 m and fetch again. Case (a): the world coordinates in `index.json` stay the same. Case (b): a clear error. A third test: a hand-edited `index.json` bbox makes `Ortho` fail.
4. **Current caches.** Run the read check on all 14 towns (`Ortho(tid)` for each town with `aerial` on). All must pass. Report the list.
5. **Byte identity.** Rebuild Sibiu and Timișoara and compare the release bytes with the current ones (exclude the `built` field of `manifest.json`, see the backlog). They must be identical.

## Output

Report `docs/briefs/reports/67-aerial-cache-georef.md`: the change, the tests, the check of step 4, the byte compare, and what you did not check. Commit on branch `brief-67`.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, any `town.yaml`, or files outside the folders above. Do not touch the pinned files on the data disk: work on copies. No network request. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Do not run the full test suite beside browser tests. No push, no upload.
