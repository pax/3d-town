# Report 158: Castelul Cantacuzino in the Bucegi scene

## Summary

- `bucegi-sud` shows the castle as a model of its own: main house, two towers, the wings round the court, roofs, openings, chimneys, the fountain and the two terraces. 4,775 triangles.
- The view `cantacuzino` is new. The opening view does not change. The credit "Scanare Castelul Cantacuzino (Sketchfab)" shows in the attribution line.
- Only `bucegi-sud` is rebuilt. `bucegi-nord` does not reach Bușteni (its south edge is y = 443,000; the castle is at y = 435,057).
- **Not changed: `bucegi`** (draft, out of the menu, kept for the friends links). It also covers Bușteni and still shows the OSM blocks. The brief did not name it.
- The scan page opens from the link row under the title ("Castelul Cantacuzino"), as for Castelul Bran. The row did this before. A click on the model does not open a page, for Bran or here. No viewer code changed.
- No download, no push, no upload.

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-158/release/bucegi-sud` (linked in the worktree). The thumbnail is a copy of the old one: the opening picture does not change.

## Model

- Script `experiments/castelul-cantacuzino/build.py <out.npz>`; files `towns/sinaia/overrides/castelul-cantacuzino.npz` and `meshes.yaml`. `bucegi-sud` uses that folder. A test checks that the site is left out in the area of `sinaia`.
- Source: scan of Dok11 (Sketchfab), CC BY 4.0, placed as report 157 states.
- **Read by hand on the scan:** all plan and height values (top view, height map, four elevations; about ±0.5 m). Highest point 29 m above the court.
- **Assumed:** windows behind the banner and on walls that the scan shows badly; wall depth below ground; the wall colours.
- **Scale and height are not verified** against a published measure (report 157).
- Left out: banner, glass tent, umbrellas, tables, gazebos, cars, trees, stairs of the terraces.

## Differences to the release before

The release before was built from `7f7ca54`. To separate the engine changes, a baseline was built from the branch without `meshes.yaml`.

| Comparison | Result |
|---|---|
| Baseline to new | 7 files differ: `buildings.json`, `info.json`, `manifest.json`, `overview.glb`, `overview-terrain.bin`, `tiles/18_9.glb`, `tiles/18_10.glb` |
| Buildings | 4 OSM buildings out (`way/245590656`, `245590657`, `268552904`, `295818894`), 1 landmark in |
| Other records | 1 changes: chapel `way/964668156`, `floor_m` 0.33 to 0.69 (the terrain under the castle) |
| `routes`, `layers`, `places`, `streets` | equal |
| Terrain | 38 nodes of 20 m set, change -10.0 to +5.6 m |
| Old release to baseline (**not from this brief**) | 71 files differ; `way/1454608434` and `way/1454608435` (two 8.9 m blocks near Sinaia) are gone; 15,231 to 15,229 buildings |

An upload of this release also brings the engine changes since `7f7ca54`.

## Size of the first view

| | Before | After |
|---|---|---|
| Manifest, overview, terrain, cover (gzip 6) | 4,837,182 | 4,860,433 bytes (+23 KB) |
| `overview.glb` | 9,138,548 | 9,276,876 bytes |
| `tiles/18_9.glb` | 2,373,208 | 2,863,680 bytes |

The e2e run measures 6.13 MB for the first view (limit 8 MB).

## Checks

| Check | Result |
|---|---|
| Two builds | 493 files equal; only `manifest.json` differs (`built`, commit, zoom of the new view) |
| Mesh script against the committed `.npz` | same arrays |
| `tsc`, Vitest | pass, 292 of 292 |
| e2e `fixture` | all passed |
| e2e `bucegi-sud` | all passed: 297 passed, 3 skipped |
| Terrain under the walls | 6.8 to 12.1 m in scan heights, scan ground about 8 to 11.5; walls go down to 3 |
| pytest (all) | 1294 passed, 31 skipped, 25 min 51 s |

The first e2e run of `fixture` failed one check (no map pin for `bucegi-sud`) because the link to its release was empty during a build. The second run passed.

## Faults and limits

- **The front terrace wall shows about 3 to 5 m, not about 7 m.** A terrain cell of 20 m cannot hold the step under the wall.
- The model roofs are one flat colour. The scan roofs have moss.
- The terraces are bare: no stairs and no balustrade details.
- From the west at a low angle the mountain of the other side of the valley hides the castle. This is the terrain.
- Not checked: a real phone, the frame rate, a click on the model, the live host.

## Pictures (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-158/pics/`)

`model-vs-scan.jpg`, `four-sides-1280.jpg` and `phone-sides-390.jpg` (before and after), `far-1280.jpg` and `phone-far-390.jpg` (view, about 1 km, Bușteni, home), `low-four-sides.jpg`.

## Licences and times

Scan CC BY 4.0; OpenStreetMap ODbL; GEDTM30 CC BY 4.0. Network requests: none.
2026-12-27: model 12:45 to 12:53; three builds of about 5 minutes; checks and pictures to 14:00; e2e `bucegi-sud` took 21 minutes, pytest 26 minutes.
