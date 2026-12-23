# Brief 114 — Ten places: bare builds (three groups)

**For:** Sonnet, one agent for each group. Author: session `3d-worker-2312` (Opus), 2026-12-23. The owner asked for these places on 2026-12-23.

## Read first

`CLAUDE.md`; `docs/briefs/98-fagaras-villages.md` and its report (the pattern); `docs/briefs/reports/112-ten-places-measure.md` (numbers, traps, named buildings with OSM ids); `towns/ploiesti/town.yaml`; the entries on `eubucco_*`, `aerial` and `roofs` in `docs/specs/scene-contract.md`.

## Windows and switches (decided from report 112)

| Group | id | Name | Centre lat, lon | `size_m` | transfer / fill | Region | Note |
|---|---|---|---|---:|---|---|---|
| A | `sibiu` | Sibiu | 45.79669, 24.15178 | 1500 | off / on | RO12 | replaces the 500 m scene; keep `roofs.old_core_radius_m: 300` and extend it if the lower town shows flat blocks |
| A | `targu-mures` | Târgu Mureș | 46.54480, 24.56080 | 1500 | off / on | RO12 | 491 building parts |
| A | `sfantu-gheorghe` | Sfântu Gheorghe | 45.86740, 25.78660 | 1500 | on / on | RO12 | Covasna county |
| B | `iasi` | Iași | 47.16380, 27.58220 | 2000 | off / on | RO21 | replaces the 1.5 km scene; the centre moves about 300 m south, so that the Palace of Culture is inside |
| B | `craiova` | Craiova | 44.31792, 23.79494 | 1500 | on / on | RO41 | |
| B | `herculane` | Băile Herculane | 44.88500, 22.41950 | 2500 | off / off | RO42 | 2500 m, so that Hotel Roman and the new hotels are both inside; steep valley, `forest: true` |
| C | `braila` | Brăila | 45.27150, 27.97428 | 2000 | on / on | RO22 | `eubucco_fill_skip: {on_water: true}` |
| C | `galati` | Galați | 45.43570, 28.05406 | 2000 | on / on | RO22 | `eubucco_fill_skip: {on_water: true}` |
| C | `radauti` | Rădăuți | 47.84510, 25.91642 | 1500 | on / on | RO21 | 64 % fill buildings |
| C | `onesti` | Onești | 46.24941, 26.76083 | 1500 | on / on | RO21 | |

`tile_m: 500` (Iași, Brăila and Galați: 400, because the engine needs an odd number of tiles and 2000 / 500 is even), `buffer_m: 0`, terrain `gedtm30`, the aerial stage on (`roof_colour`, `trees`, `yard_green`), the layer list of Ploiești. `forest` where a wood lies in the window. You may move a centre by at most 150 m if a named building is cut; say why.

Group C needs `eubucco_fill_roofs: pitched` (brief 113) and starts after its merge. Groups A and B start without it. The author tells you when it is merged; then merge the branch he names, set the key in your fill places and rebuild.

## Tasks, one place at a time

1. `town.yaml` with the reasons as comments, as in Ploiești. For Iași move or check whatever depends on the old centre (`overrides/landmarks.yaml` and its tests).
2. Pin the terrain windows, the orthophoto (`aerial-fetch`) and the layers (`layers-pin`). State requests and bytes. If a layer has no file for the town, leave the layer out of the list and name it in the report. If the orthophoto has no picture there, build without the aerial stage and say so.
3. Build. Record the table of report 98, section 4, and the count of fill buildings.
4. Pictures: home view, far view, two well-known buildings, one street, the height-source overlay, one crop against the orthophoto. Read every PNG. Say plainly what is wrong. Look for the traps of report 112 (bridges, rivers, rails, parts, steep ground).
5. The five most missed landmarks for each place, with OSM ids, as input for later models.
6. Entry in `viewer/public/towns/index.json`: new places with `"draft": true` (another session could upload the viewer before the release), Sibiu and Iași stay as they are. `thumb_camera` on the best-known building, and a thumbnail.
7. `TOWN=<id> pnpm e2e`. Budgets: first view at most 3 MB gzip, whole scene at most 12 MB gzip. If a place is over a budget, report the parts that cost most; do not change the engine.

## Checks

Two builds of one place in the group identical (`built` line excepted). `pnpm test`. The pytest files that name Sibiu or Iași. No full `pytest`: the author runs it at the merge.

## Rules

- Work only in your own worktree and branch. Commit after each place; stage only your paths. No push, no upload.
- Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/pipeline/`, `viewer/src/`. If a build fails because of code, record the cause (file, function, OSM object) and go on to the next place.
- Environment for each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`. Never `uv add`, `uv remove`, `uv lock` or `uv sync`.
- Scratch, releases (`--out`) and pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-114/<id>/`; link a release into `viewer/public/towns/` of your worktree with `ln -s`. The internal disk is nearly full. Do not touch the releases of the main checkout.
- Network: only the pinned-source commands of the pipeline, one request at a time, at most 15 requests and 250 MB for one place. No Google, no street-level imagery, no other source.
- Viewer: link `viewer/node_modules` from `/Users/pax/xdev/l/3d-town/viewer/node_modules`. Use only the port given to you. No `pnpm build` into `viewer/dist`.
- Other sessions and sibling agents build on this machine. Run one heavy command at a time. Do not stop a process that you did not start.
- Report `docs/briefs/reports/114-ten-places-<group>.md` in Simplified Technical English: numbers, picture paths, a plain verdict for each place, faults ranked, "measured" or "assumed" for each claim, proposed backlog lines.
