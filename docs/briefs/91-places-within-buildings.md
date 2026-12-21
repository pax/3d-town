# Brief 91 — A layer point that lies in a building belongs to the building card, not to a circle

**For:** Sonnet. **Folders:** `pipeline/pipeline/layers.py`, `pipeline/tests/test_layers.py`, `viewer/src/layers.ts` (and `search.ts`, `style.css`, `main.ts` only where a line needs it), viewer tests and `viewer/scripts/e2e.mjs` (layers checks), `docs/specs/scene-contract.md` (one entry), one report.

Read first: contract v2.23, v2.25 and v2.27 (`layers.json`, join rules, pins); `pipeline/pipeline/layers.py` (`join_all`, `build_layers`, `point_changes`); `viewer/src/layers.ts` (`joinedTo`, `showJoined`, `featureBody`, the pin drawing); `viewer/src/search.ts` (layer entries); reports 81 and 83.

## Why

Owner, 2026-12-21 (relayed by the GISint session): "I'd like, instead of circles, when they overlap a building, attach that info to the building".

Today `join_all` joins by position (`inside`) only when `coord_quality` is `exact`. In the Brașov release all 1,612 `overture-places` features and 280 of 294 `lmi` features are free pins (measured by GISint on `89f8466`). The scene is full of circles over roofs.

## Work

1. **New join value `within`** (pipeline). After the rules `osm`, `lmi` and `inside`, a feature of any `coord_quality` whose point lies in a building outline joins that building with `join: "within"`. Candidate rule: the smallest outline that covers the point (ties: lowest fid), as for `inside`. No LMI-code or name guard is needed, because `within` claims location only. Context volumes (`kind: context`) are not candidates. A point outside every outline stays free, with its circle.
2. **`within` means "located in", not identity.** It must not give the building a name, an LMI status, or a search title. Example to test: the parish house BV-II-m-A-1142 lies in the outline of Biserica Neagră; the church must not become that monument. Keep `inside`, `osm` and `lmi` exactly as they are (byte-identical features for them).
3. **Viewer.**
   - No circle for a `within` feature. The pin layer draws only free features and, as today, the joined pins of `osm`, `lmi` and `inside` (do not change how those are drawn).
   - The building card lists `within` features in their own part, under the identity joins: heading "În această clădire (poziție aproximativă)". Group by layer. Show at most 8 rows, then a "Arată toate (n)" control. Each row: title and kind label; a click opens the same body that the pin card shows.
   - The layer switch still applies: a layer that is off shows no rows of that layer on the card.
   - The counts in the "Straturi" menu keep counting all features of the layer.
   - Search: a `within` feature stays findable; choosing it selects the building and opens the card with that row visible. The building's own search title does not change.
   - A building that is a piece of a group: the rows show on the group card (use the same fid list that `showJoined` receives).
4. **Contract.** One entry at the next free version number on `main` at the time you write it (brief 90 may take v2.29; check `git log` and the changelog): `join` may be `within`; its meaning; `pos` of a `within` feature (keep the source point in `src_xz` as for other joins).
5. **Tests.** Pipeline: `within` for an approx point in an outline; free outside; `inside` unchanged for an exact point; a context volume is no candidate; the counts in the stats. Viewer unit tests for the grouping and the limit of 8. e2e (Brașov links exist in the script): a building with `within` rows shows the part; no circle is drawn for them.
6. **Measure and look.** Rebuild Brașov and Viscri into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-91/`. Every `.glb`, `buildings.json` and `info.json` must be byte-identical to the release in the main checkout (only `layers.json` and `manifest.json` change). Report for Brașov, for each layer: free, `osm`, `lmi`, `inside`, `within` before and after; the largest number of `within` rows on one building. Screenshots of Piața Sfatului with the layers on, before and after, and of one card with more than 8 rows, at 1280×800 and 390×844. Look at each; say what reads.

## Output

Report `docs/briefs/reports/91-places-within-buildings.md`. Commit on branch `brief-91`. Do not copy releases into the main checkout.

## Rules

First run `git checkout -B brief-91 main` in your worktree. Do not edit `town.yaml` files, `pipeline/sources.lock.json` (revert any change a build makes), other specs, `docs/backlog.md`, `docs/activity-log.md`, `walls.py` or `build.py` (brief 90 works there). Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Another agent (brief 90) builds Alba Iulia and runs e2e on the fixed port 5198 at the same time: if `pnpm e2e` cannot bind its port, wait and try again; do not stop a process you did not start. Dev server port 5195 for screenshots, with symlinks to your build folder (do not commit them). Run the full pytest suite once, not beside browser tests. The Mac has about 8 GB free: keep builds on the data disk. No push, no upload, no new downloads.
