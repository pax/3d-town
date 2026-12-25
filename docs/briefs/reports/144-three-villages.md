# Report 144: Biertan, Prejmer, Saschiz

## Summary

The three villages build, each with its fortified church as a ready mesh, as drafts in `viewer/public/towns/index.json`.

| Village | Verdict from the pictures | Main faults |
|---|---|---|
| Prejmer | **Very good.** The round ring wall, the granaries with their timber galleries, the cross-shaped church, the tower with the clock and the gate works read at once and agree with the orthophoto. | No trees in the courtyard. Tracery and blind arches are simple. The round towers and the barbican are approximate. |
| Biertan | **Very good.** The church on its hill, the rings of walls, the towers and the lanes read well. No floating wall in the views. | Some triangle edge lines show on the ground of the hill. No trees inside the walls. Heights come from the earlier experiment, partly assumed. One small fill barn at the west edge can be a white tank on the photo. |
| Saschiz | **Good.** The clock tower is recognisable (tiled roof, four turrets, lantern, onion, spire). The church has its steep roof, buttress arches and defence windows. | All heights and details are estimates from photos. The church is plainer than the real one. Trees hide part of the south side. The peasant fortress on the hill is omitted. |

## Numbers

Measured windows (1,500 m, EUBUCCO RO12). "Buildings" and "fill" are from `measure.py` before the models.

| Town | Centre (lat, lon) | OSM outlines | Match % | EUBUCCO not in OSM % | Buildings measured | Fill % | Default height % |
|---|---|---|---|---|---|---|---|
| biertan | 46.13610, 24.52142 | 649 | 97.2 | 7.2 | 649 | 0 | 2.8 |
| prejmer | 45.72235, 25.77243 | 1615 | 99.1 | 23.2 | 2002 | 19.3 | 0.7 |
| saschiz | 46.19455, 24.96122 | 500 | 82.6 | 16.3 | 707 | 29.3 | 6.6 |

Releases (built from commit `3770a07`):

| | Biertan | Prejmer | Saschiz |
|---|---|---|---|
| Buildings | 842 | 1978 | 706 |
| Heights: EUBUCCO estimate / area / default / OSM | 823 / 0 / 18 / 0 | 1953 / 0 / 15 / 9 | 618 / 40 / 47 / 0 |
| Fill footprints added (rectangles) | 208 (197) | 387 (302) | 207 (187) |
| Mesh triangles / buildings replaced | 24,269 / 16 | 7,078 / 25 | 3,932 / 2 |
| First view, compressed (e2e, limit 3 MB) | 2.92 MB | 2.36 MB | 2.00 MB |
| All release files, gzip (limit 12 MB) | 4.4 MB | 3.9 MB | 3.5 MB |
| Burial: maximum / over 3 m | 3.00 m / 0 | 1.12 m / 0 | 3.00 m / 0 |
| Plinth over 3 m | 1 (3.13 m) | 0 | 2 (3.88 m) |

Biertan has little room under the first-view limit (80 kB).

- **EUBUCCO fill (brief task 4).** On in all three, with pitched roofs. The pictures show small rear barns and no slabs. Biertan is under the 10 % rule (7.2 %); the fill is on because of the pictures. Saschiz has 18 flat roofs; the group seen at the east edge is grey U-shaped blocks, not fill slabs.
- **Two builds.** Each village: 16 files equal byte for byte, except the `built` line of the manifest.

## Checks

- All of pytest: 1,200 passed, 31 skipped (37 minutes on a loaded machine). New: `tests/test_villages.py`.
- `tsc --noEmit`: clean. Vitest: 276 of 276.
- E2E: Biertan and Prejmer: all passed. **Saschiz: 212 passed, 2 failed** (`streets: names show, none upside down`, `streets: a reload keeps them on`). Cause as far as measured: Saschiz has 2 named streets in OSM. The test picks the trail "Colinele Transilvaniei Poteca lui Crulici", and at the view where the search lands (bearing 30, tilt 36, zoom 0.85) the viewer places no name; the check then sees 0 names. With the same switch, names show at the home view (Strada Principală) and at bearing 0, tilt 60, zoom 1 (the trail). I changed neither the viewer nor the test. The exact placement rule that drops the name was not examined.

