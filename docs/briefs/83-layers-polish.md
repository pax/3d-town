# Brief 83 — Layer labels, safer join, pins on the roof, layers in all towns (contract v2.25)

**For:** Sonnet. **Folders:** `pipeline/pipeline/layers.py`, `pipeline/tests/test_layers.py` and the Brașov build test, `viewer/src/layers.ts`, `viewer/tests/layers.test.ts`, `viewer/scripts/e2e.mjs` (layers section only), `towns/*/town.yaml` (the `layers:` key only), `pipeline/sources.lock.json`, one report. Branch `brief-83` from local `main`: run `git checkout -B brief-83 main` first. Brief 82 (search, `viewer/src/search.ts`) runs at the same time: do not touch `search.ts`, `main.ts` or `index.html`.

Read first: `CLAUDE.md`; `docs/specs/scene-contract.md` sections **v2.23** and **v2.25** (the spec: follow it exactly); `docs/briefs/reports/81-information-layers.md`; `pipeline/pipeline/layers.py`; `viewer/src/layers.ts`; `~/xdev/g2/GISint/docs/contract-out.md` (`kind_label`, and `osm` set to the building outline for exact LMI points) and `~/xdev/g2/GISint/data/out/index.json` (read only; never write under `~/xdev/g2/GISint/`).

## Task

1. **Pipeline (v2.25):** copy `kind_label`; join rule 3 skips a building with another LMI code; a joined pin gets the building's representative point and its absolute top height, with the source point in `src_xz`; `licence_url` for layer sources. Remove the test workaround that strips `layers:` from the Brașov `town.yaml` copy (report 81), so the Brașov build test covers layers.
2. **Viewer:** show `kind_label`; never show the English `kind` slug. Use `src_xz` nowhere in the drawing; the pin card may say "poziția sursei" only if it helps (your choice, state it).
3. **Re-pin** the newest GISint files for Brașov (`lmi`, `osm-water`, `cismele-mymaps`, `overture-places`), if GISint has newer versions with `kind_label`. Then add `layers: [lmi, osm-water, cismele-mymaps, overture-places]` to the `town.yaml` of every other town (13), and pin. Viscri and the villages: same list.
4. **Build** Brașov, Sibiu and Viscri. Numbers per town and layer: features in the box, joins by rule, free pins; for Brașov, the change against report 81 (which features changed their join, and why). Check `BV-II-m-A-1142` and `BV-II-m-A-11574`.
5. **Look:** a building card with a joined monument (label in Romanian), a joined pin on its roof at a low tilt, a free Overture pin card. Read every PNG.

## Checks

Two Brașov builds identical (`built` line excepted). Every `.glb`, `buildings.json` and `info.json` of the three towns identical to a build from `main` (this brief changes only `layers.json` and the manifest). `uv run pytest -q` alone at the end; `pnpm build`; `pnpm test`; `TOWN=brasov pnpm e2e`; `TOWN=fixture pnpm e2e`.

## Output

Report `docs/briefs/reports/83-layers-polish.md`: the numbers, `layers.json` sizes for the three towns, screenshots, what you assumed, what you did not check, proposed backlog and activity lines.

## Rules

Stop and ask if v2.25 does not fit the data (do not edit `docs/specs/`). Do not edit `docs/backlog.md`, `docs/activity-log.md`. Build into your worktree or `/Volumes/geana/NAS-devbox/3d-cities/work/layers-83/` (check the mount), never into the main checkout. Set `PYTHONPATH` to your worktree's `pipeline/` and `UV_NO_SYNC=1`. No network fetch, no new dependency. Start no detached process; stop only programs that you started, by process id. No push, no upload.
