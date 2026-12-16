# Brief 44 — A tile-red roof is not flat: roof shape hint from the aerial colour

**For:** Sonnet. **Folders:** `pipeline/` (`roofs.py`, the build order if needed, tests), one report. The data disk can be detached at short notice: commit in small chunks.

## Why

The roof rules make a building flat when it is large (over 1,500 m²), has 5 or more levels, or matches the tall block rule (`docs/specs/roofs.md` §5.1 rows 5 and 5a). In the old centres this is often wrong. After brief 38 the defect is visible: flat roofs painted tile red (Cluj, north and south-east of Piața Unirii; the photo shows pitched tile roofs there).

## Rule (the overseer decided; report a problem instead of deviating)

A building that row 5 (by area or by levels) or row 5a makes flat gets the pitched roof of its class instead, when all of these hold:

- the aerial stage gave it a **trusted** roof colour (`roof_source` of the trusted kind, not neighbour, not palette);
- the colour family is tile red or brown (the families that mean fired clay; name them from `aerial.py`);
- no `roof:shape` tag, and the building type is not one of the flat types of row 5 (garage, industrial, warehouse and the others).

Everything else stays flat. The height fit of §5.3 still applies (a large roof is cut flat at the top, `skeleton_cut`). Record the reason in `buildings.json` in the existing roof reason field, with a new value such as `aerial_tile`. A town without the aerial stage builds the same bytes as before.

If the roof stage runs before the aerial stage today, move only the colour family step earlier; do not run the image sampling twice.

## Checks

1. **Count first**, per town (the five towns with the switch on): buildings that change from flat to pitched, by which row made them flat. Report the list with id, name, area, levels.
2. **Compare with the photo:** for up to twelve changed buildings per town, a crop of the pinned photo (`sources/mapn-rgbs42s70/<town>/`) next to the scene before and after. Read every PNG. Count how many changes are right, wrong or unclear by your eye, and say that it is your eye. If more than one in five is wrong in a town, propose a stricter rule and do not ship the loose one.
3. Two builds identical (the `built` line excepted); the four towns without aerial identical to the baseline of `main`.
4. Full `uv run pytest -q`; `pnpm e2e` on brasov, cluj, sibiu.
5. Report `docs/briefs/reports/44-roof-shape-from-colour.md` with the proposed text for `docs/specs/roofs.md`, backlog and log lines.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/roofhint-44/`. No push, no upload.
