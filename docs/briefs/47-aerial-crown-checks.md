# Brief 47 — Aerial crowns: the checks that brief 46 left open

**For:** Sonnet. **Folders:** one report, one CSV in `docs/calibration/`, a picture script under `viewer/scripts/` if you need one. **No change to `pipeline/pipeline/` in this brief** (brief 48 edits `aerial_green.py` at the same time). The data disk can be detached at short notice: run nothing that you cannot stop in a minute.

Read first: `docs/briefs/reports/46-aerial-trees-instances.md`, `docs/specs/scene-contract.md` v2.15, `pipeline/pipeline/aerial_green.py`, and `/Volumes/geana/NAS-devbox/3d-cities/work/trees-46/` (`lost.py`, `probe.py`, `pic.py` are reusable).

## Questions

1. **Roof test, false removals.** The roof test (disc mean index below 0.13 and mean 5×5 luminance deviation below 9.0) removed 79 crowns in Oradea (9.9%) and 671 in Brașov. Take all 79 in Oradea and a random 80 in Brașov (fixed seed). For each, cut the pinned orthophoto around the disc (40 m square, disc drawn as a ring) and judge by eye: `roof`, `tree`, `lawn or bush`, `shadow`, `unclear`. Report the share of real trees lost.
2. **Crowns at eaves.** In Cluj, Brașov and Sibiu, list the kept crowns whose disc overlaps a building footprint by more than 20% of the disc area. Count them. Judge 40 per town on the photo (footprint outline and ring drawn): tree beside the building, tree over the roof (a real overhang), or a false crown on the roof.
3. **Brașov pitch.** The 19 crowns lost in the window at (170, −370): judge each on the photo.
4. **Sibiu hall.** The yard green patch that stays on the upper-right hall roof: give its index and texture numbers and say which threshold would remove it, and what else that threshold would remove in Sibiu (m² and a picture).
5. **Frame time.** Measure the frame time of the Brașov default view and of a street-level view in the old town with Playwright (`requestAnimationFrame` deltas over 5 s after the tiles are ready; median and 95th percentile), for the current release and for a build with `aerial.trees` off. Run alone. State the machine and that headless numbers are not phone numbers.
6. **Timișoara e2e.** `TOWN=timisoara pnpm e2e` took several minutes longer than the other towns on 2026-12-17. Time each step once and say which step is slow.

## Output

- `docs/calibration/aerial-crown-audit.csv`: one row per judged crown (town, x, y, r, question, verdict).
- Report `docs/briefs/reports/47-aerial-crown-checks.md`: numbers per question, what you did not check, and a proposal per question (keep, or a changed threshold with its measured cost). One reader, one pass: say so.
- Pictures and sheets under `/Volumes/geana/NAS-devbox/3d-cities/work/crowns-47/`. Read every sheet that you cite.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/pipeline/`. Build only into `viewer/public/towns/<id>/` of your worktree. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started. No downloads, no new dependency, no Google or street-level imagery. No push, no upload. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1` (see `CLAUDE.md`).
