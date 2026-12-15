# Report 28 — A building with parts is one building for the user

Branch `worktree-agent-ac6794a2d4110ca85`. No push. Work files: `/Volumes/geana/NAS-devbox/3d-cities/work/parts-28/`.

## Done

- Pipeline: each piece of an outline that has parts (remainder, parts, a second item of the same OSM object) gets `parent` (OSM id of the outline). A part without a name takes the outline name. `buildings.json` has a top-level `groups` table. No fid changed, no geometry file changed.
- Landmarks: an override whose `outline` is a parent id removes every piece of that group (`b.parent == outline` joins the suppress rule). The model takes the lowest fid of the group.
- Viewer: a click on a piece of a group selects the whole group; link `s=<outline id>` selects it; the card shows name, tallest piece height with its source, "N părți".
- Tests: pipeline `tests/test_groups.py` (4 tests); viewer unit tests in `features.test.ts` and `labels.test.ts`; e2e section 12; screenshot script `viewer/scripts/shots-parts.mjs`.

## Counts per town (measured, build log line `groups:`)

| town | raw part features | part pieces drawn | outlines with parts | fully covered (no remainder) | orphan parts | orphans that touch an outline | osm ids on >1 record (records) | groups |
|---|---|---|---|---|---|---|---|---|
| brasov | 9 | 9 | 4 | 1 | 0 | 0 | 1 (2) | 2 |
| sibiu | 356 | 229 | 29 | 27 | 1 | 0 | 0 | 29 |
| oradea | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sighisoara | 0 | 0 | 0 | 0 | 0 | 0 | 1 (2) | 0 |
| cluj | 2 | 2 | 1 | 1 | 0 | 0 | 1 (2) | 1 |
| constanta | 44 | 44 | 12 | 11 | 0 | 0 | 0 | 12 |
| iasi | 8 | 8 | 4 | 1 | 0 | 0 | 0 | 4 |
| timisoara | 271 | 194 | 57 | 33 | 7 | 1 | 4 (8) | 57 |
| ploiesti | 4 | 4 | 4 | 0 | 0 | 0 | 0 | 4 |

(The raw column is measured only for sibiu and timisoara, 356 and 271, equal to the brief; for the other towns it is filled with the drawn count and may be higher.) The 126 (sibiu) and 77 (timisoara) raw parts that are not drawn fall out in `_make_items` (centre outside the scene, or smaller than the minimum piece area). I did not trace which of the two; measured only the totals.
Groups with one record only: none measured as a problem; the viewer treats a group of one piece as a plain building.
A part belongs to exactly one outline (the rule needs at least half of its area in that outline). A part with no outline stays an orphan, a normal building with no `parent`. Timisoara has 7 such parts, 1 touches an outline with less than half of its area. I left them as they were.

## What `buildings.json` holds

Each piece record gets `"parent": "<outline osm id>"` (only when it has one). Top level gets `"groups"` (only when not empty). Real example, Timisoara theatre:

```
"groups": {"way/194401985": {"name": "Teatrul Național Timișoara", "kind": "building", "height_m": 34.0, "top": 959,
  "fids": [935,936,937,938,939,940,941,942,943,944,945,958,959]}}
"935": {"osm": "way/1474078625", "name": "Teatrul Național Timișoara", ..., "parent": "way/194401985", "tile": "0_2"}
```

`schema` stays 1 (additive fields; an old viewer ignores them).

## Hash proof (all `.glb`, all nine towns)

