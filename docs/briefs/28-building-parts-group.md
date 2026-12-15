# Brief 28 — A building with parts is one building for the user

**For:** Sonnet. **Folder:** `pipeline/`, `viewer/`. **Do not push.**

## Why

OSM maps a complex building as one outline (`building=*`) plus `building:part` pieces. The pipeline draws each part as its own record with its own `fid`. When the parts cover the outline, the outline itself leaves `buildings.json` (`build.py`, `build_town`, "parent remainder"). Results: a click on Teatrul Național in Timișoara shows a part id with no name; a landmark override keyed by the building's OSM id finds nothing (Timișoara: way/194401985, relation/1404334, relation/58417); `s=<building id>` in a link selects nothing. Sibiu has 356 parts, Timișoara 271.

## Design (the overseer's; record a deviation with its reason)

Do **not** renumber or merge records: every drawn piece keeps its own record and `fid`, so every `.glb` stays byte-identical. Add a group on top:

1. **Pipeline, `buildings.json`:** each part record, and each remainder piece of an outline that has parts, gets `parent: "<OSM id of the outline>"`. A part with no `name` gets the parent's `name`. Add a top-level `groups` table: `{"<parent OSM id>": {"name", "fids": [...], "height_m": <max of the pieces>, "tags-derived fields that the viewer shows today for a building"}}`. A parent with a remainder piece is in its own group too. State what you did where a part belongs to two outlines or to none (measure how many).
2. **Viewer:** a click on a piece that has a `parent` selects the whole group: all its pieces are highlighted, the panel shows the parent's name, the height of the tallest piece with its source label, and "N părți" (Romanian UI copy: short, one term for each concept). `s=<parent OSM id>` in the URL selects the group, and "copy link" writes the parent id. A second click on a piece of the selected group may select that single piece: decide, keep it simple, and say what you chose. The height-source overlay stays per piece.
3. **Landmarks:** a landmark override whose `osm` is a parent id resolves: the model replaces all pieces of the group (as it replaces a single building today). Test it on a fixture; do not add a landmark to a real town.
4. **Contract text** for a v2.7 section (`parent`, `groups`), in your report.

## Measure first

For each of the nine towns: parts, outlines with parts, outlines fully covered (no remainder), parts with no outline, records that share one `osm` today. Before any change, record the hashes of all release files.

## Acceptance

- All `.glb` files of all nine towns are byte-identical to the baseline. Only `buildings.json` (and `manifest.json` hashes and sizes) change. Prove it with the hash lists.
- Timișoara: a click on the theatre selects the group and shows "Teatrul Național"; `#t=timisoara&s=way/194401985` selects it. Sibiu: the same on one parted building. Shots of both (look at them with the Read tool).
- The landmark keys of Brașov and Sighișoara and the 40 OSM ids of `docs/calibration/brasov-floor-counts.csv` resolve as before.
- First view budget: `buildings.json` grows; report the gzip size per town (limit 3 MB first view).
- Tests: pipeline tests for `parent` and `groups` on a synthetic outline with parts (covered, partly covered, orphan part); viewer unit tests for group selection and the URL; an e2e check on a parted building. Full pipeline suite clean in the last run; viewer unit tests; build; e2e on all nine towns and the two fixtures.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline` and `UV_NO_SYNC=1`. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/parts-28/`.
- Do not change `docs/specs/`. No Google data. No new downloads. Do not commit `pipeline/sources.lock.json` unless a pin really changed.
- Commit in small chunks. Stop your background processes before you report. Leave the nine releases in your worktree.

## Report

End with `docs/briefs/reports/28-building-parts-group.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, the counts per town, the hash proof, test results verbatim, shot paths. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
