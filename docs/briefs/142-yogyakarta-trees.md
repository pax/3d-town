# Brief 142: the trees of Yogyakarta

Owner, 2026-12-25: "download Meta/WRI Yogyakarta data". **Branch:** `brief-142` from local `main`.

## Input
`/Volumes/geana/NAS-devbox/3d-cities/work/canopy-yogya/310013122.tif` (205,870,656 bytes; Meta and WRI, High Resolution Canopy Height, CC BY 4.0, about 1 m, Web Mercator). It is complete. No other download.

## Known
- The scene (`towns/yogyakarta/town.yaml`, 3.5 × 7.5 km, EPSG:32749, 500 m tiles) has 92,760 buildings and about 800 OSM trees. The city is much greener.
- The wooded areas of an area scene are drawn as cones (firs). That is wrong for Java. So the canopy becomes **single round crowns** with a radius, as the orthophoto trees of the Romanian towns (`aerial_green.apply`, the layer `aerial_trees`, budget by tile in `tiles.py`).
- First view 4.13 MB before the names (check limit 4.5 MB for more than 50,000 buildings), whole scene 236 MB on disk.

## Task
1. **Measure:** read only the window of the scene; pin that window in `sources/` with its checksum (as the Open Buildings tile, `pipeline/pipeline/open_buildings.py`), and the tile's name, size and checksum in the source entry. Share of canopy ≥ 3 m, before and after the building outlines and the roads are cut out. Compare with the OSM trees: is there a shift? Look at crops at the palace, Kotabaru, UGM and a river bank.
2. **Rule:** crowns from local maxima of the smoothed canopy, height ≥ 3 m, minimum spacing by crown size, radius from the area round the maximum (limit 1.5 to 8 m), no crown centre on a building, a road or water. Dense canopy (UGM, the river banks) fills with crowns that touch, not with one point for each pixel. Drop a crown within 3 m of an OSM tree. Deterministic.
3. **`town.yaml`:** `trees: {source: canopy_height, tile: ...}`; contract next free version v2.62; credits line and licence in the manifest and the info page. The label of the source must say that the trees are estimated from satellite pictures.
4. **Budget:** first view at most 4.5 MB; a tile at most 10 % larger than now; at most 40 trees in 100 m × 100 m. The overview must look greener than today without single trees, if that is possible with the existing `overview_cover` (tint the canopy share); no viewer change unless a few lines suffice.
5. The two banyans of Alun-Alun Kidul and of Alun-Alun Utara should have wide crowns: use the canopy radius for an OSM tree when the canopy shows one there.

## Checks
Unit tests (a synthetic canopy: one crown, two that touch, one on a building, a dense stand). A town without the key keeps its bytes. Two builds are the same. `TOWN=yogyakarta pnpm e2e` with your own `PORT`. Pictures before and after from the same camera: home, wide, the palace, UGM, Kotabaru, a river bank, phone width. Look at each one. Frame time at the home view before and after.

## Limits
No push, no upload, no other download, no change in the main checkout. Stage only your own paths; no `git stash`. Do not edit the backlog or the activity log: propose lines.

## Deliver
`docs/briefs/reports/142-yogyakarta-trees.md` (summary first, numbers, what is assumed), release from a clean commit in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-142/release/yogyakarta` with `thumb.webp`.
