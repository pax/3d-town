# Report 129: the orthophoto ground layer in all town scenes

Branch `brief-129`, local only. The 25 releases are in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-129/release/`, all built from commit `4cc4d85`. No push, no upload.

## Result

- Task 1 (audit item 5) is done. The aerial fit, the shift field, the lightness ranks and the neighbour votes use the buildings before the landmark, sign and mesh replacements. The ground photo shift uses the same outlines.
- All 25 towns of the scope have `ground_photo: true, ground_grade: neutral`. The layer is off at opening. No first view asked for `ortho.webp`.
- All builds passed. No building count and no height changed.
- The ranks and votes are one step more than the brief asked. A fit from stable outlines alone still changed unrelated roofs a little, because the ranks used the finished buildings.

## Table by town

| Town | ortho.webp bytes | Release bytes, old -> new | First view 1280 px, old -> new | Changed roof colours | Photo |
|---|---:|---:|---:|---:|---|
| alba-iulia | 1,433,320 | 11,617,357 -> 13,052,497 | 2,638,767 -> 2,639,326 | 0 | colour good; fit bad (some metres locally) |
| braila | 2,910,148 | 19,143,999 -> 22,055,896 | 2,591,631 -> 2,592,131 | 0 | colour good; fit varies by place |
| brasov | 1,306,344 | 43,064,670 -> 44,372,901 | 2,737,793 -> 2,738,194 | 455 | bad: haze, pale (strong) |
| calbor | 895,052 | 4,137,946 -> 5,034,807 | 1,631,727 -> 1,632,267 | 0 | bad: haze, pale |
| cluj | 1,588,766 | 16,376,571 -> 17,967,156 | 2,477,421 -> 2,477,940 | 89 | fair; east fit varies by place |
| craiova | 1,742,076 | 14,181,002 -> 15,924,813 | 2,477,791 -> 2,478,290 | 0 | good; gain at the limit 2.0 |
| fagaras | 1,343,140 | 13,596,059 -> 14,941,077 | 2,337,459 -> 2,338,036 | 233 | bad: haze, pale |
| galati | 3,118,986 | 19,968,380 -> 23,089,116 | 2,467,753 -> 2,468,255 | 0 | colour good; north fit varies by place |
| herculane | 1,639,698 | 12,824,434 -> 14,465,863 | 2,629,067 -> 2,629,546 | 0 | dark forest; no trusted fit (zero shift); gain at the limit 2.0 |
| hunedoara | 1,490,104 | 16,253,884 -> 17,745,175 | 2,586,879 -> 2,587,338 | 233 | bad: haze, pale |
| iasi | 3,818,268 | 25,593,890 -> 29,413,620 | 2,597,096 -> 2,597,676 | 364 | good |
| mandra | 927,956 | 5,069,926 -> 5,999,695 | 1,824,369 -> 1,824,895 | 0 | bad: haze, pale |
| miercurea-ciuc | 1,756,962 | 11,897,745 -> 13,656,446 | 2,297,549 -> 2,298,035 | 82 | fair; hard blue shadows |
| onesti | 1,857,426 | 8,546,722 -> 10,405,890 | 2,426,099 -> 2,426,594 | 0 | colour good; east fit varies by place |
| oradea | 145,860 | 3,018,751 -> 3,166,427 | 882,977 -> 883,530 | 0 | bad: pale, washed out |
| ploiesti | 1,513,052 | 14,423,983 -> 15,938,855 | 2,380,370 -> 2,380,909 | 0 | good |
| radauti | 1,802,770 | 12,646,825 -> 14,451,338 | 2,710,139 -> 2,710,642 | 0 | bad: hard dark shadows; 1 trusted fit of 3 |
| rasnov | 1,125,082 | 14,585,321 -> 15,712,995 | 2,230,537 -> 2,231,195 | 254 | bad: haze, pale (worst) |
| sfantu-gheorghe | 1,488,308 | 11,827,133 -> 13,314,577 | 2,375,449 -> 2,375,652 | 985 | fair: pale |
| sibiu | 1,609,022 | 17,437,837 -> 19,051,953 | 2,442,855 -> 2,443,813 | 1,365 | good |
| sighisoara | 1,593,274 | 18,015,656 -> 19,610,748 | 2,619,325 -> 2,622,060 | 88 | good |
| sona | 1,048,458 | 3,775,435 -> 4,825,706 | 1,445,368 -> 1,445,907 | 0 | bad: haze, pale |
| targu-mures | 2,204,910 | 22,332,335 -> 24,537,456 | 2,246,294 -> 2,246,489 | 539 | good |
| timisoara | 1,466,804 | 12,660,813 -> 14,131,747 | 2,346,648 -> 2,347,928 | 355 | colour good; north fit varies by place |
| viscri | 983,430 | 4,274,352 -> 5,260,099 | 1,643,112 -> 1,644,206 | 139 | bad: haze, pale |
| **total** | 40,809,216 | 357,271,026 -> 398,126,853 | | | |

Release bytes do not count `thumb.webp`. The old thumbnails are copied into the new releases. The first view grows by 200 to 2,700 bytes (compressed): the manifest names the photo and its source, and moved trees change some tiles. The largest first view is 2.74 MB (budget 3 MB).

## What changed, and why

A control build of the 13 changed towns used the old `build.py` and `aerial.py` with the new `town.yaml`. Each control release has the same buildings and geometry as the linked release. So the code changes since the old builds explain no difference; task 1 explains all of them.

- **Roof colours (13 towns).** brasov, cluj, fagaras, hunedoara, iasi, miercurea-ciuc, rasnov, sfantu-gheorghe, sibiu, sighisoara, targu-mures, timisoara, viscri. In brasov, cluj, fagaras, miercurea-ciuc and sighisoara no family changes and no colour moves more than 8 of 255: only the lightness ranks move. In the other towns the shift or the field moves, and some families change (sibiu 79, targu-mures 37, sfantu-gheorghe 32).
- **Fit shift (0.25 m).** iasi, sfantu-gheorghe, sibiu, targu-mures, timisoara.
- **Trees and yard green** move with the field: brasov, fagaras, hunedoara, iasi, rasnov, sfantu-gheorghe, sibiu, targu-mures, timisoara, viscri.
- **Three roof shapes.** A tile-coloured roof keeps its pitch or loses it with its colour (brief 44 and brief 113 rules): sfantu-gheorghe fids 2098 and 2126 (fill outlines), targu-mures `way/585976474`.
- The other 12 towns differ from their linked releases only in the photo, the manifest and the credits.

## Checks

| Check | Result |
|---|---|
| pytest, all, in two parts | 967 passed, 31 skipped |
| New unit test: two different landmark replacements | same shift, fit, field and unrelated roofs |
| Sibiu without the cathedral model (real build) | same shift, fit and field; 0 of 2,903 unrelated roofs differ in family, shape, colour or height |
| Same bytes: second build of sibiu | only `manifest.built` differs |
| e2e onesti, herculane, brasov, oradea, sibiu, viscri | 190, 190, 280, 174, 205, 191 passed; 0 failed (each log has some SKIP lines) |
| First view, 25 towns, 1280 and 390 px | no `ortho.webp` request |
| Pictures, 25 towns | looked at; see the verdicts |

The first build of sibiu and onesti failed (`stable` not passed to the tiled finish). Commit `4cc4d85` fixes it.

## Pictures

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-129/shots/`:

