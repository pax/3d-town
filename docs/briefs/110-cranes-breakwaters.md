# Brief 110: harbour cranes and raised breakwaters (Constanța port)

**For:** Sonnet. **Branch:** `brief-110-cranes-breakwaters`, worktree `.claude/worktrees/brief-110`. **Folders:** `pipeline/pipeline/` (new `cranes.py`; `sea.py`, `features.py`, `build.py`, `scene.py`, `tiled.py`, `export.py` where needed), `pipeline/tests/`, `towns/constanta-port/`, `viewer/src/` only for part B step 4, one report.

**Owner's yes:** 2026-12-23, "do both above in which order you see fit, false blocks, cranes & breakwaters". Local work only: no push, no upload, no download, no change on main.

In parallel, Opus edits `town.yaml` (`eubucco_fill_skip.ids`, `default_layers`) and the viewer files `hash.ts` and `main.ts` on another branch. Do not touch those parts.

## What is measured (Opus, 2026-12-23)

- OSM has 26 `man_made=crane` nodes, 22 of them on this layer list. Their positions are old: cranes roll on rails. On the photo about half of the nodes have no crane under them (for example x -1298, y -2849; x -2376, y 3999). So OSM positions are not good enough.
- The 0.5 m photo shows cranes clearly, with their shadows. Kinds seen: blue ship-to-shore container cranes with a long boom over the water (Constanța South, x about -909, y -2120 to -2490; more on the photo); yellow or red level-luffing portal cranes on quay rails (x -1300, y -2900 to -3000; x -1940, y 3980; x -2156, y 4144); shipyard gantries (x -2519, y 4003; the OSM tag says 110 m, not verified); blue yard gantries over the container stacks; one small gantry (x -4415, y 3057).
- `man_made=breakwater`: 25 ways, nearly all rings. The Digul de Larg (way 915023133, 31 km of ring) is drawn as its two rock slopes; the road between them is outside the polygon. Today: `sea.pier_pieces` keeps the part within 4 m of the sea and draws a flat prism 2.5 m high; in the pictures the breakwater reads as a flat land-coloured strip.
- Local metres: x east, y north from the scene centre (794000, 298500 in EPSG:3844). Scene z = -y.
- Helper scripts to read the photo by place, with outlines: `/private/tmp/claude-501/s/266845365387/scratchpad/ships/` (`sheet.py` has `crop(cx, cy, width_m, px)`; `port.pkl` has the port ways and tags; `cranes.png` and `bw.png` are examples). Copy what you need; do not edit the files there.

## Part A: cranes

1. **A reviewed list:** `towns/constanta-port/overrides/cranes.yaml`. One record for each crane that you see on the photo: `kind` (`sts`, `portal`, `gantry`, `yard`), `at: [x, y]` (the centre of the legs on the ground, not of the leaning top), `bearing`, `boom` state where it shows, `colour`, optional `span_m` and `height_m`, and `source` (photo; OSM node when one is near). Go through all quays, the shipyard and the container yard systematically, with contact sheets. Leave out a crane that you are not sure of; count those in the report.
2. **Heights are estimates.** Use the shadow when it is clear: calibrate the ratio of shadow length to height on something with a known height, or say that you could not. Otherwise use one default for each kind and write it as assumed. Never present the 110 m tag as measured.
3. **Models:** `cranes.py`, simple parametric boxes and struts, readable at a normal view: legs, portal beam, boom, cabin or machine house. Aim at 150 triangles or fewer for one crane, 300 for `sts`. Deterministic.
4. **Layer:** a crane is not a building: no `_FEATURE_ID`, no record in `buildings.json`, no count in the heights. It belongs to one tile by its base point. Cranes over about 30 m also go into the overview, so that they show at the home view; report the bytes that this adds to the first view.

## Part B: breakwaters

1. Give a breakwater a body: slopes from the outline up to a crest, in place of the flat prism. Choose the crest from evidence (terrain nodes, shadow, the width of the rock slope on the photo) and write it as assumed when it is. The two rock strips of the Digul de Larg must read as one mole with the road between them, with no trench and no wall at the inner edge. Piers and quays keep their flat top.
2. Colour: rock grey, with a small deterministic variation, not a flat fill.
3. Other scenes keep their bytes. Put the new shape behind a key in `town.yaml`, for example `sea: {breakwater: body}`.
4. With "Ortofoto" on, the photo of the rocks should lie on the body, as it does on the terrain today. If the `piers` layer does not take the photo, change that in the smallest way, for the breakwater body only.

## Then

- **Tests:** each crane kind (size, triangle count, orientation, determinism); a crane lands in one tile; a bad record stops the build with a clear message; the breakwater body is closed at the sides, never under the sea at the crest, and handles a ring, an open way and a narrow strip; without the new keys the bytes of `fixture-py` and of one coastal build do not change.
- Run slow parts in parallel, but do not overload the Mac: at most two builds at a time.
- **Release** to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-110/release/constanta-port`. Compare with `work/ships-2212/release/constanta-port`: `buildings.json` must not change.
- **Pictures** in `work/brief-110/pics/`, photo off and photo on (`l=ortho:70,orthosat:35`): home view; views `sud`, `vechi`, `moluri`, `digul`, `canal`; the container quay close up; the shipyard close up; the Digul de Larg from the sea side. Look at each one yourself, and fix what looks wrong.
- Use your own port for a viewer (5194). 5173, 5184, 5185 and 5190 belong to others.
- **Report:** `docs/briefs/reports/110-cranes-breakwaters.md`: what you measured, what you assumed, crane counts by kind, bytes, proposed contract text for v2.48. Do not edit the contract, the backlog or the activity log. Commit in small steps on your branch.

## Stop and ask when

A step would change an existing scene's bytes, needs a new dependency, or adds more than 150 KB gzip to the first view.
