# Report 126: Sinaia and Baia Mare, bare scenes

Brief: `docs/briefs/126-sinaia-baia-mare.md`. Date: 2026-12-24. Branch `brief-126`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- Both scenes build. Both are draft entries in `index.json`.
- **Sinaia:** 1500 m, 1211 buildings. Good. Peleș with its forest is the best part (139 OSM building parts).
- **Baia Mare:** 2000 m, 4134 buildings, 47 % from EUBUCCO only. Fair to good. The old centre reads; the sights have no models.
- The orthophoto ground layer is in both releases, off at opening (owner request).
- Two builds of each give the same bytes, except the `built` line. `pnpm e2e` passed for both.
- **One problem for the owner:** Sinaia cannot take the 2000 m window. Check T1 fails by 0.3 m, because GLO-30 carries the forest canopy.

Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-126/release/<id>`, built from commit `a26649a`.

## 1. Windows (measured before the builds)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-126/tools/measure.py`, `work/brief-126/res.json`.

| Place | Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Transfer / fill | Buildings | Fill % | Default % |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| sinaia | **1500** (built, moved) | 45.35491, 25.54461 | 976 | 3.1 | 76.0 | 12.0 | on / on | 1251 | 11.4 | 11.1 |
| sinaia | 1500 | 45.35545, 25.54462 | 945 | 3.1 | 76.0 | 11.9 | on / on | 1219 | 11.6 | 11.2 |
| sinaia | 2000 | 45.35365, 25.54460 | 1409 | 2.8 | 77.9 | 8.4 | on / off | 1541 | 0 | 12.4 |
| sinaia | 2500 | 45.35275, 25.54498 | 1680 | 2.4 | 79.1 | 7.8 | on / off | 1812 | 0 | 11.8 |
| baia-mare | 1500 | 47.65783, 23.58105 | 1553 | 1.2 | 74.3 | 40.6 | on / on | 2918 | 46.8 | 9.1 |
| baia-mare | 2000 | 47.65691, 23.57974 | 2405 | 5.2 | 79.0 | 36.0 | on / on | 4495 | 46.5 | 6.5 |
| baia-mare | **2000-s** | 47.65411, 23.57849 | 2146 | 10.8 | 77.1 | 34.3 | on / on | 4099 | 47.6 | 6.9 |

The chosen rows are bold. The build centre of Baia Mare is 36 m north of the `2000-s` row (47.6545, 23.5785). The "Buildings" column is before the fill skips.

- **Sinaia, 1500 m, centre 60 m south of the first 1500 m window.** It holds Peleș, Pelișor, Foișor, the monastery, the Casino, Parcul Dimitrie Ghica, the station, the Primăria and the lower cable car station. It misses the lower gondola station (about 100 m west).
- **Why not 2000 m.** I chose it first. The build stopped: T1 gave -10.3 m (limit 10 m). T1 of a town compares all cells, and the forest lifts GLO-30. The built window gives -8.8 m. 2500 m was not tried (assumed: the same problem).
- The terrain pin reads the whole saved window. I removed the 2000 m Sinaia window that I had pinned minutes before (from `SOURCES.json` under its lock, and from `sources.lock.json`), and pinned a 1500 m window. No release used the removed pin.
- The Sinaia orthophoto pin is still the 2000 m one. It covers the built window.
- Against `herculane` (2500 m, `forest: true`, GEDTM30): Sinaia uses the same settings. Sinaia has five times the buildings, so a smaller window is enough.
- **Baia Mare, 2000 m moved south.** It holds Piața Libertății, Turnul Ștefan, Bastionul Măcelarilor, the Holy Trinity church and the new cathedral (`way/443642540`, 1.5 km south of the square). It loses the north part of Parcul Regina Maria and the village museum. The station does not fit any of these windows.
- "Catedrala Sfânta Treime" of the brief is two buildings. `way/467723691` is the old church next to Turnul Ștefan. `way/443642540` is the large new cathedral (OSM name "Catedrala Ortodoxă Episcopală Sfânta Treime"). The window holds both (assumed: the brief lists the old one).
- "Casa Iancu de Hunedoara" has no named object in the OSM crop. It stands on Piața Libertății (assumed), inside the window.

## 2. Build (measured)

