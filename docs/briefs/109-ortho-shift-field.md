# Brief 109: the ground photo follows a smooth shift field (Constanța port)

**For:** Sonnet. **Branch:** `brief-109-ortho-shift-field`, worktree `.claude/worktrees/brief-109`. **Folders:** `pipeline/pipeline/aerial.py`, `build.py`, `export.py` (manifest key only), `pipeline/tests/test_aerial.py`, `towns/constanta-port/town.yaml`, one report. No viewer code.

**Owner's yes:** 2026-12-23, "yes, start with photo alignment". Local work only: no push, no upload, no download.

## Goal

The photo ("Ortofoto") of `constanta-port` lies 1 to 2.5 m beside the building outlines, because the scene has one shift (-2.08, -2.17). At 0.5 m for one pixel this is visible. Give the photo a shift that changes slowly over the scene. `ortho.webp` and the tile photos use the same field.

## What is measured (Opus, 2026-12-23, from `stats.aerial.shift_field` of the current release)

- `fit_field` (150 m blocks, for roof sampling) covers 1,026 of 2,900 blocks. The others take the scene shift.
- Two fitted neighbour blocks differ by 0.9 m (median), 3 m (90 %), 10 to 12 m (maximum). **Do not warp the photo with this field:** quays and rails would bend.
- A slow pattern is below the noise. Median east shift by 1 km band: about -3 m in the north half, about -0.5 m in the south (y under -5,000). The north shift moves by 2 to 3 m between bands (for example -4.4, -2.5, -1.0, -3.75 for y 4 to 8 km). Assumed cause: photo strips. If a jump is real and sharp, a smooth field spreads it; report where.
- The fit follows roof edges. A roof leans in the photo and the ground does not. Use low buildings only (`FIT_MAX_HEIGHT_M` or lower; test it).

## Work

1. **Measure first** (a scratch script, not committed; about one minute a run). Split the low buildings into two halves by a fixed seed, in patches of about 100 m, not building by building. Fit on one half, score on the other half. Compare: (a) no shift, (b) the one shift of today, (c) at least two smooth fields, for example larger blocks (300 to 600 m) with a robust median, or the 150 m blocks with a weighted smoothing. Score: for each held-out patch, the distance between the shift used and the patch's own trusted best shift (median, 90 %, share over 2 m), and the mean image gradient along the held-out outlines.
2. **Rules for the field.** It is continuous. It goes smoothly to the value of the nearest fitted area where there are no outlines (sea, piers), with no step back to the scene shift. The change is at most about 1 m for 100 m of distance; report the real maximum. Take the simplest field that passes; do not add a dependency.
3. **Build it** behind `aerial: {ground_shift: field}`. `true` (default) and `false` keep their present meaning, and their bytes. The value `field` falls back to the one shift when too few blocks are trusted, with a log line.
4. **Warp once.** `ground_photo` and `ground_tiles` read the pinned pixels through the same field, for the colours and for the no-data mask. Two tiles that touch must agree at their border. Keep the sharpness: compare the image gradient of three tiles with the present release, and choose the interpolation from that. Work in bands or by tile: the whole window as floats does not fit in memory.
5. **Manifest:** `files.ortho.shift_field` in the shape of `stats.aerial.shift_field` (contract v2.19); `shift_m` stays, as the mean. Propose the contract text in the report; do not edit the contract.
6. **Tests:** `true` gives the same bytes as before; a painted drift is corrected in the whole photo and in the tiles; the border of two tiles agrees; the empty area gets no step; the fallback.
7. **Release** to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-109/release/constanta-port`. Compare it with `work/brief-105/release/constanta-port`: only `ortho.webp`, `ortho-tiles/*` and the manifest may differ.
8. **Pictures** in `work/brief-109/pics/`: outlines over the photo, before and after, side by side, at the same places: old town, silos, a pier with rails, the tank farm, the south block (scene x -3148, z +5557), a place far from any building, and the place with the steepest field. Look at each one yourself. Straight quays and rails must stay straight.

## Accept when

The held-out median error is clearly lower than with the one shift, no place in the pictures is worse, and straight lines stay straight. If the gain is small or a place gets worse, say so and stop: "not worth it" is a valid result. State what you measured and what you assumed.

## Rules

- Environment for each `uv` call: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`.
- Do not write in the folders of other briefs. Do not change the links in `viewer/public/towns/` of another worktree. Do not touch servers that you did not start.
- Run independent slow commands at the same time, but at most three. Run `test_aerial.py` often and the full suite once at the end.
- Commit in small chunks; stage only your paths; end each commit message with the two trailer lines that Opus gives you. Do not merge.
- Do not edit the backlog, the activity log or the contract: propose the lines in `docs/briefs/reports/109-ortho-shift-field.md`.
