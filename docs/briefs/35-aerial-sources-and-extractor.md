# Brief 35 — Aerial imagery for Romania: what exists, and the design of a detail extractor

**For:** Opus. **Output:** a survey with measured samples, and a design spec. No pipeline or viewer change. **Do not push.**

## Why

The owner decided (2026-12-16): the project will get as much as possible from aerial imagery and other usable data, with an automated detail extractor. Brief 34 tested the one open national orthophoto (MApN, 1.5 m): hazy, blue, good only for a red-or-grey roof class and a ground tint. The extractor is worth building only if a finer source exists that we may use. Find out.

## Part 1 — Sources (measure, do not assume)

For each candidate: who publishes it, resolution, years, coverage of our nine towns, access (WMS, WMTS, tiles, files; the address), the licence text as published and what it allows (derive features, publish derived data, automated access), and whether it worked when you tried it. Candidates to check, and any other you find:

- ANCPI: the geoportal and INSPIRE view services (orthophoto by year), the LAKI II products, any open-data release. Brief 34 and `docs/data-sources.md` §5.3 say "no public download found": check view services again, with addresses.
- MApN/AIGA `inspire.geomil.ro`: other layers beside the one tested (other years, infrared).
- County and city halls (Brașov, Cluj, Oradea, Sibiu, Timișoara, Iași, Constanța, Ploiești): open-data portals, GIS portals with an orthophoto layer.
- EU and global open sources: Copernicus VHR mosaics (2.5 m and finer: licence and access), Sentinel-2 (10 m), OpenAerialMap, any national LiDAR-derived surface model (it would also give heights and roof shapes: check ANCPI LAKI again).
- Commercial layers whose terms allow deriving features: Esri World Imagery, Bing, Mapbox, Maxar open data. Quote the clause that allows or forbids deriving non-OSM data. Read terms only.
- Google: read the current terms only (Maps Platform, Earth, Photorealistic 3D Tiles) and quote the clauses on extraction, derived content and automated access, with the date. **Do not fetch Google imagery or tiles.** State plainly what a project may and may not do, and what a licence or a written permission would need.
- Street-level open imagery (Mapillary, KartaView, Panoramax): licence, coverage of the Brașov centre (count the images in the scene box through the public API if no account is needed).

For each source that is open to us and finer than 1.5 m, fetch ONE sample of about 500 × 500 m at the Brașov centre (and one in Cluj if cheap), one request at a time, generic client name, no personal data, at most 200 MB in total. Pin the samples under `/Volumes/geana/NAS-devbox/3d-cities/sources/aerial-samples/<source>/` with a README (address, date, licence, credit) and sha256. Look at each sample with the Read tool and describe what a roof looks like in it.

## Part 2 — Extractor design (`docs/specs/aerial-extractor.md`)

A design, not code. For each detail, state the minimum resolution it needs, the method (classic image processing first; a model only where it clearly wins, with its licence and where it runs: local, no paid API without the owner's yes), the trust rule and fallback, how to validate it without ground truth, and where the result enters the scene contract:

1. roof colour family (tile, sheet, bitumen) and then colour;
2. flat or pitched; ridge direction; hip or gable;
3. dormers, chimneys, skylights (probably landmarks only);
4. trees and tree rows as points; hedges; green cover of yards;
5. ground material: paved, bare, grass, sand, water edge;
6. footprint corrections where OSM is wrong or missing (report only: no automatic geometry change);
7. road markings, car parks, sports pitches (low priority).

Keep provenance for each extracted value (source, date, method, score), as heights have today. Say which steps the sources of Part 1 can support **today**, and which wait for a finer source. Propose a first module that is worth building now, with an estimate of its effort, and a test on Brașov and one flat town.

## Constraints

- Web reading through your fetch and search tools; small API calls only. No account creation, no tokens, no login. No Google imagery.
- Python, if needed: `/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python`; do not install into it; no `uv`.
- Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-35/`. Do not edit `docs/backlog.md`, `docs/activity-log.md`, `docs/data-sources.md` (put corrections in the report), the pipeline or the viewer.
- Mark each fact as measured, published or assumed.

## Report

`docs/briefs/reports/35-aerial-sources.md` (commit it with the spec): the source table, the sample paths and what you saw, the terms quotes with addresses and dates, the recommendation (which source, which first module), and the decisions that need the owner.
