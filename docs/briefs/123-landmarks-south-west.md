# Brief 123: landmark models, Onești, Băile Herculane, Craiova, Rădăuți

Owner, 2026-12-24: "do the next landmarks, yes". **Base:** `main`. **Branch:** `brief-123`.
**Files:** `towns/<id>/overrides/landmarks.yaml`, `docs/specs/landmarks-ten-places.md` (a new section at the end), a new test file `pipeline/tests/test_landmarks_123.py` with its own outline file. Another agent does the other towns at the same time: do not edit the shared tests, and keep `pipeline/pipeline/landmarks.py` as it is unless a piece is really missing in `composed`; then add it as a separate small commit and say so.
Read: brief and report 118, `docs/specs/landmarks-ten-places.md` (the `composed` model: a list of pieces in YAML).

## Buildings, in this order
1. Onești: Catedrala Ortodoxă `way/1145644476`. Today a 48 m flat prism. White walls, dark ribbed barrel roof over the nave, a tall main drum with a dome, four corner towers with small domes, a round apse with a half dome on each side arm, the entrance gable with a mosaic window, the red stair.
2. Herculane: Băile Imperiale `way/271718930`; then Pavilionul 4 `relation/3626417`.
3. Craiova: Palatul Constantin Mihail `way/292832237`; Biserica Madona Dudu `way/843620632`; Teatrul Marin Sorescu `way/151414404`.
4. Rădăuți: Mânăstirea Bogdana `way/328014654`; Biserica Pogorârea `way/328023037`; Templul evreiesc `way/328034869`.

If the evidence for a building is poor (no photo from two sides), leave it out and say so. Do not invent a facade. Fewer good models are better than many weak ones.

## Evidence
Onești: four photos of the owner in `/Users/pax/xdev/l/3d-town/tmp/images/onesti/catedrala/` (read only; three sides; one shows the older copper colour, the newer ones show dark roofs: use the dark roofs). Free photos from Wikimedia Commons (at most 80 requests and 40 MB together; note author and licence of each photo that you use), OSM outline and tags, published heights. Plan from OSM. Give each height its source and its quality.

## Rules
600 to 2,500 triangles for each model. Recognisable from the usual view (from above, 45 degrees): roof shape, towers, domes and colours first, windows second. The old block and its parts go away; nothing stands twice; no other building changes its height. A new landmark can move the aerial shift by 0.25 m, so some roofs change colour (report 118): count them, do not fix it here.

## Checks
All landmark tests and the new ones; the full pytest in parts; two builds of one town with the same bytes; e2e for each town; first view at most 3 MB. For each building a sheet: photos above, model below, and viewer pictures from two sides and from above. Look at each one, correct what is wrong, then report.

## Deliver
Releases, built from a clean commit, in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-123/release/<id>`, pictures in `work/brief-123/pics/`, report `docs/briefs/reports/123-landmarks.md`: a table with evidence, triangles, an honest verdict and the known faults.

## Limits

No push, no upload, no change in the main checkout. No Google imagery, no `geoportal.ancpi.ro`, no trail platform. Never put a name, an email address or the project name in a request; use a generic client name. No photo in git: pictures in `tmp/` and downloaded photos serve for measurement only. Do not edit the backlog, the activity log or the contract: propose the lines in the report. Stage only your own paths. Several agents run at the same time: at most one town build and one browser at a time.
