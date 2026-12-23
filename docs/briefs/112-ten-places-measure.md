# Brief 112 — Ten places: measure the pinned data, propose centre and size

**For:** Sonnet. Author: session `3d-worker-2312` (Opus), 2026-12-23. **Measurement only. No scene build, no pipeline change, no `town.yaml`.**

## Why

The owner asked for ten places: Rădăuți, Onești, Sibiu (now 500 m; larger), Târgu Mureș, Brăila, Galați, Iași (now 1.5 km; "extend a bit"), Băile Herculane, Sfântu Gheorghe (Covasna county, not the village in the Danube Delta), Craiova. The author needs numbers to choose the windows and the EUBUCCO switches before the builds start. The matrix of `docs/data-sources.md` has 1 km windows, no row for Onești or Băile Herculane, and place nodes as centres.

## Read first

`docs/data-sources.md` sections 2, 4 and 7; `docs/briefs/reports/23-five-towns-bare.md` (the switch rules and the measure script); `docs/briefs/reports/98-fagaras-villages.md` (the table to follow); `docs/briefs/reports/50-aerial-fit-four-towns.md` only as needed; `docs/backlog.md`: the Iași scene options and the Sibiu items.

## Tasks

1. **Centre and window** from the pinned OSM extract. Choose the historic or civic centre, not the place node. Report the square or building with its OSM id.
   - For each place measure 1.5 km and 2 km (multiples of the 500 m tile). For Sibiu also check that Piața Mare, Piața Mică, Piața Huet, the lower town and the town walls fit.
   - Iași: compare the options in the backlog. The Palace of Culture must be inside.
   - Brăila and Galați: the old centre and the Danube front. Brăila has a radial street plan: say which streets the window cuts.
   - Băile Herculane: a narrow valley. The old baths centre and the new hotels lie apart: say what each window holds and what a longer window would hold.
   - List up to ten well-known buildings for each place with OSM id, and if they are inside.
2. **Numbers for each window:** OSM buildings; share with a height or level tag; one-to-one EUBUCCO match of untagged outlines; half-covered share; EUBUCCO area with no OSM building; the resulting `eubucco_transfer` (match under 90 %) and `eubucco_fill` (missing area over 10 %) switches; expected share of default heights.
3. **Fill quality.** Fill buildings get flat roofs (known limit, report 98, Șona). For each place where the fill is on: the count and the footprint area distribution (under 60, 60 to 150, 150 to 400, over 400 m²) of fill outlines, and the share of all buildings in the window that they make. Say for which places flat fill roofs would spoil the scene.
4. **Traps:** river, port, rail, bridges, steep ground (terrain range in the window where a pinned raster covers it), a window across a whole-degree line, ships or silos as buildings, OSM building parts.
5. **Cost:** the terrain and orthophoto windows that each scene still needs (requests, bytes). Do not fetch them.
6. **Rank** the ten places by expected result, with one line of reason.

## Rules

- Environment for each `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`. Never `uv add`, `uv remove`, `uv lock` or `uv sync`.
- Scratch in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-112/`, with the scripts. The internal disk is nearly full: write nothing large there. No network.
- Other sessions build on this machine. Run one heavy command at a time. Do not stop a process that you did not start.
- Write `docs/briefs/reports/112-ten-places-measure.md` and the raw numbers as `docs/evidence/ten-places.json` in the worktree given to you. Start the report with one table: place, id, centre, size, switches, buildings, warnings. Say "measured" or "assumed". Simplified Technical English. Commit only these two files. No push.
