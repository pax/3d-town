# Report P01: historical photos, pipeline

Branch `photos-p01` (from `main`, merged with `main` after the scope change). Contract v2.34 needed no change.

## What was built

- `pipeline/pipeline/photos.py`: `photos-pin`, `photos`, the core `build_photos`, the demo positions. `build` calls `photos.run` after the release is written, so both ways share one function.
- Pins: `sources/photos/inventory.<stamp>.json` and `places.<stamp>.json`. A pin never changes, so a new catalogue gets a new stamp; the newest pair is read. An unchanged catalogue pins nothing.
- `towns/brasov/town.yaml`: `photos:` with the owner `approval` and `demo_positions: true`.
- `towns/brasov/overrides/photo-places.yaml`: first draft, all `status: proposed`.
- `scripts/deploy.sh`: gate for `photos.json` without `approval` (test `test_deploy_refuses_photos_without_approval`).
- `fixture-tiled`: synthetic `photos.json` and its manifest entries only.
- `pipeline/tests/test_photos.py`: 27 tests.

## Measured: Brașov (copy of the current release, on /Volumes/geana)

| | without demo | with demo (on in town.yaml) |
|---|---|---|
| photos | 113 | 113 |
| camera / subject / both (real) | 0 / 36 / 0 | 0 / 36 / 0 |
| street only / unplaced (real) | 25 / 52 | 25 / 52 |
| `counts.demo` | absent | 113 |
| photos with a camera / a subject in the file | 0 / 36 | 113 / 113 |
| places with photos / with a position | 51 / 29 | 51 / 34 (5 lost places get a demo point) |
| `photos.json` raw / gzip | 31,654 B / 7,495 B | 48,711 B / 10,650 B |
| run time of `photos` | 5.6 s | 5.8 s (13.1 s while the test suite ran) |

- The other files of the release are byte-identical (sha256 of every file compared before and after); only `manifest.json` changed and `photos.json` was added. A second run changes no byte.
- The 5 lost places that got a demo point: E-BASTION-CASTELULUI-44, E-CABANA-TAMPA, E-FUNICULAR-TAMPA, E-MONUMENTUL-MILENIULUI, E-SCHUTZENHAUS.
- Places: 29 of 51 placed without demo, 22 without a position (the draft `photo-places.yaml` and the catalogue together give 14 buildings, 1 point and the streets that have an OSM line).
- All 113 demo cameras: 0 inside a building outline (OSM polygons with `building`, tested with `contains`), 0 outside the box, distance to the subject 25.3 to 79.8 m. One bearing differs from the line to the subject by 8.03 degrees (jitter limit 8.00 plus rounding).

### Five photos checked against the outlines (computed with shapely on the pinned OSM crop; I did not look at a picture)

| photo | subject | camera (xz) | distance | bearing | check |
|---|---|---|---|---|---|
| 1_PGE_0001_an1918 | demo: fid 271, Casa Mureșenilor, way/270789264 (real subject unknown; the real entity has no position) | -16.8, -98.8 | 73 m | 203.4 | subject point is inside that outline; camera on Piața Sfatului (0.0 m from the line), 9.3 m from the nearest outline |
| 1_PGE_0002_an1914 | demo: fid 5575, Biserica Adormirea Maicii Domnului, way/314375354 | 103.7, -140.0 | 64 m | 253.7 | in the outline; camera on Piața George Enescu, 5.6 m from the nearest outline |
| 1_SBC_0002_an1967 | real (local): E-BALCESCU-58-60, fid 546, way/271442299 | 530.3, -104.5 | 28 m | 101.3 | in the outline; camera on Str. Nicolae Bălcescu, 6.8 m from the nearest outline |
| 1_SBC_0003_an1967 | real (local): E-LICEUL-UNIREA, fid 5548, way/287509453 | 634.2, -178.7 | 75 m | 294.1 | in the outline; camera on Str. Dobrogeanu Gherea, 8.4 m from the nearest outline |
| 1_SBT_0006_cca.1900 | demo point of the lost E-SCHUTZENHAUS (no `fid`) | 354.2, -253.7 | 67 m | 301.1 | the point is on no outline (tested); camera on Str. Mihail Sadoveanu, 4.1 m from the nearest outline |

Bearings are the line to the subject plus a fixed jitter of -8 to +8 degrees.

## Decisions and assumptions

