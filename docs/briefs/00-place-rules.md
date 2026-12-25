# Rules for each brief that builds a place (2026-12-25)

**Read first:** `CLAUDE.md`; brief 141 (Buzău) with its report; brief 126 with its report (sections "Checks" and "Deliver"); the `town.yaml` of Buzău and Brăila; for models `docs/specs/landmarks-ten-places.md` and `mesh-landmarks.md`; for the ground under large buildings brief 140 (`terrain.flatten`).

**Files:** `towns/<id>/`, one entry for each place in `viewer/public/towns/index.json` with `"draft": true`, new pins in `pipeline/sources.lock.json`, an own section of a landmark spec, an own test file, the report. `atlas.ts`, `places.ts`, the backlog, the activity log and the contract stay with the overseer.

**Steps for a place:** measure windows and commit the measurement. Build: roofs, fill only if it helps, roof colour, trees, yard green and ground photo from the MApN orthophoto; layers as in Buzău; views with names, home camera, `thumb_camera`, `thumb.webp`. `streets.json` comes with the build. Use `terrain.flatten` when a large building stands on a false hill. Look at pictures from four sides and from close, and correct what looks wrong: slabs, floating or buried buildings, missing blocks at the main square.

**Models:** each place needs at least one better-defined building (owner, 2026-12-24). Proportions from photos of at least two sides, OSM outline and published measures. State for each measure: published, photo or assumed.

**Downloads allowed** (the owner asked for new places, 2026-12-25; same sources as before): the MApN orthophoto (at most 16 requests and 150 MB for a place), the terrain windows and Copernicus tiles of the normal fetch, Wikimedia Commons (at most 20 requests and 20 MB for a place, for measuring only, never in git). Nothing else: no Google imagery, no `geoportal.ancpi.ro`, no trail platform, no login. Never put a name, an email address or the project name in a request.

**Machine:** set `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `UV_NO_SYNC=1`, `PYTHONPATH=<worktree>/pipeline`; run in `pipeline/`. Output and scratch files in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-<n>/`; releases in `…/release/<id>`, built from a clean commit. The internal disk is nearly full: no large files there. `viewer/node_modules` is a link to `/Users/pax/xdev/l/3d-town/viewer/node_modules`. In your worktree, link `viewer/public/towns/<id>` to your releases; the other places are links to the targets that `readlink` shows in `/Users/pax/xdev/l/3d-town/.claude/worktrees/ortho-start/viewer/public/towns/`; those folders are read only. The shell is zsh: a glob without a match cancels the command; there is no `timeout`. Browser headless only. Start long commands with `caffeinate -i`. One build and at most two e2e runs at a time, each with its own `PORT`. Do not edit viewer source while e2e runs in the same worktree.

**Git:** only your own branch and worktree; small commits; stage only your own paths; no `git stash`; no push, no upload, no change in the main checkout. Commit messages end with:
`Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_012EFuHgH58DeH52ujpaS5bq`

**Checks:** the tests of what you changed, then all of pytest once at the end; `tsc` and Vitest; e2e on each new place; two builds give the same bytes.

**Deliver:** `docs/briefs/reports/<n>-….md` (summary first; numbers; faults; what is assumed; what was not checked; requests, bytes and licences; start and end time of each phase, for the time estimate of new scenes), pictures in `work/brief-<n>/pics/`, and a last message with the same summary, the release folders, the last commit and proposed backlog and log lines. If something does not work, stop and report with pictures; do not hide it.
