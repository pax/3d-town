# Brief 74 — The tracked lock is the truth for a replay; a tested quick start

**For:** Sonnet. **Folders:** `pipeline/pipeline/fetch.py`, `pipeline/tests/`, `README.md`, `docs/guide/README.md`, one report. Check the mount of the data disk before each use.

Read first: `docs/reviews/2026-12-18-project-audit.md` finding 5 (last bullet); the backlog lines "The Brașov build tests rewrite `SOURCES.json`…" and "Manifest `built` field differs…"; `pipeline/pipeline/fetch.py` (`pin`, `_merge`, `ensure`, `LOCK`); `pipeline/tests/test_release.py` (L12 tests); `docs/guide/README.md`.

## Work

1. **Is the old backlog line still true?** Record the mtime and sha256 of `/Volumes/geana/NAS-devbox/3d-cities/sources/SOURCES.json` and of `pipeline/sources.lock.json` in your worktree, run the pipeline test suite (`-k "not solver_crash"`), and compare. If either file changed, find the test and fix it (it must use a temporary registry and lock, as the L12 tests do). If neither changed, say so: the overseer closes the line.
2. **The lock wins on a replay (decided by the overseer).** In `_merge`: a name that the tracked lock holds with another sha256 is an error, as it is for the machine registry today. The error names the file, both hashes, and says that an update of an input is a deliberate change of the lock in git. A name that is missing from the lock is added as today. Test: an empty machine registry plus a lock that holds the name with another hash → error, and neither file changes.
3. **`built` and byte identity.** Read `SOURCE_DATE_EPOCH` when it is set, and write `built` from it (UTC, ISO 8601). Without it, keep today's behaviour. Test: two builds of the fixture with the variable set give byte-identical `manifest.json`.
4. **Quick start.** In a temporary clone on the data disk (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-74/clone/`, not on the Mac disk), follow only what you write: from `git clone` to the fixture release in the viewer (`--fixture`, `pnpm dev`, the fixture URL). Write that as a short "Quick start" section at the top of `README.md`. Then correct the Sibiu part of `docs/guide/README.md`: Sibiu has `aerial` on today, so the guide must say to run `aerial-fetch` first or to remove the `aerial` line. Do not run a real download: say which steps you ran and which you only read. Add one paragraph that tells a replay (pinned inputs, the lock in git) from an update (a new input: a deliberate change of the lock).

## Output

Report `docs/briefs/reports/74-pins-and-quick-start.md`: step 1 result with the hashes, the change, the tests, the quick-start run (commands and their output, shortened), and what you did not check. Commit on branch `brief-74`.

## Rules

First run `git checkout -B brief-74 main` in your worktree. Do not edit `docs/backlog.md`, `docs/activity-log.md`, `docs/specs/`, any `town.yaml`, or files outside the folders above. No network request except the `git clone` of the local repository and `pnpm install` in the temporary clone. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Other agents run builds at the same time: run the full test suite once only, and do not run it beside browser tests. Revert any change to `pipeline/sources.lock.json` that a build makes. Dev server port 5190. Stop only processes you started, by process id. Delete the temporary clone at the end. No push, no upload.
