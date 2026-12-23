# Report 113 — Pitched roofs for fill buildings

Branch `brief-113`, 2026-12-23. Contract v2.50. All numbers are **measured** unless marked **assumed**.

## Result

- The new key `eubucco_fill_roofs: pitched` works. Without the key the bytes stay as before.
- Șona has the key. The pictures are clearly better: the street reads as village houses, not as flat grey blocks.
- The three limits (400 m², 0.80, 10 %) are the values of the brief. I did not tune them. They are **assumed**.

## Change

- `pipeline/pipeline/build.py`: `_fill_rectangle`, the parameter `pitched_blockers` of `_eubucco_fill`, the check of the value, and four lines after the aerial stage.
- The irregular rule sits after the aerial stage. There the pipeline removes the flat tag for a trusted `red` or `brown` colour.
- `pipeline/tests/test_fill_roofs.py`: 10 tests.
- A rectangle that the cut rejects counts as an irregular outline.

## Numbers

| | Șona before | Șona after | Ploiești before | Ploiești after |
|---|---|---|---|---|
| Records / fill | 336 / 314 | 336 / 314 | 3071 / 509 | 3071 / 509 |
| Flat roofs, all | 314 | 73 | 672 | 205 |
| `skeleton` | 22 | 248 | 2306 | 2768 |
| `skeleton_cut` | 0 | 14 | 88 | 89 |
| `skeleton_single` | 0 | 1 | 0 | 4 |
| Solver errors (all solved by fallback 1) | 0 | 1 | 0 | 4 |
| Trusted roof colours | 63 (red 7, brown 9, grey 47) | 67 (7, 12, 48) | 711 | not compared |
| Build time (machine shared, so rough) | 39 s | 28 s | 81 s | 103 s |

| Fill outlines | Șona | Ploiești |
|---|---|---|
| Become rectangles | 232 of 314 (74 %) | 457 of 509 (90 %) |
| Rejected by the 10 % cut | 0 | 1 |
| Rectangle against old outline, IoU: median / 10 % value / minimum | 0.998 / 0.855 / 0.711 | 0.998 / 0.928 / 0.681 |
| Irregular outlines that get a pitched roof | 9 of 82 | 9 of 52 |

Colour of the 241 new pitched fill roofs in Șona: trusted red 6, trusted brown 11, **trusted grey 36**, neighbour grey 26, palette 162.

Overlaps of more than 1 m² between two fill outlines: Șona 3 before and 3 after, Ploiești 2 before and 1 after. None is more than 10 % of the smaller outline. The cut uses only **earlier** fill outlines, as the brief says.

## Pictures (read)

All in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-113/pics/`.

- Șona: `sona-base/` and `sona-new/` (`home`, `street`, `church`, `top`), `sona-new/big.png`, `sona-ortho-crop.png`.
- Ploiești: `ploiesti-base/` and `ploiesti-new/` (`home`, `block`, `irr`, `top`), `ploiesti-new/big1.png`, `big2.png`, `irregular-pitched-ortho.png`.

What is wrong:

- Șona: the large L-shapes and bands stay flat grey with window rows. They still read as blocks. This is most visible north of the church.
- Șona: many pitched roofs are grey, where the photo crop shows mostly red and brown roofs. The cause is the aerial colour, not the shape. This brief does not change it.
- Șona: almost all roofs are hipped. Real houses there often have gables. **Assumed** from the known gap of report 66; I cannot read the roof form from the crop.
- Șona: a few very small outlines become small pyramids.
- Ploiești: the change is small in the home view, because most fill outlines are small outbuildings. I saw no apartment block or hall with a new wrong pitched roof in the views that I read. I did not check all 466 new roofs.
- Ploiești: one commercial building at local (108, 593), 447 m², 17.5 m, gets a pitched roof. The photo shows a flat or very low red roof. This is the known limit of the tile colour hint (brief 44): a flat red roof is drawn pitched. The 17.5 m height also looks too high (**assumed**).

## Checks

- Șona, two builds: identical; only the `built` line differs.
- Mândra (fill off) and Oradea (fill on, no key): identical to a build of the branch start (`ebf551c`); only the `built` line differs.
- `pytest -q`: 795 passed, 31 skipped (22 min on a loaded machine).
- `TOWN=sona PORT=5186 pnpm e2e`: 174 PASS, 0 FAIL, exit 0. Some checks are skipped for Șona (Brașov links, address search).
- The first e2e run failed with a timeout: the landing test opens Brașov, and this worktree had no Brașov release. The second run used a link to the release of the main checkout. I removed the link after the run.

## Open

- The EUBUCCO `changes` text in the credits does not say that outlines become rectangles. ODbL asks to state changes. I propose to add it. I did not change it, because the brief does not name it.
- The key is not set for other towns.

## Proposed lines

Backlog:

- `[x] Brief 113: pitched roofs for fill buildings (eubucco_fill_roofs, contract v2.50); on for Șona.`
- `[ ] Fill roofs: state the rectangle outlines in the EUBUCCO credit line.`
- `[ ] Fill roofs: large L-shaped and joined fill outlines stay flat in Șona.`

Activity log (`### 2026-12-23 — Pitched roofs for fill buildings`):

- **Done:** key `eubucco_fill_roofs: pitched`; Șona flat roofs 314 to 73.
- **Hard:** a runner script without a `__main__` guard made the solver workers start the build again; the first build hung.
- **Decided:** rectangle first, then the normal roof rules. An irregular outline needs a trusted red or brown colour.
