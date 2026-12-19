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

## Roofs, brief 78

Date: 2026-12-19. Keys: `roof_shape`, `roof_pitch_max_deg`, `roof_colour` in `towns/hunedoara/overrides/heights.json` (`docs/specs/roofs.md` section 11). Labels: **published**, **photo**, **assumed**. Photo A is `panorama3.jpg` (1920 x 1295 px).

**Tile colour (photo).** One value for the castle tiles: `#cd8864` (205, 136, 100). It is the median of the orange tile pixels (r > g > b, saturation above 0.35, r above 120) in four sunlit red roofs of photo A: gate tower roof x770-940 y260-480, palace roof x1000-1250 y520-620, turret roofs x1020-1300 y590-720, hip roof x500-680 y590-690 (41,171 pixels). The lit half of those pixels alone gives (241, 175, 134): the sun glare clips the red channel at 253, so the lit half would paint a pale pink. The whole-tile median keeps the lit and the shaded slopes of a roof together, as the viewer lights the scene again. The family of the nearest palette tone is `brown` (Lab distance), not `red`: the value is a light orange.

**Weathered spire (photo).** Buzdugan has a clearly different roof in photo A: ochre, aged tiles. Median of the orange pixels in x300-410 y400-580: `#d29f6a` (210, 159, 106). Only this tower gets it.

| way | name | outline | shape | eave / apex (m) | colour | label |
|---|---|---|---|---|---|---|
| 253868802 | Turnul nou (gate tower) | 9 vertices, 172 m2, notch at vertex 9.0/5.7 | pyramid wanted; built as tower roof (no single apex tiles the outline), cap 70 deg | 22 / 34 | `#cd8864` | eave published, apex photo, colour photo |
| 253875244 | Turnul Buzdugan | round, 43 m2 | cone, cap 78 deg (pitch 72.8) | 18 / 30 | `#d29f6a` | eave photo (drum foot row 1020, cone base row 600, 24 px/m), apex published, colour photo |
| 253875243 | Sala Cavalerilor | skeleton | unchanged | 15 / 24 (21 built) | `#cd8864` | colour photo |
| 253876966 | Aripa Matia | skeleton | hip (label only) | 10.5 / 16 | `#cd8864` | photo |
| 253898597 | Galeriile Neboisa | skeleton | unchanged | 9 / 15 (14.4 built) | `#cd8864` | colour photo |
| 253898599 | Turnul Neboisa | square | pyramid, cap 70 (pitch 53.4) | 20 / 28 | `#cd8864` | photo; the far tower looks darker in photo A from distance (assumed: same tile) |
| 253875245, 253875246, 253889752, 253898600, 253898601 | five round towers | round | cone | EUBUCCO height, unchanged | `#cd8864` | shape and colour by analogy with Buzdugan (assumed) |
| 253876968, 253876969, 253876971, 253889753, 253889754 | Galeria neogotica, Palatul administrativ, Aripa Bethlen, Turnul vechi, Capela | skeleton or tower | unchanged | unchanged | `#cd8864` | by analogy with the castle roofs (assumed); the aerial stage had read grey on most of them |
| 253876970 | east curtain wall | flat | unchanged | 8 / 8 | none | flat wall top |

**Why the gate tower is not a pyramid.** The apex of `cone` and `pyramid` is one point, with one triangle per edge. The gate outline has a concave vertex that no single point sees together with the others (triangle areas sum to 177.5 m2, outline 172.0 m2). The rule table then builds the tower roof and the cap of 70 degrees lifts its 60 degree limit, so the rise is the 12 m of the photo (apex 34 m, pitch 65.6). It reads as a steep hip with a short ridge, not as the spire of photo A. A real pyramid needs a hand-made outline or a landmark model (not done).

**Limits.** The tile colour is one measurement from one photo with glare. The unidentified roofs by analogy are an assumption: if a roof of the castle is lead or sheet metal, it is now wrong. Colour overrides carry `roof_source.method: override`; the viewer card still says "after the neighbour roofs, from the orthophoto" for it (viewer follow-up, see contract v2.28).
