# Brief 49 — Ground tint from the aerial photo, and a cleaner yard green mask

**For:** Sonnet. **Folders:** `pipeline/` (`aerial_green.py` or a new `aerial_ground.py`, the tint texture code of brief 48, tests), `viewer/src` only if needed, one report. The data disk can be detached at short notice: check the mount before each use, run nothing that you cannot stop in a minute, commit in small chunks.

Read first: `docs/specs/aerial-extractor.md` §4.5, `docs/specs/scene-contract.md` v2.14 to v2.16, `docs/briefs/reports/48-yard-green-terrain-tint.md`, `pipeline/pipeline/aerial_green.py`.

## Why

Yard green is a 1 m tint texture on the terrain (brief 48). All other unmapped ground is one flat beige. The texture is paid for already (texture coordinates and a PNG per tile), so more classes in its palette cost little.

## Part A — yard green mask (do first, commit)

The mask is mottled on open meadows (see `/Volumes/geana/NAS-devbox/3d-cities/work/tint-48/pics/brasov-hill-after.png`: bare gaps inside the green). Close small gaps (a morphological closing, or a fill of holes under a stated area) so that a meadow reads as one surface. Do not let green grow onto roads, squares, water or footprints. State the gap size chosen, the green m² before and after per town, and show the Brașov wall meadow and one old-town yard block before and after.

## Part B — ground classes

1. On unmapped ground only (not roads, squares, water, footprints, OSM green, and not under a crown), classify each 1 m pixel from the photo into at most three more classes: **paved or hard** (grey, low saturation), **bare soil or gravel** (warm, light), and **unknown** (shadow or anything unsure, which keeps the terrain colour). Use simple colour rules like the vegetation index; state the thresholds. A deep-shadow pixel is always unknown.
2. Add the classes to the palette of the same tint texture. The texel stays a multiplier of the terrain base colour, so each class colour must not be brighter than the base colour in any channel; choose muted colours that sit between the terrain and the road colours. Minimum patch 20 m²; smooth the class map so that the result is calm, not noisy. A noisy tint is worse than no tint.
3. Switch: `aerial: {ground_tint: true}`, default off; it needs `roof_colour`. With the switch off, a build gives the bytes of today. Turn it on in the five aerial towns only if the pictures are better than without it; if a town looks worse, leave it off there and say why.
4. Budget: the module rule stays (a tile grows by at most 10% gzip against a build without the aerial tree and green modules). Report the PNG bytes and the growth per town.
5. Stats: `manifest.stats.aerial.ground_tint` with the m² per class.

## Checks

1. Two builds identical (`built` line excepted) for Sibiu and Cluj. Switch off: identical to builds of the code before your change (make the baselines first; the releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` are brief 48 builds).
2. Full `uv run pytest -q` alone, after your last code change; `pnpm test`; `pnpm build`; `pnpm e2e` on brasov, cluj, sibiu. First view at most 3 MB.
3. Pictures before and after, same camera: Brașov old-town yards, the Brașov wall meadow, a Cluj block with paved yards, a Timișoara square edge, the Sibiu hall area. Compare each with the photo crop of the same place. Read every PNG; say what is better and what is worse.
4. Eye check of the classes: 40 random patches per class in two towns on the photo (ring or outline drawn); count right, wrong, unclear. One reader, one pass: say so.
5. Report `docs/briefs/reports/49-ground-tint.md` with the proposed contract text (v2.17), backlog and log lines, and what you did not measure.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Do not change the crown rules. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/ground-49/`. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No downloads, no new dependency, no Google or street-level imagery. No push, no upload. Another agent (brief 50) builds other towns at the same time: run one heavy job at a time.
