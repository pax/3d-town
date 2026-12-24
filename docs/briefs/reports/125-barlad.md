# Report 125: Bârlad, bare scene

Brief: `docs/briefs/125-barlad.md`. Date: 2026-12-24. Branch `brief-125`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- The scene builds: 2000 m, 5 x 5 tiles of 400 m, 5580 buildings, first view 2.69 MB. It is a draft entry.
- It is a fair bare scene at most. 68 % of the buildings are machine outlines from EUBUCCO.
- **Worst fault:** the cathedral shows as a large orange box. OSM draws the church yard as a building (`way/1233065967`) around the church (`way/1233065968`).
- The Grădina Publică does not fit a useful window. The railway station is outside too.
- The old table said "more than 15 %" of the area is missing in OSM. In this window it is 51 %.

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-125/release/barlad` (final build: commit `c1aa796`, clean tree; see section 11).

## 1. Windows (measured)

Offsets are from the point 46.228, 27.669. All rows: transfer on, fill on, RO21.

| Window | Offset E, N (m) | OSM outlines | Match, untagged | EUBUCCO area not in OSM | Buildings | Fill | Default | Outside the window |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 1500 | 40, 0 | 1161 | 76.9 % | 40.1 % | 2757 | 58 % | 5.8 % | cathedral, station, garden |
| 1500-n | 40, 150 | 1142 | 78.9 % | 39.0 % | 2782 | 59 % | 5.3 % | cathedral, station, garden, Sf. Voievozi |
| 2000 | 40, 0 | 1761 | 76.4 % | 52.6 % | 5644 | 69 % | 4.0 % | cathedral, station, garden |
| **2000-s (chosen)** | 0, -100 | 1808 | 75.8 % | 51.1 % | 5584 | 68 % | 4.2 % | station, garden |
| 2000-n | 60, 450 | 1582 | 83.3 % | 47.2 % | 4750 | 67 % | 3.2 % | cathedral, station, garden, Sf. Voievozi |
| 2500 | 0, 200 | 2174 | 79.5 % | 55.7 % | 7804 | 72 % | 3.0 % | station, most of the garden |

- Chosen centre: 46.22710, 27.66896. It holds Biserica Domnească, the cathedral, the town hall, the museum and theatre, the library and the old churches.
- The cathedral (1.0 km south of Piața Victoriei) and the Grădina Publică (1.3 to 2.1 km north) do not fit one useful window. I chose the cathedral and the old centre.
- The station is 1.4 km south of the square.
- The 1500 m window is the alternative. It has half the machine outlines in number, but it loses the cathedral.

## 2. Build (measured)

| Item | Value |
|---|---:|
| Buildings | 5580 |
| Fill buildings | 3772 (67.6 %) |
| `eubucco_estimate` / `eubucco_area` / `osm_height` / `osm_levels` / default | 5132 / 202 / 8 / 5 / 233 |
| Roofs flat / pitched | 673 / 4907 |
| Roof solver calls / errors (all fallback 1) | 4936 / 29 |
| Roof colour: photo / neighbour / palette | 610 / 385 / 4585 (82 % palette) |
| Aerial shift E, N; fit ratio | +0.75, -2.5 m; 1.133 (trusted) |
| Trees kept; yard green | 8717; 1,158,656 m² |
| T1, GEDTM30 minus GLO-30 median | -0.1 m |
| T7, burial over 3 m / max | 0 / 3.00 m |
| Plinth over 1 m / over 3 m | 413 / 1 |
| First view (limit 3 MB) | 2.69 MB (e2e) |
| Whole scene, gzip (limit 12 MB) | 6.50 MB |
| Release on disk | 22 MB |

## 3. Choices that the brief did not give

1. Window 2000-s, for the reasons in section 1.
2. `forest: false`: the OSM wood share of the window is 0.0 %. No `walls` key.
3. No `overture-places`: GISint has no file for this town.
4. `eubucco_fill_skip.ids` drops 4 outlines: the checkered paving of Piața Victoriei (365 m²), two on streets, one on bare ground. I looked at 36 fill outlines on open ground.
5. Two views: Piața Victoriei and Muzeul Vasile Pârvan. No cathedral view until the cathedral has a model.
6. I did not add a height override to hide the yard box of the cathedral. A model replaces it.

## 4. Verdict and faults (assumed, from the pictures)

Fair. The street plan, the stream, the block districts, the house quarters and the park paths read well. No landmark reads.

Faults, ranked:

1. Cathedral: a 1453 m² box of 14.6 m hides the small church. The photo shows a church in a garden. Fix: a model that replaces both OSM ways, or an OSM correction.
2. Piața Victoriei is one large empty beige area. The photo shows a garden with many trees around Biserica Domnească. The OSM pedestrian polygon covers the garden, and the trees stay off it.
3. Biserica Domnească is a low house with a red roof. It has no tower. The photo shows a grey metal roof.
4. The museum and theatre palace is a set of flat blocks of 19 m. The real building has two courtyards and white mansard roofs.
5. Roof colour: 82 % of the roofs use the palette. The photo shows mainly grey metal, and the scene shows mainly red.
6. 68 % of the buildings are machine outlines. Positions and forms are approximate.
7. The town hall has no tower.

## 5. Five landmarks for later models

Free photos on Wikimedia Commons. Small copies (500 px) are in `work/brief-125/commons/` (`sheet0.jpg`, `sheet1.jpg`, `list.json`), for measurement only. The number is the number on the sheet.

| Priority | Building, OSM id | Free photos (licence) | Two sides? |
|---:|---|---|---|
| 1 | Primăria, `way/208567814` | 21 "Primaria Barlad" (CC BY-SA 3.0, Mihai Petrovici, 500 px), 23 "Primaria si Consiliul Municipal Barlad" (CC BY-SA 4.0, ElaG), 24 "Primăria municipiului Bârlad" (CC BY-SA 3.0, Bogdan29roman) | Yes: front and one end |
| 2 | Muzeul Vasile Pârvan and theatre, `way/228960247`, `way/228960244` | 18 "Museo Vasile Pârvan" (CC BY-SA 3.0), 19 and 20 "Muzeul..." (CC BY-SA 3.0 ro, ElaG), 25 "Teatrul Victor Ion Popa" (CC BY-SA 3.0 ro, ElaG) | Yes: street front, entrance end, theatre court |
| 3 | Biserica Sfântul Ilie, `way/208644073` | 5 "Biserica Sf Ilie", 13 "Esglesia de bd" (CC BY-SA 3.0, Bogdan29roman); also "Bârlad Romania - Biserica Sf. Ilie" (CC BY-SA 2.0, Felix O, not viewed) | Yes: tower end and long side |
| 4 | Biserica Sfântul Dumitru, `way/208571661` | 12 "Esglesia Sf Dimitrie", 26 "Turlă Sf Dimitrie" (CC BY-SA 3.0, Bogdan29roman) | Partly: entrance front, and tower with a part of the roof. No full long side |
| 5 | Biserica Domnească, `way/208571660` | 7 "Biserică bîrlad" (public domain, 600 px; its coordinates are at the church), 14 "Hotel view" 2001 (CC BY-SA 2.0, far, trees) | Weak: one front. That photo 7 shows this church is assumed |

- Cathedral: I found no free photo. It needs a photo before a model.
- Other candidates with one view: the library Stroe Belloescu (1, 3), Sf. Spiridon (4), Casa de Cultură (9), Palatul de Justiție (17, `way/135787628`, outside the window).
- I searched the category tree and the file search only. Geosearch and other sites: not checked.

## 6. Downloads (measured)

| Source | Requests | Bytes |
|---|---:|---:|
| MApN orthophoto | 4 | 34,335,683 |
| GLO-30 tile `N46_00_E027` | 1 | 44,757,977 |
| GEDTM30 window (saved file) | a few range requests (not counted) | 16,215 |
| Wikimedia Commons: API and 27 small photos | about 55, some answered "too many requests" | 1.7 MB kept |

EUBUCCO RO21 and the OSM extract were pinned before. `layers-pin` copies local GISint files.

## 7. Checks (measured)

- Two builds: the same bytes, except the `built` and `dirty` lines of `manifest.json`. The `dirty` line is there because I edited `town.yaml` during the second build. The release build was later, from a clean tree; all other files are identical to the second build.
- `TOWN=barlad PORT=5333 pnpm e2e`: 201 PASS, 0 FAIL, ALL PASSED. Skips: the town switch, the parts group, the Brașov-link groups, the layer address. The first run stopped at "a card opens its town": the worktree had no Brașov release. The second run had a read-only link to it, which I removed after.
- pytest, the 12 files that name towns (deploy guard, friends, landmarks, photos, release, tiled, tracks): 491 passed, 30 skipped, 27 min 41 s on a loaded machine. Full `pytest`: not run.
- `pnpm test`: 229 passed.
- `scripts/thumbs.mjs` ran from a copy in the work folder with port 5332 (the script has port 5232 fixed).

## 8. Pictures (I read each one)

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-125/pics/`: `home`, `far`, `centre`, `square`, `street`, `sources` (height source), `top` with `ortho-crop`, `museum` with `ortho-museum`, `cathedral` with `ortho-cathedral`, `station`, `river`, `ortho-all`, `thumb.webp`. Fill check: `../fill-open-0.png`, `../fill-open-1.png`, `../fill-zoom.png`. `station.png` shows the south edge, not the station.

