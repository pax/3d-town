# Brief 124: landmark models, Galați, Brăila, Sfântu Gheorghe, Miercurea Ciuc

Owner, 2026-12-24: "do the next landmarks, yes". **Base:** `main`. **Branch:** `brief-124`.
**Files:** `towns/<id>/overrides/landmarks.yaml`, `docs/specs/landmarks-ten-places.md` (a new section at the end), a new test file `pipeline/tests/test_landmarks_124.py` with its own outline file. Another agent does the other towns at the same time: do not edit the shared tests, and keep `pipeline/pipeline/landmarks.py` as it is unless a piece is really missing in `composed`; then add it as a separate small commit and say so.
Read: brief and report 118, `docs/specs/landmarks-ten-places.md` (the `composed` model: a list of pieces in YAML).

## Buildings, in this order
1. Galați: Palatul Navigației `way/42505464`; Biserica Precista `way/685047508`.
2. Brăila: Biserica Greacă `way/586672572`; Biserica Sf. Arhangheli `way/494572983`; Teatrul Maria Filotti `way/586666594`.
3. Sfântu Gheorghe: Vártemplom `way/143059483`; Muzeul Național Secuiesc `way/143232918`.
4. Miercurea Ciuc: castelul Mikó `relation/4438693`; biserica Millennium `way/224539481`; Sf. Augustin `way/217349329`.

If the evidence for a building is poor (no photo from two sides), leave it out and say so. Do not invent a facade. Fewer good models are better than many weak ones.

## Evidence
Free photos from Wikimedia Commons (at most 80 requests and 40 MB together; note author and licence of each photo that you use), OSM outline and tags, published heights. Plan from OSM. Give each height its source and its quality.

## Rules
600 to 2,500 triangles for each model. Recognisable from the usual view (from above, 45 degrees): roof shape, towers, domes and colours first, windows second. The old block and its parts go away; nothing stands twice; no other building changes its height. A new landmark can move the aerial shift by 0.25 m, so some roofs change colour (report 118): count them, do not fix it here.

## Checks
All landmark tests and the new ones; the full pytest in parts; two builds of one town with the same bytes; e2e for each town; first view at most 3 MB. For each building a sheet: photos above, model below, and viewer pictures from two sides and from above. Look at each one, correct what is wrong, then report.

## Deliver
Releases, built from a clean commit, in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-124/release/<id>`, pictures in `work/brief-124/pics/`, report `docs/briefs/reports/124-landmarks.md`: a table with evidence, triangles, an honest verdict and the known faults.

## Limits

No push, no upload, no change in the main checkout. No Google imagery, no `geoportal.ancpi.ro`, no trail platform. Never put a name, an email address or the project name in a request; use a generic client name. No photo in git: pictures in `tmp/` and downloaded photos serve for measurement only. Do not edit the backlog, the activity log or the contract: propose the lines in the report. Stage only your own paths. Several agents run at the same time: at most one town build and one browser at a time.
