# Brief 61 — Why deep narrow plots get a stub or a cross ridge

**For:** Sonnet. **Folders:** `pipeline/pipeline/roofs.py`, tests, one report. A change of the roof algorithm needs a spec change: this brief allows it inside the limits below, and you write the spec text in the report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit in small chunks.

Read first: `docs/briefs/reports/60-ridge-direction-report.md` (Q3, Q4 and the terrace test), `docs/calibration/ridge-audit.csv`, the sheets `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-60/audit/terrace_0*.png`, `docs/specs/roofs.md` (party walls §5.2, gables, the classes, the invariants R4 to R10), `pipeline/pipeline/roofs.py` (`party_edges`, `_gable_pieces`, the fit steps cut, lowered, full).

## Finding to explain

Brief 60 judged 30 deep narrow plots between party walls on the photo. 11 are clear and all 11 have the real ridge along the plot depth (the long axis). The generated roof is across, or a stub under 6 m, in 8 of them. In the whole audit, where the generated ridge is under 6 m the photo was right 14 times and the generated roof never.

## Task

1. **Explain.** Take the 8 roofs (and the other "photo right" roofs of the audit with a generated stub) and trace each through `roofs.py`: which class, which party edges, which fit step, which fallback. Say in plain words why the long plot gets a short or cross ridge (for example: gables on the party edges turn the ridge across; the lowered or cut fit leaves a flat top that the report counted as a ridge; a party edge on the long side; a height cap). Count how many pitched roofs in each of the nine towns fall in each cause.
2. **Fix what is a defect, not a design choice.** A deep plot with party walls on its long sides is real: the ridge along the depth with gables at the street and the yard, or a ridge parallel to the street, both exist in Romanian towns; brief 60 saw only the first on clear roofs, on a small sample. So: fix clear defects (a stub where the outline is a plain rectangle-like deep plot and nothing forces it). Where the right answer needs the photo, do not guess: list it as a case for the photo rule of brief 60 and change nothing.
3. Keep every invariant of `docs/specs/roofs.md` §7 and the party-wall rule (no roof surface leans over a neighbour). The solver runs only in its worker.
4. **Measure the change:** per town, roofs changed; for the roofs with a confident photo ridge (`pipeline/pipeline/aerial_ridge.py`), the share 60° or more off, before and after; the 30 audited terrace plots before and after, drawn on the photo.
5. Pictures: three street-zoom views (Brașov old town, Sighișoara lower town, Cluj centre) before and after, same camera. Read every PNG; say what is worse.

## Checks

Full `uv run pytest -q` alone after your last change; two builds identical (`built` line excepted) for Sighișoara; a town where nothing should change stays identical, or you explain each difference; `pnpm e2e` on brasov and sighisoara; first view at most 3 MB.

## Output

Report `docs/briefs/reports/61-deep-plot-ridge.md` (write the file): the causes with counts, what you changed and why, the spec text for `docs/specs/roofs.md`, backlog and log lines, what you did not check. If the explanation shows no defect (all cases need the photo), change no code and say so.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `aerial*.py`, `landmarks.py`, any `town.yaml`. Build into `viewer/public/towns/<id>/` of your worktree; baselines in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only). Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/ridge-61/`. No downloads, no new dependency, no Google or street-level imagery. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload.