## 9. Not checked

- A phone on real hardware, and frame rate. The scene has about twice the buildings of Rădăuți.
- Fill outlines that are not on open ground.
- Height accuracy.
- Layer pins one by one (only the build log).

## 11. Models, orthophoto and one height (phases 2 and 3, the same day)

Sections 1 to 10 describe the bare scene. This section replaces their faults 1, 3, 4 and 7, and their backlog lines.

**Six `composed` models** (triangles): Primăria (394), Muzeul Pârvan with the theatre (875), Sf. Ilie (934), Sf. Dumitru (791), the cathedral (775), Colegiul Gheorghe Roșca Codreanu (541). The college is inside the window (`way/208577612`, 340 m west of the centre), so the window did not move.

**Provenance.**

- Pictures of the owner, authors unknown: all models except the town hall. For measuring only. Not in git.
- Wikimedia Commons: "Primaria si Consiliul Municipal Barlad" (CC BY-SA 4.0, ElaG), "Primaria Barlad" (CC BY-SA 3.0, Mihai Petrovici), "Museo Vasile Pârvan" (CC BY-SA 3.0, Bogdan29roman), the "Muzeul" and "Teatrul" files (CC BY-SA 3.0 ro, ElaG), "Biserica Sf Ilie" and "Esglesia de bd" (CC BY-SA 3.0, Bogdan29roman), "Biserica Sf. Ilie" (CC BY-SA 2.0, Felix O), "Esglesia Sf Dimitrie" and "Turlă Sf Dimitrie" (CC BY-SA 3.0, Bogdan29roman).
- **Google Earth screenshots by the owner, 2026-12-24** (owner approval, relayed by the coordinator; backlog of `main`). Two uses, both tagged: the college block in `landmarks.yaml` (between the two "Google Earth block" lines) and `way/208737523` in `heights.json`. No pixel and no texture is in the release. I fetched nothing from Google.
- **No credit line** for Google is in the release. A town can add credits only through a mesh model or a layer file. That needs a pipeline change.

