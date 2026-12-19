# Corvin Castle: reviewed heights for the OSM outlines (brief 76)

Date: 2026-12-19. Inputs: `docs/research/corvin-castle-facts.md`, the pinned OSM crop of Hunedoara, nine Commons photos (9 download requests, 1 metadata request, generic client, no Google imagery). The photos are in `/Volumes/geana/NAS-devbox/3d-cities/research/corvin-76/` (not in git). Output: `towns/hunedoara/overrides/heights.json`.

## Method

- A height is above the terrain at the outline. `height_m` is the apex (total), `eave_m` the wall top. For a cone or a pyramid roof the pipeline lowers the rise to 60 degrees at most (`roofs.md` 5.5), so the built apex can be lower than `height_m` (last column).
- Scale from a part with a published height on the same facade plane (`landmarks.md` section 5): the Buzdugan tower (30 m), the gallery (15 m), the gate tower wall top (22 m). Error is about +-15 % (assumed, not measured: no second survey exists).
- Photo A: `RO HD Hunedoara castle panorama 3.jpg` (1920 x 1295 px as read; from the north, from the access bridge). Photo B: `Vajdahunyad - Vár - látkép - panoramio.jpg` (1920 x 1277; same side). Photo C: `Corvin Castle walls rising from the rock (IMG 4249).jpg` (1920 x 2560; from the west). Photo D: `Castelul Corvinilor zona de vest.JPG`; photo E: `Tower Nemboisa - panoramio.jpg`; photo F: `Vajdahunyad ... Buzogány-torony ... panoramio.jpg`.
- No camera heading is in the files. I matched outlines to objects by centroid position (looking south from the bridge, east is on the left) and by the shapes. Matches are inferred.

## Outlines of the castle complex (17 outlines)

Area from the OSM crop, EPSG:3844-like local metres. "Today" is the EUBUCCO estimate; "built" is `height_m` of the new release.

| way | name | tags (no `height`, `roof:shape` or `building:levels` on any) | area m2 | today (m, roof) | new height / eave (m) | label | built apex (m), roof |
|---|---|---|---|---|---|---|---|
| 253868802 | Turnul nou de piatra (new gate tower) | man_made=tower, start_date=1440 | 172 | 10.4, tower | 34 / 22 | eave published, rise photo | 31.4, tower |
| 253875244 | Turnul Buzdugan | man_made=tower | 43 | 10.7, cone | 30 / (none) | published | 30.0, cone (eave 23.6) |
| 253875243 | Sala Cavalerilor (palace wing) | name only | 441 | 12.6, skeleton | 24 / 15 | photo | 21.0, skeleton |
| 253876966 | Aripa Matia | historic | 344 | 11.1, skeleton | 16 / 10.5 | photo | 16.0 |
| 253876970 | (unnamed, east curtain wall) | historic | 136 | 5.9, skeleton | 8 / 8 | photo (match inferred) | 8.0, flat |
| 253898597 | Galeriile Neboisa | historic | 262 | 10.4, skeleton | 15 / 9 | published height, eave photo | 14.4 |
| 253898599 | Turnul Neboisa | man_made=tower | 110 | 8.5, tower | 28 / 20 | photo | 28.0, tower |
| 253875245 | Turnul Tobosarilor | tower | 50 | 10.9, cone | unchanged | no photo of it found | |
| 253875246 | (unnamed tower, 50 m north of the gate) | tower | 50 | 9.2, cone | unchanged | no usable photo | |
| 253889752 | Turnul Capistano | tower | 19 | 8.9, cone | unchanged | not in the photos (the site says "low, two levels": 8.9 m is plausible) | |
| 253889753 | Turnul vechi de piatra | historic | 148 | 9.8, tower | unchanged | not identified in a photo | |
| 253898600 | Turnul Regal (Alb) | tower | 151 | 12.5, cone | unchanged | no photo | |
| 253898601 | Turnul singuratic | tower | 40 | 10.5, cone | unchanged | no photo | |
| 253889754 | Capela | name only | 112 | 8.4, skeleton_cut | unchanged | inside the yard, hidden in the photos | |
| 253876968 | Galeria neogotica | historic | 185 | 10.1, skeleton | unchanged | not identified | |
| 253876969 | Palatul administrativ | name only | 310 | 11.4, skeleton | unchanged | not identified | |
| 253876971 | Aripa Bethlen | historic | 230 | 10.5, skeleton_cut | unchanged | not identified | |

