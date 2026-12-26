# Report, brief 153: a search bar that is always visible (trial)

## Summary

Two variants are behind a switch. Without the switch the page is as before.

- `?bara=1`: a line under the town name and its links.
- `?bara=2`: a line at the bottom centre, above the credit line.
- `?bara=0` turns the switch off. The browser keeps the value for the session.

Both use the box of `viewer/src/search.ts`: the same field, list, keys and data loading. There is no second search code.

## Recommendation

Take variant 1. It reads as part of the title of the sheet, and its list opens downward into free map, while the bottom centre is already used by the credit line, the toast and the signs to the next scene. Variant 2 needs rules that move it away from the legend, the card, the layer menu and the trail list, so it does not stay at one place.

## What changes with the switch

- The bar replaces the magnifier button above 700 px. At 700 px or less the button stays.
- The list shows while the field has the focus. Escape closes it. `/` focuses the field.
- Placeholder: "Caută o stradă sau un loc".
- Variant 1: the card starts under the field, not at a fixed 68 px. It now also starts under the scene links.
- Variant 2: the toast moves up. The free map area ends above the field. The field moves aside when a menu or a card is near it in a narrow window.
- Over a neighbour scene, the field changes the scene first, as the button does (checked with a click and with `/`, Mamaia to the port).

## Faults and limits

- Variant 1: the card has about 60 px less height when the town has scene links.
- Variant 2: the list opens upward, so the best result is the farthest from the field.
- Variant 2: the field is hidden while the trail list is open in a window of 960 px or less.
- The field shows the last typed text after a choice.
- Old overlaps that this trial did not change (seen with and without the field in variant 2): the card and the layer menu lie over the scene links; at 760 px the legend touches a credit line of two lines.
- Street names on the map can be out of date about the place of the field until a menu or the window changes (assumed, not seen).

## Not checked

- A real phone or tablet, and a screen reader. The labels are in the markup (`role="search"`, `aria-label`, combobox).
- Firefox and Safari. All pictures are from headless Chromium with software GL.
- Tab to the field while the view centre is over a neighbour scene.

## Checks

- `tsc --noEmit`: clean. Vitest: 289 tests pass.
- e2e without the switch: `fixture` passes all checks; `brasov` passes all checks (354 PASS lines, no FAIL). Both runs include section 153.
- `scripts/e2e.mjs`, section 153: field and button, no street data before the first focus, `/`, the list, Escape, a result and the card, the session, a 390 px window.

## Pictures

In `/Volumes/geana/NAS-devbox/3d-cities/work/brief-153/pics/`. Name: `bara<1|2>-<scene>-<size>-<inchis|lista>.png`.

- Scenes: `brasov` (opening look: Rețea with the orthophoto), `retea`, `normal`, `lut`, `yogyakarta`, `mamaia` (joined), `ortho` (Mamaia from close).
- Also: `fisa-legenda`, `legenda`, `straturi`, `lista-trasee`.
- Scripts: `shots.mjs`, `shots-more.mjs`, `check-joined.mjs` in `work/brief-153/`.
