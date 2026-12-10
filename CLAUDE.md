# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## State of the project

The repository is in the research phase. It holds reports, evidence and two audit scripts. It holds no renderer code yet. There is no build, no lint and no test suite at the root.

The goal is a rotatable 3D map of Romanian town centres. The first target is a 500 × 500 m scene around Piața Sfatului in Brașov.

## Read first

Read the documents in this order. A later document revises an earlier one.

1. `docs/pilot-decision.md` — the current decision summary. It wins when documents disagree.
2. `docs/height-sources.md` — height data, the match method, the Google terms and the partner requests.
3. `docs/romanian-town-maps.md` — the original brief (pipeline, roadmap, release tests). Its town order is superseded.
4. `docs/reference/` — earlier briefs and the Cartografia prototype. This folder is reference material only.

## Decisions that constrain the code

- **Town order:** Brașov first, Sibiu second, Oradea as the hard case (split footprints, missing geometry).
- **Renderer:** Three.js displays a prebuilt GLB. Keep the projected footprints and the building IDs, so that MapLibre and PMTiles stay possible for the later atlas.
- **Height priority:** reviewed local model → surveyed or tagged height → verified floor count with an explicit conversion → matched EUBUCCO estimate → local type median or documented default (3 m per level, 8 m when levels are unknown).
- **Provenance:** store the source of each height (source polygon ID, match score, interval, release, method). The viewer shows an "estimated" label and a source-colour toggle.
- **Google:** do not copy Google-derived geometry or measurements into the scene. The EEA terms restrict extraction, and no private-demo exception exists.
- **Licences:** OSM and EUBUCCO v0.2 are ODbL. Keep the attribution and the release identifiers in each output.
- **Cartografia prototype** (`docs/reference/cartografia-3d-românia/`, Next.js 15 + Three.js): reuse its orbit controls, selectable buildings and shareable camera links. Do not reuse its scene generator or its coverage numbers: the geography is synthetic.

## Audit scripts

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
