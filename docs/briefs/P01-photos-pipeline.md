# Brief P01 — Historical photos: pipeline

**For:** Sonnet. **Folders:** new `pipeline/pipeline/photos.py`, `pipeline/tests/test_photos.py`, small hooks in `build.py`, `export.py`, `__main__.py` and `fixture.py`, `towns/brasov/town.yaml` (one line), `towns/brasov/overrides/photo-places.yaml`, `pipeline/sources.lock.json` (through `photos-pin` only), `scripts/deploy.sh` (the gate), the committed `fixture-tiled`, one report.

Read first: contract v2.34 (the whole design), v2.7 (groups) and v2.23; `pipeline/pipeline/layers.py` as the pattern for pinning, sources and writing; `/Users/pax/devbox/pixeldust/docs/DATA-DICTIONARY.md`.

## Why

Another team catalogues old photos of Brașov. Today: 113 photos, 61 linked to 31 named places, 16 linked only to a street, 36 with no link, no coordinates and no pictures. Camera positions, bearings and building coordinates will come later: in the end each photo has both its camera point and its subject point. The owner wants the process first: new data must flow in with two commands. Data quality is not a goal of this brief.

## Work

1. **`photos.py`**: read the pinned files, resolve the positions, write `photos.json` by contract v2.34. Use an allowlist of fields. One function serves `build` and `photos`.
2. **Commands** `photos-pin` and `photos`. `photos` needs only `buildings.json`, the manifest and the pinned terrain. It updates `files.photos`, `stats.photos` and the entry in `sources`, and it changes no other file. A second run changes no byte.
3. **Log, for the data team:** the `counts` of the contract; places without a position with their number of photos; local values that the catalogue replaced; unknown ids in the local files (warn, do not fail). A broken value in the catalogue (a coordinate that is no number, a bearing outside 0 to 360) is skipped and logged with the photo code: one bad row must not stop the build.
4. **`photo-places.yaml` for Brașov:** a first draft for the 31 entities and 20 streets, from data that we have (`buildings.json`, `info.json`, `layers.json` of the current Brașov release, the pinned OSM). `status: proposed` everywhere, one short reason in `note`. For a street: a point in the middle of its OSM line in the old town. Leave a place out when the evidence is weak, and list it in the report. Do not search the web. Known conflicts, to leave out: `E-CASA-JEKELIUS` (the catalogue says Str. Michael Weiss, LMI says Republicii 17), `E-CAZARMA-ARTILERIE` ("Cercul Militar" is only an alternative name). Spend little time here: the data will change.
5. **Fixture:** add a synthetic `photos.json` to `fixture-tiled` that covers every branch: a place on a building, on a group, lost, street, without position; a photo with camera and bearing, with camera and derived bearing, with `fov`, with camera only, with subject only (own point and through an entity), with both, by street, unplaced, undated. All other files of the fixture keep their bytes, except the manifest.
6. **Deploy gate** by contract, with a check that a release without `approval` fails. The owner approved the public use of this layer for Brașov on 2026-12-21: write `approval: {by: owner, date: 2026-12-21, scope: public use, note: "metadata of the Pixeldust catalogue, proof of concept"}` in `town.yaml`.
8. **Demo positions** by contract, on for Brașov. Tests: a real value wins, the result is stable when a photo is added, no demo camera inside a building or outside the box, every invented value is marked. `photos` may need the streets and outlines: read them from the pinned OSM or from the release, and say which.
9. **Tests:** each position rule and its order; catalogue wins over local; camera and subject resolve apart, each alone and both; the three subject columns from `extra`; lost never gets a `fid`; group gives the main piece; derived bearing for the four compass directions (north is −z); a point outside the box; bad values; no forbidden field in the output (search the text for each `oldName` of the test data); `build` and `photos` give identical bytes.

## Measure

Run `photos` on a copy of the current Brașov release. Give the `counts`, the places placed and not placed, the size of `photos.json` (raw and gzip) and the run time. Confirm by sha256 that all other files are unchanged.

## Output

Report `docs/briefs/reports/P01-photos-pipeline.md`: what you measured, what you assumed, the places left out. Commit in small steps.

## Rules

Work in your own git worktree on branch `photos-p01`, made from `main`. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other specs, or anything in `/Users/pax/devbox/pixeldust` (another team; read only). Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`, beside the two `UV_` variables of `CLAUDE.md`. Run the full pytest suite once, not beside browser tests. Keep builds on the data disk (`/Volumes/geana/NAS-devbox/3d-cities/work/photos-P01/`): the Mac disk is nearly full. No push, no upload, no downloads. Do not copy a release into the main checkout. Stage only the paths that you changed. Stop and ask when a step needs a change of the contract.
