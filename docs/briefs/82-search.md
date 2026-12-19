# Brief 82 — Search by address and name in the viewer

**For:** Sonnet. **Starts after brief 81 is merged into `main`.** **Folders:** `viewer/src/` (a new file `search.ts`; a few lines in `main.ts` and `index.html`), `viewer/src/style.css`, `viewer/tests/`, `viewer/scripts/e2e.mjs`, one report. Branch `brief-82` from local `main`: run `git checkout -B brief-82 main` first. No pipeline change, no contract change.

Owner, 2026-12-18: show the known addresses of each building. Brief 80 put addresses in `info.json` (Brașov: 1,456 of 5,710 buildings have one). This brief lets a visitor find a building by its address or name.

Read first: `CLAUDE.md`; `docs/specs/scene-contract.md` sections v2.21 and v2.23; `viewer/src/info.ts` (brief 80); the layers file of brief 81; `viewer/src/main.ts` `select()` and `revealAboveCard()`.

## Task

1. **Index** (in the browser, from files the viewer already loads): each building name (`buildings.json`, group names), each address in `info.json` (street + number), each POI name, and each layer feature title of `layers.json` (only for layers that are on). Fold case and Romanian diacritics (ă â î ș ş ț ţ), so that "piata sfatului" finds "Piața Sfatului". Build the index when `info.json` has loaded; until then, search names only.
2. **Match:** every word of the query is a prefix of a word of the entry; a house number must match exactly ("Republicii 12" does not find 120). Rank: exact name, then address, then POI, then layer feature; at most 8 results.
3. **UI:** one search field, reached by a button with a magnifier icon in the existing top controls, and by the key `/`. A result list under the field; arrow keys and Enter choose; Escape closes. A result calls `select()` with reveal, as a link does; a layer feature without a building opens its pin card. Romanian copy: placeholder "Caută o adresă sau un nume", empty result "Nimic găsit". Text as text only.
4. **Phone:** the field and the list fit a 390 × 844 screen with the keyboard open; the list does not hide the field. Also check the brief 80 card on the phone with a long "Date OSM" section (open in report 80): screenshot, and fix the card if the section pushes the Share button or the close button off screen.
5. **Measure:** index build time and memory for Brașov and Cluj (the largest `info.json`); search time for one query.

## Checks

`pnpm build`; `pnpm test` (unit tests for the folding, the number rule and the ranking); `TOWN=brasov pnpm e2e` and `TOWN=fixture pnpm e2e` with a new search step; first view unchanged (the search adds no download).

## Output

Report `docs/briefs/reports/82-search.md`: the measurements, screenshots (desktop result list, phone with keyboard, phone card with a long section), what you assumed, what you did not check, proposed backlog and activity lines.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/`. Another session works on the side column (the Info button) and first views in `main.ts`: keep your code in `search.ts` and add at most a few lines in `main.ts`; tell me in the report every line you changed outside `search.ts`. No new dependency. Start no detached process; stop only programs that you started, by process id. No push, no upload.
