# Brief 143: street names on the maps, streets in the search

Owner, 2026-12-25: "adding street names on the maps, and a search bar for streets or landmarks, places"; then "let's do the street names". **Branch:** `brief-143` from local `main`.

## Known
- `features.py` collects `named_roads` (name, centreline) for each scene; only `near_street` in `info.json` uses them.
- The search (`viewer/src/search.ts`) finds names, addresses, points of interest, layer features and viewpoints. A street is no result.
- Place labels of the area scenes are HTML elements in `#labels` (`trails.ts`, `chooseLabels` in `routes.ts`). Towns have none.
- The owner wants a light interface: white letters in the title font with a thin half-transparent dark outline, no boxes (2026-12-24).

## Design (decided; stop and report if the measurement speaks against it)
1. **Data.** `streets.json` for each release, contract v2.63: `{"schema": 1, "streets": [{"name", "class", "lines": [[x, z, x, z, …], …]}]}`. Scene coordinates, whole metres or 0.5 m, simplified (about 1 m), pieces of one name joined where they touch, clipped to the scene, sorted, deterministic. `class`: 1 = motorway to secondary, 2 = tertiary and pedestrian streets, 3 = the rest. No heights: the viewer takes the ground (`groundHeightAt`). `manifest.files.streets` with checksum and sizes. Names as in OSM (`name`), no translation.
2. **No rebuild.** A command `python -m pipeline streets <town.yaml> --out <release>` adds the file and the manifest entry to an existing release, as the `photos` command does, from the same pinned OSM extract that built it. No other file changes. A normal build writes the same file: the two must agree byte for byte.
3. **Loading.** The viewer reads the file after the first view, not before. A release without the file works as today.
4. **Names on the map.** HTML text in a layer of its own, one line, turned to the direction of the street on the screen (from two projected ground points round the anchor), never upside down. Only where the visible straight part of the street is longer than the text. Class 1 first, then 2, then 3 as the visitor zooms in; choose the limits (metres for one pixel) from pictures. No overlap with other names or with the place labels, a free gap, at most about 40 names; the same name again only after about 400 px. The anchor stays stable while the camera moves: names must not jump or flicker; they may fade in. Hide the names below the title, the controls and an open card.
   - Buildings hide the street at a flat angle: test the anchor with a ray only when the view has settled, and prefer another anchor on the same street. A name must not lie on a roof as if it belonged to the building.
   - Work for each frame while the camera moves: only the positions of the chosen names. Choose again when the view settles.
   - Style: `--tf`, about 12 to 14 px, white, the thin outline of the title at half strength; readable over the three looks (Normal, Rețea, Lut) and over the ground photo. On the pale look Lut, dark letters with a light outline may read better: compare.
5. **Switch.** "Nume de străzi" in the layers panel (`#layers`) of all scenes with the file; on by default; it is kept between towns (`prefs.ts`) and in the link only when it is off. Off in the pictures for cards and thumbnails (`atlas-pics.mjs`, `thumbs.mjs`) and in the film script (`movie.mjs`: one line, tell the overseer).
6. **Search.** A street is a result of its own kind, sub-line "Stradă", after an exact name and before the addresses of the same street. Choosing it moves the camera to the street (its middle, a zoom that shows most of it, at most the limits of the scene) and marks its line on the ground for a few seconds or until the next click. Aliases without the type word work already by word search: test "republicii", "sfatului".
7. The bar that is always visible is **not** in this brief.

## Measure
Streets and bytes (raw, gzip) for all scenes; the largest is probably Yogyakarta or a mountain scene. If a file is over 150 kB gzip, drop class 3 pieces shorter than 40 m or raise the simplification, and say so. Frame time while the camera moves, with and without names (Brașov, Yogyakarta).

## Steps
Contract first. Then the pipeline with tests. Then the viewer with unit tests (choice, no overlap, direction, never upside down) and e2e checks in `scripts/e2e.mjs` (a name shows; the switch hides it and the link holds it; the search finds a street and moves there; no errors). `fixture` and `fixture-tiled` get the file, so that the checks run on them.
Then run the command on **copies** of the live releases, into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-143/release/<id>` (hard links or copies on the same volume; the live folders must stay unchanged). All places of `towns/index.json` that have a `town.yaml`.

## Checks
pytest, Vitest, tsc. e2e on fixture, fixture-tiled, brasov, sighisoara, iasi, yogyakarta, constanta-port with your own `PORT`, at most three at a time. Pictures: Brașov (home, close, wide), Sighișoara citadel, Yogyakarta, Constanța, Iași; three looks; with the photo; phone width. Look at each one and be strict: crowded, crooked or cut names are faults.

## Limits
No push, no upload, no download, no change in the main checkout. Stage only your own paths; no `git stash`. Do not edit the backlog or the activity log: propose lines. The film session may commit to `viewer/scripts/movie.mjs`: change only the one line.

## Deliver
`docs/briefs/reports/143-street-names.md` (summary first, numbers, faults, what is assumed), the releases, pictures in `work/brief-143/pics/`.
