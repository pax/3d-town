# Report 76 — Corvin Castle heights

Branch `brief-76`. Files: `towns/hunedoara/overrides/heights.json` (7 outlines), `docs/research/corvin-castle-heights.md` (sheet with all 17 outlines, pixel measures, ground table). No pipeline code changed.

## Outline table (changed outlines)

| way | name | old height / eave, roof | new height / eave | label | built (apex, roof) |
|---|---|---|---|---|---|
| 253868802 | Turnul nou de piatra | 10.4 / 5.2, tower | 34 / 22 | eave published, rise photo | 31.4 / 22, tower |
| 253875244 | Turnul Buzdugan | 10.7 / 5.35, cone | 30 / (cone rule) | published | 30.0 / 23.6, cone |
| 253875243 | Sala Cavalerilor | 12.6 / 6.6 | 24 / 15 | photo | 21.0 / 15.0 |
| 253876966 | Aripa Matia | 11.1 / 5.55 | 16 / 10.5 | photo | 16.0 / 10.5 |
| 253876970 | east curtain wall (unnamed) | 5.9 / 2.95 | 8 / 8 | photo, match inferred | 8.0 flat |
| 253898597 | Galeriile Neboisa | 10.4 / 5.2 | 15 / 9 | published height, eave photo | 14.4 / 9.0 |
| 253898599 | Turnul Neboisa | 8.5 / 4.25, tower | 28 / 20 | photo | 28.0 / 20.0 |

Ten outlines keep the EUBUCCO value (Tobosarilor, the unnamed north tower, Capistano, Turnul vechi, Regal (Alb), singuratic, Capela, Galeria neogotica, Palatul administrativ, Aripa Bethlen): no photo showed them with a safe match to an outline. The unchanged list is in the sheet.

## Choices (the owner was away)

- The official "22 m now" for the gate tower is not clear: wall top or apex. In the photo the apex stands about 3 m above the Buzdugan tip (30 m), so 22 m cannot be the apex. I read it as the wall top (eave 22) and added 12 m of roof from the photo. If the owner reads it as the apex, set `height_m` 22 and drop `eave_m`: one line, reversible.
- Cone rule: the roof is 60 degrees at most. The real Buzdugan roof is steeper (about 75 degrees by photo). I kept the published apex 30 m, so the model eave is 23.6 m, 5 m above the real wall top (about 18 m). The tower reads as a long drum with a squat cone. Not changed (`roofs.py` is out of the brief).
- The gate tower built apex is 31.4 m, not 34: the 60 degree rule lowers the roof ("lowered").

## Terrain check

No difference over 3 m proven. At the palace the terrain is 18.1 m against 12.2 m in the valley (6 m); photo IMG 4249 shows about 6.5 m of rock: they agree. The 6 to 9 m moat does not show in the 10 m grid (moat 7.5 m, gate tower 11.3 m). Terrain not changed. Tables in the sheet.

## Pictures (on the data disk, not in git)

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-76/shots/`: `before-` and `after-` for `b30` (the "Castelul Corvinilor" view), `b210`, `b300`, `close180` (from the north, like panorama 3), `close0` (from the south). Commons photos: `/Volumes/geana/NAS-devbox/3d-cities/research/corvin-76/` (`panorama3.jpg` for the north view). The builds: `.../work/brief-76/hunedoara` and `hunedoara-b`.

What I saw:
- Reads: the castle now has a skyline. Buzdugan, the gate tower and the Nebojsza stand above the wall mass; the palace wing is a tall block. `close180` has the same layout as photo A (Buzdugan left, gate tower centre, palace right). The Nebojsza with its gallery block reads as in photo C.
- Does not read: the gate tower roof is low and hip-like against the tall photo spire (60 degree cap); the Buzdugan cone is squat on a long drum; the 18 m wide gate tower outline gives a wide box, not the narrower real shaft; all castle roofs are grey (aerial colour), not red. The 30 m terrain still hides the rock and the moat. The curtain wall is flat, with no crenellation.

## Record compare

`buildings.json` against the release in the main checkout: 2389 records each, same keys. Seven records differ (the seven above); each differs in `height_m`, `eave_m`, `height_method` (`override`), `height_source` and the roof fields that follow; two also change `roof_shape` (way/253876970 to flat) or the roof colour sample. Every other record is identical. Two builds of the same inputs are identical byte for byte (`diff -rq`); only `manifest.json` `built` differs (timestamp, as before). `sources.lock.json` unchanged.

## Measured versus assumed

- Measured: pixel rows and scales in nine photos (sheet); terrain values from the release mesh; record compare; the two builds.
- Assumed: the +-15 % error; the match of outlines to objects (by centroid and shape, no camera heading); the reading of 22 m; the 24 m / 15 m palace values (spread 21 to 25 m by side); the east wall match (way/253876970).
- I looked at 6 of 9 photos in full (the others were downloaded only). Requests: 1 API plus 9 downloads (10 of 30). No Google imagery.
