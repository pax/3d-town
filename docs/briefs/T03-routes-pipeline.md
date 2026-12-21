# Brief T03 — Area scene, part 2: routes, pistes, lifts and places in the pipeline

**For:** Sonnet (build). **Worktree:** `/Users/pax/xdev/l/3d-town-trails`, branch `trails`. Starts after brief T02 is accepted.

Read first: `CLAUDE.md`; `docs/specs/trails.md` §5 to §8 and §11; `docs/specs/scene-contract.md` section vA.1; reports T01 (part A, part D items 2, 3, 4, 7) and T02; `scripts/trails/osm_survey.py` (how T01 read the relations).

## Goal

A build of `towns/poiana-brasov/` writes `routes.json` and `places.json`, the tile layers `pistes` and `lifts`, and a forest that is open along the ski slopes. The viewer work is brief T04; this brief delivers the data and a fixture for it.

## Work

1. **OSM crop.** An area scene needs the route relations. Find out why the build crop holds none (T01 says the `-S types=multipolygon` option drops them; verify). Change the crop for `kind: area` only. The crop must not pull whole long-distance relations (E8 is 1,279 km): keep the member ways inside the crop box. If `len_full_m` needs complete relations, compute it in a separate cheap step or leave it out, and say which.
2. **Reader.** Hiking and bike route relations, piste ways and ski relations, aerialway ways with their pylon and station nodes, and the place points (`trails.md` §5.1, §8).
3. **Lines and routes** by `trails.md` §5.2 and §5.3: cut the ways into lines where the route set changes; drape, sample, simplify, round; marks from `osmc:symbol`; chains with climb and descent; piste and lift records. Deterministic ids and order.
4. **Piste bands** (`trails.md` §6): buffer, union, drape into the tile layer `pistes` and into `ovs_<tile>`; subtract from the wooded ground and from the tree scatter; a way with `piste:type` gives no earth trail strip.
5. **Lift supports** (`trails.md` §7): layer `lifts`; cable heights in the lift lines.
6. **`places.json`** (`trails.md` §8).
7. **Manifest:** `files.routes`, `files.places` with `gzip_bytes`, `stats.routes`. A town scene writes none of these.
8. **Fixture:** extend the tiled fixture writer (`pipeline/pipeline/fixture.py`, release `viewer/public/towns/fixture-tiled`) or add a small `fixture-area` release with one hiking route on two lines, one shared line with two routes, one piste with a band, one lift with two supports, and three places. Brief T04 tests against it. Prefer a new `fixture-area`, so that the existing fixtures keep their bytes.
9. **Preview:** `python -m pipeline preview` draws the route lines over the PNG of an area release, so that the data can be checked without the viewer.

## Checks

- **Byte identity** of Brașov and Sibiu before and after, as in brief T02. The existing fixtures keep their bytes.
- Counts against report T01: 21 hiking relations and 7 ski relations touch the 6 km window (the 7 km scene may hold more: explain each difference); 44 piste ways; 11 lift lines; 31 pylons; 8 peaks. Total line length against the 60.8 km of unique hiking way length.
- For each hiking route: `len_m` against the T01 table (within 2 % for the same window, or explain).
- Lifts: list the lowest clearance of each; say which cables run under the ground and why (terrain model or missing pylons).
- Piste bands: share of the band area that was wooded ground before the cut; trees removed.
- Sizes: `routes.json` and `places.json` raw and gzip; the growth of the tiles and of the overview.
- `uv run pytest -q` passes with new tests (line cutting on a shared way, `osmc:symbol` parsing, chain and climb on a synthetic slope, band cut of the forest, cable heights, deterministic output). Two builds give identical bytes.
- Pictures (preview PNGs and, if the viewer shows the new layers without code, screenshots) to `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T03/shots/`: the whole scene with all lines, the slopes with bands, one lift in profile. Look at them.

## Rules

As in brief T02 (environment, disk, port 5183, no push, no outside platforms, stage only your paths, commit trailer, no backlog or log edits). You may change `pipeline/`, tests, the fixture release, `towns/poiana-brasov/`. Viewer code only where a loader would crash on the new layers. Record each deviation from the spec in `trails.md` §11 with its measurement. Stop a step and report when it would change an invariant, another spec or a dependency.

## Output

`docs/briefs/reports/T03-routes-pipeline.md`: files changed, the count and length tables, the lift clearance table, sizes, byte-identity result, tests, pictures, deviations, what you did not check. Final message: the commits, the five main numbers, each failure, each assumption.
