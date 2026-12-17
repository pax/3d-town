# Brief 53 — Aerial shift per block

**For:** Sonnet. **Folders:** `pipeline/pipeline/aerial.py`, `aerial_green.py`, tests, one report. The data disk can be detached at short notice: check the mount before each use, run nothing that you cannot stop in a minute, commit in small chunks.

Read first: `docs/briefs/reports/50-aerial-fit-four-towns.md` (the block shifts and the sharpness measure), `docs/specs/aerial-extractor.md` §3, `pipeline/pipeline/aerial.py` (`fit_shift`), `aerial_green.py` (it takes one shift), `/Volumes/geana/NAS-devbox/3d-cities/work/fit-50/diag/`.

## Why

One shift moves the whole photo onto the footprints. Brief 50 measured that the best shift drifts across a scene: about 2 m from north to south in Ploiești and about 4 m in Constanța. A roof sample 2 to 4 m off reads the street or the neighbour, and a crown lands on a roof edge.

## Task

1. **Measure first, for all nine towns:** the best shift per block (a 3 × 3 or finer grid, or per tile), with its sharpness, and the largest difference between a block shift and the scene shift. Draw it as a vector map per town. State for which towns a per-block shift matters (over 1 m) and for which it does not.
2. If it matters in at least one town: build a smooth shift field (for example block shifts at block centres, each accepted by the trust rule of brief 50 or replaced by the scene shift, then bilinear interpolation; no jump at a block or tile border). Use the same field in the roof colour stage and in `aerial_green.py` (crowns, yard green, the no-crown and roof tests).
3. A town whose block shifts all lie within 0.5 m of the scene shift must give the bytes of today, or you explain each difference. State which towns changed.
4. Report per changed town: trusted share before and after, roofs whose colour family changed, crowns kept, crowns that overlap a footprint by over 20% before and after (the measure of brief 47), green m².
5. If the measurement shows that no town gains (all under 1 m, or the block fits are too noisy to trust), stop there: report the map and the numbers, change no code.

## Checks

1. Two builds identical (`built` line excepted) for one changed town.
2. Full `uv run pytest -q` alone after your last code change; `pnpm test`; `pnpm e2e` on each changed town.
3. Pictures: for the two towns with the largest drift, the footprint overlay on the photo at the north and south ends, with the scene shift and with the field; and a roof colour audit of 40 roofs in the worst block before and after (right, wrong, unclear; one reader, one pass: say so). Read every PNG.
4. Report `docs/briefs/reports/53-aerial-shift-per-block.md` with proposed spec and contract text (manifest fields for the field), backlog and log lines, and what you did not measure.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `landmarks.py` or the landmark overrides (brief 52 works there). Build into `viewer/public/towns/<id>/` of your worktree; the baseline releases are in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only, built 2026-12-17 from `main`). Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/shift-53/`. No downloads, no new dependency, no Google or street-level imagery. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload. Another agent (brief 52) builds Brașov and Sighișoara at the same time: run one heavy job at a time.
