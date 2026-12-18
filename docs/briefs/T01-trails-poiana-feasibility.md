# Brief T01 — Feasibility: a mountain scene with trails, bike trails and ski slopes (Poiana Brașov + Postăvaru)

**For:** Sonnet (measurement). **Output:** one report with measured numbers and pictures. No change to the engine, the specs, the contract, the backlog or the log. The `T` series numbers the briefs of the trails track, so that they do not collide with the town briefs.

Owner, 2026-12-18: a sister product of the town scenes that renders hiking trails, bike trails and ski slopes; Poiana Brașov first; same repo, new scene kind; first extent Poiana Brașov + Postăvaru, about 6 × 6 km. A later step layers the owner's Strava history as a heat layer (not in this brief).

**Where you work:** the git worktree `/Users/pax/xdev/l/3d-town-trails`, branch `trails`. Do not touch `/Users/pax/xdev/l/3d-town` (another session works there). Scratch: `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T01/`. Check the mount of the data disk before each use.

Read first: `CLAUDE.md` (commands, the shared Python environment rule: set `PYTHONPATH` to `/Users/pax/xdev/l/3d-town-trails/pipeline` and `UV_NO_SYNC=1`), `docs/specs/scene-contract.md`, `docs/specs/terrain.md` §1 to §5, `pipeline/pipeline/features.py` (`read_osm`, `sort_trails`), `forest.py`, `tiled.py`, `build.py`, and report 65 (`docs/briefs/reports/65-villages-and-yogyakarta.md`) as a model of the report form.

## Part A — What OSM holds (pinned Romania PBF, `sources/romania-latest.osm.pbf`)

Window: a square of 6 km. Fix its centre from OSM: it must hold the resort of Poiana Brașov, all ski slopes and lifts of the Postăvaru massif and the Postăvaru peak (1,799 m). Start near 25.560 E, 45.582 N (approximate, not verified) and state the centre that you chose and why. Say what a 6 km square cuts off (for example trails that go down to Brașov, Râșnov or Timișu de Jos) and what square would hold them.

Measure in the window and give counts and total length in km:
1. Route relations: `route=hiking`, `foot`, `mtb`, `bicycle`, `piste`, `ski`. For each kind: count; share with `name`, `ref`, `osmc:symbol`, `network`; the list of names with their marks; the length inside the window and the full length.
2. Ways: `highway=path|footway|track|steps|cycleway` by kind; share with `sac_scale`, `mtb:scale`, `trail_visibility`, `surface`, `bicycle`. How many km of path are in no route relation.
3. Pistes: `piste:type` by value (downhill, nordic, sled, skitour…), `piste:difficulty` by value, `piste:name` / `ref`; mapped as a line, as an area, or both; for areas the width range. Say if the forest polygons already have gaps where the slopes are (does `landuse=forest` / `natural=wood` cover the pistes?).
4. Aerialways: by kind (gondola, cable_car, chair_lift, drag_lift…), with names, lengths, stations and pylons (`aerialway=pylon`).
5. Other content of a mountain map: peaks, saddles, huts and shelters (`tourism=alpine_hut|wilderness_hut`, `amenity=shelter`), springs, viewpoints, guideposts, cliffs and rock, streams, parking.
6. Buildings: count; tagged heights and levels; share of wooded ground in the window.

Use the tooling that the repo already uses to cut and read OSM (see `fetch.py`); do not add a dependency to the project. A script of yours may live in the scratch folder; copy the final version to `scripts/trails/` in the worktree so that the numbers are reproducible.

## Part B — Terrain

GEDTM30 window for the square (the pipeline fetches it by range reads; a pinned file is written to `sources/` by the normal build: that is allowed, say what was written). Give: elevation min / max, the elevation at the resort centre and at the peak against the published values, the slope distribution (share above 30° and 45° on the 10 m grid), and a hillshade picture. Compare with Copernicus GLO-30 (`N45_E025` is pinned) on the pistes and in forest: the difference tells how far the canopy lifts the surface model. Say where a 30 m grid visibly fails for this product (piste cuts, ridges, cliffs, the summit).

## Part C — One bare build with today's engine

Throwaway config `towns/poiana-brasov/town.yaml` on the branch (model: `towns/rasnov/town.yaml`; `eubucco_region: RO12` is assumed, verify it; aerial stage off for the first run). Build with `--out` to the scratch folder, not to the internal disk: the internal disk has about 16 GB free. Use at most 1 GB of it.

1. Build with `tile_m: 500` (the size must be an odd multiple: 6500 m) and with one larger tile size that the code accepts or nearly accepts (for example 1500 or 2000 m). Do not change engine code to make a run pass. If a run fails, record the error and the place, and continue with a smaller scene (for example 3500 m) to get the other numbers.
2. Record for each run: wall time by stage, peak memory if easy, release size (raw and gzip), overview size, tile count and the largest tile, the tree count against the cap, the count of trail strips (`trail_forest`, `trail_green`), what happens to pistes and aerialways today (ignored, or drawn as something wrong).
3. Viewer: link or copy the release into the worktree viewer (`viewer/public/towns/`, a symlink to the data disk is fine), `pnpm install`, dev server on port **5183** (5173 belongs to another session; stop your server by its process id at the end). Take screenshots (`TOWN=poiana-brasov pnpm shots`, or Playwright directly): the home view, the whole massif from the north, a close view of a ski slope, a close view of a forest trail. Record the first-view bytes and a frame time if the tooling gives one.
4. Look at the pictures and describe plainly what is wrong or missing.

## Part D — What must change

A list, ordered by need, each item with: the file or spec it touches, a size estimate (lines or agent hours), and the evidence from A to C. Cover at least: tile size and grid step for a 6 km scene; the far forest (the tree cap); route relations as pickable features (what the `_FEATURE_ID` scheme and `buildings.json` can carry, what needs a new file); pistes as areas or buffered lines; lift cables and pylons; the labels; the default camera for a scene with 800 m of relief. Do not design the solution in detail: name the options and what you measured that bears on them.

## Rules

Measure where you can; label each claim measured, published (with the URL) or assumed. No fetch from Trailforks, Komoot, Strava, Google or any similar platform. Web only for published reference values (peak elevation, piste list of the resort); a few requests; generic client name; no project or personal data. No paid calls. Downloads: at most 500 MB, into the scratch folder. Do not edit engine code, specs, backlog or log. Start no detached process that outlives you; stop only programs that you started, by process id. No push, no upload, no merge.

Commit on the branch `trails` in small chunks, staging only your paths: the `town.yaml`, `scripts/trails/`, the report. Do not commit the release.

Stop and ask if a step would need a change to a spec, the contract, an invariant or a dependency.

## Output

`docs/briefs/reports/T01-trails-poiana-feasibility.md`: the tables of Part A; Part B numbers; Part C run table and what the pictures show (name the picture files; keep them in `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T01/shots/`); Part D list; decisions for the owner in plain words; what you did not check. In your final message give the path of the report, the commits, and the five most important findings.
