# Report: brief 74 (lock wins on a replay; tested quick start)

Branch `brief-74`. Commits: c7b4f0a (code, tests, guide) and the commit that adds this report and the README section.

## Step 1: is the old backlog line still true?

No. Hashes and mtimes are equal before and after two runs of the pipeline tests (the full suite `-k "not solver_crash"`, then a targeted run of the Brașov, tiled and porting tests):

| File | sha256 | mtime (epoch) |
|---|---|---|
| `/Volumes/geana/NAS-devbox/3d-cities/sources/SOURCES.json` | a8cbe4ed597f8c90e239cc6ea5f0143cc721a621a1c02cc722ea2d85c8b45be0 | 1797633646, 1797633646 |
| `pipeline/sources.lock.json` | 2535c69f16cc46b2cdc6e8d6e7d9d998ec9f71cbf486a9fdb32f9dfcbfb4a1ce | 1797637463, 1797637463 |

The overseer can close the line "The Brașov build tests rewrite `SOURCES.json`...". Caveat: the first full run was made with a bug of mine (a missing `import os`), so 7 tests that reach `write_release` failed. The pin step ran before it. After the fix I ran those tests again, and the files stayed equal.

## Change

- `fetch._merge`: a name that the tracked lock holds with another sha256 than the entry (or than the machine registry, when it holds the name) is a `RuntimeError`. The message names the lock file, both hashes, and says that an update of an input is a deliberate change of the lock in git. The check runs before any write, so neither file changes. A name that the lock lacks is added as before.
- `export._built_now()`: `built` comes from `SOURCE_DATE_EPOCH` (UTC, ISO 8601) when it is set; otherwise from the clock, as before.
- `docs/guide/README.md`: Sibiu has `aerial`, so the text says to run `aerial-fetch` first or remove the line (the example command now names Sibiu). A new paragraph tells a replay from an update and names `SOURCE_DATE_EPOCH`.
- `README.md`: "Quick start" at the top.

## Tests

- New `test_the_tracked_lock_wins_over_an_empty_registry`: empty registry, lock with another hash, error; registry not created, lock bytes and mtime unchanged; a new name is still added.
- New `test_built_follows_source_date_epoch_and_two_builds_have_equal_bytes`: `_built_now()` gives `2023-11-14T22:13:20Z` for 1700000000; two fixture builds have equal `manifest.json` bytes. Note: the fixture passes a fixed `built` already, so the byte check alone is weak. The unit assertion on `_built_now` is the real test of the variable.
- Full suite `-k "not solver_crash"` (before the `os` fix): 549 passed, 30 skipped, 7 failed (all `NameError: os`), 783 s. After the fix: the 7 previously failing tests, the 2 new ones and the 5 L12 pin tests pass (7 passed in 172 s; 5 passed in 1209 s for porting and tiled). I did not run the full suite a second time (brief rule).

## Quick-start run (temporary clone on the data disk, deleted at the end)

Run: `git clone` of the local repository and checkout of `brief-74`; `uv run python -m pipeline --fixture` (wrote both fixtures, 273372 bytes GLB, 9 buildings); `pnpm install --frozen-lockfile` (15.7 s); `pnpm dev --port 5190`; a Playwright screenshot of `#t=fixture-py`: title "Fixture (synthetic) 3D", no console error, the nine buildings visible. `curl` returned 200 for page, manifest and GLB. The dev server was stopped by its pid.

Only read, not run: `uv sync` (I used the shared venv through `UV_PROJECT_ENVIRONMENT`, as the brief's environment says), a real download, Sibiu `aerial-fetch`, a Sibiu build.

Finding: the committed `fixture-py/manifest.json` and `fixture-tiled/manifest.json` lack `stats.selections`. A rebuild changes both files. I did not commit them (outside the brief's folders). A follow-up can regenerate and commit them.

## Measured versus assumed

Measured: hashes and mtimes, test counts, the quick start run. Assumed: that a fresh machine has `uv`, Node and `pnpm` (the README says so); that `uv run` creates the venv on its own (not run, it needs network).
