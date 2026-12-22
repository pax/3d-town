# Brief 99 — Făgăraș: Combinat and Platforma Chimică (bare scene)

**For:** Sonnet. Author: session `3d-ro-1812-hiking`, 2026-12-22. Owner, 2026-12-22: "explore … also Combinat / Platforma Chimică area". The owner's reference point is 45.8029 N, 24.9883 E: the former chemical works south of Făgăraș, with the housing estates Combinat and Colonia Combinat at its north edge, between the roads DJ104C (west) and DJ104B (east). The works are about 2.5 km east to west and 3.5 km north to south; large parts are ruins under trees.

Read first: `CLAUDE.md`; `docs/briefs/64-four-towns.md` and its report (Făgăraș); `towns/fagaras/town.yaml`; `docs/briefs/66-viscri.md` (form of task and report); the Rules section of `docs/briefs/98-fagaras-villages.md` (it applies here).

## Task

1. Measure first, from the pinned OSM extract and EUBUCCO, in a box of about 4 × 5 km around the reference point: OSM buildings (count, area, tags: `industrial`, `ruins`, `abandoned`, `man_made` such as chimneys, tanks, towers), landuse polygons, roads and rails, woods; EUBUCCO outlines without an OSM building (count and area). The platform is probably mapped poorly: say how poorly, with numbers.
2. New scene `fagaras-combinat`, name "Făgăraș — Combinat". Do not change the scene `fagaras`. Choose the size and the centre from the measure, so that the two housing estates and the whole platform fit; 500 m tiles, as the wide Brașov scene (2.5 km, 25 tiles). If the box needs more than 49 tiles, propose a cut and build the cut. `forest: true` if woods cover the platform.
3. Pin terrain and orthophoto; build with the aerial stage on. If the tree stage is killed for memory on a large photo (known on Mamaia), switch `trees` and `yard_green` off, state it, and go on.
4. Numbers and pictures as in brief 66: home view, the housing estates, the centre of the platform, one photo-fit overlay. Compare with the orthophoto: which halls, chimneys, tanks and ruins are missing in the scene, and how the overgrown ground reads.
5. Say what would make this scene worth a visit: for example EUBUCCO fill for the halls, chimneys and tanks from `man_made` tags, a ruin look, the information layer of industrial heritage. Rank by effect and cost. Build none of it.
6. Add the scene to `viewer/public/towns/index.json`; make the thumbnail.

## Checks

Two builds identical (`built` line excepted). `pnpm e2e` on the scene; first view at most 3 MB (if not, say why). `pnpm test`. No full `pytest` run.

## Output

Report `docs/briefs/reports/99-fagaras-combinat.md`: the measure, numbers, picture paths, a plain verdict, the ranked list, proposed backlog and log lines.
