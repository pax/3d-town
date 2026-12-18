# Report 59 — Painted openings on the other Brașov landmarks

Branch `worktree-agent-a2412af596c9e02de`. Only `towns/brasov/overrides/landmarks.yaml` changed (plus this report). No code change in `landmarks.py`. No test budget changed.

## Done

| Model | What was added | Label |
|---|---|---|
| Casa Sfatului | `arc: 7` on the two portals; `arc: 5` on the 12 round lower windows and the tower slit | brief 52 values, only the head changed |
| Biserica Neagră | Dials: blue `#3F5C9A` with an ivory rim `#E6DAB8` (was `#2D3F78`, no rim); a red-brown square dial frame `#8A3B2A`, 3.6 m, behind each dial | Kosson photo; frame size and colours read from the photo, +-15 %; gold stars not drawn |
| Sf. Nicolae | West front: round portal, icon panel, 2 belfry windows, slit above the clock, 4 slits on the two front turrets | measured from 3 Commons photos, +-0.7 m |
| Poarta Ecaterinei | West face: 2 slit windows and a plaque; east face: 2 windows | measured (west +-0.3 m, east +-0.5 m) |
| Poarta Șchei | 2 inscription plaques on the west face, copied to the town face | west measured (+-0.3 m); town face **assumed** |
| Petru și Pavel | One dial and one round-headed window on the +u (street) tower face | existence measured; size and height **assumed** |
| Adormirea | West facade: triple window as one round field, 2 oculi, plaque on the tower | measured from one photo that I **assume** shows this church; not seen in a picture (hidden by the parish house) |
| Turnul Alb | Town face: 4 windows and a door | aerial photo, +-1 m; door height assumed |
| Turnul Negru | 3 rows of 2 arrow slits on each of the 4 faces; each row follows the lean of the shaft | 2 rows on 2 faces measured; the low row and the other 2 faces assumed |

Photos (Wikimedia Commons, local copies in `research/landmarks-11/photos/`, `research/landmarks-17/photos/`, `research/photos/`; nothing copied into the repository). The file names and licences are in the YAML comments of each model. Licences used: CC0 (Whitepixels), CC BY 4.0 (Chainwit.), CC BY-SA 4.0 (Antimuonium, Yair-haklai, Mihai Raducanu), CC BY-SA 3.0 ro (Brigaela, Kosson).

## Left (not done)

- Bastionul Țesătorilor: photo shows small loopholes on the tower walls. The tower frames need a world-to-ring mapping; no time. The ring walls vary in height.
- Casa parohială: no photo available locally, and no fetch made.
- Sf. Nicolae nave, chapels and apse: no clear photo of a face, and the apse outline is a curve (flat quads would float or sink). The east turret is buried in the apse roof by the model, so I removed its windows.
- Turnul Alb hill side (round ring) and the bartizan windows.
- Petru și Pavel: the second dial (adjacent face, I cannot tell which); nave walls.
- Adormirea: belfry arches, side walls.
- Home-view picture of Piața Sfatului: see "Pictures".

## Sizes

Triangles (live build, before = same build without the new YAML keys):

| Model | Before | After |
|---|---|---|
| Casa Sfatului | 963 | 997 |
| Biserica Neagră | 1,177 | 1,193 |
| Turnul Alb | 200 | 211 |
| Turnul Negru | 30 | 78 |
| Poarta Ecaterinei | 514 | 524 |
| Sf. Nicolae | 990 | 1,014 |
| Poarta Șchei | 348 | 356 |
| Petru și Pavel | 364 | 381 |
| Adormirea | 280 | 299 |
| Bastion, casa parohială | 450, 182 | unchanged |

Total +211 triangles. I did **not** measure gzip bytes for each model (the landmarks are inside the tile and overview files). Brașov `overview.glb`: 5,652,428 B → 5,660,308 B (+7,880 B raw); gzip level 6: 1,536,354 → 1,532,603 B (the drop is noise from the different byte order; there is no real gain). Tile files: three tiles grew by 1.8 to 9 kB raw.

