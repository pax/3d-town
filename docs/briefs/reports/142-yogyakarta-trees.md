# Report 142: the trees of Yogyakarta (2026-12-25)

Branch `brief-142`. Nothing is pushed or uploaded. Contract v2.62.

## Summary

- The scene has 52,502 round crowns from the Meta and WRI canopy height map, and the 796 OSM trees. 248 OSM trees take the canopy radius.
- The close views are much greener. The wide view is only a little greener.
- The canopy is thin in this data: 7.7 % of the area has 3 m or more. The real city is probably greener.
- Tiles grow 1.1 % in gzip (at most 3.2 %). The first view is 4.18 MB (before 4.13 MB, limit 4.5 MB).
- The frame time in software GL grows by about a third at the home view. It is not measured on a GPU.
- All checks pass: pytest 1191 passed and 31 skipped; e2e `TOWN=yogyakarta` ALL PASSED.

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-142/release/yogyakarta` (commit `0d4fc8c`, with `thumb.webp`).
Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-142/pics/pair-*.png` (before on the left, after on the right).

## Measured

| Item | Value |
|---|---|
| Pinned window | `canopy_yogyakarta_cb2b8f48.tif`, 1.37 MB, of tile `310013122.tif` (copy in `sources/canopy/`) |
| Canopy of 3 m or more | 7.7 % of the 26 km2; 6.0 % after buildings, roads, squares and water (11.9 % of the free ground) |
| Height in the canopy | median 5 m, 90 % under 10 m, 99 % under 15 m |
| Canopy on building pixels / road pixels | 1.7 % / 8.0 % (before the shift) |
| Crowns found / cut by the 40-per-hectare cap / kept | 57,411 / 4,909 / 52,502 (all fit the tile budget) |
| Crowns in a 500 m tile | 129 minimum, 492 median, 895 maximum |
| Crown radius | 10 % 2.2 m, median 3.2 m, 90 % 5.2 m |
| Tiles, gzip | 52.75 MB to 53.30 MB (raw 200.8 to 202.2 MB) |
| Overview cover | 247 kB to 294 kB |
| Release on disk | 242,364 kB to 243,828 kB |
| Orbit frame time, home view, SwiftShader, two runs | median 420 and 326 ms before, 583 and 433 ms after; p95 544 and 546 before, 668 and 643 after |
| Scene triangles at the settled home view | 718k to 809k; draw calls 49-50 to 52 |

### The shift

The raw canopy lies about 4 m south of the OSM map. The share of canopy at the OSM trees is 15.6 % without a shift and 24.6 % with 5 m.
The building outlines give the same direction (least canopy on buildings at 3 m south, 1 m west). The north, middle and south parts agree on the north-south value within 4 m, mostly within 1 m.
`town.yaml` moves the canopy 4 m north (`shift_m: [0, 4]`).

## The rule (`pipeline/pipeline/canopy.py`)

1. Candidates are canopy pixels of 3 m or more, off buildings, roads, squares and water.
2. Local maxima come first, by height. Then a fixed hash of the pixel fills the gaps. The hash stops rows of trees in flat stands.
3. The spacing is 0.6 of the height (4 to 9 m). In a dense stand it is larger, so that a hectare takes few large crowns.
4. The radius comes from the canopy area nearest to the centre (1.5 to 8 m). A crown reaches at most 2.5 m over a building.
5. The height is the canopy height plus 1 m (4 to 16 m), not 2.7 radii as for the Romanian towns.
6. An OSM tree takes the canopy radius. No other centre lies within 1.5 radii of it.

## Look (verdict)

- Palace, UGM, Kotabaru, river bank: good. Groves and avenues stand where the map had bare ground.
- Alun-Alun Utara: the two banyans are now clearly wider. They are still modest against a real banyan.
- Alun-Alun Kidul: the two banyans are wide, but small crowns round them make one grove.
- Dense stands (a courtyard in Kotabaru) look like equal hexagonal balls. The crown shape and the single colour are the limit.
- Wide view: the tint shows, but it is faint. The terrain grid lines hide much of it.
- In tiles that are not loaded, the tint is a soft green patch.

## Checks

- Unit tests: `tests/test_canopy.py` (one crown, two that touch, a building and low canopy, a dense stand, an OSM tree, determinism).
- Two builds give the same bytes, except `manifest.built`.
- Yogyakarta without the `trees` key gives the same bytes as the brief 139 release, except `manifest.built` and `manifest.code`.

## Assumed, not checked

- The licence (CC BY 4.0) comes from report 139 and the brief. The dataset page was not read. The source URL `registry.opendata.aws/dataforgood-fb-forests` was not opened.
- The download URL in the window entry is the known path of the dataset. It was not fetched.
- The date of the satellite pictures for this place is unknown.
- No crown was compared with a picture of the real place. Only OSM was used.
- The frame time on a real GPU or a phone.
- The viewer has no switch to hide these crowns. The viewer code did not change.
