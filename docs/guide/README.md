# Reproduction guide: from a clean machine to a built town

First version · 15 December 2026 · Brief 40

This guide takes you from a clone of the repository to a town that you can turn and inspect in a web browser. It also tells you how to add a town, how to check a build and how to publish it.

The project builds Romanian town centres and one test town outside Romania (Luxembourg, brief 42). A town in another country needs only `town.yaml` keys (`crs`, `osm`, `heights`, section 5.1) and a country where the OSM extract and a height source exist. Read `porting-gaps.md` before you choose a town outside Romania. Read `sources-worldwide.md` for the data that replaces the Romanian sources.

To see your own GPX tracks on a mountain scene, read `own-tracks.md`.

**Status of each step.** Each command has one of these marks:

- **(run)**: we ran the command for this guide on 15 December 2026 (macOS, Apple silicon). The result is next to it.
- **(not run)**: we did not run it. The data disk of the project was not mounted, and the brief did not allow downloads. Treat the step as untested.

## 1. What the project does

```
towns/<id>/town.yaml  ──►  pipeline/  ──►  viewer/public/towns/<id>/  ──►  viewer/
   (+ overrides/)         (Python, offline)   manifest.json, scene.glb       (Vite + TypeScript
                                              or overview.glb + tiles/,       + Three.js, static)
                                              buildings.json
```

- The **pipeline** reads OpenStreetMap (OSM) footprints, estimated heights (EUBUCCO), terrain (GEDTM30, checked against Copernicus GLO-30) and, as an option, an aerial image. It writes a **release**: a folder of glTF files and JSON.
- The **viewer** is a static web page. It loads a release and shows it. It needs no server code.
- `docs/specs/scene-contract.md` defines the release. It is the only interface between the two parts.

## 2. Requirements

| Item | Version | How we know |
|---|---|---|
| Python | 3.12 (`requires-python = ">=3.12,<3.13"` in `pipeline/pyproject.toml`) | read |
| `uv` | any recent version; it installs Python 3.12 when it is missing | read |
| `osmium` (the `osmium-tool` package) | the project used 1.19 | from `docs/data-sources.md`; the pipeline calls it in `fetch.crop_osm` |
| Node.js | we used 22.13.1; `package.json` sets no minimum | run |
| `pnpm` | any recent version | run |
| A Chromium for Playwright | for the end-to-end checks and the screenshots only | the test machine had it |
| `git` | any | — |

The Python dependencies (NumPy, Shapely 2, pyproj, PyArrow, Rasterio, SciPy, trimesh, PyYAML, mapbox-earcut, Matplotlib, requests, `compas-cgal` 0.10.0) come from `pipeline/pyproject.toml`. Rasterio and `compas-cgal` come as binary wheels. The system Python of macOS has no wheels for them; use `uv`.

### Disk space

Measured from `pipeline/sources.lock.json` (the pins of the nine Romanian towns) and with `du`:

| Item | Size |
|---|---:|
| OSM extract of Romania | 335 MB |
| One EUBUCCO region file | 137 to 310 MB (six files pinned, 1,344 MB together) |
| One Copernicus GLO-30 tile (1° × 1°) | 35 to 45 MB |
| One GEDTM30 window | 4 to 27 KB |
| Aerial pieces of one town (optional) | about 12 MB each; 62 MB for the five pieces pinned |
| **Sources of one town (Brașov: OSM, RO12, one tile, one window)** | **about 0.57 GB** |
| Sources of all nine towns | 2.13 GB |
| Python environment | 412 MB (`du`) |
| `viewer/node_modules` | 123 MB (`du`; pnpm links files from its store, and a first install downloads more; not measured) |
| Releases of all nine towns | 110.7 MB (`docs/briefs/reports/31-deploy-script.md`) |
| OSM crops in the work folder | not measured |

Plan for about 2 GB for one or two towns, and more for a country with a larger OSM extract.

## 3. From clone to a town in the viewer

### 3.1 Get the code and the tools

```sh
git clone <repository URL> 3d-town
cd 3d-town
# Install uv, osmium-tool, Node.js and pnpm with the package manager of your system,
# for example `brew install uv osmium-tool pnpm node` on macOS
# or `apt install osmium-tool` on Debian and Ubuntu (uv and pnpm from their own installers).
```

(not run as written: our machine had the tools already.)

### 3.2 Choose a data folder

The pipeline keeps downloads in `$TOWN3D_ROOT/sources/` and intermediate files in `$TOWN3D_ROOT/work/`. Choose a disk with several GB free. Set the variable in every shell that runs the pipeline:

