# Brief 56 — Shift field that follows a jump

**For:** Sonnet. **Folders:** `pipeline/pipeline/aerial.py` (`fit_field`, `ShiftField`), tests, one report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit in small chunks.

Read first: `docs/briefs/reports/55-timisoara-photo-step.md` (all of it, with its section 6), `docs/briefs/reports/53-aerial-shift-per-block.md`, `scripts/step55_*.py`, `scripts/shift53_*.py`, `/Volumes/geana/NAS-devbox/3d-cities/work/step-55/map_timisoara_100.png`.

## Problem (measured in brief 55)

In Timișoara the north shift jumps by about 8.5 m along a wobbly east-west line near y = 120 to 280 m: +3 to +4 m south of it, −4 to −5 m north of it. The cause is assumed to be the lean of roofs away from the nadir of two photo frames. The field of brief 53 (300 m blocks, bilinear, 3 m outlier rule, neighbour fill) handles it badly:

- Stored field, north row (block centres at y = +600), west to east: `dy` = 2.0, 0.88, −2.25, −4.25, −4.5. The two western blocks have few outlines, were refused, and took southern values. The 100 m cells there read −3 to −5.
- Against 50 m strip fits, buildings north of the step have a median residual of 3.8 m; 198 of 310 are over 2 m. South of it: median 0.55 m.
- The search window is ±5 m; the northern strips peak at −5.25 to −5.5 m, at its limit.
- Cluj has the same pattern in its east shift (a 5.5 m step near x = 500 to 550).

## Task

1. **Build the reference first and commit it:** for every town, the best shift per 100 m cell (search ±10 m, trust rule, minimum outline points stated), as brief 55 did for Timișoara. This is the reference for all numbers below. State its own noise (for example the spread between neighbouring trusted cells away from a jump).
2. **Change the field** so that it follows a jump and does not copy values across one. Brief 55 section 6 proposes: smaller blocks (150 m), the search window widened to what the data needs, no blending across a jump of over about 3 m between neighbouring blocks (nearest block value there), and no outlier refusal for a block with a sharp peak; a refused block is filled from neighbours on its own side of a jump. You may choose another design if it scores better; say why. Keep it simple: no seam polygon by hand, no per-town switch.
3. **Score, before and after, all nine towns:** per building, the distance between the field at the centroid and the reference of its cell (median, share over 2 m); the hold-out score of brief 53; trusted share; crowns with over 20% of the disc on a footprint. The change is accepted when Timișoara north (y > 300) has a median under 1.5 m, and no town gets a higher median or a higher share over 2 m than today by more than noise. If you cannot reach that, report the best design and its numbers, and leave the code as it is.
4. Smaller blocks were noisy in brief 53 (Sibiu, 167 m blocks: errors up to 8 m from aliasing between parallel streets). Show that your design does not bring that back (Sibiu and Oradea numbers and one overlay each).

## Checks

1. Full `uv run pytest -q` alone after your last code change; `pnpm test`. Two builds of Timișoara identical (`built` line excepted).
2. Overlays, field of today against the new field: Timișoara north-west, Timișoara at the step, Cluj east at its step, Sibiu centre. And a roof colour audit of 40 roofs in Timișoara north before and after (right, wrong, unclear; one reader, one pass: say so). Read every PNG.
3. Report `docs/briefs/reports/56-shift-field-jumps.md` with the proposed spec text (replacing the "Shift field" paragraph of `docs/specs/aerial-extractor.md` §8), the manifest fields if they change, backlog and log lines, and what you did not measure.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `landmarks.py` or the landmark overrides (brief 54 works there). Build into `viewer/public/towns/<id>/` of your worktree; the baselines are in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only). Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/field-56/`. No downloads, no new dependency, no Google or street-level imagery. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload.