## Models: source of each measure

See `docs/specs/mesh-landmarks.md`, section "The fortified churches of brief 144". No measure is published.

- **Biertan:** plan from OSM; heights and details as `experiments/biertan/build2.py` states them (photo and assumed). The ground of the hill is the model's, joined to the town terrain.
- **Prejmer:** plan and heights measured on the INP scan (scale 1:1 in metres by the fit to the orthophoto, 0.995), redrawn by hand. Colours and galleries from photos. The height record is 43 m.
- **Saschiz:** plan from the OSM outlines (church, tower, two walls). Heights from photos: church eave 14.5 m, ridge 24.5 m, tower walls 26 m, finial 50 m. Uncertainty about 15 % or worse.

## Omitted and not checked

- Saschiz: the fortress on the hill. OSM has no walls for it in the window (searched to 2,500 m).
- Prejmer: the Overture places layer is absent (no pinned file covers the box).
- Not checked: the views of each village on a phone screen; the street names over the new models; the height of any building against a measurement.
- The photo-crop picture of brief 126 was compared by eye only for the church surroundings, not for each village as a saved file.

## Incident: card pictures of other places rewritten

I ran `node scripts/thumbs.mjs biertan`. The script ignores arguments and reads `TOWNS`, so it started to write `thumb.webp` again for every town. I stopped it. **44 files (102 paths, the releases share them by hard link) have new content**, 20 of the paths are targets of `viewer/public/towns/` of the main checkout. They render correctly (montage `work/brief-144/thumbs-montage.png`), but some differ in size from the old ones. I did not restore them. A later upload would take these new pictures. The list is `work/brief-144/thumbs-overwritten.txt`. The overseer decides.

Proposed fix: `thumbs.mjs` must refuse arguments that it does not read.

## Requests, bytes, licences

- MApN orthophoto: 1 request for each village; 15.5 MB, 14.4 MB, 16.0 MB.
- GEDTM30 windows: 11.5 kB, 7.6 kB, 11.0 kB.
- Wikimedia Commons: Prejmer 10 requests, 0.53 MB; Saschiz 14 requests, 0.87 MB (log `work/brief-144/photos/requests.log`). Some searches failed with "too busy" and one with HTTP 429. Photos are for measuring only and are not in git: Prejmer 2 (CC BY-SA 3.0 ro), Saschiz 4 (CC BY 2.0, CC BY-SA 2.0, CC BY-SA 3.0 ro).
- Prejmer scan: already on the volume, "Biserica fortificata de la Prejmer" by Institutul Național al Patrimoniului, CC BY 4.0. The release credits it.
- OSM and EUBUCCO: ODbL, from the pinned files.

## Times (EET, 2026-12-25)

| Phase | Start | End |
|---|---|---|
| Read the brief, measure the three windows | 20:09 | 20:14 |
| Biertan | 20:14 | 20:50 |
| Prejmer | 20:50 | 21:15 |
| Saschiz | 21:15 | 21:25 |
| Tests, final builds, e2e, report | 21:25 | 22:40 |

## Proposed backlog and log lines

Backlog:
- `[x] Brief 144: Biertan, Prejmer, Saschiz village scenes (drafts; upload waits for the owner).`
- `[ ] thumbs.mjs: refuse arguments; the TOWNS variable alone limits the run.`
- `[ ] Waits for owner: keep or restore the 44 card pictures that brief 144 rewrote by mistake.`
- `[ ] Biertan: first view 2.92 MB of 3 MB; make room before more detail.`
- `[ ] e2e street checks: pick a street whose name the view can show; Saschiz fails 2 checks.`
- `[ ] Saschiz: the fortress on the hill (no walls in OSM); better measures of the church and the tower.`

Log: `### 2026-12-25 — Three fortified-church villages (brief 144)`. Done: three scenes, three mesh landmarks. Hard: the fine ground grid of Biertan read as hatching (the viewer draws mesh edges), solved with a 7,000-triangle net. Decided: Prejmer is redrawn on the scan measures, not imported (the scan is 4.5 million triangles); EUBUCCO fill on in all three. Wrong turn: the thumbs run.
