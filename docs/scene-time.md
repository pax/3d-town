# How long a new scene takes

Owner, 2026-12-25: "we might need a way to estimate time for a scene, based on area, available data, level of details".

## Measured (agent time from the reports and commits, Mac with other work on it)

| Scene | Size | Buildings | Height-ready (1 km) | Models | Time |
|---|---|---|---|---|---|
| Saschiz | 1.5 km | 706 | 92 % | 1 mesh, photos only | 10 min |
| Prejmer | 1.5 km | 1,978 | 99 % | 1 mesh, from a scan | 25 min |
| Biertan | 1.5 km | 842 | 96 % | 1 mesh, from our own model | 36 min |
| Piatra-Neamț | 2 km | 2,836 | 97 % | 2 | about 35 min |
| Arad | 2.5 km | 3,877 | 91 % | 2, and fortress walls | about 55 min |
| Buzău | 2 km | 5,909 | 90 % | 2 | 74 min (all steps) |

The first five times leave out the shared end: tests, two builds for the byte check, browser checks and the report took 75 min for the three villages and about 60 min for the two towns. One build takes 2.5 to 6 min for a town and 5 min for Yogyakarta (26 km², 92,752 buildings).

## Rule of thumb

Machine and agent time for one scene. Add 20 to 30 min for tests and the report when it is built alone.

| Level | 1.5 km | 2 to 2.5 km |
|---|---|---|
| Bare (blocks, roofs, streets, terrain) | 5 to 10 min | 10 to 15 min |
| With photo colours, trees, views | 10 to 20 min | 20 to 30 min |
| With one or two models | 25 to 45 min | 35 to 75 min |

The first two rows are estimates: no scene of 2026-12-25 was timed at these levels. The third row covers the table above, without Saschiz (10 min).

**Add time for:** less than 90 % height-ready, or more than 10 % of the buildings missing in OSM (false outlines need a review: Arad 20 min); a slope or a castle on a hill; no photos of two sides (then no model); a source that is new for the project (Yogyakarta: several hours over two days).
**Faster with:** a scan or an earlier model of the landmark.

**The owner's time** is separate: pictures of the landmark if Commons has none, one look at the result, and the yes for the upload.
