# Report 134: Bucegi up to Valea Prahovei, Râșnov and Moeciu (2026-12-25, branch `brief-134`)

**Result.** The wider Bucegi is two new scenes that join: `bucegi-sud` and `bucegi-nord`. `bucegi` does not change. Both new entries are drafts in `towns/index.json`.

**Recommendation.** Publish the pair and then retire `bucegi`. Accept the neighbour memory (1.43 times in the south) or ask for a lighter neighbour overview first.

## Box

EPSG:3844, chosen from the pinned OSM extract.

| Scene | x (east) | y (north) | Size, tiles | Holds |
|---|---|---|---|---|
| `bucegi-sud` | 524,000 to 547,000 | 424,000 to 445,000 | 23 x 21 km, 483 | Sinaia, Bușteni, Azuga, the plateau, Moeciu de Sus |
| `bucegi-nord` | 527,000 to 546,000 | 443,000 to 456,000 | 19 x 13 km, 247 | Râșnov, Bran, Moieciu de Jos, Predeal |

The two boxes overlap by 2 km (y 443,000 to 445,000).

What the edges cut (share of the OSM buildings of the commune; measured on a first 23 x 19 km south box, the south edge is now 1 km lower):
- South: about 3 % of Sinaia commune, or less.
- West (south scene, 524,000): parts of the Moeciu villages (Peștera, Măgura, Cheia, Drumul Carului). Fundata is outside.
- West (north scene, 527,000): Zărnești (not asked) and the western villages of Bran.
- East: Azuga about 4 % (a separate hamlet). Predeal about 9 % (Timișu side and houses east of 546,000).
- North (456,000): Cristian, and the part of Râșnov commune north of the town.
- **Gap against `bucegi`:** the strip x < 527,000, y 445,000 to 445,733 (west of Bran) is in neither half. It holds 263 buildings of the live scene.

Overlap with other scenes: `piatra-craiului` (x about 515,800 to 534,800) covers the western 11 km of the south box. `brasov-trasee` / `brasov-mare` (13 km about Brașov) covers y above about 452,000, so it overlaps the north 4 km of `bucegi-nord` (Râșnov is at its south-west corner; assumed from the centres and sizes).

## Why two scenes, not one

One scene of 23 x 31 km needs the records of both halves: about 28,800 buildings against 12,893, so `buildings.json` is about 2.4 times (estimate). Coarser overview settings do not change `buildings.json`. So one scene cannot meet 1.3, and I did not build it.

A split with no overlap does not work: each line that balances the halves goes through Bran or Predeal.

## Numbers against the live scene

Headless Chromium, M1 Pro GPU, 10 Mbit/s, 100 ms, gzip on the fly, home view. The Mac had load 25 to 45 (other agents). Byte counts do not depend on the load. Times can.

| | `bucegi` (live) | `bucegi-sud` | `bucegi-nord` |
|---|---|---|---|
| Buildings | 12,893 | 15,231 (1.18) | 15,462 (1.20) |
| `buildings.json`, bytes | 4,344,510 | 5,636,589 (**1.30**) | 5,681,526 (**1.31**) |
| First view, MB | 4.83 | 6.19 (1.28) | 6.19 (1.28) |
| First complete view, s | 5.2 to 5.4 | 6.5 | 6.2 |
| Renderer memory, scene alone, MB | 510 | 605 (1.19) | 477 (0.94) |
| Renderer memory, with the neighbour, MB | 511 | 728 (**1.43**) | 478 at 1280 px, 655 at 390 px (**1.28**) |
| All transfer after idle, with the neighbour, MB | 5.5 | 12.2 | 6.6 at 1280 px, 11.6 at 390 px |
| Release, MB on disk | 173 | 223 | 143 |

- Estimate before the full build (from OSM counts): 13,100 and 15,500 buildings. Real: 15,231 (the south box grew afterwards) and 15,462.
- `bucegi-nord` `buildings.json` is 1 % over the limit.
- The joined memory is over the limit in the south. It is the overview of the neighbour. The coast scenes work the same way (report 117).
- Frame times: 33 ms median in each scene, the same as `bucegi` (30 fps cap of headless).
- 390 x 844 is a window on the Mac, not a phone.

Not tried: `overview_min_area_m2` and `cover_mpp: 8`. They make the neighbour and the first view lighter, but far villages get sparser (report 101).

## Landmarks

