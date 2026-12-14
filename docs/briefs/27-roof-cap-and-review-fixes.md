# Brief 27 — Roof cap for tall buildings, and the fixes of review three

**For:** Sonnet. **Folder:** `pipeline/`, `viewer/`. **Do not push.** Starts after brief 24 is merged (same files).

## Read first

`CLAUDE.md`, `docs/reviews/2026-12-15-opus-review-three.md` (M2, M3, L1, L2, L5, L6, L7, L8, questions 6 and 7), `docs/specs/roofs.md` (classification table, the height fit), `pipeline/pipeline/roofs.py` (`_classify`, `_fit`), `features.py`, `fetch.py`, `scene.py`, `docs/briefs/reports/24-engine-sea-rail-bridges.md`.

## Tasks

1. **Baseline.** Build all nine towns unchanged. Record the hashes of all files except `manifest.json`, and for each town: the count of buildings of 18 m or more with a pitched roof, and the median and maximum roof rise of those.
2. **Roof cap (M2).** Rule, in this order:
   - a building with no roof tag and no level tag, and `height_m` ≥ 15 m, of a residential or commercial type (`apartments`, `residential`, `yes`, `commercial`, `office`, `retail`, `hotel`, `industrial`): flat roof with a parapet;
   - for every other pitched roof, the rise is at most `min(0.5 h, h − 2.5, 6.0 m)`; churches, chapels, cathedrals, towers and landmark models keep the old limit.
   Measure both parts separately on Cluj, Ploiești, Oradea, Brașov and Sibiu before you fix the constants: how many buildings change, and show shots before and after from the same camera. Brașov and Sibiu centres have tall steep Saxon roofs: check ten buildings there that the 6 m cap changes, and say if the cap is wrong for them. If it is, restrict the cap to buildings of 12 m or more and say so.
3. **Large churches (L7).** `church`, `cathedral`, `chapel`, `monastery`, `synagogue`, `mosque`, `temple` are exempt from the "area over 1,500 m² is flat" rule. Check Sfântul Mihail in Cluj and list every building in the nine towns that changes.
4. **Round outlines.** A near-circular outline (state your test, for example isoperimetric ratio over 0.85 and at least 8 vertices) gets a cone (small) or a flat roof (large), not a skeleton "starburst". Find the Ploiești cases from the review shots in `/Volumes/geana/NAS-devbox/3d-cities/work/review-25/`.
5. **Wall polygon (L1).** The `barrier=city_wall` polygon rule gets a thinness test (mean width `2A/P` at most 4 m, the same as `walls.centreline`); a thick one stays a building. A town without `walls:` or a single-file town must not drop such a polygon: it stays a building.
6. **Unlit parts in single-file towns (L2).** Schema 1 writes and the viewer draws `landmarks_unlit`. Test on a fixture.
7. **Tests that were missing (L6):** the wall-polygon rule; the unlit split in `build_tiles` and `build_overview`; the burial list in the tiled summary; two builds give the same bytes for Sighișoara and one of the five new towns (mark slow tests so that they can be skipped).
8. **Safe source registry (M3, L8).** In `fetch.py`: lock the registry file, read it again, merge the new entry, write to a temporary file, rename; sorted keys. Write the osmium crop and the terrain windows to a temporary file, then rename. A build writes into `pipeline/sources.lock.json` only the entries that the town uses, or none when nothing changed: choose, and say why. Test with two processes that pin at the same time.
9. **Not in this brief:** one record for a building with parts (it changes `fid` values; it is brief 28). Landmark value changes (L3, L4, L5): list what you would change, and change nothing.

## Acceptance

- Sibiu and Brașov: say exactly which buildings change and why. A town or tile with no building touched by tasks 2 to 5 gives identical bytes.
- Budgets hold (first view 3 MB gzip, whole scene 12 MB gzip).
- Full pipeline suite clean in the last run; viewer unit tests; build; e2e on all nine towns and the two fixtures.
- Look at your shots (Read tool). Say plainly what still looks wrong.

## Constraints

- Export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline`, `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`, `PYTHONPATH=<your worktree>/pipeline` and `UV_NO_SYNC=1`. Never run `uv add`, `uv remove` or `uv lock`. Work files under `/Volumes/geana/NAS-devbox/3d-cities/work/roofs-27/`.
- Do not change `docs/specs/`; write the spec and contract text in the report. No Google data. No new downloads.
- One task, one commit. Stop your background processes before you report.

## Report

End with `docs/briefs/reports/27-roof-cap-and-review-fixes.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**, statistics before and after for each town, test results verbatim, shot paths. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
