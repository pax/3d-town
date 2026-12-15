# Brief 36 — `aerial-1`: the aerial stage and roof colour from the 0.5 m orthophoto

**For:** Sonnet. **Folder:** `pipeline/`, small viewer label. **Do not push.**

## Read first

`CLAUDE.md`; `docs/specs/aerial-extractor.md` (sections 2, 3, 4.1, 5, 6 and 8 are your spec: build what they say); `docs/briefs/reports/35-aerial-sources.md` (the source, the measured shift, the failed range request); `docs/briefs/reports/34-spike-orthophoto-colours.md` and `scripts/spike34_*.py`, `scripts/aerial35_*.py` (working code for fetch, alignment and sampling: reuse it); `docs/specs/scene-contract.md`; `pipeline/pipeline/fetch.py`, `build.py`, `scene.py` (`roof_color`), `tiled.py`.

## Decisions already taken (overseer, 2026-12-16)

- Source: MApN `Ortofoto/RGBS42S70` (about 0.5 m), through its `export` call, under the CC BY 4.0 of the data.gov.ro dataset that lists it. The service states no licence of its own: keep that caveat in the README of the pinned files and in the report. Credit line in `manifest.sources`.
- Contract v2.9 of spec section 6 is accepted as proposed. I write the contract text after your report; you write the code to it and give me any change you needed.
- Switch `aerial: {roof_colour: true}` in `town.yaml`, off by default. Turn it on for Brașov and Timișoara only.
- Flat roofs keep the grey family rule only where the photo gives no trusted sample. Landmark models keep their specified colours.

## Tasks (one commit each)

1. **Baseline:** build the nine towns unchanged; record the hashes of every file except `manifest.json`.
2. **Aerial stage** (spec section 3): fetch the scene window in pieces of at most 4096 px at 0.5 m, one request at a time, generic client name, at most 300 MB for the two towns; pin under `/Volumes/geana/NAS-devbox/3d-cities/sources/mapn-rgbs42s70/<town>/` with README and sha256; record it in `pipeline/sources.lock.json` the way other sources are recorded. A build never fetches: it reads the pinned files and fails with a clear message when they are missing. Alignment: fit one shift per town against the OSM outlines and store it; refuse a fit without a clear optimum (use zero and say so).
3. **Roof colour** (spec 4.1): masks for vegetation and shadow, the sampler, the family, the trust rule, the fallbacks (neighbours, then the palette), provenance fields. The colour that enters the scene must stay inside a sane range for its family: no pink, purple or olive roofs (the failure of brief 34). Colour both the tiles and the overview.
4. **Contract fields and viewer label** as in spec section 6. The viewer change is a label on the card only.
5. **Tests** as in spec section 8. Two builds give identical bytes.
6. **Build Brașov and Timișoara** with the switch on. Shots: for each town three views (old centre or centre, one residential district, far view), before and after, same camera. Look at every shot with the Read tool beside the orthophoto crop of the same place. Say plainly what looks wrong.

## Acceptance

- With the switch off: all nine towns byte-identical to the baseline. Seven towns stay off.
- Report the measures of spec section 8 (trusted share, fallback shares, cross-flight family agreement with the brief 34 classes in Brașov, agreement with OSM `roof:colour`, time, bytes). The thresholds in the spec are assumptions: report the numbers even when they miss.
- Whole-release gzip budgets hold; report sizes before and after.
- Full pipeline suite clean in one final run; viewer unit tests; build; e2e on brasov, timisoara and both fixtures.

## Constraints

- **Another agent (brief 32) is changing `pipeline/pipeline/landmarks.py`, the landmark YAML of Cluj, Iași and Timișoara, and the centre of `towns/timisoara/town.yaml` (100 m south) right now.** Put your code in a new module (`pipeline/pipeline/aerial.py`); keep the edits in `build.py`, `scene.py`, `tiled.py` and `export.py` small and local. In `towns/timisoara/town.yaml` add only your `aerial:` block at the end. Fetch the Timișoara window with a 150 m margin, so that the shifted scene is covered.
- One env file, sourced in every command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline`, `UV_NO_SYNC=1`. Never `uv add`, `uv remove`, `uv lock`, `uv sync`. If you need a package that is missing, stop that path and report it; Pillow, numpy, shapely and pyproj are there.
- Do not download the national zip files (the server ignores range requests and sends 10 GB). No Google sources. No other imagery source.
- Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-36/`. Port other than 5173. Stop your processes. Leave the nine releases in your worktree.
- Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `docs/data-sources.md`.

## Report

`docs/briefs/reports/36-aerial-1.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, the measures, deviations from the spec, test results verbatim, shot paths and which you opened, and your recommendation: turn it on for all towns, change it first, or keep it off.
