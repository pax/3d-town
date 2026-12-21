# Report 94 — Mamaia as its own scene

The owner stopped the Sonnet agent before its report. The overseer wrote this report from the agent's builds, logs and pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-94/`. Numbers marked "agent" come from its `town.yaml` comments and were not measured again.

## Extent

- Buildings of the strip (agent, from the pinned OSM extract): x 788,000 to 791,500 m, y 308,000 to 316,000 m in EPSG:3844. With a margin of 300 m the box is 4.1 × 8.6 km.
- Scene: centre lon 28.62696, lat 44.24929; `size_m: 9000`, `tile_m: 1000` (81 tiles). About 90 % of the square is water or empty (agent). The square also holds Mamaia-Sat, Palazu Mare and the north edge of Constanța: 7,930 buildings.

## Shapes

| | A: town scene | B: area scene (chosen) |
|---|---|---|
| build | 90.7 s | 61.3 s and 67.0 s |
| overview, gzip | 3,419,319 bytes | 1,661,887 bytes |
| first view (budget 3 MB) | 4.09 MB: fails | 2.29 MB |
| e2e | 1 failure (first view) | 0 failures |

- B: largest tile 707,605 bytes gzip; release 50 MB raw; 0 solver crashes, 1 solver error, 65 roofs on the last fallback.
- Two builds of B (B1, B2) differ only in `manifest.json` (the `built` time). C1 is B with the proposed home view: only `manifest.json` differs (`built`, `home_camera`); its e2e run was cut off by the stop, with no failure up to that point.
- Terrain: GEDTM30 refuses the window (NoData over the sea: 43,913 of 137,218 cells, agent). The scene uses `glo30` with `cell_m: 20`.
- An area scene collects trails: 145 lines, 22.1 km: 144 bike lines (20.05 km) and 1 lift, the gondola (2.01 km).
- Layers: `overture-places` has no GISint file for this box and is left out.
- Aerial: not fetched (the brief's limit). Roofs use the palette; the scene has 152 trees (agent), all from OSM.

## Heights

- Methods: EUBUCCO estimate 6,361; OSM levels 1,004; default 320; EUBUCCO by area 230; OSM height 15.
- 95 buildings have "hotel" in the name: 74 from EUBUCCO, 21 from OSM levels. Median 12.2 m; only 4 above 25 m; the tallest is Hotel Riviera, 42 m from 14 levels. EUBUCCO gives nothing above about 30 m, so a tower hotel without `building:levels` reads at 10 to 15 m (Hotel Delfin 13.4 m, Hotel Pescăruș 12.2 m, Grand Hotel Rex 13.7 m). This is the main fault of the scene.

## Seen in the pictures (`shots/B`)

- Home view (bearing 270, from the sea): the strip between sea and lake reads at once; Lake Siutghiol and its island are water.
- Middle of the strip: buildings, roads and green read well. The beach is a wide khaki band (no sand tone exists). Hotels look low.
- The cycle route on the boulevard is a loud yellow and purple line through the whole scene. Place labels include car parks ("Parcare 1 Hotel Astoria").
- Not looked at by the overseer: the beach, lake, gondola and phone pictures.

## Recommendation

Shape B. Before a public release: reviewed or tagged levels for the tower hotels; quieter cycle lines and no car-park labels for a scene that is not a mountain; the aerial image (trees, roof colours) needs the owner's yes for the fetch; a sand tone.
