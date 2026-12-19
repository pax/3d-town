# Brief 81 — Information layers from GISint (`layers.json`, contract v2.23)

**For:** Sonnet. **Starts after brief 80 is merged into `main`** (it reuses the lazy loading and the card section of brief 80). **Folders:** `pipeline/pipeline/` (a new `layers.py`, the CLI, export), `pipeline/tests/`, `towns/brasov/town.yaml` (the `layers:` key only), `pipeline/sources.lock.json`, `scripts/deploy.sh` (the licence gate only), `viewer/src/` (a new file for layers; a few lines in `main.ts` and `hash.ts`), `viewer/tests/`, fixtures, one report. Branch `brief-81` from local `main`: run `git checkout -B brief-81 main` first.

Owner, 2026-12-18: "start adding information layers over the buildings and placemarks: the heritage list (LMI), the fountains map, other placemarks." The GISint project (`~/xdev/g2/GISint`) makes the layers.

Read first: `CLAUDE.md`; `docs/specs/scene-contract.md` sections **v2.21** and **v2.23** (the spec: follow it exactly); `~/xdev/g2/GISint/docs/contract-out.md` (the input format); `~/xdev/g2/GISint/data/out/index.json` and the layers it lists: whole-Romania `lmi` (version `20261218b`, 8,603 features after the county check of GISint) and `osm-water` (5,095), which the extent rule of v2.23 prefers to the Brașov-centre samples; `cismele-mymaps` (Brașov centre, 5); and `overture-places` with one file per town (Brașov 1,613 named places, all `approx`); `pipeline/pipeline/fetch.py` `pin`; the brief 80 code (`info.json`, the card section).

## Task

1. **Pin:** the `layers-pin` command as in v2.23. Pin the Brașov files. Add `layers: [lmi, osm-water, cismele-mymaps, overture-places]` to `towns/brasov/town.yaml`.
2. **Build:** `layers.py` makes `layers.json` (projection to the scene grid, terrain height, the three join rules, sorted output). Add the sources to the manifest.
3. **Measure** on Brașov: per layer, features in the town box, features joined by each rule, free pins. For `lmi`: how many joined buildings have a `ref:RO:LMI` tag whose code GISint does not have (the codes OSM has and GISint lacks), and how many GISint codes match no building. Check every `exact` LMI point in the town box: each must join by rule 1; list any that does not. Do not pin `lmi-rowiki` (CC BY-SA; it nearly repeats the Wikidata points).
4. **Deploy gate:** `scripts/deploy.sh` refuses a release whose `layers.json` holds a layer with licence `none stated` or `permission:…` and no `approval` (v2.23). Test it with a dry run; do not upload.
5. **Viewer:** the "Straturi" menu, the pins, the pin card, the joined features on the building card, the link key `l=`. Pins must stay readable from the home view and must not hide the selected building's card. `overture-places` has 1,613 pins in Brașov: a layer with more than 200 pins shows only the pins within a screen distance limit of the view centre, or the nearest ones up to a fixed number; choose the simplest rule that keeps the frame rate, and measure it. Text as text only; links only `http`/`https`.
6. **Look:** screenshots of the home view with each layer on, a pin card for one `approx` monument, a building card with a joined monument, a fountain pin. Read every PNG.

## Checks

Two builds identical (`built` line excepted). Without `layers:` in `town.yaml`, a town builds byte-identical to `main`. `uv run pytest -q` alone at the end; `pnpm build`; `pnpm test`; `TOWN=brasov pnpm e2e`; `TOWN=fixture pnpm e2e`; first view at most 3 MB.

## Output

Report `docs/briefs/reports/81-information-layers.md`: the step 3 numbers, sizes of `layers.json` (raw and gzip), the screenshots, problems with the GISint data to send back to GISint (do not message GISint yourself), what you assumed, what you did not check, proposed backlog and activity lines.

## Rules

Stop and ask if v2.23 does not fit the data (do not edit `docs/specs/`). Do not edit `docs/backlog.md`, `docs/activity-log.md` or any file under `~/xdev/g2/GISint/`. Set `PYTHONPATH` to your worktree's `pipeline/` and `UV_NO_SYNC=1`. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/layers-81/`; check the mount first. No network fetch, no new dependency. Start no detached process; stop only programs that you started, by process id. No push, no upload.
