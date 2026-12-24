# Brief 122: the next coast scene is ready before the visitor needs it

Owner, 2026-12-24: "can't we anticipate the next bit still? There's still a wait for maybe 1-2 seconds or more before it loads, at least an arrow, some sign for the user that there's something waiting for them there … move the map/view towards the new scene?"
**Base:** `main`. **Branch:** `brief-122`. **Files:** `viewer/src/joined.ts`, `town.ts`, `main.ts`, `lod.ts`, `style.css`, `index.html`, tests, `viewer/scripts/e2e.mjs`.
Read: reports 117 and 120, the log entry "Faster change between the joined scenes" (2026-12-24), `TileLoader` and `loadNeighbour` in `town.ts`.

## Why it waits today
The page changes the open scene with a reload behind a still. The still covers the map for 1.0 to 1.5 s, and the map does not answer in that time. The neighbour shows only its overview until then.

## Part A: the sign (do it first, commit it alone)
1. When a neighbour is near (the view comes within 1,000 m of its box) and its box is not the open scene, show one pill at the screen edge in the direction of the neighbour: an arrow that turns with the bearing, and the name ("Mamaia"). It stands clear of the toolbar, the place name, the credit line and the phone card. At most one pill for each neighbour.
2. The pill shows the state: loading (a small ring), then ready. It is a real button with an `aria-label` ("Mergi la Mamaia").
3. A click glides the camera over the edge into the neighbour (about 400 m inside, same bearing, tilt and zoom; no glide with `prefers-reduced-motion`), and the normal change follows. Loading starts at the click if it has not started.
4. The pill also shows on touch devices.

## Part B: no frozen map
1. Draw the detail tiles of the neighbour in place, in the open page, when the view is over it and near enough for detail: the same rules as `planTiles`, one common budget of resident tiles for both scenes, the same clip. Reuse `TileLoader` if it can take an offset and its own materials; do not copy it. Load tiles ahead in the direction of the pan.
2. Then the reload is no longer urgent. Change the open scene only when the camera has rested for about 2.5 s with everything warm in the cache, or at once when the visitor needs the scene (a click on a building of the neighbour, search, layers). The target of a click goes along where it is possible.
3. The still must go as soon as the new page shows the same picture. Goal: at most 0.5 s warm on localhost, at most 0.8 s at 20 Mbit/s with the cache rules of the host. Input during the still must not be lost: pass on a pan that runs.
4. On a touch device: tiles yes, neighbour photo no (as today).
Spend at most a third of the effort on finding out if B1 works. If it needs a rewrite of `start()`, stop B, deliver A, and report what is in the way with numbers.

## Checks
`pnpm test`, `pnpm build`; e2e for `mamaia` (three known failures: keys bearing, two phone taps), `constanta-port`, `petromidia`, `sibiu`, `fixture`, `fixture-tiled`, in turn, with your own `PORT`. New e2e checks for the pill, its click, the neighbour tiles and the later change. Measure before and after: time from the edge to full detail, time of the still, longest frame while panning over the edge, heap and texture memory, on desktop and a 390 px touch viewport, on localhost and at 20 Mbit/s. A scene without joins must not change (bytes and requests of the first view).
Pictures of the pill in each direction, loading and ready, at 1300 and 390 px, day and winter. Look at them.
Releases for the test: links to the folders that `readlink` gives for the main checkout. Never write there.

## Deliver
`docs/briefs/reports/122-coast-anticipation.md` with the numbers, limits, contract text if it is necessary (v2.57 is reserved), backlog and log lines. Pictures in `work/brief-122/pics/`.

## Limits

No push, no upload, no change in the main checkout. No Google imagery, no `geoportal.ancpi.ro`, no trail platform. Never put a name, an email address or the project name in a request; use a generic client name. No photo in git: pictures in `tmp/` and downloaded photos serve for measurement only. Do not edit the backlog, the activity log or the contract: propose the lines in the report. Stage only your own paths. Several agents run at the same time: at most one town build and one browser at a time.