- **Streets and outlines for the demo** come from the pinned OSM, not from the release (the release has centroids only). `demo_from_release` reads the same OSM crop as the build (same bounding box, so the crop in `work/brasov/` is reused; `osmium extract` runs only when it is missing). Named streets: `highway` in residential, pedestrian, living_street, tertiary, secondary, primary, unclassified, tertiary_link, trunk. Camera candidates: a point every 12 m along them, not within 1.5 m of an outline, inside the box. Named buildings for a demo subject: the 153 named non-context buildings of `buildings.json`; 71 are inside 700 m of the centre and those are used.
- **Demo subject for a street photo**: one of the 5 named buildings nearest to the street point of the place, chosen by hash. A photo with no link: any of the 71. A real camera without a subject: one of the 5 named buildings nearest to the camera (the 25 to 80 m rule is not applied to this case; the contract does not say).
- **Bearing of a demo or real-camera-without-bearing**: line to the subject plus jitter, `bearing_from: "demo"`. A real camera without bearing but with a real subject keeps `bearing_from: "subject"` (a real value derived by rule).
- Demo hash: sha256 of `<photo id>|<purpose>`; the candidate lists depend on the release only. Test: a new photo moves no other photo.
- Real counts count real values only; `counts.demo` counts photos with at least one invented value (a subject through a demo place counts).
- A lost place with no position gets a street point (`approx: true`, `position: "demo"`); its photos then take it as subject through the place rule.
- `alt` of a place is a string: alt names joined by "; " (the contract gives no type).
- A photo `date` is written only when `from` is not null; `text` is the raw date.
- A photo `places` list is its entity and street ids from the catalogue, not `streetIdsEffective`; `counts.street` uses the same list.
- A place whose catalogue state is demolished but with no `gone` year is lost only when `photo-places.yaml` says `lost: true` (done for E-FUNICULAR-TAMPA and E-MONUMENTUL-MILENIULUI).
- An OSM reference of a lost place is ignored for its position (the building that stands there is another one); the log says so.
- The building point of a place is the centroid in `buildings.json`; `y` = ground at the centroid plus `height_m`. Ground comes from the pinned GEDTM30 through `tracks.load_terrain_of` (no sea lowering; irrelevant for Brașov).
- `fov` has no source column, so no code writes it. The fixture sets it by hand on photo `P12_FOV`.
- Top-level `title`, `credit`, `licence` of `photos.json` are my texts ("Licență nestabilită; textele se publică numai cu aprobare"). The catalogue names no licence. Change them when the catalogue team states one.
- `approval` is written as the brief gives it (owner, 2026-12-21, public use). The gate and its failing test stay.

## Not done or different from the brief

- **Fixture: no group.** The committed `fixture-tiled` has no building with a `parent`; adding one would change `buildings.json` and the tiles, which the brief forbids. The group rule is covered by a unit test on a synthetic `buildings.json`.
- **The committed fixture is stale against the current engine.** A fresh `build_tiled_fixture` gives different roof shapes (`gabled_fallback`, other eaves) in this environment, so I did not regenerate it. `write_fixture_photos` adds `photos.json` and the manifest entries to the committed copy; `build_tiled_fixture` calls it. The test `test_the_committed_fixture_matches_the_code` checks the bytes. Someone should find out why the engine output moved (not part of P01).
- **Fixture with demo on**: every fixture photo gets its missing values, so the unplaced branch is visible only in the real counts, not in the records.
- Not run: a full `build` of Brașov (the hook is tested by source inspection and by `run` on a fake release). `build` and `photos` share `photos.run`.
- Full pytest suite (once, before the last one-line fix): 712 passed, 31 skipped, 1 failed in 22 min. The failure was `test_release.py::test_brasov_build_is_valid_and_stable`: my manifest source entry had no `licence_url`. Fixed (the entry says licence "none stated", as v2.25 asks); that test and `test_photos.py` then pass together (28 passed). The full suite was not run a second time.
- `test_brasov_build_is_valid_and_stable` builds Brașov through `build_town`, so the `build` hook ran there (500 m scene: many local points fall outside that box and are logged, no crash).
- Places left out of `photo-places.yaml` for weak evidence: E-HOTEL-CONTINENTAL, E-HOTEL-COROANA, E-CINEMA-ASTRA, E-BURZENLANDER-HOF, E-BOTH-MULLER, E-SALON-HILD, E-CASTELUL-DE-APA, E-APEDUCT-TAMPA, E-TELECABINA-TAMPA (two OSM stations, name and place disagree), S-GHEORGHIU-DEJ (no name), S-SUISUL-CASTELULUI (my name match gave Str. Castelului), S-FANARILOR, S-PICTOR-ANDREESCU, S-CARAMIDARIEI, S-CAPRIOAREI (no OSM line with this name in the crop). Conflicts left out on purpose: E-CASA-JEKELIUS, E-CAZARMA-ARTILERIE. Weak but included: E-LUNGA-56 (address match only), E-MODAROM, E-LICEUL-UNIREA, E-HANUL-ROSU, E-OLIMPIA (the entity also covers the rink).
- Pins write to the shared `sources/` on /Volumes/geana (stamp 20261221T163819Z) and to `pipeline/sources.lock.json` in this branch.

## After the review (overseer, 2026-12-21)

- An entity without a position now gets one demo position in its place record, and all its photos share it. Before, the four photos of the Burzenländer Hof stood on different buildings. The `places placed` number with demo is now 45 of 51; the real counts are unchanged.
- The `licence` text of `photos.json` is "Licență nestabilită".
