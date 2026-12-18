# Brief 62 — Building heights from shadows in the aerial photo: an independent check

**For:** Sonnet. **Folders:** `scripts/` (a new audit script), one report, one CSV in `docs/calibration/`. **No change to any height in a release, and no change to `pipeline/pipeline/`.** Check the mount of the data disk before each use; run nothing that you cannot stop in a minute.

Read first: `CLAUDE.md` (height priority, height evidence: no correction rule without evidence), `docs/briefs/reports/21-height-evidence.md`, `docs/calibration/README.md`, `docs/specs/aerial-extractor.md` §3 (shift field; relief displacement moves roofs, not ground shadows), `pipeline/pipeline/aerial.py` (`Ortho`, `ShiftField`), `scripts/field56_pics.py` (how to load outlines and the photo).

## Why

The heights of most buildings come from EUBUCCO estimates or from a default. The only planned independent test is a floor-count walk by the owner. A shadow in the 0.5 m orthophoto gives a height with no use of EUBUCCO: height = shadow length × tan(sun elevation). The owner asked how heights can be measured (2026-12-18).

## Task

1. **Sun direction per town (and per photo frame, if it differs across a scene: brief 55 found frame joins).** The service has no flight date. Fit the sun azimuth from shadow directions (cast shadows of towers, poles, building corners), and the sun elevation from objects of known height on flat ground: landmark models with a published or surveyed height (`docs/specs/landmarks.md`: for example Casa Sfatului 49 m, Biserica Neagră, the Sighișoara clock tower), and buildings with an OSM `height` tag. State the azimuth, the elevation and their uncertainty per town, and how many references you had. A town without a usable reference gets no result: say so.
2. **Shadow length per building.** For free-standing buildings or building sides whose shadow falls on flat open ground (street, square, yard; not on another building, not on trees; terrain slope under a stated limit from the terrain model): measure the shadow length along the sun azimuth from the eave line of the footprint (the wall foot) to the shadow edge, from the luminance profile. Mind what casts the far edge: on a pitched roof it is the ridge or the eave depending on the sun direction; state the rule you use and compare with `eave_m` and with the total height of `buildings.json`.
3. **Error budget.** Pixel size 0.5 m, the shadow edge blur, the footprint position (shift field), the sun elevation uncertainty, slope. Give the expected error per building, and validate it: leave out half of the reference objects and predict their heights.
4. **Compare.** For Brașov, Sibiu and Cluj at least (more if the sun fit works): per building the shadow height against the scene height, grouped by `height_method` (tagged, floor count, EUBUCCO estimate, default). Median difference and spread per group, with the count. Draw the 30 largest disagreements on the photo with the footprint, the sun line and the measured shadow, and judge by eye whether the shadow measure is sound (one reader, one pass: say so).
5. **Answer plainly:** is EUBUCCO too high, too low or neither in these towns, within what error? Is the default (3 m per level, 8 m when unknown) too low for the buildings that have it? Does the answer agree with report 21? Is the method good enough to (a) replace the owner's walk, (b) shorten it to the buildings where shadow and scene disagree, or (c) neither?

## Output

- `docs/calibration/shadow-heights.csv` (town, fid, osm, method of the scene height, scene eave and total, shadow height, expected error, flags).
- Report `docs/briefs/reports/62-shadow-height-check.md` (write the file) with the numbers, the answer to question 5, the list of buildings worth a visit in Brașov, backlog and log lines, what you did not check.
- Sheets under `/Volumes/geana/NAS-devbox/3d-cities/work/shadow-62/`.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/pipeline/`, any `town.yaml`. Do not propose a height correction as a fact: this is evidence for the owner. Releases to read: `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only; `centroid` is `[x, z]` with z = −north: check the sign with one overlay first). No downloads, no new dependency, no Google or street-level imagery. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload.