| Landmark | Scene | From |
|---|---|---|
| Castelul Peleș, Pelișor, the Sinaia monastery church | south | `overrides: ../sinaia/overrides`, `detail` = the Sinaia square |
| Cetatea Râșnov | north | the mesh of `rasnov`; the yaml entry is repeated, a test compares it |
| Castelul Bran | north | new: `python experiments/castelul-bran/build.py --town ...` (18,638 triangles, two runs give the same bytes) |

- **Bran is CC BY-SA 4.0** (derived from a scan). The release credits it and the file is separate. The scan was made from a video whose licence we did not see (brief 127). The owner must agree before an upload.
- `bucegi` has no models of its own, so there was nothing else to carry.
- Not carried from the towns: aerial roof colour, trees and ground photo (`detail` holds one square only, and area scenes have none today).

## Default heights

On the 12,553 buildings that both `bucegi` and the pair hold:

| | default | EUBUCCO match | EUBUCCO by area |
|---|---|---|---|
| `bucegi` (RO31) | 54.8 % | 5,534 | 0 |
| new (RO31 + RO12, `eubucco_transfer`) | 10.6 % | 10,279 | 796 |

Yes, RO12 helps. In the south scene 5,519 of the 12,548 matched heights come from RO12. The change needs `eubucco_region` as a list (contract v2.57, proposed). One region gives the same credit as before.

## Old links

`bucegi` stays live, so its links work. If `bucegi-sud` replaces it:
- The south box has its centre at (535,500, 434,500). The old centre is (534,547.64, 436,232.56).
- Convert `c=x,z` as `x - 952, z - 1733`. `z=` and `b=` stay. The new home view is the old one in this way.
- A view with the old z under -6,767 (north of 443,000) belongs to `bucegi-nord`. The joined viewer loads it for a link that looks outside the open scene.
- `s=way/...` links work. `fid` links do not.

**Proposal for `viewer/src/hash.ts` or `main.ts`** (brief 136 owns these files now): when `t=bucegi`, open `bucegi-sud` with the converted `c=`.
**Proposal for `places.ts` and `atlas.ts`:** short names "Bucegi" and "Râșnov și Bran", one card, the `bucegi` camera `c=-152,-3233`, `bucegi-nord` as a part of `bucegi-sud`.

## Checks

- Two builds of each scene: all files equal except `manifest.json`. The final rebuild of both equals the measured release in the same way.
- T1: south -3.2 m, north -1.8 m (limit 10 m). Roof solver: 0 crashes.
- pytest: 1043 passed, 31 skipped. Vitest: 253 passed (22 files).
- e2e `TOWN=bucegi-sud`: all passed (240 checks, 3 skipped). e2e `TOWN=bucegi-nord`: all passed (227 checks, 4 skipped).
- Screenshots looked at: overview, Valea Prahovei, Sinaia, Peleș, monastery, Bușteni, plateau, Moeciu, Râșnov, citadel, Bran, Predeal, the joint, 1280 x 800 and 390 x 844.

## Faults seen

- `bucegi-nord` home view looks south from the north side of the box, so the box edge can show at the bottom on a phone.
- At the joint, the open scene shows tiles and trees, the neighbour only its overview.
- The first south window of GEDTM30 (`gedtm30_bucegi-sud_window.tif`, for the 23 x 19 km box) stays in the lock. The build uses the tagged second window.

## Releases and pictures

- `/Volumes/geana/NAS-devbox/3d-cities/work/brief-134/release/bucegi-sud`, `.../release/bucegi-nord` (linked in the worktree).
- Both releases were built again from the committed tree (`manifest.code`, not dirty).
- Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-134/pics/`.

## Proposed lines

**Backlog:**
- `[x]` (brief 134) Bucegi up to Valea Prahovei, Râșnov and Moeciu: two joined scenes, `bucegi-sud` and `bucegi-nord`, drafts.
- `[ ]` Waits for owner: publish the two Bucegi halves in place of `bucegi`; Bran in a release is CC BY-SA 4.0.
- `[ ]` Old `t=bucegi` links: convert to `bucegi-sud` (c: x - 952, z - 1733).
- `[-]` One scene of 23 x 31 km for the wider Bucegi: 2.4 times the `buildings.json` of `bucegi` (estimate).

**Activity log:** `### 2026-12-25 — The wider Bucegi as two joined scenes (brief 134)`
Done: two area scenes, three Sinaia models, Râșnov and Bran meshes, EUBUCCO RO31 + RO12. Measured: default heights 54.8 % to 10.6 %; first view 6.19 MB against 4.83; `buildings.json` 1.30 and 1.31 times. Hard: Bran and Predeal lie on each balanced split line, so the boxes overlap. Decided: two scenes, because one scene cannot meet the 1.3 limit.
