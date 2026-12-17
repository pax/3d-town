# Brief 50 — Aerial fit for Sighișoara, Iași, Ploiești; Constanța exposure

**For:** Sonnet. **Folders:** `pipeline/` (`aerial.py`, tests), `towns/{sighisoara,iasi,ploiesti,constanta}/town.yaml`, one report. The data disk can be detached at short notice: check the mount before each use, run nothing that you cannot stop in a minute, commit in small chunks.

Read first: `docs/specs/aerial-extractor.md` §3 and §8, `docs/briefs/reports/36-*.md` and `38-*.md` (the fit and the trusted share), `pipeline/pipeline/aerial.py`, `docs/specs/scene-contract.md` v2.10.

## Why

Five towns have roof colours, trees and yard green from the MApN orthophoto. Four do not. In Sighișoara, Iași and Ploiești the build refuses the photo-to-footprint fit (ratio 1.045, 1.008, 1.018; the rule is 1.05). In Constanța the fit passes but 12% of the roofs are trusted (a saturated flight).

## Task

1. **Diagnose before you change the rule.** For each of the three towns, draw the fit score surface over the shift search window and overlay the footprints on the photo at the best shift (several crops: centre and corners). Say what is wrong: a real shift outside the window, a shift that differs across the scene (relief displacement on a hill town like Sighișoara, or mosaic seams), too few contrasted roofs, a photo date that does not match the footprints, or footprints that are poor.
2. **Fix what the diagnosis supports.** Candidates: a larger window; a fit per tile or per block where the shift varies; edge features (roof edges against the footprint outline) in place of the mean colour contrast; a score that is robust to trees over roofs. A lower threshold alone is not a fix: if you change 1.05, show with overlays that the accepted fit is right within 1.5 m on at least 20 buildings spread over the scene.
3. The five towns that pass today must keep their shift within 0.5 m and their trusted share within 2 points, or you explain each change. If their bytes change, say so; the overseer decides.
4. **Constanța:** try a per-town exposure correction (gamma or a highlight roll-off before the colour classes). Report the trusted share and an eye check of 40 roofs against the photo. If the flight is clipped (values at 255 over the roofs), say so and leave it off.
5. For each town that now passes, switch on `roof_colour`, `trees` and `yard_green`, build, and report: shift, fit score, trusted share, roofs changed by the tile hint, crowns kept, green m², tile growth, first view size.
6. If a town cannot be fitted, say why with the pictures, and leave it off. Do not force a result.

## Checks

1. Full `uv run pytest -q` alone, after your last code change; `pnpm test`; `pnpm e2e` on each town that you switched on. First view at most 3 MB.
2. Two builds identical (`built` line excepted) for one switched-on town. Towns that you did not switch on: bytes identical to the releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/`.
3. Pictures per switched-on town: overview, one old-town block and one park, before and after; and a roof colour audit of 40 roofs against the photo with the outline drawn (right, wrong, unclear). For Sighișoara look at the citadel hill in particular. Read every PNG. One reader, one pass: say so.
4. Report `docs/briefs/reports/50-aerial-fit-four-towns.md` with any proposed spec or contract text, backlog and log lines, and what you did not measure.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Do not edit `aerial_green.py` or the tint texture code (brief 49 works there). Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/fit-50/`. The orthophoto windows of the four towns are pinned on the disk already; if one is missing, stop and report (no download over 200 MB in total). Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No new dependency, no Google or street-level imagery. No push, no upload. Another agent (brief 49) builds the five aerial towns at the same time: run one heavy job at a time.