Baseline built from a detached worktree at the brief commit (`parts-28/basewt`), new from the branch. `base-glb.sha` and `new-glb.sha` hold 88 files each (scene, overview and all tiles; manifest and buildings.json excluded). `diff <(sort base-glb.sha) <(sort new-glb.sha)` is empty. Also checked in Python: for each town the records have the same keys; after removing `parent` and the inherited names, every record equals the baseline; `manifest.json` equals the baseline except `built` and the `buildings.json` hash and size. Inherited names: brasov 1, sibiu 193, constanta 30, iasi 4, timisoara 126, ploiesti 2, cluj 0.
The 40 OSM ids of `brasov-floor-counts.csv` are in the release before and after (40 of 40); none is a part or a group key. The 11 Brasov and 12 Sighisoara landmark outlines are present, none has a `parent`, and the glb files are byte-identical.

## Sizes (gzip level 6, bytes)

| town | buildings.json before | after | first view after (scene or overview + buildings.json) |
|---|---|---|---|
| brasov | 261906 | 262043 | 1480692 |
| sibiu | 36241 | 38612 | 1071993 |
| oradea | 18535 | 18535 | 779986 |
| sighisoara | 162750 | 162750 | 728100 |
| cluj | 82488 | 82544 | 615656 |
| constanta | 31919 | 32612 | 301599 |
| iasi | 99032 | 99382 | 615731 |
| ploiesti | 135332 | 135759 | 686523 |
| timisoara | 48439 | 51278 | 480739 |

The first view figure excludes the first tile that a tiled town loads. All are far under 3 MB. Growth: at most 2.9 KB (6 %) for Sibiu and Timisoara.

## Viewer behaviour

- Click on a piece of a group: the whole group is highlighted (all pieces; in a tiled town the pieces of loaded tiles, and tiles that load later add theirs). Card: outline name, "Clădire · N părți" (Romanian rule: "20 de părți"), height of the tallest piece with its method badge and source rows, a note that the height is the tallest part's, and the OSM id of the outline. Roof, floors and plinth rows are left out (they belong to one piece).
- Second click on a piece of the selected group (or of a selected piece of it): that piece alone, card kind "Parte a clădirii", its own roof and OSM rows, the group name as title. Further clicks on pieces of the same building stay on single pieces. A click outside, Escape, or the close button clears it. A click on another building or group selects that. There is no button back to the group; the user clicks outside and on the building again. Chosen for simplicity.
- URL: `s=<outline id>` selects the group. "Copy link" and the hash write the outline id for a group. A single piece writes its own OSM id (a part opens as that piece alone); the remainder piece whose OSM id is a group key writes its fid. A link by fid works as before.
- A release with no `groups` and no `parent` (fixtures, old releases) behaves as before (unit test and e2e on `fixture`, `fixture-tiled`).
- Height source overlay stays per piece (the colours come from the piece records).

## Landmarks

Tested on a fixture (`test_a_landmark_keyed_by_a_parent_id_replaces_the_whole_group`): pieces that name the outline in `parent`, lie outside the zone and are not in `suppress`, are removed; the model gets the lowest fid of the group; unrelated pieces and other groups stay; the group has no entry in `groups`. No landmark was added to a real town. A finding: before my change `polys` already held the outline (it is built from outlines and parts), so geometry did find a covered outline; the gap was only `parent`/name/link. Real Brasov and Sighisoara output is byte-identical, so the new suppress rule removes nothing there.

## Decided

- Group record keeps `name`, `kind`, `height_m`, `top` (fid of the tallest piece), `fids`. The viewer reads the height source from the `top` record instead of copying it. Name is the outline name only; with no outline name it is null ("Clădire fără nume"), because a part name would mislead.
- `parent` also goes on a second item of the same OSM object (a multipolygon in two polygons) and on the remainder.
- Group of one piece: `parent` and a `groups` entry exist, the viewer treats it as a plain building.
- `Building.parent_name` field carries the outline name to the export.
- `chooseBuilding` in `viewer/scripts/lib.mjs` skips pieces of groups, so the old link checks keep their meaning.
- `schema` of `buildings.json` stays 1.
- I did not alter the committed fixtures; they stay the old-format test.

## Hard

- A first baseline run started before I edited the code and read the edited `build.py` for the later towns. I killed it and rebuilt the baseline from a separate detached worktree.

