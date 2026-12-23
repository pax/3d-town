# Brief 117: neighbour scenes that load as one place (trial)

**For:** Sonnet. **Author:** session `3d-worker-2312` (Opus), 2026-12-23. **Branch and worktree:** `brief-117`.
**Folders:** `viewer/src/` (new module `joined.ts`; small edits in `main.ts`, `town.ts`, `related.ts`), `viewer/tests/`, `viewer/scripts/e2e.mjs`, `viewer/public/towns/index.json`, one report. No pipeline change. No release is rebuilt.

## Why

The owner wants the coast (Constanța port, Constanța, Mamaia, Petromidia) to feel like one place. Today "În apropiere" keeps the camera but reloads the page, and each scene ends at a hard edge.

## Design (decided)

All scenes share EPSG:3844. A neighbour needs an offset only: x = its `origin.east` minus ours, z = minus the difference of `origin.north`, y = the difference of `origin.elevation` (petromidia has 2.69 m, the others 0; check the sign against the code).

**Part A: the neighbour is visible.**
1. `towns/index.json`: optional `"joins": ["<id>"]`, symmetric like `related` (brief 104). Pairs: `constanta-port` + `mamaia`, `mamaia` + `petromidia`. `constanta` lies inside `constanta-port`: it stays a normal related link.
2. After the first view is quiet, and only when the view shows or comes near the shared edge, load the manifest and the overview files of the joined scene and draw it in place. Overview only: no tiles, no picking, no labels, no layers, no search.
3. Where the boxes overlap (`constanta-port` and `mamaia`: y 305,800 to 306,000), the open scene wins: clip the neighbour at the edge. No z-fighting, no double buildings, no gap that shows.
4. `town.ts` holds shared state (`LOOK`, the loaded mask, the ortho and winter looks). The neighbour must not take the tile mask of the open scene. Check each shared uniform.
5. The camera limits must let the target cross the shared edge.

**Part B: the change of the open scene.**
1. When the target is more than about 150 m inside the neighbour and the movement has stopped, the neighbour becomes the open scene at the same ground point, bearing, tilt and ground width. Use a hysteresis, so that it does not flip at the edge.
2. First mechanism to try: draw the last frame as a still picture over the page, open the other scene through the normal start-up with a warm cache, and fade the still away when the new scene is quiet. `start()` in `main.ts` is one closure of about 1,700 lines: do not rewrite it into a disposable form in this brief.
3. Measure the time from the still to the same picture, cold and warm, on `constanta-port` + `mamaia`. Goal: at most 1.5 s warm, with no jump of the picture larger than a few pixels. If the goal is not met, say what takes the time and what a real change without a reload would need (list the listeners, controllers and shared state that `start()` owns). `experiments/scene/site/app.js` has a small working example of a change without a reload.
4. The link in the address bar is always a normal link of the open scene. The browser history gets no entry for each automatic change. Looks, layers and overlays go along when the other scene has them. An open building card or selection blocks the change until it closes.
5. A failed load of the neighbour is silent: the page behaves as today.

## Limits

- The first view of each scene keeps its bytes and its time: the neighbour loads later. Measure it.
- Memory: measure geometries, textures and JS heap with and without the neighbour. On a phone view (390 x 844) the neighbour can stay off if the numbers are bad: propose, with numbers.
- A scene without `joins` behaves exactly as before.
- Contract text (v2.55) goes in the report. Do not edit the contract, the backlog or the activity log.
- The place picker (`setupTownMenu`, `placeCard`, `addProjects`) is new: keep edits there minimal.

## Checks

- Unit tests: offsets in both directions, clipping boxes, hysteresis, `joins` lookup, drafts left out.
- e2e: the neighbour appears near the edge; crossing the edge changes the scene at the same EPSG:3844 point within 5 m; coming back works; the link reloads to the same view; no console errors; a scene without `joins` is unchanged.
- `pnpm test`, `pnpm build`, e2e on `mamaia`, `constanta-port`, `petromidia`, `sibiu` and `fixture`. Two runs side by side at most, each with its own `PORT`.
- Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-117/pics/`: both edges, from both sides, high and low; the frames before, during and after a change; the phone view. Look at each one.

## Deliver

`docs/briefs/reports/117-joined-scenes.md`: summary of at most 10 lines, the measured times and memory, the verdict (publish, improve or rebuild), what you did not check, proposed contract, backlog and log lines.
**Stop and ask** when a step needs a pipeline change, a new dependency or a rewrite of `start()`.
