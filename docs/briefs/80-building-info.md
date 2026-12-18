# Brief 80 — Addresses and OSM details of a building (`info.json`, contract v2.21)

**For:** Sonnet. **Folders:** `pipeline/pipeline/` (export and the feature data it needs), `pipeline/tests/`, `viewer/src/` (a new file for the card section; a few lines in `main.ts`), `viewer/tests/`, `viewer/public/towns/fixture/`, `pipeline/fixture-py/`, one report. Work in your own git worktree, on branch `brief-80`.

Owner, 2026-12-18: "We need to display known street addresses and other existing placemark info for each object." This brief shows what OSM already holds. External layers (heritage list, fountains) come in a later brief, from the GISint project.

Read first: `CLAUDE.md`; `docs/specs/scene-contract.md` section **v2.21** (the spec for this brief: follow it exactly); `pipeline/pipeline/export.py` `_building_table`; `pipeline/pipeline/features.py` (`out["points"]`, the node tags); `viewer/src/main.ts` `renderCard`.

## Task

1. **Measure first** (Brașov, Sibiu, Cluj, Viscri, from the pinned OSM crops): of the buildings in `buildings.json`, how many have `addr:*` on the outline, how many get an address only from an address node or an entrance node, how many have no address; how many have at least one allowlisted tag; how many have POIs. Say whether the address nodes are in the node data that `features.py` keeps; if they are not, keep them (all tagged nodes in the town box).
2. **Pipeline:** write `info.json` as in v2.21, list it in `manifest.files.info` for schema 1 and schema 2. Node-to-building join: point inside the footprint or on its outline (0.5 m tolerance); a node in two footprints goes to the smallest one. Deterministic order everywhere.
3. **Viewer:** load `info.json` after the first view (also when a card opens before that). The card shows the first address under the title; a collapsed section "Date OSM" shows the rest (Romanian labels for the tag keys; the POIs as "name · kind"; a link "Vezi pe OpenStreetMap" to `https://www.openstreetmap.org/<osm>`). A group card uses the outline's record. No HTML injection: build DOM nodes, `textContent` only; links only as in v2.21.
4. **Fixtures:** add `info.json` to `fixture/` and `fixture-py/` with one building with an address, one with a POI, one with a `wikipedia` tag.
5. **Build** Brașov and Viscri; report raw and gzip bytes of `info.json`. Look at three cards (address on the outline, address from a node, a building with POIs) in screenshots; read every PNG.

## Checks

Two builds of the same town are byte-identical (`built` line excepted). Unchanged `.glb` files and `buildings.json` against `main` for Brașov (this brief must not change the scene). `uv run pytest -q` alone at the end; `pnpm build`; `pnpm test`; `TOWN=brasov pnpm e2e` and `TOWN=fixture pnpm e2e`; first view still at most 3 MB.

## Output

Report `docs/briefs/reports/80-building-info.md`: the step 1 numbers per town, the sizes, the screenshots, what you assumed, what you did not check, proposed backlog and activity lines (do not write them into those files).

## Rules

Stop and ask if the contract v2.21 text does not fit the data (do not edit `docs/specs/`). Do not edit `docs/backlog.md` or `docs/activity-log.md`. Another session changes the card header (a Share button, branch `brief-68`): keep your card change in a new file and add at most a few lines in `main.ts`. Set `PYTHONPATH` to your worktree's `pipeline/` and `UV_NO_SYNC=1`. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/info-80/`; check the mount first. No network fetch, no new dependency. Start no detached process; stop only programs that you started, by process id. No push, no upload.
