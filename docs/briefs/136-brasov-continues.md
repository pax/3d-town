# Brief 136: Brașov continues into its surroundings

Owner, 2026-12-24: "why don't we have just one Brasov, Suceava and Constanta scenes, that would integrate the rest bits". Report 131 built `brasov-mare`: right content, but its first view is 8.3 MB against 3.03 MB of `brasov`.

## Decisions (overseer, 2026-12-24)
- The card "Brașov" keeps opening `brasov`. `brasov-mare` replaces `brasov-trasee`. For the visitor both are one place with the title "Brașov".
- The contract takes the wording that report 131 proposes (`overrides`, `detail`, `terrain.window`, ground photo of a part). Next free version after 2.57. Contract first.
- The angle fix in `landmarks.py` is accepted.

## Do
1. Merge the current `main` into `brief-131` and go on there (brief 122 is in `main` now: `viewer/src/joined.ts`, `lod.ts`, `town.ts`).
2. Budget: apply `cover_mpp: 8` and `overview_min_area_m2: 150` if the pictures hold (compare overview, hills, the town at mid zoom). Goal: at most the first view of `brasov-trasee` (6.72 MB).
3. The step from one to the other: when the visitor pans to the edge of `brasov` or zooms out past its box, the viewer opens `brasov-mare` at the same ground point, zoom, bearing and look, with the still picture and the early load of brief 122. Going back inwards needs no change: the centre has the same detail. The scenes are nested, not side by side: do not draw one inside the other. Reuse `joined.ts`; if the nested case needs more than a small extension, stop and report.
4. `viewer/src/places.ts`: the links under the title for `brasov-mare` (Tâmpa, Cetățuia, Poiana Brașov, MTB, neighbours) and one link "Trasee montane" that opens the new scene at the view of the old one. Old links `#t=brasov-trasee&…` open `brasov-mare` with the same ground point, selection and route (`ALIAS` in `hash.ts`; both origins must agree, else convert `c=`).
5. The 204 m of extra wall lines: check them against OSM tags and the photo; drop what is not a town wall.
6. The e2e tool section must not crash without `FID`.

## Check
Unit tests, pytest, e2e on `brasov`, `brasov-mare` and one coast scene. Screens at 1280 x 800 and 390 x 844: before, during and after the change. Time from the edge to a complete view at 10 Mbit/s.

Do not touch `docs/activity-log.md` (another session has an uncommitted entry in it): put your entry in the report. No upload, no push. At most 2 heavy processes. Delete your comparison builds (`same/`, `release-c10/`) when you no longer need them.
