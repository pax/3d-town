# Report 10 — Data sources and coverage document

Opus · 11 December 2026 · branch `worktree-agent-a6a2e8b1dfde8f10d`

## What I delivered

- `docs/data-sources.md`: summary, readiness ranking, one table of 49 sources in 46 rows, a matrix of 66 towns, source-by-source facts with URLs, partner requests, method, and a list of what we could not reach.
- `scripts/coverage_matrix.py`: measures the OSM and EUBUCCO columns, the LiDAR index, the ANCPI MNT tile, the Urban Atlas 2021 products and the heritage models for each town. It reuses the match rule of `scripts/audit_heights.py`.
- `docs/evidence/coverage-matrix.json` (66 towns, input hashes) and `docs/evidence/eubucco-romania.json` (whole-file counts of the 8 EUBUCCO region files).

I did not change other docs, the pipeline, the viewer, the backlog or the activity log.

## Measured (by the committed script, 11 December 2026)

- For 66 towns: OSM building count and tag shares in a 1 km window; EUBUCCO one-to-one match; "half covered" share; height-ready share; EUBUCCO footprint area missing in OSM; region file; LiDAR index zone; MNT tile; Urban Atlas 2021 FUA; INP Sketchfab models.
- EUBUCCO Romania: 12,645,080 buildings, 84.8 % Microsoft footprints, 99.7 % estimated heights, 35,208 heights from OSM.
- National OSM key counts (`osmium tags-count`, not in the script; the command is in the document).
- Agreement with the earlier audit: Brașov 99.1 %, Sibiu 94.9 %, Oradea 26.6 % in the 1 km windows (earlier: 98.7 %, 98.7 %, 17.6 % in smaller windows).
- By hand or by the research agents (not in the script): Overture heights in a Brașov box (DuckDB), one Microsoft tile, Wikidata SPARQL counts, data.gov.ro search counts, host reachability, Oradea `Cladiri_IMEA_view` (275 features, extent, field values).

## Published (a fetched page states it)

Licences, resolutions, dates and coverage of every source in section 5, each with its URL. Four research agents (Sonnet) fetched most pages in this session; I re-fetched the load-bearing ones myself: EUBUCCO licence, GBA licences, Overture licence and sources, Google EEA terms §3.3.2 and the EEA Map Tiles page, the OSM copyright page, the Sketchfab licences of Casa Sfatului, Biserica Neagră and Turnul Alb, the owner of the "ROLiDAR" web map, the archived Urban Atlas pages and the archived Copernicus Land data policy.

## Not verified

- The Romanian city list of Urban Atlas Building Height **2012** (portal down all day, no catalogue entries).
- EU-DEM, Tree Cover Density, Small Woody Features (Copernicus Land portal: HTTP 503).
- LAKI III completion, LAKI licences, point clouds; the ANCPI INSPIRE buildings service (host has no DNS record).
- GlobalBuildingAtlas coverage of Romania (HTTP 401).
- 3D-GloBFP accuracy in Romania (not downloaded: 1.47 GB).
- Whether EUBUCCO uses OSM floor counts as a model input; the EUBUCCO v0.2 release date.
- The meaning of `RegimDeInaltime` in the Oradea layer.
- Municipal portals of 13 county seats and of most of the 24 smaller towns (not checked); several portals answered 403 or are JavaScript only.
- KartaView terms, SRTM and AW3D30 licences.

## Unreachable on 11 December 2026

`land.copernicus.eu`, `sdi.eea.europa.eu`, `*.discomap.eea.europa.eu` (HTTP 503); `geoportal.ancpi.ro`, `inspire.ancpi.ro` (no DNS); `geoportal.gov.ro` (timeout); EU INSPIRE geoportal (DNS); FABDEM page at Bristol (reset); GBA on Hugging Face (401); Nature (login); `lmi.cultura.ro`, eGISpat (no DNS); oradea.ro and the Cluj GIS (403).

## Findings the project did not know

1. **INP publishes 35 Brașov monument scans under CC BY 4.0**, downloadable on Sketchfab: Casa Sfatului, Biserica Neagră, Turnul Alb and others. They can replace or check the hand-made landmark models.
2. **EUBUCCO in Romania is 85 % Microsoft footprints.** That explains Oradea. An area-weighted height transfer would lift Oradea from 26 % to about 73 % of buildings with a height, and unblock most other "blocked" towns.
3. **Urban Atlas Building Block Height 2021 exists for 34 Romanian FUAs** (10 m, 2020–2022), including Brașov, Sibiu, Oradea and Cluj-Napoca. It is the first independent height check available for EUBUCCO.

Also: ANCPI's own licence lists a 1 m terrain model of Brașov city (2008–2009); the "RO-LiDAR" index is a student account, not ANCPI; `laviitor.patrimoniu.ro`, linked in `docs/height-sources.md`, is compromised; the army agency (MApN) publishes a 25 m terrain model and a 1.5 m orthophoto under CC BY 4.0.

## Downloads

- EUBUCCO region files RO11, RO21, RO22, RO31, RO32, RO41, RO42 into `/Volumes/geana/NAS-devbox/3d-cities/sources/eubucco/`: 1,429,551,279 bytes (1.43 GB). RO12 was already pinned.
- Scratch in `/Volumes/geana/NAS-devbox/3d-cities/research/sources-10/`: 262 MB (OSM extracts, LiDAR layers, agent notes).
- Total new data: about 1.7 GB, below the 5 GB limit.

## Decisions for the owner

1. **Next towns.** I suggest Sighișoara (ready, 100 %, 1,650 buildings, no landmark scans) and Cluj-Napoca (ready, 93 %). Choose one, or name another town from the ready list.
2. **Urban Atlas account.** Create a free Copernicus Data Space account, so that an agent can download the Brașov and Sibiu 2021 building height files (about 0.4 MB each) and compare them with EUBUCCO.
3. **Area-weighted height transfer.** Approve a pipeline brief: use EUBUCCO heights for outlines that EUBUCCO covers by at least half, with its own provenance label. It is the step that makes Oradea possible.
4. **INP landmark models.** Approve a test: decimate the INP Casa Sfatului and Biserica Neagră scans and compare them with the hand-made models. Confirm with INP that CC BY 4.0 covers a simplified public copy.
5. **3D-GloBFP.** Allow a 1.47 GB download for one test of a second height estimate, or drop it.
6. **Partner letters.** ANCPI (Brașov 1 m model, tile host, LAKI licences), INP (licence scope, other towns), Primăria Brașov (open terms in the digital twin tender). Section 6 of the document has the exact questions.
7. **Fix the dead link.** `docs/height-sources.md` (partner table) points to `laviitor.patrimoniu.ro`, which is compromised. I did not edit that doc (brief rule).