```sh
export TOWN3D_ROOT=/path/to/town3d-data        # an example; use your own folder
```

If you do not set it, the pipeline uses a path of the project machine that does not exist on yours (`pipeline/pipeline/fetch.py`, `ROOT`).

Optional: put the Python environment and the `uv` cache on the same disk.

```sh
export UV_PROJECT_ENVIRONMENT=/path/to/town3d-data/venv-pipeline
export UV_CACHE_DIR=/path/to/town3d-data/uv-cache
```

### 3.3 Install and test the pipeline

```sh
cd pipeline
uv sync
uv run pytest -q
```

(run) `uv sync` created the environment from the local `uv` cache. `uv run pytest -q`: **483 passed, 37 skipped in 104 s**. The skipped tests need pinned sources ("pinned sources are not on this machine"), or a macOS arm64 machine.

### 3.4 Build the synthetic fixture

This step needs no download. It shows that the pipeline and the roof solver work.

```sh
uv run python -m pipeline --fixture --out /path/to/town3d-data/fixture-test
```

(run) It writes a one-file release (`fixture-test/`) and a tiled release (`fixture-test-tiled/`), and preview images in `pipeline/out/preview-fixture/`. Two runs gave identical bytes for all 13 files, and `scene.glb` had the same sha256 as the committed `viewer/public/towns/fixture-py/scene.glb`.

Without `--out`, the command writes over the committed fixtures in `viewer/public/towns/`. Use `--out` unless you mean to change them.

### 3.5 Build a real town

Start with Sibiu: it is small (500 m, one file). Its `town.yaml` has an `aerial` line, so run `aerial-fetch` first (see "Aerial step" below) or remove that line.

```sh
uv run python -m pipeline build ../towns/sibiu/town.yaml          # add --debug for verbose logs
```

(not run) The first build downloads and pins these files into `$TOWN3D_ROOT/sources/`:

- the OSM extract of Romania from Geofabrik (335 MB),
- the EUBUCCO region file `RO12.parquet` (190 MB),
- the Copernicus GLO-30 tile of the centre (43 MB),
- a GEDTM30 window, read from the global file by HTTP range requests (a few KB).

The pipeline records each download in `$TOWN3D_ROOT/sources/SOURCES.json` (URL, date, sha256, bytes, licence) and copies the entry to `pipeline/sources.lock.json`. A later build checks the sha256 and stops when a file changed. When your download has another sha256 than the committed lock file (OSM changes every day), the build still runs, but `pipeline/sources.lock.json` then shows a change in git.

The release goes to `viewer/public/towns/sibiu/`. Git ignores it. `--out <folder>` writes it elsewhere.

**Aerial step (Romania only).** A town with an `aerial` line in its `town.yaml` (Sibiu, Brașov, Timișoara) needs the image first. A build never downloads it.

```sh
uv run python -m pipeline aerial-fetch ../towns/sibiu/town.yaml     # (not run)
```

Remove the `aerial` line from `town.yaml` to build without it.

**Replay or update.** A replay builds again from the pinned inputs. The lock in git (`pipeline/sources.lock.json`) is the truth for a replay: when the lock holds a file with another sha256 than your machine, the build stops and names both hashes. An update takes a new input (a new OSM extract, a new EUBUCCO release). It is a deliberate change of the lock in git: review the new hashes, then commit the lock. For equal bytes in `manifest.json`, set `SOURCE_DATE_EPOCH` (seconds since 1970): `built` then comes from it.

### 3.6 Open the viewer

```sh
cd ../viewer
pnpm install
pnpm dev --host            # then open http://localhost:5173/#t=sibiu
```

(run) `pnpm install` and `pnpm build` passed. `pnpm test`: 55 tests passed. We did not open a real town: no real release was built.

The town menu lists the towns of `viewer/public/towns/index.json`. A town without a release shows an error message when you choose it. `#t=fixture` opens the committed test scene.

## 4. The folders

| Path | What it holds | In git |
|---|---|---|
| `towns/<id>/town.yaml` | the settings of one town | yes |
| `towns/<id>/overrides/` | reviewed heights (`heights.json`) and landmark models (`landmarks.yaml`) | yes |
| `pipeline/` | the pipeline (`pipeline/pipeline/`), its tests and `sources.lock.json` | yes |
| `viewer/` | the viewer | yes |
| `viewer/public/towns/<id>/` | a release | no (build output) |
| `viewer/public/towns/fixture*/` | test releases | yes |
| `$TOWN3D_ROOT/sources/` | downloads and `SOURCES.json` | no |
| `$TOWN3D_ROOT/work/<id>/` | OSM crops | no |
| `docs/specs/` | the scene contract and the algorithms | yes |

