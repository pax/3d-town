# Brief 34 — Spike: real roof and ground colours from the open orthophoto

**For:** Sonnet. **Folder:** a new script under `scripts/` and work files on the volume. **A spike: pictures and numbers for the owner's decision. No pipeline change. Do not push.**

## Goal

Find out whether the open Romanian orthophoto (MApN, scale 1:5000, 1.5 m per pixel, 2017 to 2020, CC BY 4.0, <https://data.gov.ro/dataset/ortofotoplan-scara-1-5000-pentru-teritoriul-romaniei>) can give one real colour for each roof and a ground tint, in place of the random roof palette. Area: the Brașov scene (2.5 × 2.5 km around lon/lat in `towns/brasov/town.yaml`).

## Steps

1. **Access, measured first.** Read the dataset page. List each resource with its size (HTTP HEAD; do not download yet) and licence text. Find the INSPIRE view service (WMS or WMTS): its address, layers, formats, maximum request size, native resolution, its terms. **Download rule:** prefer the view service for the Brașov window only (a few dozen requests at most; one request at a time; a generic client name in the User-Agent, no personal data). A file download over 1 GB is not allowed in this brief: stop and report its size instead. Pin what you fetch under `/Volumes/geana/NAS-devbox/3d-cities/sources/mapn-ortho/` with a README (address, date, licence, credit line) and sha256.
2. **Quality.** Check the georeference against OSM (road centrelines or building outlines): the offset in metres at five points. Note the season, shadows, and the date of the Brașov tiles if the service states it.
3. **Sampling.** For each building of `viewer/public/towns/brasov/buildings.json` in the main checkout (`/Users/pax/xdev/l/3d-town/viewer/public/towns/brasov/`; read only) with its OSM outline (get outlines through the pipeline's feature reader or the pinned OSM extract): shrink the outline by 1 m, take the median colour of the pixels inside, and the pixel count. Report how many buildings have at least 6 pixels. Classify each sample: clay red, brown, grey, dark, green (tree cover), other; show the share of each class, and the same split for our current random palette.
4. **Use in the look, without the pipeline:** write a JSON of `fid → colour` and a small viewer switch `fx=ortho` that recolours roofs from it (viewer only, off by default), OR, if that is more than a few lines, render a top-down preview with matplotlib: orthophoto, current roofs, sampled roofs, side by side for the centre and for one district. The owner must be able to see the difference in pictures.
5. **Ground:** the same for ground areas (green, bare, paved): is the tint useful at 1.5 m? One picture.
6. **Honest limits:** shadows and trees over roofs, roofs changed since 2017 to 2020, colour cast, the 1.5 m mixing of a narrow roof with the street. Give a rule for when to trust a sample (pixel count, colour variance) and what to fall back to.

## Constraints

- The environment's Python directly: `/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python`, `PYTHONPATH=<your worktree>/pipeline` if you import the pipeline. Do not run `uv`. If a package is missing (for example rasterio), say so and use what is there (Pillow, numpy, pyproj, shapely); do not install into the shared environment.
- No Google sources. No other imagery source. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/spike-34/`.
- Commit the script and the report on your branch; do not edit `docs/backlog.md`, `docs/activity-log.md`, `docs/specs/`, the pipeline, or `docs/data-sources.md` (put corrections for it in the report).

## Report

`docs/briefs/reports/34-spike-orthophoto-colours.md`: **Done / Hard / Decided / Measured / Assumed / Open**, the access facts, the numbers, picture paths (look at them with the Read tool), and your recommendation: use for roofs, use for ground only, or drop; plus what a national run would cost in download and time.