First view of Brașov (`PROD=1 node scripts/first-view.mjs brasov,brasov-base --size 1280x800`, built viewer, 3 runs): new **2.75 MB** settled (+3.28 MB late), baseline 2.75 MB. The limit is 3 MB. Two earlier runs showed 6.03 MB "OVER" for the new build with 9 tiles in the first view. The totals were the same (6.03 MB = 2.75 + 3.28). The cause is load order under a machine load average above 20 (other agents run). I could not reproduce it in three later runs. Treat the first-view figure as 2.75 MB, and note that it depends on timing.

## Checks

1. Two Brașov builds: identical except the `built` line of `manifest.json`. Oradea built here: identical to the main checkout except `built` (and `thumb.webp`, which my build does not make).
2. Full `uv run pytest -q` after the last change: see the line at the end of this report.
3. `pnpm test` and `TOWN=brasov pnpm e2e`: see the line at the end.
4. Pictures, `/Volumes/geana/NAS-devbox/3d-cities/work/openings-59/`, before and after, same camera: `nicolae/west-*.png`, `nicolae/east-*.png`, `ecaterinei/w-*.png`, `ecaterinei/e-*.png`, `schei/w-*.png`, `schei/e-*.png`, `alb/town-*.png`, `negru/e-*.png`, `negru/n-*.png`, `petru/e-*.png`, `adormirea/w*-*.png`. I read the "after" pictures of Nicolae west and east, Ecaterinei west and east, Șchei west, Alb, Negru east, Petru, Adormirea.
   - Notes: the Șchei plaques were nearly invisible in the first build (`#B9A57C` on `#D8BE86`); I darkened them to `#A8905F` and did **not** look at the picture again. The Ecaterinei pictures cut off the lower half of the gate (the camera centre logic of `shot-at.mjs` targets the centroid). The Adormirea facade is not visible from any street camera I tried; the openings there are **not verified** in a picture. The Petru și Pavel window sits on the gable roof surface in the picture (the tower face is flush with the roof end).
   - The pictures were made with `ZOOM_MAX` raised from 8 to 80 in `viewer/src/hash.ts` on my machine only. I reverted it (`git checkout`). With the committed limit of 8 the camera is about three times too far for street pictures. The brief 52 pictures were closer, so the limit probably changed after brief 52.
   - No home view of Piața Sfatului and no montage with a photo: not made.

## Text for `docs/specs/landmarks.md` (§25, add)

> Brief 59: `arc: 7` on the Casa Sfatului portals, `arc: 5` on its lower windows and tower slit. Openings added to Sf. Nicolae (west front), Poarta Ecaterinei, Poarta Șchei (plaques), Petru și Pavel (one dial and window), Adormirea (west facade, not seen in a picture), Turnul Alb (town face), Turnul Negru (arrow slits; one coordinate for each row, because the shaft leans 0.0285 m per metre). Black Church dials: blue disc, ivory rim, red-brown square frame as an `openings` quad with `offset: 0.03`. Not done: Bastionul Țesătorilor, casa parohială, nave and apse of Sf. Nicolae, hill side of Turnul Alb. Labels are in the YAML comments.

## Backlog and log lines

- Backlog, "Windows, left": Brașov landmarks done except Bastionul Țesătorilor and casa parohială (brief 59); left also the Sighișoara churches and wall towers.
- Log: 9 Brașov models, +211 triangles, +7.9 kB raw in the overview. A first-view run can show 6.03 MB instead of 2.75 MB when the machine is loaded; the totals are equal (progressive load order). The viewer `ZOOM_MAX` of 8 is too low for street pictures of tiled towns.

## Not verified

- The Adormirea facade (hidden behind the parish house in every view), the Petru și Pavel window height, the Șchei plaque colour after the change.
- That the Adormirea photo shows this church (assumed).
- Which face of the Șchei photos is which beyond the file name "from the west" (I used that name).
- gzip bytes for each model.

## Test results (after the last change)

- `uv run pytest -q` alone: 537 passed, 30 skipped (1,272 s).
- `pnpm test`: 56 passed. `TOWN=brasov pnpm e2e`: ALL PASSED.