## 5. Add a town

### 5.1 Write `towns/<id>/town.yaml`

Copy a town of the same shape: `towns/sibiu/town.yaml` for one 500 m file, `towns/constanta/town.yaml` for 1.5 km of tiles. The keys (read from `pipeline/pipeline/build.py` and the scene contract):

| Key | Required | Meaning |
|---|---|---|
| `id` | yes | folder name of the release; lower case, no spaces |
| `name` | yes | name in the viewer |
| `centre: {lon, lat}` | yes | centre of the scene, WGS 84. Use the main square, not the place node of OSM: a place node can lie far from the old centre |
| `size_m` | yes | side of the detailed square, metres |
| `buffer_m` | yes | context ring around it (plain grey volumes). Must be 0 with `tile_m` |
| `tile_m` | no | tiled release (schema 2). `size_m` must be an odd multiple of `tile_m` |
| `forest` | no | woods and trees; needs `tile_m` |
| `crs` | no (default `EPSG:3844`) | the metric grid of the scene: any projected CRS in metres that pyproj knows. Use the UTM zone of the centre (`EPSG:326NN` north, `EPSG:327NN` south). `manifest.origin.crs` carries it. The EUBUCCO match stays in `EPSG:3035`. Not with `aerial` |
| `osm: {url}` | no (default: the Romania extract) | a Geofabrik `.osm.pbf` URL. The build pins the file by its name. Two towns of one country share one file |
| `heights: {source}` | no (default `eubucco`) | `eubucco` or `none`. With `none`, the build reads no EUBUCCO file, `eubucco_region` is not needed, the credits do not list EUBUCCO, and each height comes from overrides, OSM tags and the defaults |
| `eubucco_region` | yes when `heights.source` is `eubucco` | the NUTS 2 code of the centre, for example `RO12` (see `porting-gaps.md`, gap 3) |
| `sea: {level_m}` | no (default 0) | the absolute elevation of the sea in the terrain model. Measure the median terrain over the sea first |
| `sources_lock` | no | file name of the lock copy of the pins of this town, in `pipeline/` (default `sources.lock.json`). A town outside Romania uses its own file, so that the Romanian pins stay as they are |
| `eubucco_transfer`, `eubucco_fill` | no | area-weighted heights, and EUBUCCO footprints where OSM has none. Measure first (`docs/data-sources.md`, section 2) |
| `seed` | no (default 1) | seed of the colour variation |
| `home_camera: {bearing, tilt, zoom}` | yes | first view |
| `terrain: {source}` | no | `gedtm30` (default) or `glo30` |
| `roofs: {old_core_radius_m, keep_pitched}` | no | inside this radius a tall untagged building keeps a pitched roof (`docs/specs/roofs.md`, section 10) |
| `walls: {height_m, thickness_m, colour, ways}` | no | town walls from OSM lines; tiled towns only |
| `aerial: {roof_colour}` | no | roof colour from the Romanian aerial service |

### 5.2 Add the town to the menu

Add one line to `viewer/public/towns/index.json`:

```json
{"id": "<id>", "name": "<name>"}
```

### 5.3 Reviewed heights (optional)

`towns/<id>/overrides/heights.json` maps an OSM id to a height. It wins over every other source (`heights.assign_heights`):

```json
{"way/123456": {"height_m": 14.5, "eave_m": 11.0, "note": "measured from a survey drawing"}}
```

`eave_m` and `note` are optional. The scene contract does not describe this file yet. The release shows the method `override` and the note.

### 5.4 Landmarks (optional)

A landmark is a hand-made model that replaces the OSM building. It needs three things:

1. **A spec.** Write the facts and the measured sizes of the building in `docs/specs/`. Follow the frame and the rules of `docs/specs/landmarks.md`, sections 1 and 7: a local frame from the OSM outline, a guard on the outline area and angle, the objects to suppress, and a budget of triangles. Mark each number as published, measured or assumed. Do not take measurements from Google imagery or Google 3D (`CLAUDE.md`, "Google").
2. **A model function.** Add a Python function to `pipeline/pipeline/landmarks.py` and register it in `MODELS`. It builds the parts from the primitives of that file (boxes, prisms, cones).
3. **An entry in `towns/<id>/overrides/landmarks.yaml`.** The key names the function (or set `model:`). It gives the outline (`outline: way/<id>`), the objects to suppress, the guard `expect`, the heights and the parts. `towns/iasi/overrides/landmarks.yaml` is a short example.