Not part of the castle: way/253889755 (Restaurant Castelu) and the other outlines within 150 m. I did not change them. The bridge outlines of the Zlasti are not buildings in the release.

## Measurements (pixel rows are rows of the downloaded image, 1920 px wide)

1. Buzdugan, photo A: tip row 300, foot row about 1020: 720 px for 30 m = 24 px/m at its plane. Drum diameter at row 600: 147 px = 6.1 m. This agrees with the 6 m round towers of the official tour. So 30 m (published) is consistent with the photo.
2. Gate tower, photo A: apex row 225, roof base row 500, gallery base row 590, bridge sill row 935. Shaft plus gallery: 500 px for the published 22 m = 22.7 px/m; the roof (275 px) is then 12 m. Total 34 m. Check against Buzdugan: the gate apex stands 75 px above the Buzdugan tip, which is 3 m at 24 px/m. This gives 33 m. The two checks agree within 3 %, but both depend on my reading of 22 m as the wall top (see report: the reading is not certain).
3. Nebojsza, photo C: gallery from the arch feet (row 1060) to the ridge (row 790): 270 px for 15 m = 18 px/m. Tower tip row 550: 28 m. Roof base row 700: 20 m. Photo A, far right: gallery ridge 795, arch feet 955: 160 px = 10.7 px/m; tower tip 650: 28.5 m. Two photos, two scales, 28 and 28.5 m.
4. Palace wing, photo A: ridge row 505, eave row 640, foot row 940 at a plane of about 21 px/m: ridge 20.7 m, eave 14 m. Photo C (west side): at 28 px/m the ridge stands 36 m above the valley-side foot and the eave 18 m; the lowest 11 m of that wall is rock-base masonry. Courtyard-side values 21 to 25 m: I took 24 m / 15 m. This one has the widest spread (the foot level is not the same on both sides).
5. Aripa Matia, photo A: hipped roof apex row 575, eave row 700, foot row 940, 23 px/m: 16 m and 10.4 m.
6. East curtain wall, photo A (left edge): crenellation top row 860, foot row about 1050, 22 px/m: 8.4 m.

## Ground

Terrain mesh of the release (GEDTM30, 10 m cells), median within 11 m of the outline centre, metres above the scene origin (239 m a.s.l.):

| place | terrain min / median / max |
|---|---|
| valley west of the palace (z 290) | 9.1 / 12.2 / 17.4 |
| valley east | 8.4 / 10.6 / 12.7 |
| moat north of the gate | 5.8 / 7.5 / 8.5 |
| gate tower | 10.0 / 11.3 / 13.0 |
| Buzdugan | 8.4 / 10.7 / 13.4 |
| palace wing | 13.7 / 18.1 / 19.1 |
| Tobosarilor | 15.6 / 18.5 / 21.4 |
| Regal / old gate tower / gallery / Nebojsza | 22 to 27 (a hill south of the castle) |

Photo C: the rock under the palace rises about 6.5 m above the grass of the valley (180 px at 28 px/m); the terrain says 18.1 against 12.2 m of the valley: 6 m. The two agree. So the terrain is not lower than the rock by more than 3 m at the palace. The moat (6 to 9 m deep, 20 to 35 m wide, official tour) does not show in a 10 m grid: the gate tower stands at 11.3 m beside a moat that reaches 7.5 m. I cannot say that the gate tower foot in the photos (the pier base) differs from the terrain by more than 3 m. No terrain change was made.
