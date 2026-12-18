# Brief 60 — Roof shape from the photo, first step: where is the generated ridge wrong?

**For:** Sonnet. **Folders:** a new module `pipeline/pipeline/aerial_ridge.py` (report only), `scripts/`, tests for it, one report, one CSV in `docs/calibration/`. **No change to the roofs of any release in this brief.** Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit in small chunks.

Owner, 2026-12-18: go on with roof shape from the photo. The overseer's plan: measure before any roof changes, because a wrong automatic ridge is worse than the generated one.

Read first: `docs/specs/aerial-extractor.md` §4.2 (method, probe numbers, trust rule) and §3 (shift; use the shift field of `aerial.py`, `ShiftField`), `docs/specs/roofs.md` (how the generated roof and its ridge come from the straight skeleton; party walls; the roof classes), `pipeline/pipeline/roofs.py`, `docs/briefs/reports/45-roof-hint-audit.md` (how an audit with outlines was done).

## Questions

1. **Ridge direction from the photo.** For each pitched roof of a detailed building, estimate the direction of the main ridge from the 0.5 m photo inside the shifted outline (structure tensor of the luminance, or the line between the sunlit and the shaded half, or both; say which works). Give a confidence. State how many roofs get an estimate at all, per town.
2. **Compare with the generated roof.** The main ridge of the generated roof (longest ridge edge of the skeleton, by length-weighted direction). Histogram of the angle between the two, per town, for the confident estimates. How many roofs are off by 60° or more?
3. **Who is right when they disagree?** Take 60 disagreeing roofs (20 each in Brașov, Sighișoara, Cluj; fixed seed) and 30 agreeing ones as a control. Draw each on the photo with the outline, the generated ridge (one colour) and the photo ridge (another), at a scale where the roof is at least 120 px wide. Judge by eye: generated right, photo right, both wrong (for example an L or U roof, a courtyard block, a cross ridge), unclear. One reader, one pass: say so.
4. **What kind of roofs are the disagreements?** Elongation, area, party walls, corner buildings, terraced rows (where the real ridge runs along the street across several footprints, and the skeleton of one narrow deep plot runs the other way). A terraced row is the case the overseer expects most: test it directly (ridge along the street against ridge along the plot depth).
5. **Hip or gable.** Say whether 0.5 m can tell a hipped end from a gable end on any roof size (try the 20 largest simple rectangles per town); the spec assumes it cannot.
6. **Proposal.** From the audit: a rule that would turn a ridge (for which class of roofs, at what confidence), the share it would change per town, its expected error rate from your audit, and what `roofs.py` would need (a ridge direction as an input to the roof of a rectangle-like footprint is simple; for a general skeleton it is not: say what you would restrict it to). Do not build it.

## Output

- `docs/calibration/ridge-audit.csv` (town, fid, osm, angles, confidence, class, verdict).
- Report `docs/briefs/reports/60-ridge-direction-report.md`: numbers per question, the proposal, what you did not check.
- Sheets under `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/`; name the ones the overseer should look at. Read every sheet that you cite.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `roofs.py`, `aerial.py`, `landmarks.py` or any `town.yaml`. The roof solver runs only in its worker (see `CLAUDE.md`). Releases to read are in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only). No downloads, no new dependency, no Google or street-level imagery. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload. Another agent (brief 59) builds Brașov at the same time: run one heavy job at a time.
