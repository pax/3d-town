# Report 119: Miercurea Ciuc / Csíkszereda, bare scene

Brief: `docs/briefs/119-miercurea-ciuc.md`. Date: 2026-12-23. Branch `brief-119`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## Summary

- The scene builds: 1500 m, 3 x 3 tiles, 1910 buildings, first view 2.45 MB. It is a draft entry.
- Window: centre 46.3592, 25.80296. It holds Castelul Mikó, the two squares, the town hall, the main churches and the railway station.
- Șumuleu Ciuc (Csíksomlyó, `way/153244997`) does not fit. It is about 2.7 km north-east. A useful window cannot hold it. I did not stretch the scene.
- Heights are strong: 35 % have a tag, 64 % are EUBUCCO estimates, 1 % are default.
- Weak point: only 25 % of the roofs take their colour from the photo.
- The long name fits at 1280 px and at 390 px. The picker card wraps it to two lines. No change is necessary.

Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-119/release/miercurea-ciuc` (built from commit `ba88bfb`, clean tree).

## 1. Windows (measured)

Centre of the first two rows: 46.3592, 25.8040. "1500-w" is 80 m west of it.

| Window | OSM outlines | Tagged | Match, untagged | EUBUCCO area not in OSM | Transfer / fill | Buildings | Default | Rail km | Station inside |
|---|---:|---:|---:|---:|---|---:|---:|---:|---|
| 1500 | 1470 | 44.1 % | 97.4 % | 13.9 % | off / on | 1868 | 1.1 % | 2.8 | no (27 m outside) |
| 1500-w (chosen) | 1532 | 42.9 % | 97.8 % | 13.0 % | off / on | 1919 | 1.0 % | 4.2 | yes |
| 2000 | 2304 | 35.5 % | 97.1 % | 9.2 % | off / off | 2324 | 1.9 % | 7.5 | yes |

- Terrain in the window: 656 to 705 m (GLO-30, 1500 window). No river, no whole-degree line.
- 2000 m adds mostly rail land, silos and industry (39 industrial outlines against 15). I chose 1500 m (assumed to be the better picture).
- At 2000 m the fill goes off, because 9.2 % is under the 10 % rule.

## 2. Build (measured)

| Item | Value |
|---|---:|
| Buildings | 1910 |
| Fill buildings | 363 (19.0 %) |
| `osm_height` / `osm_levels` / `eubucco_estimate` / default | 350 / 317 / 1224 / 19 |
| Roofs flat / pitched | 175 / 1735 |
| Roof solver calls / errors / crashes | 1625 / 0 / 0 |
| Roof colour: photo / neighbour / palette | 483 / 276 / 1151 |
| Aerial shift E, N; fit ratio | -3.75, -2.0 m; 1.15 (trusted) |
| Trees kept; yard green | 5844; 468,676 m² |
| T1, GEDTM30 minus GLO-30 median | -2.8 m |
| T7, burial over 3 m / max | 1 (`way/258880014`) / 3.61 m |
| First view (limit 3 MB) | 2.45 MB |
| Whole scene, gzip (limit 12 MB) | 4.03 MB |
| Release on disk | 11 MB |

## 3. Choices that the brief did not give

1. The centre moved 80 m west to hold the station.
2. `eubucco_fill_skip.ids` drops 9 footprints: 3 market tents or open road, 6 car park or road surfaces. I looked at 27 fill outlines on open ground on the orthophoto. I kept the market halls and the uncertain dark ones.
3. No `overture-places`: GISint has no file for this town.
4. No `walls` key: the OSM crop has no town wall in the window. `forest: false`: wood covers 0.2 %.
5. `home_camera.target: [0, 100]`, so that the home view holds the castle and the square. Three views: Castelul Mikó, Piața Libertății, Gara.

## 4. Verdict (assumed, from the pictures)

Good for a bare scene. The pedestrian axis, the two squares, the park paths, the castle with its corner bastions, the block districts, the house quarters and the station tracks read well. The church of Saint Augustine has its two towers. The Millennium church and the Holy Cross church read as churches.

Faults, ranked:

1. Roof colour: 60 % of the roofs use the palette. The photo is dark, as in Târgu Mureș (the cause is assumed).
2. The central blocks and public buildings are plain prisms with flat grey roofs. The square looks more grey and empty than a model with details.
3. The speed skating oval and the sports field south-west of the centre are not drawn. The engine draws no pitches. The photo shows them clearly.
4. Castelul Mikó is a correct shape but has no fortress character (walls, cornice, bastion roofs).
5. The fill has 363 small buildings. Some can be tents, car park roofs or shadows. 18 outlines on open ground stay, and I am not sure about all of them.
6. The station stands at the west edge, and the edge of the scene shows behind it.

## 5. Five landmarks for later models

| Priority | OSM | Building |
|---:|---|---|
| 1 | `relation/4438693` | Castelul Mikó |
| 2 | `way/224539481` | Biserica Mileniului (Millennium church) |
| 3 | `way/217349329` | Biserica Sfântul Augustin |
| 4 | `relation/16017083` | Primăria / county council building |
| 5 | `way/292157690` | Catedrala ortodoxă (12.3 m estimate, no dome) |

Outside the window, for a separate small scene: the Șumuleu Ciuc basilica, `way/153244997`.

## 6. Downloads (measured)

| Source | Requests | Bytes |
|---|---:|---:|
| MApN orthophoto | 1 | 16,999,838 |
| GEDTM30 window (saved file) | a few range requests (not counted) | 9,102 |

The GLO-30 tile `N46_00_E025` and EUBUCCO RO12 were pinned before. `layers-pin` copies local GISint files.

## 7. Checks

- Two builds: the same bytes, except the `built` line of `manifest.json` (measured).
- `TOWN=miercurea-ciuc PORT=5219 pnpm e2e`: 213 PASS, 0 FAIL, ALL PASSED. Two groups skip because they use Brașov links. A read-only link to the Brașov release serves the landing check.
- `pnpm test`: 212 passed.
- `pytest` on `test_deploy_guard`, `test_fill_skip`, `test_release`, `test_porting`: 41 passed. Full `pytest`: not run.

## 8. Pictures (I read each one)

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-119/pics/`: `home`, `far`, `castle`, `square`, `street`, `overlay` (height source), `crop` with `ortho-crop`, `station`, `church-millennium`, `church-augustin`, `ortho-all`, `ortho-rink`, `title-1280`, `title-390`, `menu-1280`, `menu-390`, `thumb.webp`. Fill check: `../fill-open-0.png`. Grey cards in the menu pictures are towns without a release in this worktree.

## 9. Not checked

- A phone on real hardware, and frame rate.
- Roof outlines over the photo, and height accuracy against floor counts.
- Layer pins one by one (only the build log).
- The GEDTM30 range request count.

## 10. Proposed lines (not added: the brief forbids it)

Backlog:

- [ ] Miercurea Ciuc: roof colour, 60 % palette. Test `aerial.grade` together with Târgu Mureș.
- [ ] Models: Castelul Mikó, Millennium church, Saint Augustine, town hall, Orthodox cathedral (report 119, section 5).
- [ ] Sports pitches and tracks are not drawn (Miercurea Ciuc skating oval).
- [ ] Waits for owner: does Șumuleu Ciuc (pilgrimage basilica, 2.7 km outside the town scene) get its own small scene?
- [ ] Waits for owner: remove `"draft": true` for Miercurea Ciuc and upload.

Activity log:

`### 2026-12-23 — Miercurea Ciuc, bare scene (brief 119)` — Done: 1500 m draft scene, 1910 buildings, first view 2.45 MB, e2e passed. Hard: station 27 m outside the first window; dark orthophoto. Decided: centre 80 m west (holds the station); 1500 m and not 2000 m (the larger window adds industry, not sights).
