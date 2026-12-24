# Brief 128: Cetatea de Scaun a Sucevei, then the town Suceava

Owner, 2026-12-24. **Base:** `main`. **Branches:** `monument-cetatea-suceava` (part A), `brief-128` (part B). Local only.
Read: `.claude/commands/monument.md`, report `monument-cetatea-fagaras.md` (same method: solved cameras, OSM scale), `docs/specs/mesh-landmarks.md`.

## Part A: the fortress as a monument page `cetatea-suceava`

### Evidence
Pictures of the owner in `/Users/pax/xdev/l/3d-town/tmp/images/suceava/` (read only; measurement only; no known author for most; one has a stock watermark):

| Index in name order | File | Shows |
|---|---|---|
| 0 | 20240901_103226-plus.webp | drawn bird's-eye view on a board, names of the parts |
| 1, 2, 3 | Cetatea_de_Scaun_a_Sucevei18, 19, 21 | gate, bridge, the tower with the pyramid roof (before the restoration) |
| 4 | Cetatea_de_Scaun_a_Sucevei8 | **the ground plan** with the building phases in colour |
| 5 | Szucsáva… légi fotó | aerial view, after the restoration (2019): **the best view of the current state** |
| 6 | cetate-drona-1 | aerial view with the road and the car park |
| 7 | images.jpeg | aerial view in winter |
| 8 | s index.webp | aerial view **before** the restoration: shape only |
| 9 | stock photo | far aerial view with the town |

Facts from ro.wikipedia (secondary, no survey): inner fort 36 m (N, S) by about 40 m (E, W); its walls 1.5 to 2 m; square towers of 4 m; an outer wall 20 to 25 m from the fort, 15 m high above the floor of the moat (before 1476); a second wall of 2 m; seven semicircular bastions (NW, SW, S, SE, NE, two on the E side); moat about 10 m deep; an entrance bridge on two high stone piers, NE side; a counterscarp wall (E side stands, S side collapsed); the N side of the fort fell in 1684 and is not rebuilt. Coordinates 47.6449 N, 26.2703 E. LMI SV-II-a-A-05449. The sources on the page disagree about the wall thickness. Heights of the walls today are not published there.
Commons has a Romstorfer plan of 1901 and more photos (Category:Suceava_Capital_City_Fortress): a few requests are allowed; note author and licence of each file.

### Tasks
1. Rectify the plan (4) on the OSM outline. Say how far the two disagree. Solve the cameras of 5, 6, 8 and 9 against the plan.
2. Model the **current** state (after 2015): the inner fort with its ruined ranges and the courtyard, the covered tower, the outer wall with the bastions, the moat, the counterscarp, the bridge. The stepped, broken wall tops are the character of this place: no flat box walls.
3. Surroundings from OSM and the pinned terrain: the spur, the wood, the road, the car park, the museum building and the first houses.
4. Six to eight views with short Romanian captions. Credits and note as for Făgăraș: authors unknown, pictures not published.

## Part B: the town `suceava`, after the review of part A
A bare scene as in briefs 119 and 125 (region RO21; 1,124 OSM buildings and 94 % height-ready in the 1 km window; 9 % of the EUBUCCO area missing). Measure 1.5, 2 and 2.5 km. The fortress lies about 1 km east of the centre: choose the window that holds the centre, Mirăuți, the princely inn, Sf. Gheorghe (Sf. Ioan cel Nou) and the fortress. Put the fortress in as a lighter mesh (at most 8,000 triangles).

## Limits, checks, delivery
As in briefs 121 (part A) and 125 (part B). Report `docs/briefs/reports/monument-cetatea-suceava.md` and `128-suceava.md`. Scratch in `/Volumes/geana/NAS-devbox/3d-cities/work/monument-cetatea-suceava/` and `work/brief-128/`.