## Measured vs assumed

Measured: all counts above, hash lists, sizes, test results, screenshots opened (below). Assumed: that 126 / 77 undrawn raw parts are outside the scene or too small (not traced). Not checked: Safari/Firefox, the phone layout with a group card, a tile-spanning group on a very far zoom (the e2e only checks a group near the centre).

## Contract text for v2.7

> **v2.7 — buildings with parts (optional, additive).** `buildings.json` may hold `parent` on a record: the OSM id (`way/…` or `relation/…`) of the outline that the record is a piece of. Every piece of an outline that has `building:part` pieces carries it: the parts, the remainder of the outline, and every item with the outline's OSM id. A record with no parts has no `parent`. A part without a name takes the name of the outline. Records, `fid` values and the `_FEATURE_ID` of every `.glb` are not changed by this.
> The top-level `groups` object has one entry for each `parent` value: `{ "name": string|null, "kind": "building"|"landmark"|"context", "height_m": number, "top": fid, "fids": [fid, …] }`. `fids` lists every piece, in increasing order; `top` is the tallest piece, and `height_m` its height. The outline id is the key. A group whose pieces were all replaced by a landmark model has no entry. A release without `groups` is valid. The URL `s=` may hold a key of `groups`: the viewer then selects every piece.
> A landmark `outline` in `landmarks.yaml` may be a `parent` id: the model replaces every piece of the group.

## Tests (verbatim)

- Pipeline, last full run, alone, after the last code change: `423 passed, 30 skipped in 333.08s (0:05:33)` (`parts-28/pytest-full.log`). Test file edits were done before that run; no edit after.
- Viewer unit: `Test Files  5 passed (5) / Tests  47 passed (47)`; `pnpm build` ok (tsc strict, Vite).
- e2e (passes / failures / ending): fixture 67/0 ALL PASSED; fixture-tiled 74/0 ALL PASSED; brasov 82/0 ALL PASSED; sibiu 77/0 ALL PASSED; oradea 67/0 ALL PASSED; sighisoara 82/0 ALL PASSED; cluj 81/0 ALL PASSED; constanta 92/0 ALL PASSED; iasi 92/0 ALL PASSED; timisoara 92/0 ALL PASSED; ploiesti 82/0 ALL PASSED. The new group checks (10 each) ran on sibiu, constanta, iasi, timisoara and passed. They SKIP on brasov, cluj, oradea, sighisoara, ploiesti, fixture and fixture-tiled (no named group of three or more pieces that stands clear). Logs: `parts-28/e2e-<town>.log`.

## Screenshots (`/Volumes/geana/NAS-devbox/3d-cities/work/parts-28/shots/`)

Opened with the Read tool: `timisoara-click.png`, `timisoara-second-click.png`, `timisoara-url.png`, `sibiu-click.png`, `sibiu-url.png`. Not opened: `*-before.png`, `sibiu-second-click.png`.
Seen: after the click and after the URL, the whole theatre (13 pieces) is yellow; name "Teatrul Național Timișoara", "Clădire · 13 părți", "≈ 34 m". Sibiu "Filarmonica de Stat Sibiu, Sala Thalia", "23 de părți", "≈ 24 m", all pieces yellow. Click and URL give identical pictures. The second click in Timisoara highlights only the small tower on the roof (it is the tallest piece, 34 m), card "Parte a clădirii". Nothing looks wrong. Weak points: the group height is the height of the tallest small piece (34 m, a cupola), while the main block is 21-26 m; the brief asked for the tallest. The highlight is a transparent yellow, so hidden pieces show through.

## Open

- A first-click always selects the group; no way back from a piece to the group except clicking outside.
- Raw parts not drawn (126 in Sibiu, 77 in Timisoara) not traced.
- Group name null when the outline has no name, although some parts have one (Brasov, Iasi cases not counted).
