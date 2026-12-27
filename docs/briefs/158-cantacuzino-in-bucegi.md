# Brief 158: Castelul Cantacuzino in the Bucegi scene

General rules: `docs/briefs/00-place-rules.md`. Worktree and branch `brief-158`; output in `work/brief-158/`. No download is needed.

**Goal.** The visitor of the area scene Bucegi sees the castle in Bușteni as a recognisable model, as Castelul Bran stands in `bucegi-nord` today, and opens its scan page from there if the scene of Bran does the same.

**Read first:** `docs/specs/mesh-landmarks.md`; `docs/briefs/reports/monument-castelul-bran.md` and `134-bucegi-wider.md` (section Landmarks); `experiments/castelul-bran/` (`from_scan.py`, `fit_photo.py`, `build.py --town`); `towns/bucegi-nord/overrides/`; `docs/briefs/reports/157-scan-pages.md` (scale and fit of the scan).

**Do:**
1. Make a light model from the scan (`sources/sketchfab-scans/`, Dok11, CC BY 4.0): main body, tower, roofs, terrace walls. At most about 20,000 triangles, plain face colours in the tones of the other landmarks. Leave out the banner, the glass tent, the tables, the cars and the trees. Real proportions come before detail. Look at it from four sides beside the scan.
2. Find the scene or scenes that hold the building (`bucegi-sud`, perhaps `bucegi-nord`), replace the OSM blocks at that place, and set the base on the terrain without a gap or a buried wall. Record source, licence and method; the credit must show in the scene.
3. Give the scene a view `cantacuzino`. The opening view does not change.
4. Rebuild only the scenes that hold it. Compare with the release before: the other buildings, models, trails and layers stay equal. Keep the private friends layer and its files untouched: do not read or copy them.
5. Miniature or card pictures: only if the picture of the scene changes.

**Pictures:** the castle in the scene from four sides and from 1 km, before and after, also at 390 px width.
**Checks:** as in the shared rules; e2e on `fixture` and on each rebuilt scene; the size of the first view before and after.
**Report:** `docs/briefs/reports/158-cantacuzino-in-bucegi.md`.
