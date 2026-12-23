---
description: Build or improve a 3D monument from the reference pictures in tmp/images/<name>/
argument-hint: [name] [check | build] [extra wishes]
---

Build a measured 3D model of a monument from pictures and open map data. Request: $ARGUMENTS

`experiments/biertan/` is the worked example. Read its three newest entries in `docs/activity-log.md` first.

## 1. Find the references

- With no name: list the subfolders of `tmp/images/`, with the number of pictures and the state of `experiments/<name>/` (none, or the newest build). Then stop.
- With a name: match it without diacritics or case (`rasnov` = Râșnov). Also search the other subfolders for file names that contain it, and report a picture that is in the wrong folder.
- Look at every picture. For each one, write: photo, drawing or render; direction of view; what it shows best; size; a usable scale or not.
- Read `tmp/images/<name>/notes.md` if it exists (author, link, licence, wishes). A picture without a known author is for measuring only: do not publish it and do not copy it to git, because the repository is public.
- Do not build from an image that looks generated or strongly edited. Use it for mood at most.
- Compare the newest file dates with the last log entry. New pictures mean: improve the model, do not start again.
- Do not fetch from Google Maps, Street View or 3D tiles.

Report the sides that no picture shows, and which picture would help most. With `check`, stop here. Otherwise continue; do not wait for more pictures.

## 2. Measure

- Take the plan from OSM. Take the terrain from the source that `extract_wide.py` uses.
- Solve one pinhole camera for each photo, against OSM corners and tower axes (`fit_photos3.py`). Use points on all sides of the picture: a fit from the centre only was 5 m wrong at the edge.
- Take heights from the most level telephoto view, and plan shapes from the aerial views. A drawing can stretch heights (Oltean: 1.4 times), so never take scale from a drawing alone.
- Draw the model edges over each photo and look at the result. A tower that does not fit is often the wrong tower.
- Where OSM and two photos disagree, say so, and follow the photos within the limits of the neighbouring buildings.
- Keep a list: measured, read by eye, assumed.

## 3. Build

- Work in a git worktree, on the branch `monument-<name>`, in `experiments/<name>/`. Do not work on `main`.
- Reuse the code of `experiments/biertan/build2.py`. When the second monument needs it, move the common helpers to `experiments/monument_kit/`. Then prove that `biertan-2.glb` keeps the same bytes.
- Every foot follows the terrain. Run the floating test for each part alone, and prove once that it finds a part that you lift on purpose.
- Two builds must give the same bytes.

## 4. Show

- All monuments share one page: `experiments/scene/site/`. Add the monument or the version to `scenes.js` (name, files, views, captions in Romanian, credit). Do not make a new HTML page.
- Then run `node experiments/scene/build.mjs <id>/<version>` (picture and `index.json`) and `node experiments/scene/check.mjs <folder>` (all monuments, looks, panes). `node experiments/scene/serve.mjs` serves the site locally.
- Do not make drawn or painted versions in the manner of Radu Oltean, unless the request names them.
- Never overwrite a version that the owner has seen. Add a new version in `scenes.js`.
- Look at the pictures of each preset, at 1300 px and at 390 px. Check for page errors and for requests to other hosts.
- Credit OSM (ODbL), the terrain source and each picture author that is known.

## 5. Finish

- Write the activity entry and the backlog items. Commit on the branch.
- Serve the pages on 127.0.0.1 and send the owner one picture and one overlay on a photo.
- Merge, push and upload only on the owner's yes for that step.
