# Brief 100 — Constanța with the full harbour

**For:** Sonnet. Author: session `3d-ro-1812-hiking`, 2026-12-22. Owner, 2026-12-22: "extend Constanța to include full harbour".

The scene `constanta` is 1.5 km around Piața Ovidiu and is on the preview host. The Port of Constanța runs from the old harbour under the Casino south to Constanța Sud and Agigea (the Danube–Black Sea canal mouth), about 10 km; with its breakwaters it is several km wide.

Decision of the author: build the harbour as a NEW scene, id `constanta-port`, name "Constanța — Portul". Do not change `towns/constanta/`. The owner decides after the pictures if it replaces the town scene.

Read first: `CLAUDE.md`; `docs/briefs/94-mamaia-scene.md` and its report (a wide scene by the sea: terrain source, sea, photo memory, first-view budget); `towns/mamaia/town.yaml`; `docs/specs/trails.md` (area scenes; a rectangle is possible since contract v2.38, see `towns/` of the three massifs for the config keys); the backlog items "Sea: the waterline is jagged in harbours" and "Mamaia, known faults"; the Rules section of `docs/briefs/98-fagaras-villages.md` (it applies here).

## Task

1. Measure from the pinned OSM extract: the port extent (`landuse=harbour` / `industrial=port`, piers, breakwaters `man_made=breakwater|pier|groyne`, quays, basins, cranes `man_made=crane`, silos, tanks, rails, the canal mouth and the lock at Agigea), the old town and the Casino. Give the box that holds all of it, with the count and area of buildings, in EPSG:3844.
2. Choose the scene shape from the measure and from brief 94: a town scene of that size will not meet the first-view budget, so expect `kind: area` and a rectangle. The old town (the 1.5 km of `constanta`) must be inside, with the same building rules as far as an area scene allows. State what an area scene loses against the town scene `constanta` (aerial trees, yard green, landmark views, tile size).
3. Terrain: GEDTM30 refuses windows with NoData over the sea (Mamaia used GLO-30). Follow brief 94.
4. Orthophoto: the window is large. Before the fetch, print the plan (requests, expected bytes). Inside the limit of the Rules, fetch; above it, build without the aerial stage and report the plan.
5. Build. Numbers: buildings, heights by method, roofs, sizes of overview and tiles, first view, triangles and draw calls at the home view.
6. Pictures: home view over the whole port from the sea; the old harbour and the Casino; the container terminals of Constanța Sud; the breakwaters; the canal mouth. Read every PNG. Say what is wrong: jagged waterline, piers missing or under water, breakwaters as land or missing, cranes and silos as plain blocks or missing, ships (none).
7. Named views (`views:` in the yaml) for four or five places of the port. Home camera that shows the port, not the open sea.
8. Add the scene to `viewer/public/towns/index.json`; make the thumbnail.

## Checks

Two builds identical (`built` line excepted). `pnpm e2e` on the scene (brief 94 lists known script faults on scenes without a hiking route; check whether they still exist, and report, do not fix). `pnpm test`. No full `pytest` run.

## Output

Report `docs/briefs/reports/100-constanta-port.md`: the measure, the shape decision with numbers, the pictures, a plain verdict, what the harbour needs most (ranked: waterline, piers, cranes, silos, ships), and what replacing `constanta` by this scene would cost. Proposed backlog and log lines.
