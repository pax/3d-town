# Brief 68 — A selected building is visible; a failed tile loads again

**For:** Sonnet. **Folders:** `viewer/src/`, `viewer/e2e/` (or the folder of the Playwright checks), `viewer/index.html` and its CSS, one report.

Read first: `docs/reviews/2026-12-18-project-audit.md` findings 3 and 4 and its pictures `normal-1000.jpg`, `normal-390.jpg`, `landscape.jpg`; `viewer/src/main.ts` (`revealAboveCard`, `screenOf`, the hash handling); `viewer/src/town.ts` (`TileLoader.start`, `update`, `pump`).

## Part A — selection reach (audit finding 3)

Measured by the audit: `#t=brasov&s=way/272864769` at 1000 × 750 selects the right building, but its roof is at about (1496, −519), outside the view. At 390 × 844, `#t=brasov&s=way/272883913` puts the roof at x = −25, and the card covers Share and Info. At 844 × 390 both buttons are off screen.

1. **A link with `s=` and no camera:** centre the view on the selected building before the tiles are requested, on all layouts (today only the phone layout pans, and only vertically). Keep the zoom of the home view unless the building does not fit.
2. **A link with `s=` and a camera:** keep the camera. If the building is outside the free map area, show a small "Arată clădirea" action on the card that moves the view to it.
3. **Free map area:** the map minus the card (bottom sheet on the phone, side card on the desktop) and minus the top bar. Change `revealAboveCard` to pan in x and y into this area, on every layout.
4. **Share on the card:** add one Share button to the card's header row, next to the title. It shares the same link as the main Share. Change nothing else in the card layout (another session, ro3d-meta0, adds an info section to the card in brief 80).
5. **e2e checks** at 1000 × 750, 390 × 844 and 844 × 390, on Brașov with the two links above: the projected roof point is inside the free map area; the Share action of the card is hit-testable (`elementFromPoint` at its centre returns the button).

## Part B — tile retry (audit finding 4)

Today a failed tile stays `failed` with its rejected promise in `promises`, and `update` queues only `idle` tiles. One failed request removes the detail for the session.

1. On failure: clear the promise, keep the overview, and retry after a delay (for example 2 s, 4 s, 8 s), at most three times. After the last failure, mark the tile `failed` and show a short toast in Romanian with a "Reîncearcă" action that resets the failed tiles to `idle`.
2. e2e checks: (a) the first request of Brașov tile `2_2` fails, the second succeeds: the tile becomes ready without user action; (b) every request of that tile fails: the overview stays, the toast shows, and the view keeps working.

## Output

Report `docs/briefs/reports/68-selection-reach-and-tile-retry.md`: the change, the e2e results on Brașov and on `fixture`, screenshots of the three viewports after the fix (`viewer/shots/` or the work folder, look at each), and what you did not check. `pnpm build`, `pnpm test`, `TOWN=brasov pnpm e2e` and `pnpm e2e` must pass. Commit on branch `brief-68`.

## Rules

No change to the scene contract, to `pipeline/`, to `docs/specs/`, `docs/backlog.md` or `docs/activity-log.md`. No new dependency. Use a dev server port other than 5173 (5185). Stop only programs that you started, by process id. No push, no upload.
