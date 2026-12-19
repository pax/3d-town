# Brief 84 — Polygon layers as lines on the terrain (contract v2.27)

**For:** Sonnet. **Folders:** `pipeline/pipeline/layers.py`, `pipeline/tests/test_layers.py`, `viewer/src/layers.ts`, `viewer/tests/layers.test.ts`, `viewer/scripts/e2e.mjs` (layers section only), `towns/brasov/town.yaml` and `towns/sibiu/town.yaml` (the `layers:` line only), `pipeline/sources.lock.json`, one report. Branch `brief-84` from local `main`: run `git checkout -B brief-84 main` first. Do not touch `main.ts`, `index.html`, `search.ts`; if the layers menu needs a change there, stop and ask.

Owner, 2026-12-18: information layers over the buildings and placemarks. Brief 81 drew point layers. GISint (`~/xdev/g2/GISint`) also has polygon layers: administrative units (`uat-ancpi`, ANCPI, CC BY 4.0), protected natural areas (`protected-areas`, Ministry of Environment, CC BY 4.0; Brașov has the Tâmpa reserve), and neighbourhoods (`neighbourhoods`, Overture divisions from OSM, ODbL; Brașov 8, Sibiu 5).

Read first: `CLAUDE.md`; `docs/specs/scene-contract.md` sections **v2.23**, **v2.25** and **v2.27** (the spec: follow it exactly); `pipeline/pipeline/layers.py`; `viewer/src/layers.ts`; `~/xdev/g2/GISint/docs/contract-out.md` and `~/xdev/g2/GISint/data/out/index.json` (read only; never write under `~/xdev/g2/GISint/`).

## Task

1. **Pipeline:** polygon layers as in v2.27. Pin `uat-ancpi`, `protected-areas` and `neighbourhoods` for Brașov and Sibiu (`layers-pin`, from your worktree with `PYTHONPATH` set to it: check afterwards that the main checkout's `pipeline/sources.lock.json` is unchanged). Add the three ids to the `layers:` line of Brașov and Sibiu.
2. **Measure** for Brașov and Sibiu: per polygon layer, features with lines, features in `around`, line vertices, `layers.json` size added (raw, gzip). Say which UAT boundaries cross each town box.
3. **Viewer:** the lines, the labels, the label card, the `around` line in the switch. Lines must stay visible on slopes (Tâmpa) and must not flicker against the terrain (choose the simplest fix: a height offset, `polygonOffset`, or drawing order; say which and why).
4. **Look:** Brașov home view with each polygon layer on; Tâmpa from a low tilt with `protected-areas` on; a label card. Sibiu with `neighbourhoods` on. Read every PNG.

## Checks

Two builds identical (`built` line excepted). Every `.glb`, `buildings.json` and `info.json` identical to a build from `main`. A town without polygon layers: `layers.json` identical to `main`. `uv run pytest -q` alone at the end; `pnpm build`; `pnpm test`; `TOWN=brasov pnpm e2e`; `TOWN=fixture pnpm e2e`; first view unchanged.

## Output

Report `docs/briefs/reports/84-polygon-layers.md`: the numbers, sizes, screenshots (keep the PNGs out of git: write them to `/Volumes/geana/NAS-devbox/3d-cities/work/layers-84/shots/`), data problems to send to GISint (do not message GISint), what you assumed, what you did not check, proposed backlog and activity lines.

## Rules

Stop and ask if v2.27 does not fit the data (do not edit `docs/specs/`). Do not edit `docs/backlog.md`, `docs/activity-log.md`. Build into `/Volumes/geana/NAS-devbox/3d-cities/work/layers-84/` (check the mount), never into the main checkout's `viewer/public/towns/`. Set `PYTHONPATH` to your worktree's `pipeline/` and `UV_NO_SYNC=1`. No network fetch, no new dependency. Start no detached process; stop only programs that you started, by process id. No push, no upload.
