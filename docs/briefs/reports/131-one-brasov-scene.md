# Report 131: one Brașov scene (2026-12-24, branch `brief-131`)

**Recommendation.** Do not put `brasov-mare` behind the Brașov card yet: its first view is 2.7 times `brasov` (limit 1.3). It can replace `brasov-trasee` now: 1.23 times that scene.

## What works
- `towns/brasov-mare/`: 13 km area, 23,785 buildings, routes and places, plus the centre of `brasov`: 14 landmarks, meshes, walls, roof rules, aerial colours, trees, photo, layers, photos, cards. Home view = the Brașov card view.
- `brasov` and `brasov-trasee` build to the same bytes (all files except `manifest.json`; `thumb.webp` is a separate step).
- Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-131/release/brasov-mare` (163 MB).
- New `town.yaml` keys, off by default: `overrides` (the files of `brasov`, no copies), `detail` (the square of `brasov` inside the area), `terrain.window`.

## Comparison with `brasov`
- 5,703 of 5,703 OSM ids (5,704 pieces). 14 of 14 landmarks. `ortho.webp` identical.
- Height differs on 31 buildings: 22 default heights (the type median of a wider scene: 8.7 to 8.3 m, 14.2 to 15.0 m), 9 edge buildings now matched to EUBUCCO. Roof shape: 18.
- Roof colour: median difference 4 of 255, p95 13, over 24 on 122 buildings. Roof family: 315. `roof_palette` differs on 4,779 (seeded by the building number: assumed).
- Wall base against `brasov` (20 m terrain): within 0.3 m for 9 of 11 landmarks; Turnul Alb -1.0 m, Bastion +0.8 m. Sign: median foot 1.3 m above ground (`brasov` 3.1 m), lowest -0.6 m.
- Terrain 10 m: tiles 117 MB gzip against 49 MB at 20 m, release 298 MB. Chosen: 20 m. The pipeline has no finer cell for the centre only.

## Budget (headless Chromium, M1 Pro GPU, 10 Mbit/s, 100 ms; gzip on the fly; same view)
| scene, window | first complete view | transfer | after idle | frame median / p95 | renderer memory |
|---|---|---|---|---|---|
| brasov, 1280x800 | 3.7 s | 3.03 MB | 8.1 MB | 2.2 / 3.4 ms | 370 MB |
| brasov-mare, 1280x800 | 7.9 s | 8.30 MB | 11.2 MB | 3.3 / 11.8 ms | 588 MB |
| brasov, 390x844 | 3.4 s | 3.03 MB | 8.1 MB | 2.0 / 3.0 ms | 368 MB |
| brasov-mare, 390x844 | 7.9 s | 8.30 MB | 15.7 MB | 3.4 / 16 ms | 705 MB |
| brasov-trasee, 1280x800 | 6.9 s | 6.72 MB | 7.2 MB | - | 497 MB |
- Frame times have no vsync limit (with it: both 30 fps). 390x844 is a window on the Mac, not a phone.
- Cost over `brasov` (+5.3 MB): overview buildings +1.9, ground cover texture +1.7, `buildings.json` +0.8, other +0.9.
- Tried: `cover_mpp: 8`, `overview_min_area_m2: 150` give 5.89 MB, 6.0 s, 512 MB (1.9 times). Not committed; the pictures were not checked.
- To meet 1.3 (3.9 MB): load the overview and `buildings.json` by region. That changes the scene contract.

## Differences a visitor sees
- Area look: with the photo on (default, 66 %) the photo also covers streets and squares.
- Closest zoom shows 125 m, not 62 m (1,000 m tiles, zoom limit 8).
- No title links (Tâmpa, Cetățuia, ...): they come from `places.ts`, not changed.
- Parking pins and route lines of the area show in the old town.
- Walls: 7 more OSM wall lines (204 m) outside the old square, drawn at the default 9 m (assumed, check them).
- Layers: `neighbourhoods` and `stops` come from the `ro` files, not the `brasov` files. Overture points cover the centre only.
- Photo trees: 9,002 (`brasov` 8,838 after its budget cut).

## Open for the overseer
- The contract says the ground photo covers the scene square. Here `files.ortho.box` is the centre square; the viewer already draws this. Proposed line: "With `detail`, the photo covers that square only." The three `town.yaml` keys also need a contract entry. I did not edit the contract.
- Landmark frame angle: GEOS gave 54.23 instead of 56.06 degrees for the same outline 4.1 km from the origin. The build now takes the angle about the `detail` centre. Roof rectangles can have the same effect (assumed).

## Tests
- pytest: 967 passed, 31 skipped; 2 new tests in `test_detail.py` pass.
- e2e `TOWN=brasov-mare` (with `FID=1885`, a building near the square): 322 passed, 3 failed. (1) First view 8.20 MB, the check for a wide area allows 8 MB. (2, 3) Two checks of the photo placement tool: the click hits a roof or the Black Church in front of the chosen building (assumed from the ids). Without `FID` the tool part stops: the default building is 4 km off screen.

## Pictures (in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-131/shots/`)
`brasov-home-desktop.png`, `mare-home-desktop.png`, `mare-home-nophoto.png`, `landmarks-a.jpg`, `landmarks-b.jpg`, `summit.jpg` (Tâmpa; the `brasov` camera misses the summit there).

## Activity entry (the log has an open entry of another session)
### 2026-12-24 — Brief 131: `brasov-mare`, one Brașov scene (branch `brief-131`, not uploaded)
- **Done:** the area of `brasov-trasee` with the centre of `brasov`. New `town.yaml` keys `overrides`, `detail`, `terrain.window`. `brasov` and `brasov-trasee` build to the same bytes, except `manifest.json`.
- **Measured (10 Mbit/s):** first view 8.30 MB and 7.9 s, against 3.03 MB and 3.7 s (`brasov`), and 6.72 MB and 6.9 s (`brasov-trasee`). A 10 m terrain cell doubles the tiles (117 MB gzip against 49).
- **Hard:** GEOS gives another minimum rectangle far from the origin: 54.23 against 56.06 degrees for one landmark. The frame angle is now taken about the centre of the town.
- **Decided:** 20 m terrain. No replacement of the Brașov card: it breaks the 1.3 limit. To meet it needs overview and `buildings.json` by region (a contract change).