| | sinaia | baia-mare |
|---|---:|---:|
| Size / tiles | 1500 / 9 x 500 m | 2000 / 25 x 400 m |
| Buildings | 1211 | 4134 |
| Fill buildings (share) | 103 (8.5 %) | 1949 (47.1 %) |
| `eubucco_estimate` / `eubucco_area` | 833 / 87 | 3477 / 162 |
| `osm_height` / `osm_levels` / override | 127 / 25 / 0 | 187 / 27 / 1 |
| Default heights | 139 (11.5 %) | 280 (6.8 %) |
| Roofs flat / pitched | 25 / 1186 | 457 / 3677 |
| Roof solver calls / errors (fallback 1) | 1146 / 0 | 3688 / 16 |
| Roof colour: photo / neighbour / palette | 376 / 157 / 678 | 1101 / 793 / 2240 |
| Photo shift E, N; fit ratio | +0.5, -0.25; 1.009 | +1.25, -0.5; 1.023 |
| Forest cones | 4154 | 0 |
| T1, GEDTM30 minus GLO-30 | -8.8 m | -0.4 m |
| T7, burial of at most 3 m (limit 98 %) | **97.9 %**, under the limit; max 9.0 m | 100 % |
| First view (limit 3 MB) | 2.80 MB | 2.76 MB |
| Whole scene, gzip (limit 12 MB) | 5.00 MB | 9.58 MB |
| of this, `ortho.webp` | 1.44 MB | 3.24 MB |
| `thumb.webp` | 18,676 B | 21,686 B |

T7 does not stop the build. It is the valley slope: 26 buildings lie more than 3 m in the ground.

## 3. Choices that the brief did not give

1. **Fill skips, Sinaia:** 40 ids. I looked at all 143 fill outlines on the pinned photo. The worst were two outlines of 2070 and 1422 m² in deep forest, which drew as 25 m slabs.
2. **Fill skips, Baia Mare:** 21 ids. I looked at the 30 outlines on open ground (report 114 C, section 4), the 37 over 600 m², and a sample of 48 of all. The large outlines follow real roofs. In the sample, about 4 of 46 others are on a road, a yard or trees. So about 1 fill building in 12 can be false (assumed from a small sample).
3. **Turnul Ștefan:** EUBUCCO gave 8.3 m, so the main sight was a hut. `overrides/heights.json` sets 40 m. Source: Wikipedia, "over 40 metres". The viewer shows this one height as "Verificată". Delete the file if a Wikipedia value is not enough for that label.
4. **No override for the Peleș souvenir stalls** (`way/1138175425`, `way/1138175426`). They draw 11.5 m high (default). I have no source, and the viewer would call my guess "Verificată".
5. **Home cameras** use bearing 30. `e2e.mjs` line 81 expects `home_camera.bearing + 15`, but starts at bearing 30 when `home_camera.target` is set. So a target with any other bearing fails one check. This is a test defect.
6. No `overture-places`: GISint has no file for these towns. `forest: false` for Baia Mare (no wood in the window; measured by the fill script). No `walls` key.

## 4. Verdicts (assumed, from the pictures)

### Sinaia: good
The home view shows the town, the valley and Peleș in the forest. Peleș, the monastery, the park, the station tracks and the steep streets read well.

Faults, ranked:
1. Roof colour: 56 % of the roofs use the palette. The monastery has pale green metal roofs on the photo and red roofs in the scene.
2. Two rows of souvenir stalls stand 11.5 m high in the forest under Peleș.
3. The Casino, Hotel Palace and other large hotels are plain flat or plain-roofed blocks.
4. Peleș has no timber framing or spires beyond its OSM parts. A grey flat roof covers its central hall.
5. The lower gondola station and the south and north of the town are outside.
6. The fill can still hold false sheds (small ones).

### Baia Mare: fair to good
The dense old town, Piața Libertății, Turnul Ștefan, the Săsar river and the house districts read well.

Faults, ranked:
1. No sight has a model. The new cathedral is a flat grey drum of 16.6 m. The Holy Trinity church has no towers.
2. 47 % of the buildings are machine outlines, and 84 % of the heights are estimates.
3. Roof colour: 54 % palette. Red roofs dominate more than on the photo.
4. Piața Libertății and the tower square are blank pale areas. The drawn plaza also hides the orthophoto there.
5. Some fill buildings are false (section 3.2).
6. The station, the north park and the village museum are outside.

## 5. Orthophoto ground layer

Looked at with `l=ortho:70` (`pics/final-ortho.png`). The buildings fit the photo to the eye; I saw no shift. `ground_grade: neutral` gives natural colours with a light haze. Sinaia gains the most: the forest has texture. In Baia Mare the drawn squares cover the photo.

## 6. Sinaia and Bucegi

`related: ["bucegi"]` is on the Sinaia entry. Measured with `tools/jump.mjs`:
- Sinaia to Bucegi: works with the draft flag. It lands on the same ground point.
- Bucegi to Sinaia: **not in the menu while Sinaia is a draft** (the viewer hides drafts). With the flag removed for the test, the jump works and keeps the view over Peleș. I restored the flag.
- From the Bucegi home view the jump opens the Sinaia home view, because that point is outside Sinaia.

## 7. Five landmarks for later models