- `home-1.jpg` to `home-3.jpg`: each town at the home camera with `l=ortho:70`.
- `fit-1.jpg` to `fit-5.jpg`: the middle 300 m of each photo, with and without the roof edges. `zoom.jpg`: four doubtful places.

## Limits

- **Haze.** The neutral grade does not remove the veil of the pale flights: brasov, calbor, fagaras, hunedoara, mandra, oradea, rasnov, sona, viscri.
- **Fit.** A town photo has one shift (mean of three fits). The roofs use a shift field. Where the three fits disagree, the photo is some metres off: alba-iulia, braila, cluj, galati, onesti, timisoara. Herculane has no trusted fit.
- **Squares and roads** are drawn over the photo, so a large square shows the flat plaza colour. This is the viewer behaviour; this brief changes no viewer code.
- The fit verdicts come from the eye on the middle 300 m. They are not a measurement of the whole town.
- Scenes outside the scope with a ground photo or landmarks can change some roof colours on their next rebuild (task 1).

## Proposed backlog lines

- `[x]` Project audit item 5: aerial alignment separate from landmark edits (brief 129).
- `[x]` Orthophoto layer in all town scenes (brief 129). Waits for owner: upload.
- `[ ]` Town photos: try `aerial.ground_shift: field` where the three fits disagree (alba-iulia, braila, cluj, galati, onesti, timisoara, herculane).
- `[ ]` Town photos: a haze correction for the pale flights (brasov, rasnov, sona and others).
- `[ ]` Viewer: fade the plaza and road surfaces while the photo is on.

## Proposed log entry

### 2026-12-24 — Brief 129: photo layer in 25 towns, stable aerial fit

**Done:** the layer is in all town scenes, off at opening; 25 releases from `4cc4d85`; audit item 5. Ortho files total 41 MB.
**Hard:** a fit from stable outlines was not enough; the ranks also depended on the landmark set.
**Decided:** ranks and votes use the buildings before the replacements. Cost of the alternative: each landmark edit recolours other roofs a little.
