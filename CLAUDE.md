# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## State of the project

A working pilot exists. A Python pipeline builds a town centre into a static release. A Three.js viewer displays it. More than twenty places build:

- Brașov: 2.5 × 2.5 km around Piața Sfatului, 25 tiles, eleven landmark models, town walls and the sign on Tâmpa.
- Sighișoara: 1.5 km, 9 tiles, twelve landmark models.
- Sibiu: 1.5 km, 9 tiles, no landmark models.
- Oradea: 500 × 500 m, one file. Oradea has default heights for 61% of its buildings.
- Cluj-Napoca, Constanța, Timișoara, Ploiești: 1.5 km, 9 tiles each. Iași: 2 km, 25 tiles of 400 m.
- Târgu Mureș, Sfântu Gheorghe, Craiova, Rădăuți, Onești (1.5 km), Brăila, Galați (2 km), Băile Herculane (2.5 km): bare, no landmark models.
- Râșnov, Făgăraș, Alba Iulia, Hunedoara: 1.5 km, 9 tiles each, no landmark models (the castle and the fortresses are plain blocks).
- Viscri: the first Saxon village, 1.5 km, 9 tiles, no model of the fortified church.

`docs/data-sources.md` lists all data sources and a measured readiness ranking of 66 towns.

Project memory: `docs/backlog.md` (tasks, owner decisions, verified limits) and `docs/activity-log.md` (decisions with measured numbers). Read both first. Independent reviews are in `docs/reviews/`. Briefs for agents are in `docs/briefs/`, their reports in `docs/briefs/reports/`.

## Architecture

```
towns/<id>/town.yaml  ──►  pipeline/  ──►  viewer/public/towns/<id>/  ──►  viewer/
   (+ overrides/)         (Python, offline)   manifest.json, scene.glb,      (Vite + TypeScript
                                              buildings.json                  + Three.js, static)
```

- `docs/specs/scene-contract.md` is the only interface between pipeline and viewer. Change the contract first, then either side.
- `docs/specs/roofs.md`, `landmarks.md`, `terrain.md` define the algorithms. The code follows them; a deviation is recorded in the spec.
- Pipeline stages (`pipeline/pipeline/`): `fetch` (pinned sources) → `features` (OSM to local metric coordinates) → `heights` (priority chain with provenance) → `terrain` → `roofs` (CGAL straight skeleton in a worker process) → `landmarks` (parametric models from `overrides/landmarks.yaml`) → `scene` → `export`.
- A building is picked in the viewer through the `_FEATURE_ID` vertex attribute, which GLTFLoader exposes as `_feature_id`.
- The contract has two release shapes. Schema 1 is one `scene.glb` (Oradea, fixtures). Schema 2 is an `overview.glb` plus 500 m tiles (`tile_m` in `town.yaml`; all 1.5 km and larger towns, `fixture-tiled`). The viewer loads both.
- A new town needs only `towns/<id>/town.yaml` and an entry in `viewer/public/towns/index.json`.
- **Uploads:** use only `scripts/deploy.sh`, from a branch that contains the latest `main`. Never copy files to the host by hand. Commit before you build a release. Use `--replace-newer` only on the owner's yes. Merge the branch soon after the upload (`docs/deploy.md`).
- Releases in `viewer/public/towns/<id>/` are build output and git ignores them. `fixture/` (viewer tests) and `fixture-py/` (pipeline writer) are committed.

## Commands

Large data lives on the external volume, not on the internal disk, which is nearly full.

```sh
# Pipeline (run in pipeline/). Set these two variables before each uv command.
export UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline
export UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache
uv run python -m pipeline build ../towns/brasov/town.yaml [--debug]
uv run python -m pipeline preview ../viewer/public/towns/brasov   # PNG previews
uv run pytest -q                       # all tests
uv run pytest tests/test_roofs.py -k party   # one test

# Viewer (run in viewer/)
pnpm install
pnpm dev --host          # http://localhost:5173/#t=brasov
pnpm build               # strict tsc, then Vite
pnpm test                # unit tests (Vitest)
TOWN=brasov pnpm e2e     # Playwright checks; TOWN defaults to fixture
TOWN=sibiu pnpm shots    # screenshots to viewer/shots/
```

