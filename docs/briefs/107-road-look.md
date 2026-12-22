# Brief 107 — Roads that look like roads: carriageway, pavement, markings (experiment)

**For:** Sonnet. **Folders:** `pipeline/pipeline/features.py`, `build.py` (the surfaces list only), `scene.py` (palette, layer), `tiled.py`, their tests; `viewer/src/town.ts` and `main.ts` (the new layer and one switch); `docs/specs/scene-contract.md` (a draft section v2.43, marked "experiment"); `towns/constanta/town.yaml` and `towns/poiana-brasov/town.yaml` (the flag); one report. Nothing is uploaded. No release in the main checkout is replaced.

Read first: `features.py` lines 17 to 25 (`ROAD_WIDTH`, `MAIN_ROADS`, `PLAZA_ROADS`) and 205 to 246 (the road loop: every road becomes one buffered polygon, and its class is lost in a union); `build.py` near line 371 (the `surfaces` list: layer, colour key, geometry, offset); `scene.py` `PALETTE`; how `rails` draws two thin lines on a ballast strip (the pattern for thin draped strips); `town.ts` `uOrthoFlat` and the `flat` / `ovs` modes (which layers take the ground photo).

## Why

Owner, 2026-12-22, on two pictures. Poiana Brașov with the photo: no road is drawn at all; "it would be nice to attempt to also render the roads, with relative sizes and markings if we have info (single, double middle lines even)". Constanța with the photo: roads are drawn, as flat grey bands of one tone; "we need to render the road more realistic / while still stylised".

## What the data holds (measured by the overseer, share of road km with the tag)

| Scene | road km | `lanes` | `width` | `surface` | `oneway` | `lane_markings` | `sidewalk` |
|---|---|---|---|---|---|---|---|
| Constanța 1.5 km | 76 | 19 % | 1 % | 76 % | 23 % | 3 % | 11 % |
| Brașov 2.5 km | 38 | 25 % | 2 % | 87 % | 18 % | 2 % | 8 % |
| Poiana Brașov 7 km | 257 (207 are path and track) | 8 % | 1 % | 32 % | 7 % | 1 % | 1 % |

So: OSM does not hold the markings. A centre line is a **drawing convention** from the class, `lanes` and `oneway`. Say so in the contract text and in the report; do not call it data. `surface` is the one rich tag: use it.

## Work

All of it behind a flag in `town.yaml`: `roads: {style: detailed}`. Without the flag a build must stay byte-identical: prove it on `sibiu` and on one tiled town.

1. **Keep the class.** Carry, for each road way, its class, width, `lanes`, `oneway`, `surface`, bridge or not. Do not change the existing merged geometry that other stages read (trees, forest mask, tile assignment).
2. **Three surfaces in place of one grey.**
   - *Carriageway* (motorway to residential, service, living_street): asphalt, darker than today's `road` and slightly cool, so that it reads against the photo and against the pavement. Paved stone (`surface` = sett, cobblestone, paving_stones) gets a warmer, lighter tone. Unpaved (`surface` = gravel, unpaved, dirt, compacted, ground; and `track`) gets an earth tone.
   - *Pavement*: a light rim each side of a carriageway of class residential and above, in a town scene only. Width 1.5 m by default; none on a bridge; none where `sidewalk=no`. It lies under the carriageway and is cut by nothing else.
   - *Footways and paths*: as today, a little narrower if they now read as roads.
   - Widths: keep the rule (tagged `width`, else class and `lanes`). Compare 6 road sections of different classes against the photo (pixel count across the road in `ortho.webp`) and report mapped against seen width. Change a default only on that evidence.
3. **Markings** (a new thin draped layer `road_marks`, tiles only, never the overview; unlit, white, slightly transparent in the viewer):
   - centre line, dashed (3 m on, 6 m off): two-way roads of class residential/unclassified with `lanes` ≥ 2, and tertiary and secondary;
   - centre line, solid single: primary; solid double: trunk, motorway, and any two-way road with `lanes` ≥ 4;
   - one-way with `lanes` ≥ 2: dashed lane lines, no centre line; no marking on service, living_street, pedestrian, paved stone or unpaved roads;
   - line width 0.25 m (stylised: a real 0.12 m line disappears); stop each line 8 m before a junction of carriageways so that crossings stay clean;
   - optional, only if cheap: a zebra at a `highway=crossing` node on a marked road.
   Where `lane_markings=no` is tagged, draw none.
4. **Area scenes (Poiana Brașov).** Today the photo covers the drawn roads. With the flag, carriageways and their markings show over the photo; trails and paths stay under it (the route lines already draw them). Use a second layer or an attribute; do not restructure the photo shader (session 3dro-2212-outdoors edits it in brief 105). Give the viewer one switch "Drumuri" in the menu that holds "Ortofoto", on by default when the release has the detailed roads, so that the owner can compare.
5. **Size.** Constanța's first view is 2.89 MB of a 3 MB limit. Markings and pavements go into tiles, not into the first view. Report, per scene: first-view bytes, tile bytes and triangles before and after. If a tile grows by more than 15 %, simplify (longer dashes, fewer vertices on curves) and say what you did.
6. **Build and pictures.** Build `constanta` and `poiana-brasov` with the flag to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-107/<id>/` (the pinned ortho windows exist; no network). Serve them from your worktree by symlink. Pictures to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-107/shots/`: for each scene the owner's two views (Constanța: the streets north of Piața Ovidiu with the railway on the left; Poiana: the hotels below the Capra Neagră cable car), with the photo at 85 % and off, before and after, plus one close view of a junction with markings and one distant view. Look at each picture. Say plainly what looks wrong: markings that cross a junction, a pavement that runs through a building, z-fighting, a line that leaves the road on a curve.
7. **Tests.** Unit tests for the marking rule table and the dash cutter; `uv run pytest -q` (set `UV_PROJECT_ENVIRONMENT`, `UV_CACHE_DIR`, `UV_NO_SYNC=1` and `PYTHONPATH` to your worktree's `pipeline/`, as `CLAUDE.md` says); two builds of the same inputs give identical bytes; viewer `pnpm test`, `pnpm build`, e2e on `fixture`, and on your flagged Constanța build.

## Output

Report `docs/briefs/reports/107-road-look.md`: the rule table as built, the width comparison, the size table, the picture list with what you saw, measured against assumed, and your own judgement of what to keep. Commit on branch `brief-107`.

## Rules

First run `git checkout -B brief-107 main` in your worktree. Commit the two `town.yaml` flags on the branch only. Do not write into `viewer/public/towns/` of the main checkout or into any existing release folder. The roof solver runs only through the build. `pnpm e2e` uses port 5198: if it cannot bind, wait and retry. Dev server port 5194. Delete `viewer/dist` after a build. Write no file over 200 MB on the Mac disk. Stop only processes you started. No network, no push, no upload. Stop and report if a step needs a change to an existing contract rule, to the photo shader's structure, or to a file outside the folders above.