**Town views against the scene (by eye).**

- Block west of the town hall (`way/208737523`): 18.4 m in EUBUCCO, 9 to 10 storeys in the screenshot. Set to 28 m.
- Not corrected: the white tower north of it (EUBUCCO fill `f991e06aad764d70-0`, 17.7 m, about 9 storeys). A height override cannot reach a fill outline.
- Not corrected: the round tower (`way/208607634`, 17.6 m, about 11 storeys). One OSM outline holds the tower and its low wing.
- I did not compare the outer districts block by block.

**Orthophoto.** `aerial.ground_photo`, `ground_grade: neutral`. The layer "Ortofoto" is in the menu and is **off at the opening**. With `default_layers: [ortho:60]` the e2e failed: the first view was 6.71 MB (limit 3 MB). `ortho.webp` is 3,894,324 bytes (4000 px). With the layer off, the first view is 2.81 MB, and the file loads only when the user switches the layer on. The fit on the buildings is good by eye (fit shift -0.50, -2.08 m, three trusted fits). If the owner accepts a larger first view, or the e2e stops counting layers that load after the map, use 60: from 70 the viewer hides the 3D trees. The photo does not show through the Piața Victoriei polygon.

**The smallest rule for the garden of Piața Victoriei** (not done, `pipeline/` is outside the brief): a `town.yaml` key `plaza_skip: [OSM ids]` that drops those pedestrian polygons from the surfaces, so that grass, trees and the photo show there.

**Checks on the final build** (commit `c1aa796`): two builds of commit `21a1eea` give the same bytes except `built`; the build of `c1aa796` differs from them only in `manifest.json` (`built`, `commit`, `default_layers`); `pytest tests/test_landmarks*.py` 341 passed, 30 skipped; `TOWN=barlad pnpm e2e` 189 PASS, 0 FAIL. The full `pytest` was not run. The wider pytest set of section 7 was not run again.

**Faults of the models, ranked (assumed).** The town hall and the museum have flat walls with few details. Sf. Dumitru has no mosaic and no icon niche. Model heights come from photo pixels (about 15 % error). The Biserica Domnească stays a plain house with a grey roof: its photo identity is not sure.

## 10. Proposed lines (not added: the brief forbids it)

Backlog:

- [ ] Bârlad Piața Victoriei: a `town.yaml` key `plaza_skip` (report 125, section 11).
- [ ] Bârlad heights: the white tower and the round tower near the town hall are about half their height.
- [ ] A town cannot add a credit line without a mesh or a layer (Google Earth screenshots, Bârlad).
- [ ] Waits for owner: orthophoto on at the opening in Bârlad costs a 6.7 MB first view (limit 3 MB).
- [ ] Bârlad Biserica Domnească: needs a sure photo before a model.
- [ ] `scripts/thumbs.mjs`: take the port from `PORT`.
- [ ] Waits for owner: does the Grădina Publică need its own small scene?
- [ ] Waits for owner: remove `"draft": true` for Bârlad and upload.

Activity log:

`### 2026-12-24 — Bârlad, draft scene with six models (brief 125)` — Done: 2000 m draft, 5577 buildings, six models, orthophoto layer. Hard: 51 % of the EUBUCCO area is not in OSM; EUBUCCO is about half the height of the tallest blocks. Decided: the window holds the cathedral and not the public garden; orthophoto layer off at the opening, because it breaks the 3 MB first view; two Google Earth derived entries, tagged for removal.
