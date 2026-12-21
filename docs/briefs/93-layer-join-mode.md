# Brief 93 — A join mode for each layer; stops, rail stations, hospitals, schools and permits

**For:** Sonnet. **Folders:** `pipeline/pipeline/layers.py`, `pipeline/tests/test_layers.py`, the `layers:` line of each `towns/<id>/town.yaml`, `pipeline/sources.lock.json` (through `layers-pin` only), `viewer/src/layers.ts` and its tests (only if a step below needs it), `viewer/scripts/e2e.mjs`, `docs/specs/scene-contract.md` (one entry), one report.

Read first: contract v2.23, v2.25, v2.30 (`layers.json`, the joins `osm`, `lmi`, `inside`, `within`) and v2.32; `pipeline/pipeline/layers.py` (`join_all`, `pick`, `pin_layers`, `WITHIN_NEAR_M`, `WITHIN_MAX_PRECISION_M`); `viewer/src/layers.ts`; the three backlog lines "Per-layer join mode", "GISint layer `permits.cluj-napoca`" and "New GISint layers, not pinned"; the meta file of each new layer in `~/xdev/g2/GISint/data/out/` (read only; another session owns that folder).

## Why

Today every layer joins by the same rules. Three kinds of layer need different ones (GISint session, 2026-12-21):

- A **stop** is a pole on the street. It must keep its circle and never attach to a building, also not by the 5 m rule.
- A **permit**, and a **school** matched by address, is located at a building but is not the building. Its `osm` match must not give the building a name, a status or a search title.
- A **rail station** or a **hospital** from OSM is the building: the rules of today are right.

## Work

1. **Join mode.** One table in `layers.py`, `JOIN_MODE = {layer id: mode}`, default `identity`. Do not put the key in `town.yaml` or in the GISint meta (GISint never changes a file, and the mode does not differ by town).
   - `identity`: as today (`osm`, `lmi`, `inside`, then `within`).
   - `place`: an `osm`, `lmi` or `inside` hit is written as `within` (same building, location only). The `precision_m` limit still applies to a hit by position; an `osm` match from the source is kept also when `precision_m` is large (the source matched the address, not the point): confirm this in the data and say what you found.
   - `none`: no join at all; the feature stays free.
   - Modes: `stops: none`, `permits: place`, `schools: place`, the others `identity`.
2. **Tests** for each mode (a stop in an outline stays free; a permit with `osm` gets `within` and the building keeps its name and tags; an unknown layer is `identity`).
3. **Pin and add the layers.** Add to the `layers:` line of the 14 towns: `stops`, `rail-stations`, `hospitals`, `schools`. Add `permits` to Cluj only. Not `schools-2017`, `seismic-risk-b`, `geonames`, `lmi-inp`, `lmi-rowiki`. Run `layers-pin` for each town. A layer with no file for a town, or with 0 % cover, must not fail the build and must not appear in the menu: fix `pick` or the build if it does (Poiana Brașov got the Alba Iulia extract of `overture-places` with 0 % cover; see the last activity entry of track T), with a test.
4. **Viewer.** The layer menu, the circles, the cards and the search must work for the new layers with no code for a single layer. Check and fix only what is wrong:
   - each new layer has a Romanian title, a colour that differs from the others, and is off by default;
   - the rail-station card says that the number of trains is for the whole 2026-2027 timetable, not for one day (if the field label from GISint does not say so, add a note through a general mechanism such as a `note` of the layer, not a special case in the code; if no such mechanism exists, report it and do not invent one);
   - permits: up to 18 share one point. Report how many free circles stack and how it looks. Do not build grouping in this brief.
5. **Contract:** one entry at the next free version on `main` when you write it (v2.32 is taken): the join modes and the table.
6. **Measure and look.** Build Brașov, Cluj and Viscri into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-93/` ("before" from `main` code first, then "after"). Every `.glb`, `buildings.json` and `info.json` identical; only `layers.json` and `manifest.json` change. Give for each new layer and town: features, joins by kind, free. Give the size of `layers.json` before and after (raw and gzip) and the first-view size from e2e (budget 3 MB; `layers.json` must not be in the first view). Screenshots with the new layers on at 1280×800 and 390×844: a street with stops, the Brașov or Cluj station, a permit on a building card, a school. Look at each.

## Output

Report `docs/briefs/reports/93-layer-join-mode.md`. Commit on branch `brief-93`. Do not copy releases into the main checkout.

## Rules

First run `git checkout -B brief-93 main` in your worktree. Do not edit other parts of `town.yaml`, other specs, `docs/backlog.md`, `docs/activity-log.md`, or anything in the GISint folder. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Run builds one after another. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; do not stop a process you did not start. Dev server port 5196 for screenshots, with symlinks to your build folder (do not commit them). Run the full pytest suite once, not beside browser tests (one known flake: `test_wide_brasov_is_tiled_stable…` fails under load and passes alone). The Mac has about 8 GB free: keep builds on the data disk. No push, no upload, no downloads.