- Sources (Romania OSM PBF, EUBUCCO RO12, terrain windows) are pinned in `/Volumes/geana/NAS-devbox/3d-cities/sources/`; `pipeline/sources.lock.json` is the copy in git.
- Several sessions share one Python environment. Set `PYTHONPATH` to the `pipeline/` folder of your own worktree and `UV_NO_SYNC=1`, or `uv run` imports another worktree's code.
- Python is 3.12 through `uv`. The system Python has no wheels for the dependencies.
- The roof solver (`compas_cgal`) can kill its process on rare polygons. It runs in a worker with a timeout. Do not call it in the main process.
- Two builds of the same pinned inputs give identical bytes. Check this after an engine change.
- Look at screenshots after a visual change. Tests do not catch a wrong picture.

## Decisions that constrain the code

- **Town order:** Brașov first, Sibiu second, Oradea as the hard case (split footprints, missing geometry).
- **Renderer:** Three.js displays a prebuilt GLB. Keep the projected footprints and the building IDs, so that MapLibre and PMTiles stay possible for the later atlas.
- **Height priority:** reviewed local model → surveyed or tagged height → verified floor count with an explicit conversion → matched EUBUCCO estimate → local type median or documented default (3 m per level, 8 m when levels are unknown). The EUBUCCO value is the total height (ridge), not the eave.
- **Height evidence:** EUBUCCO is not shown to be too high, and no correction rule is justified (`docs/briefs/reports/21-height-evidence.md`, review three). The test is the floor-count sheet in `docs/calibration/`. Do not add a correction without it.
- **Provenance:** store the source of each height (source polygon ID, match score, interval, release, method). The viewer shows an "estimated" label and a source-colour toggle.
- **Google (owner decision, 2026-12-18; it replaces the earlier total ban):**
  - **Open datasets that Google publishes under an open licence** (Google Open Buildings, footprints and 2.5D heights: CC BY 4.0 / ODbL, to be confirmed on the dataset page before the first use) are allowed as a source, with attribution and provenance like any other estimate. They do not cover Europe.
  - **Google Maps imagery, Street View and the photorealistic 3D tiles:** the terms forbid derived data. The owner judges that these terms aim at commercial reuse, that many art and research projects derive from these images in public for years, and that the risk is acceptable for this project. The ban is therefore no longer absolute. Each use still needs the owner's yes for that use. Keep anything derived from these products marked in the provenance and separable from the release, so that it can be removed; state it in the credits. Agents do not fetch such imagery on their own.
- **Trail platforms and Strava (owner rule, 2026-12-18; `docs/specs/trails.md` §10):** area scenes use OSM first. A track from its author is a clean source: record the author and the permission. A track from Trailforks, Komoot or a similar platform stays derived data, also after simplification: each use needs the owner's yes, a separate file, the source in each record and a line in the credits. Agents do not fetch from these platforms. Strava: the owner's own export only, as a separate overlay, off in a public release by default.
- **Licences:** OSM and EUBUCCO v0.2 are ODbL. Keep the attribution and the release identifiers in each output.
- **Cartografia prototype** (`docs/reference/cartografia-3d-românia/`, Next.js 15 + Three.js): reuse its orbit controls, selectable buildings and shareable camera links. Do not reuse its scene generator or its coverage numbers: the geography is synthetic.

## Audit scripts (research phase)

The scripts reproduce the numbers in `docs/evidence/`. Run them in this order with the same data directory. Use a directory that git ignores, for example `tmp/audit`.

```sh
# 1. Fetches brasov.osm, oradea.osm, sibiu.osm once from the OSM map API (standard library only).
python3 scripts/audit_osm.py tmp/audit > osm-samples.json

# 2. Needs RO11.parquet and RO12.parquet in the same directory (links in docs/height-sources.md).
#    Needs Python 3.11+, pyarrow, pyproj, shapely 2.
python3 scripts/audit_heights.py tmp/audit > height-matches.json
```

- Each script prints JSON to stdout. The committed results are `docs/evidence/osm-samples.json` and `docs/evidence/height-matches.json`.
- `audit_heights.py` imports the sample windows (`BOXES`) from `audit_osm.py`. Change a window in one place only.
- An existing `.osm` file is read as-is. Live OSM changes, so a new fetch gives different hashes and counts. Compare the `sha256` values before you report a regression.
- The match rule is: intersection over union ≥ 0.65 in EPSG:3035, unique in both directions, OSM closed ways only (no relations). The two audits have different denominators for this reason.
- The match rates measure footprint matching in three small windows. They do not measure height accuracy or citywide coverage. Keep this qualifier in each text that cites them.
