# Brief 101 — Mamaia extended: south (Satul de Vacanță, Parcul Tăbăcărie) and north (Mamaia Nord to Năvodari, with the bridge)

**For:** Sonnet. Author: session `3d-ro-1812-hiking`, 2026-12-22. Owner, 2026-12-22: "Mamaia to include full 'sat de vacanță' and parcul Tăbăcărie in the south". Then: "and Mamaia nord, until the beginning of Năvodari, include the bridge".

The scene `mamaia` (brief 94) is an area scene, a 9 km square of which about 90 % is water or empty, and it is on the preview host. Its south edge is near 44.209 N. Satul de Vacanță (the fair and amusement quarter), Lake Tăbăcărie and Parcul Tăbăcărie (with the dolphinarium, the planetarium and the wooden church) lie at and south of that edge, down to about 44.195 N.

Read first: `CLAUDE.md`; `docs/briefs/94-mamaia-scene.md` and its report; `towns/mamaia/town.yaml`; `docs/specs/trails.md` (area scenes; a rectangle is possible since contract v2.38, see the `towns/` folders of the three massifs for the config keys); the backlog item "Mamaia, known faults"; the Rules section of `docs/briefs/98-fagaras-villages.md` (it applies here).

North part: Mamaia Nord (Mamaia-Sat and the new hotel and apartment strip) runs along the sand bar to the first houses of Năvodari. "The bridge" is not named by the owner: find the road bridges at the north end (the bridge of the coast road at the entry to Năvodari, over the canal or the outlet between Lake Siutghiol or Lake Tașaul and the sea) in OSM (`bridge=yes` on the main road), list the candidates with ids and coordinates, put every candidate inside the box, and say in the report which one you take as "the bridge" and why. Check how the scene draws a bridge (`pipeline/pipeline/bridges.py` exists) and say what the bridge looks like.

## Task

1. Measure from the pinned OSM extract: the outlines of Satul de Vacanță, Lake Tăbăcărie and Parcul Tăbăcărie (`leisure=park`, the lake, named objects), and the buildings there. Give the new box (EPSG:3844) that holds the present strip, all of these, and the north part to the first houses of Năvodari with the bridge, with a 200 m margin.
2. Change `towns/mamaia/town.yaml` to that box. Prefer a rectangle (less water) if the code accepts it for this scene; measure release size and first view against the present square. Keep the id `mamaia`.
3. The named views use offsets from the centre: recompute them so that each shows the same place as before. Add three views: "Satul de Vacanță", "Parcul Tăbăcărie" and "Podul de la Năvodari" (or the bridge's real name). Old shared links have `c=` offsets from the old centre: say in the report how far they shift.
4. Terrain as before (GLO-30). Orthophoto: the pinned window covers the old box; fetch only what the new box adds if the fetch code can do so, else print the plan first and stay inside the limit of the Rules.
5. Build. Numbers before and after: buildings, trees (the park has many: check that the forest and tree rules give the park its trees; the old scene had 152 trees), sizes, first view, triangles and draw calls at the home view.
6. Pictures: home view; each named view; the park and the lake from two sides; the join with the old south edge. Read every PNG. Say what is wrong: lake as land or missing, park without trees, fair rides and the Ferris wheel missing, the gondola.
7. Thumbnail again if the home view changed.

## Checks

Two builds identical (`built` line excepted). `pnpm e2e` on `mamaia` (the report of brief 94 lists known script faults; report, do not fix). `pnpm test`. No full `pytest` run.

## Output

Report `docs/briefs/reports/101-mamaia-south.md`: the box, numbers before and after, pictures, a plain verdict, what the two new places need most, proposed backlog and log lines. State clearly that the preview host still holds the old square.
