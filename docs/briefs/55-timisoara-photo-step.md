# Brief 55 — The north-south step of the aerial photo in Timișoara

**For:** Sonnet. **Folders:** one report; `pipeline/pipeline/aerial.py` and tests only if the diagnosis supports a change. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute.

Read first: `docs/briefs/reports/53-aerial-shift-per-block.md`, `docs/specs/aerial-extractor.md` §3 and §8, `aerial.py` (`fit_field`, `ShiftField`), `/Volumes/geana/NAS-devbox/3d-cities/work/shift-53/diag/` (`vec_timisoara_*.png`, `blocks_*.json`).

## Problem

In Timișoara the block shifts of the northern row read about −4 m north and the rows south of it +2 to +4 m: a step of 5 to 7 m. The field of brief 53 is bilinear between 300 m block centres, so it smears a step over 300 m. Near the step, roofs are sampled up to 3 m off.

## Task

1. **Find the step.** Fit the north shift in narrow east-west strips (for example 50 m high, full scene width, with enough outline points; state the count), and plot the shift against north. Is it a step (a seam between two flights or mosaic sheets) or a ramp (relief or lens geometry)? Give its position in local metres and in EPSG:3844, and its direction (is it a straight east-west line?). Check the east shift too.
2. **Find the cause, if the photo shows it.** Look at the pinned photo along that line: a visible seam (doubled or cut roofs, a change of light, shadow direction or season) on crops at full resolution. Check the service metadata that the pinned source records (sheet grid, flight year) if the project has it on disk; no new download over 50 MB.
3. Do the other eight towns have a step of over 2 m by the same strip method? One line per town.
4. **Fix only if it is a step:** let the field hold a break line (two fields, one on each side, no blending across the line), or a simpler rule that gives the same result. Towns without a break line must give the bytes of today. Report for Timișoara: roofs whose colour changed, trusted share, crowns over 20% on a footprint, before and after, and overlays on both sides of the line.
5. If it is a ramp, or the strip fits are too noisy to place a line within 30 m, change no code: report the plot and say what would be needed.

## Checks (only if code changed)

Full `uv run pytest -q` alone after the last code change; two Timișoara builds identical (`built` line excepted); one other town identical to `/Users/pax/xdev/l/3d-town/viewer/public/towns/`; `pnpm e2e` on timisoara.

## Output

Report `docs/briefs/reports/55-timisoara-photo-step.md` with the plots named, the proposed spec and contract text if any, backlog and log lines, and what you did not measure. One reader, one pass on the crops: say so.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `landmarks.py` or the landmark overrides (brief 54 works there). Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/step-55/`. No Google or street-level imagery. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No new dependency. No push, no upload.