Add a test in `pipeline/tests/` like `test_landmarks_new_towns.py`. A changed outline in OSM makes the guard stop the build. That is on purpose: check the model again.

### 5.5 Choose the town with data

Before you build, measure the data in a window around the centre: the number of OSM buildings, the share with a height or a floor count, and the share that matches a height source. `docs/data-sources.md`, sections 2 and 7, gives the rule and the script for Romania. A town with less than about 90 % height-ready buildings shows many default heights.

## 6. Check a build

| Check | Command (from the folder named) | Status for this guide |
|---|---|---|
| Pipeline tests | `pipeline/`: `uv run pytest -q` | (run) 483 passed, 37 skipped |
| One test | `pipeline/`: `uv run pytest tests/test_roofs.py -k party` | (not run) |
| Viewer unit tests | `viewer/`: `pnpm test` | (run) 55 passed |
| Viewer build | `viewer/`: `pnpm build` (strict `tsc`, then Vite) | (run) passed |
| Preview images of a release | `pipeline/`: `uv run python -m pipeline preview ../viewer/public/towns/<id>` → `pipeline/out/preview/` | (run only inside the fixture step) |
| End-to-end checks | `viewer/`: `TOWN=<id> pnpm e2e` (default `fixture`) | (run) fails on a clean machine; see below |
| Screenshots | `viewer/`: `TOWN=<id> pnpm shots` → `viewer/shots/` | (not run) |
| Two builds, same bytes | see below | (run) on the fixture only |

**Look at the pictures.** Tests do not find a wrong roof or a floating building. Open the town in the viewer, or look at the previews and screenshots, after each change.

**End-to-end checks on a clean machine (run).** `TOWN=fixture pnpm e2e` printed 32 PASS lines, then stopped with a Playwright time-out in the step "menu entry of a missing town shows the error message". The step ran with the menu open, and a second click on the menu button closed it. Brief 42 fixed the step (`porting-gaps.md`, gap 12). If Playwright has no browser, run `pnpm exec playwright install chromium` first (not run).

**Two-build byte check.** Two builds of the same pinned inputs must give the same bytes. Check it after each change of the pipeline:

```sh
uv run python -m pipeline build ../towns/sibiu/town.yaml --out /tmp/a     # (not run)
uv run python -m pipeline build ../towns/sibiu/town.yaml --out /tmp/b
diff <(cd /tmp/a && find . -type f ! -name manifest.json | sort | xargs shasum -a 256) \
     <(cd /tmp/b && find . -type f ! -name manifest.json | sort | xargs shasum -a 256)
```

The manifest of a real town holds the build time (`built`), so it differs. Compare it without that key. The fixture uses a fixed time, so its manifest is identical too (run).

## 7. Publish

`docs/deploy.md` describes `scripts/deploy.sh`. In short:

1. Copy `scripts/deploy.env.example` to `~/.3d-town-deploy.env`. Set the target (`user@host:path/`) and the public URL there. Never put them in the repository.
2. Run `scripts/deploy.sh` (a dry run). Read the plan.
3. Run `scripts/deploy.sh --go`.

The script sends the viewer build and the releases by `rsync`. It checks the files and the credits first. It requires EUBUCCO in the credits of a town only when a height of the release comes from EUBUCCO (`porting-gaps.md`, gap 10). Any static host works; `docs/deploy.md` compares an Apache host and GitHub Pages.

## 8. Licences of a release

A release is a database under the **ODbL 1.0**, because it holds OpenStreetMap and EUBUCCO data. When you publish it:

- Keep the credit line of the viewer. The viewer builds it from `manifest.json` → `sources`.
- Keep the licence notice ("ODbL 1.0") and the links in the credits.
- A database that you derive from the release stays under the ODbL.
- Keep the release identifiers (file names, dates, sha256) that the pipeline writes into each source entry.

Each source has its own credit text. `sources-worldwide.md`, section 5, lists them. GEDTM30 v1.2 carries the note "Use for testing purposes only" on its Zenodo record. Read it before a public release.

## 9. What this guide did not test

- No real town was built: the pinned sources were on a disk that was not mounted. Sections 3.5, 6 (two-build check of a real town) and 7 are not run.
- One town outside Romania was built (Luxembourg, brief 42: UTM 32 N, `heights: none`, one OSM extract, one GLO-30 tile). Its build ran without code edits. We did not build a town outside Europe, a town with a coast, or a town on a whole-degree line. `porting-gaps.md` records what the run showed.
- The commands of section 3.1 for a clean machine were not run on a clean machine.
