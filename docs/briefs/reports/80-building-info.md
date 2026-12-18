# Report, brief 80: addresses and OSM details (`info.json`, contract v2.21)

Branch `brief-80`, on top of local `main` 6c7c7a4 (it holds 65748dc, brief 68 and brief 81). Not pushed, not uploaded.
Commits: ce63bbe writer, f84ad90 viewer card, 0b3d9b7 e2e, e4ae951 `building=yes`.

## Step 1: measurement (buildings in `buildings.json`; full builds, same pinned crops)

The address nodes were already kept: `features.py` `out["points"]` holds every tagged node of the crop. No change needed there.

| Town | buildings | address on outline | address only from a node | no address | with tags | with POIs | records |
|---|---|---|---|---|---|---|---|
| Brașov | 5710 | 720 | 736 | 4254 | 551 | 401 | 1681 |
| Sibiu | 1077 | 544 | 217 | 316 | 698 | 232 | 898 |
| Cluj-Napoca | 1795 | 728 | 447 | 620 | 719 | 602 | 1392 |
| Viscri | 449 | 64 | 7 | 378 | 82 | 19 | 95 |

"With tags": at least one allowlisted tag, `building=yes` not counted.

Measured problem in the v2.21 text: `building` is on the allowlist. `building=yes` is on almost every outline. The first build gave a record to 5709 of 5710 buildings (Brașov `info.json` 451 KB, 59.5 KB gzip). Decision: the writer drops `building=yes` (other values stay). Result: Brașov 280 KB. The spec text is unchanged; please add "`building=yes` is not copied" to v2.21.

## Sizes (`info.json`, gzip level 6)

| Town | raw | gzip |
|---|---|---|
| Brașov | 280035 | 43372 |
| Sibiu | 183257 | 22346 |
| Cluj-Napoca | 358466 | 64362 |
| Viscri | 10562 | 1541 |

It is outside the first view. Brașov first view at most 3 MB: 2.75 MB (e2e).

## Checks

- Two builds of Brașov: every file byte-identical; `manifest.json` identical except the `built` line.
- Against the Brașov release in the main checkout (built 2026-12-18 02:50): all `.glb` files and `buildings.json` identical. Only `manifest.json` (new `files.info`, `built`) and `info.json` differ.
- `uv run pytest -q` (alone, full): 550 passed, 30 skipped. It ran before the rebase onto 65748dc; the crash dialog may have opened once.
- `pnpm build`, `pnpm test` (61 passed), `TOWN=fixture pnpm e2e` and `TOWN=brasov pnpm e2e`: all passed after the final rebase. New e2e block 17 (address under title, OSM link, no console errors).
- Not run after the final rebase: pytest, and the Brașov build (pipeline files are unchanged between the pytest base and the final base).

## Screenshots (read all three)

`viewer/shots/info-outline.png`, `info-node.png`, `info-pois.png` (git ignores them; copies in `/Volumes/geana/NAS-devbox/3d-cities/work/info-80/`).
- outline: Biserica Neagră, address under the title; Date OSM open: second address, names, wikidata and wikipedia links, a museum POI with website.
- node: Casa Sfatului, address from a node (way has none).
- POIs: building with two POIs (Aldus, Starbucks).
Note: the first two are landmark groups. The POI list of a long card scrolls inside the card.

## Design choices and assumptions

- New code: `pipeline/pipeline/info.py`; `viewer/src/info.ts`; tests `pipeline/tests/test_info.py`, `viewer/tests/info.test.ts`. `main.ts`: 5 added lines (import, create, `load()` after the first view, `show()` plus `load()` in `renderCard`). `#card-addr` goes right after `#card-title`; brief 68 elements are not moved. A conflict with brief 68 in `main.ts` and `e2e.mjs` was solved by keeping both.
- Info is built in `build.py` before the tile split, handed over through `cfg["_info"]` (same way as `_aerial`), written by both release writers.
- An address needs `housenumber` and `street` or `place`. A tag set with only a street gives none.
- A node with `addr:*` and also a POI key gives both an address (if new) and a POI.
- A named node without any POI key becomes a POI; its `kind` is the first other tag, or absent. v2.21 says `kind` is always there: please relax.
- A piece takes the outline's address or tags only when it has none of its own (not key by key).
- Group card: record of the `main` piece; addresses and POIs of the other pieces are added (viewer side). Link "Vezi pe OpenStreetMap" uses the group id.
- Fixtures: `fixture/` (JS script) has an address (fid 1), a POI (fid 4), a wikipedia tag (fid 12). `fixture-py/` has the same three kinds (fids 1, 2, 5). `fixture-tiled` has no `info.json`.
- The viewer loads `info.json` when the first view ends or at once when a card opens.

## Not checked

Sighișoara, Oradea and the other towns (not built). EUBUCCO-only records (brief 70) get no tags. Phone layout of the card with a long Date OSM section. Node join order for very dense POI blocks (cap 20 reached?) not counted.

## Proposed lines

Backlog: `[x] Brief 80: info.json (contract v2.21): addresses, OSM tags, POIs on the card` and `[ ] v2.21 text: say that building=yes is not copied; kind is optional on a POI`.
Activity: 2026-12-19, Brief 80. Done: writer, card section, fixtures, e2e. Hard: `building=yes` made 5709 of 5710 records (451 KB) in Brașov. Decided: drop `building=yes` (280 KB); alternative was to remove `building` from the allowlist, which loses `church`, `government` etc.
