# Brief 157: three monument pages from photo scans

General rules: `docs/briefs/00-place-rules.md` (machine, git, checks, limits). Worktree and branch `brief-157`; output in `work/brief-157/`. No new download is needed.

**Goal.** Castelul Cantacuzino (Bușteni), Cetatea Rupea and Biserica fortificată din Prejmer each get a page in "Proiecte speciale" (`experiments/scene/site/`), as the version "Scanare" of Castelul Bran and Cetatea Râșnov has. No model is drawn: the page shows the scan.

**Sources** (`/Volumes/geana/NAS-devbox/3d-cities/sources/sketchfab-scans/`, read only; authors and licences in its `README.md`): all three CC BY 4.0.

**Do:**
1. Look at each scan first, from four sides and from above. Say what is wrong with it (holes, floating pieces, invented parts, a wrong scale). If a scan is not a true record of the place, or if it is too poor for visitors, stop for that one and report it with a picture.
2. Prepare one `scan.glb` each with the existing tools (`experiments/scans/prep.py`, `experiments/castelul-bran/scan_page.py`): upright, true scale (check against an OSM length), cut to the monument and its near ground. At most 10 MB each, less if the look allows it. Prejmer: the texture of the source is 1k; if this looks poor, report it, do not download.
3. Add each to `scenes.js` with two or three good presets, the credit (author, licence, link, "changed: cut and simplified"), and the picture in `thumbs/`. Names: "Castelul Cantacuzino", "Cetatea Rupea", "Biserica din Prejmer". Then the index and each test that counts the monuments.
4. Links in the viewer: `viewer/src/places.ts` names the detailed scenes of the near places. Add Cantacuzino beside the area scene of Bucegi and Sinaia, Prejmer beside the village Prejmer and Brașov, Rupea beside the nearest places by the rule of the file. Add the cards of the start page (`viewer/src/atlas.ts`, PLAN, one small card each; pictures by `atlas-pics.mjs` and `atlas-pack.py`). Show the changed rows in a picture, also at 390 px width: a row must not become longer than on the page of Brașov today.

**Pictures:** each page at two presets, desktop and 390 px; the start page with the new cards.
**Checks:** `tsc`, Vitest, e2e on `fixture` and `prejmer`, the check of the special projects page if there is one. A page must load without a console error.
**Report:** `docs/briefs/reports/157-scan-pages.md`: file sizes, scale evidence, faults of each scan, what you left out.
