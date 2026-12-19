# Report 82 — Search by address and name

Branch `brief-82` (from local `main`). Code: `viewer/src/search.ts`, `viewer/tests/search.test.ts`, a search step in `viewer/scripts/e2e.mjs`.

## What it does
- Index in the browser: building names and group names (`buildings.json`), addresses and POI names (`info.json`), titles of features of the layers that are on (`layers.json`). Folding: NFD, no combining marks, lower case (ă â î ș ş ț ţ all work).
- Match: every query word is a prefix of an entry word. A query word that starts with a digit must equal a word ("republicii 12" does not find 120; "12" does not find "12A" as a prefix, but "12/A" splits into 12 and a, so it matches).
- Rank: exact full text first, then name, address, POI, layer feature; shorter text first; at most 8.
- UI: magnifier button in `#controls` (made by `search.ts`, inserted before the share button), key `/`, field and list in a panel under the top right, arrows, Enter, Escape, click. Copy: "Caută o adresă sau un nume", "Nimic găsit". All text through `textContent`.
- A building result: centre the view on the building, then `select(fid, true, group)` (as a link does). A piece of a group selects the group. A layer feature without a building: centre on the pin, close the building card, open the pin card.
- Until `info.json` and `layers.json` load, only names are indexed. The first open of the field loads both files (they load after the first view anyway), then rebuilds the index. The search adds no download to the first view.

## Measurements (headless Chromium, software GL, dev server; median of 10 or 30 runs)
| Town | buildings | info records | entries (name / addr / poi) | index build | heap after index | search time |
|---|---|---|---|---|---|---|
| Brașov | 5,710 | 1,681 | 2,305 (152 / 1,572 / 581) | 4.8 ms (first run 4.0) | +740 KB | 0.2 ms; "strada" 0.9 ms |
| Cluj | 1,795 | 1,392 | 3,022 (337 / 1,457 / 1,228) | 3.7 ms | +830 KB | 0.3 ms; "strada" 0.6 ms |

Heap: `gc()` before and after the first open, with `info.json` and `layers.json` already loaded; the delta is the index and the DOM of the field. Layer entries for Brașov come on top when layers are on (not in this table; the build of them is inside the 5.5 ms the page measured on first open). Queries: "republicii 12", "piata sfatului", "sfat", "strada", "a".

## Checks
- `pnpm build`: pass. `pnpm test`: 81 pass (new `tests/search.test.ts`: folding, number rule, ranking, index, layers).
- `TOWN=fixture pnpm e2e`: ALL PASSED. `TOWN=brasov pnpm e2e`: ALL PASSED. New step 19: `/` opens, miss gives "Nimic găsit", Escape closes, an address is found and Enter selects a building with that address on screen, a name is found and selects.
- Brașov data for the e2e and the shots: `viewer/public/towns/brasov` copied from `/Volumes/geana/NAS-devbox/3d-cities/work/layers-81/brasov-b/` (it has `layers.json`; the main checkout's Brașov had none). Cluj copied from the main checkout. Neither is committed (git ignores them).

## Screenshots (`/Volumes/geana/NAS-devbox/3d-cities/work/search-82/82-shots/`)
- `desktop-results.png`: "piata sfatului" on Brașov, 1280 × 800.
- `desktop-results-street.png`, `desktop-nothing.png`.
- `phone-keyboard.png`: 390 × 500 (visible height with a keyboard), list bottom at 414 px, field at 16 to 56 px: the list does not hide the field and ends above the bottom.
- `phone-card-long.png`, `phone-card-long-scrolled.png`: card 390 × 844, building with a 42-row "Date OSM" section (many POI rows).

## Card fix on the phone
Defect found: the close and share buttons of the card were `position: absolute` inside the scrolling card, so after a scroll they left the screen (measured: close button at y = -278 px). Fix: both are now `position: sticky; float: right` with a panel background, so they stay at the top of the card while it scrolls (measured: y = 424.8 px before and after the scroll). The card height (46vh) and the Share button position when not scrolled are unchanged.

## Lines changed outside `search.ts`
- `viewer/src/info.ts`: `createInfoCard` returns `map: () => InfoMap | null` too (the search reads the loaded info). 1 line.
- `viewer/src/main.ts`: `import { createSearch }` (1 line); a block of about 14 lines before `// ---- go ----` that calls `createSearch` with `openBuilding` and `openPin`; 2 lines in the `__town` hook (`search: searchCtl`, with a comment).
- `viewer/src/style.css`: a block of search rules appended at the end (about 9 lines); the two `#card-close` and `#card-share` rules (lines 51 and 52) changed as above.
- `viewer/scripts/e2e.mjs`: step 19 added before `finally`; the check "all buttons have an accessible name" changed from `names.length === 11` to `>= 11` (the search adds a button; the other session adds or removes buttons too).
- `viewer/index.html`: not changed. The button is made in `search.ts`.

## Assumed
- The search button goes before the share button; the panel covers the town button while it is open (same right edge as the layers menu).
- Layer features in the index come only from layers that are on at the time of the last rebuild; the rebuild runs when the field opens or when `info`/`layers` finish loading, not when a layer is switched while the field stays open.
- "Exact name" means the folded full text equals the folded query (also for an address or a POI).
- An address result shows the building name as its second line when the building has one.

## Not checked
- A real phone keyboard (iOS or Android): the keyboard was simulated with a 390 × 500 viewport; `visualViewport` resize sets `--vvh`, but I did not test on a device.
- Layer entries through the UI (Brașov `layers.json` build `brasov-b` was used for the load only; the e2e step does not turn layers on). The layer-entry logic is covered by a unit test only.
- Screen readers: roles are set (combobox, listbox, option, `aria-activedescendant`); not tested.
- Memory of layer entries for a layer with thousands of features.
- First view unchanged: not measured with the budget numbers; the search code runs a button and listeners only. The code adds about 5 KB to the main chunk (not measured exactly).

## Proposed lines
- Backlog: `[x] Search by address and name (brief 82)`. `[ ]` Rebuild the layer part of the index when a layer switch changes while the field is open. `[ ]` Test the search with a real phone keyboard.
- Activity log: "Brief 82: search in the viewer. Index of 2,305 entries (Brașov) builds in 4.8 ms, +740 KB heap, 0.2 ms a query. Card close and share buttons were absolute inside a scrolling card and left the screen on a long card (y = -278 px); now sticky."
