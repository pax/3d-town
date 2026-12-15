# Brief 38 — Aerial roof colour: audit by eye, tuning, then the other seven towns

**For:** Sonnet. **Folder:** `pipeline/pipeline/aerial.py`, `scene.py` palette pools, `towns/*/town.yaml` (the `aerial:` block only). **Do not push.**

## Read first

`CLAUDE.md`; `docs/briefs/reports/36-aerial-1.md` (what exists, eight deviations, open problems); `docs/specs/aerial-extractor.md` §3, §4.1; `pipeline/pipeline/aerial.py`; contract v2.10. Shots of the current state: `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-36/shots/*-trip.png`.

## Problem

`aerial-1` works but misses its targets: 59% (Brașov) and 54% (Timișoara) trusted, and the overseer saw that the west side of the Brașov centre came out pale peach and tan where the photo shows dark brown-orange tile. No threshold has ground truth.

## Tasks (one commit each)

1. **Baseline:** full pipeline suite on `main` (one clean run, nothing else running); hashes of all nine releases built from `main`.
2. **Audit by eye, 120 roofs:** a stratified random sample (fixed seed): 60 in Brașov, 60 in Timișoara; by result (trusted, neighbour, palette) and by family. For each roof write a crop of the pinned image at native resolution (about 60 × 60 m, the outline drawn thin) next to a swatch of the colour the scene used. Look at the crops with the Read tool (contact sheets of 12 are fine) and record for each roof: the family you see (red, brown, grey, dark, light, cannot tell), whether the scene colour is acceptable (yes, too pale, too dark, wrong family), and why a palette roof failed (shade, tree, small, mixed). Save the sheet as CSV under `docs/calibration/roof-colour-audit.csv` and commit it. This is a judgement by an agent on the same image, not ground truth: say so.
3. **Tune from the audit**, in this order, re-measuring after each change: the paleness (which step makes a dark brown-orange roof pale: the reddest-third sample, the lightness clamp, the palette tone pools?); the red/brown boundary; shaded roofs (use the lit slope when a roof has two clear slopes; a shaded roof next to a lit one of the same building group). Do not move chroma freely: pink, purple and olive must stay impossible. Report audit agreement before and after (family, and "acceptable").
4. **Pictures:** the six before/after/photo views of brief 36 again (`ba-shots.mjs` is in `work/aerial-36/`), plus the Brașov centre west side. Open every one. The test: does the old centre look at least as good as the palette did, and closer to the photo?
5. **Other seven towns**, only if step 4 passes for both towns: `aerial-fetch` each (one request at a time, generic client name, at most 400 MB in total), set `aerial: {roof_colour: true}`, build, and take one centre view per town, before/after/photo. A town whose fit is refused or whose picture is worse stays off: say which and why. The flights differ (Constanța saturated, Ploiești dark, per brief 35): check that the families survive that.

## Acceptance

- With the switch off, every town is byte-identical to the baseline. Two builds with it on give identical bytes.
- Report per town: shift and fit, trusted and fallback shares, family shares, gzip sizes.
- Full pipeline suite clean in one final run with nothing else running (a determinism test failed once under CPU load: do not run browser tests beside it); viewer unit tests; build; e2e on brasov, timisoara and two of the newly switched towns.

## Constraints

- Another agent (brief 39) changes the wall mesh attributes in `scene.py`, `tiled.py`, `export.py` and the viewer shader at the same time. Keep your edits in `aerial.py` and the roof colour pools; do not touch wall code or `viewer/src/`.
- One env file: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline`, `UV_NO_SYNC=1`. Never `uv add`, `uv remove`, `uv lock`, `uv sync`. Builds rewrite `pipeline/sources.lock.json`: commit it only when you pinned something new.
- Never request the national zip files. No Google sources. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/aerial-38/`. Port other than 5173. Leave the nine releases in your worktree.
- Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`.

## Report

`docs/briefs/reports/38-aerial-tuning.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, the audit numbers, per-town table, shot paths and which you opened, test results verbatim, spec text to change.
