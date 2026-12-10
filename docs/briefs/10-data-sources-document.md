# Brief 10 — Data sources and coverage document

**For:** Opus. **Output:** `docs/data-sources.md` (new). **Do not push.**

## Goal

The owner asked for one document with all potential data sources for 3D town maps in Romania, and for each source its coverage by city and area. The owner uses it to choose the next towns and the partner requests.

## Read first

`CLAUDE.md`, `docs/pilot-decision.md`, `docs/height-sources.md`, `docs/romanian-town-maps.md` (section *A data stack that can travel*), `docs/specs/terrain.md` (what was tried and what was unreachable), `docs/reviews/2026-12-10-opus-review.md` (question 6), `docs/evidence/`, `pipeline/sources.lock.json`.

## Content

1. **Summary table**: one row for each source. Columns: what it gives (footprints, heights, roofs, terrain, surface, trees, imagery, names, landmarks), resolution or accuracy, coverage in Romania, licence and whether a derived mesh can be published, access (open download, API, request, paid), status in this project (in use, tested, candidate, rejected, unreachable).
2. **Source by source**: for each one, the facts with a URL fetched in this session, the date of the data, the coverage, the known problems, and the recipe to get it for one town.
   Cover at least: OpenStreetMap (footprints, `height`, `building:levels`, `building:part`, `roof:*`), EUBUCCO v0.2, Overture Buildings, Microsoft Global ML Building Footprints, Google Open Buildings (and the Temporal product), GlobalBuildingAtlas, GHSL built-up height (GHS-BUILT-H), Copernicus Urban Atlas Building Height 2012 and Building Block Height 2021 (which Romanian cities), Copernicus GLO-30 and GLO-90, GEDTM30, FABDEM, EU-DEM, SRTM, ANCPI terrain (MNT) and orthophotos, the LAKI II and LAKI III LiDAR programmes (which counties, what is published), municipal GIS portals and open-data portals of Romanian cities (Brașov, Sibiu, Oradea, Cluj-Napoca, Timișoara, Iași, Bucharest and others that publish), data.gov.ro, national cadastre and INSPIRE services (geoportal.gov.ro), heritage sources (Lista Monumentelor Istorice, INP archives, 3D scans), Wikidata and Wikimedia Commons for landmark facts, Mapillary and KartaView street imagery, ESA WorldCover and Copernicus tree cover for vegetation, Sentinel-2. Add each other source that you find.
3. **City coverage matrix**: rows are the Romanian cities with a historic centre worth a town map: at least all county seats, plus Sighișoara, Mediaș, Făgăraș, Sinaia, Câmpulung Moldovenesc and others that you judge relevant. Columns are the per-city sources: OSM building count and the share with `height` or `building:levels` in a central 1 km window, EUBUCCO region file and whether heights exist there, Urban Atlas building height coverage, LiDAR programme coverage, a municipal open-data or GIS portal (with URL), notable heritage 3D data. **Measure** the OSM and EUBUCCO columns from the pinned files on the NAS (`/Volumes/geana/NAS-devbox/3d-cities/sources/`: the Romania PBF and RO12; download the other EUBUCCO region files that you need, at most 5 GB, into `/Volumes/geana/NAS-devbox/3d-cities/sources/eubucco/`). Use a script; keep it in `scripts/coverage_matrix.py` and commit it with its JSON output in `docs/evidence/`.
4. **Readiness ranking**: from the matrix, group the cities: ready now with the current pipeline, ready with one manual step, blocked. State the rule that you used.
5. **What to ask partners for**: per source that needs a request, who holds it and what exactly to ask. Short.

## Rules

- Verify each fact against a source fetched in this session, with the URL. Mark each value as **measured** (by your script), **published** (a source says so) or **assumed**. Say what you could not reach.
- No Google-derived geometry in the pipeline; list Google sources with their restrictions.
- Plain short sentences. Tables where the reader compares. The document must stand alone for a reader who has not read the other docs.
- Python through `uv` with `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-10` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`.
- Do not change other docs, the pipeline or the viewer. Do not edit `docs/backlog.md` or `docs/activity-log.md`.

## Report

Commit the document, the script and the evidence. End with `docs/briefs/reports/10-data-sources.md`: what is measured, what is published, what is unverified, and the decisions for the owner.
