# Brief 64 — Four new towns: Râșnov, Hunedoara, Alba Iulia, Făgăraș

**For:** Sonnet. **Folders:** `towns/<id>/town.yaml` (new), `viewer/public/towns/index.json`, `pipeline/sources.lock.json`, tests only if a town needs one, one report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit after each town.

Owner, 2026-12-18: "Next let's try Rasnov, Hunedoara, Alba Iulia, Fagaras". Bare towns: no landmark models in this brief.

Read first: `CLAUDE.md`, `docs/briefs/23-five-towns-bare.md` and its report (how five towns were added), `docs/briefs/50-aerial-fit-four-towns.md` and its report (how the photo stage was switched on and judged), `docs/data-sources.md` §2 and the rows of the four towns, `docs/guides/` (the reproduction guide, if it lists the steps), `towns/cluj/town.yaml` and `towns/sighisoara/town.yaml` as patterns.

## Task, per town

1. **`town.yaml`.** Centre: the main square or the monument that the town is known for, from OSM, with the source in a comment (Râșnov: the old centre below the citadel; decide whether the citadel hill fits in the window and say so. Hunedoara: the window must hold Castelul Corvinilor and the old centre; if they are too far apart, centre between them and say what is cut. Alba Iulia: the Alba Carolina citadel. Făgăraș: the fortress and the centre). Size 1,500 m with 500 m tiles unless the town is clearly smaller; give the reason for the size. `forest: true` where a wooded hill is in the window (Râșnov).
2. **Sources.** Pin what is missing, with hashes in `pipeline/sources.lock.json`, the same way as for the earlier towns: the GEDTM30 terrain window; the EUBUCCO region file (Râșnov, Alba Iulia, Făgăraș are RO12, already pinned; Hunedoara is RO42: download it, state the size); the orthophoto window (`python -m pipeline aerial-fetch`). Downloads are allowed (the owner's allowance is 30 GB in total on the data disk; you will need far less; state the bytes per town). Polite use of each service: one town at a time, no parallel requests, a generic client name, no project or personal data.
3. **Build** with the aerial stage on (roof colour, trees, yard green). Judge the photo fit by the rules of brief 50 (gain, sharpness, the shift field, overlays); a town whose fit is refused keeps the photo stage off, with the numbers.
4. **Numbers per town:** buildings, the share per height method (tagged, floor count, EUBUCCO, default), roofs per class, solver errors and fallbacks, trees kept, yard green area, sizes (overview, tiles, `buildings.json`, gzip), first view.
5. **Look.** Home view, one oblique view of the best-known monument area, one street-zoom view, and one overlay of the photo fit, per town. Read every PNG. Say plainly what is wrong or ugly: a castle or fortress as a plain block, a moat as grass, missing buildings, wrong heights of towers, defaults that flatten the old centre. List the landmark models that the town most needs (name, OSM id, why), for a later brief.
6. **Index.** Add the four towns to `viewer/public/towns/index.json`; make the thumbnails (`node scripts/thumbs.mjs`).

## Checks

Two builds identical (`built` line excepted) for one of the four. `pnpm e2e` on each of the four; first view at most 3 MB. Full `uv run pytest -q` alone at the end; `pnpm test`. An existing town must not change: compare Sibiu with `/Users/pax/xdev/l/3d-town/viewer/public/towns/sibiu/`.

## Output

Report `docs/briefs/reports/64-four-towns.md` (write the file): the table of numbers, the pictures, a plain verdict per town (good enough to show, or what blocks it), the landmark wish list, backlog and log lines, the text for `docs/data-sources.md` if a readiness row was wrong, what you did not check.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, or `pipeline/pipeline/` (if a town needs a code change, stop on that town, describe it, go to the next). Build into `viewer/public/towns/<id>/` of your worktree; the overseer rebuilds on main. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/towns-64/`. No Google or street-level imagery. No new dependency. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload.