Free photos: file names on Wikimedia Commons. I did not open them or check each licence, except where shown.

| Place | OSM | Building | Photos |
|---|---|---|---|
| Sinaia | `way/1454368027` and parts | Castelul Peleș | `Castle Peleş in 2009.jpg` (CC BY-SA 3.0); `Castelul Peles, Sinaia - Vedere panoramica.jpg` |
| Sinaia | `way/136985962`, `way/294129111` | Mănăstirea Sinaia | `Sinaia monastery - the Great Church.jpg` (CC BY-SA 3.0) |
| Sinaia | `way/243027350` | Cazinoul | none found (search was busy) |
| Sinaia | `way/136985938` | Gara | `Gara Sinaia (2023) - 01.jpg` to `- 03.jpg` |
| Sinaia | `way/242580048` | Castelul Pelișor | `Pelișor castle.jpg` (CC BY-SA 3.0) |
| Baia Mare | `way/443628297` | Turnul Ștefan | `Turnul Ștefan Baia Mare.jpg`; `Turnul Ștefan Centrul Vechi.jpg` |
| Baia Mare | `way/1079975750` | Bastionul Măcelarilor | `Bastionul Măcelarilor, Baia Mare.jpg` (CC BY-SA 4.0); `... 01.jpg` to `04.jpg` |
| Baia Mare | `way/467723691` | Biserica Sfânta Treime | `Biserica Sfânta Treime din Baia Mare 01.jpg` to `03.jpg` (CC BY-SA 4.0) |
| Baia Mare | `way/443642540` | Catedrala Episcopală | none found (search was busy) |
| Baia Mare | `way/729150506` | Biserica Reformată | not searched |

## 8. Downloads (measured)

| Source | Requests | Bytes |
|---|---:|---:|
| MApN orthophoto, Sinaia (2000 m) | 4 | 27,688,907 |
| MApN orthophoto, Baia Mare | 4 | 30,169,989 |
| GLO-30 tile `N47_00_E023` | 1 | 44,020,812 |
| GEDTM30 window files (saved) | range reads, not counted | 12,197 and 14,402; a removed first Sinaia window 20,070 |

EUBUCCO and OSM were pinned before. For the report I also made about 30 small requests to the Commons API (the last one got HTTP 429, and I stopped) and one web search. No request holds a name or an address of the owner.

## 9. Checks

| Check | Result |
|---|---|
| Two builds, same bytes except `built` | pass, both |
| First view at most 3 MB; scene at most 12 MB | pass, both |
| `pnpm e2e`, final releases with the photo layer | Sinaia 208 PASS, Baia Mare 193 PASS, ALL PASSED. Brașov groups skip |
| `pnpm test` | 229 passed |
| `pytest` `deploy_guard`, `fill_skip`, `release`, `porting`, `links_credits` | 48 passed. Full `pytest`: not run |
| Related jump | one direction while draft (section 6) |

The e2e runs needed `viewer/public/towns/brasov` linked to the `fixture-tiled` release. Without a small release there, the town switch or the landing card timed out: first with other agents at load average 16 to 35. Earlier runs failed for this reason and for the camera defect of section 3.5. I removed all links.

## 10. Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-126/pics/`: `final-sinaia.png`, `final-baia.png`, `final-ortho.png` (sheets), `jump.png`, and `sinaia/`, `baia-mare/` with the single pictures. Fill sheets: `../fill-*.png`. The sheets `final-sinaia.png` and `final-baia.png` show the builds before the photo layer; the geometry is the same.

## 11. Not checked

- A phone on real hardware, and frame rate.
- Height accuracy against floor counts.
- Most fill outlines of Baia Mare one by one.
- Roof outlines of OSM buildings over the photo.

## 12. Proposed lines (not added: the brief forbids it)

Backlog:

- [ ] Waits for owner: T1 for wooded towns. Use the open-ground rule of area scenes (`trails.md` section 3), so that Sinaia can grow to 2000 m.
- [ ] `e2e.mjs` line 81: compare with 30 + 15 when the check starts at `&b=30`.
- [ ] Sinaia: heights of the souvenir stalls under Peleș (needs a source).
- [ ] Models: Peleș (spires, timber), Mănăstirea Sinaia, Casino; Turnul Ștefan, Holy Trinity, the new cathedral of Baia Mare.
- [ ] Waits for owner: remove `"draft": true` for Sinaia and Baia Mare and upload.

Activity log:

`### 2026-12-24 — Sinaia and Baia Mare, bare scenes (brief 126)` — Done: two draft scenes with the photo layer, e2e passed. Hard: T1 stops a wooded town at 2000 m (-10.3 m); EUBUCCO outlines in deep forest; e2e timeouts under machine load. Decided: Sinaia 1500 m (no engine change); Turnul Ștefan 40 m from a published value.
