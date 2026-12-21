# Brief P02 — Historical photos: viewer layer

**For:** Sonnet, after brief P01 is merged. **Folders:** new `viewer/src/photos.ts` and its test, small hooks in `main.ts`, `hash.ts`, `types.ts`, `style.css`, `index.html`, `viewer/scripts/e2e.mjs`, one report.

Read first: contract v2.34, v2.23, v2.30; `viewer/src/layers.ts` (pins, menu row, cards), `viewer/src/camera.ts`, `viewer/src/hash.ts`; report P01.

## Work

1. **Load** `photos.json` after the first view, like `layers.json`. A failure or a missing file leaves the viewer as it is today.
2. **Menu row** "Fotografii istorice" with the count, and below it "n fără loc cunoscut" when n > 0. Link key `l=photos`; a town without photos ignores it.
3. **Place markers** with the number of photos: standing, lost, approximate. **Camera markers**: a point and a view cone on the ground, `fov` or 50°, about 40 m long (assumed; adjust it by eye). An assumed or derived value has a lighter cone. Keep the cone readable on a slope. A photo with both positions shows a thin line from the camera point to the subject while it is open. A photo whose own subject has no place record gets a marker at the subject too; photos on one building share one marker. The cones never reach the first view budget.
4. **Cards.** A place marker opens a list of its photos, oldest first, undated last ("fără dată"). A building card has the section "Fotografii istorice (n)". A row opens the photo: title, date text, places as links, author, credit, licence, and "Imaginea nu este încă disponibilă". Approximate positions say "poziție aproximativă". A lost place says "dispărut", with the year when known.
5. **"Privește în direcția fotografiei"** on a photo with a bearing: the camera turns to that bearing at the lowest tilt, with the centre a little in front of the camera point. The scene camera is orthographic: this gives the direction, not the exact picture. Do not add a perspective camera.
6. **Link key `f=<photo id>`** opens a photo. Encode it: a code can hold an apostrophe (`1_SLM_0022_anii'70`). An unknown id is ignored.
7. Texts from the catalogue are data: write them with `textContent`, never as HTML. A `url` passes `safeHttp`.
8. **Demo positions**: the line on the screen, the card text and the style by contract. The line must also stand on the phone and must not hide other controls.
9. **Tests:** unit tests for sorting, the cone direction, the link round trip; e2e on `fixture-tiled` for the switch, a marker click, the building card section, a camera photo, `f=`. The existing e2e passes on `fixture` and `fixture-tiled`.

UI text is Romanian: short sentences, one term for each concept ("fotografie", not "poză" or "imagine", for the record).

## Output

Screenshots at 1280×800 and 390×844: fixture with cones, Brașov (the P01 release) with the layer on, the Olimpia card (13 photos), a lost place. Look at each. Report `docs/briefs/reports/P02-photos-viewer.md` with the first-view size before and after (budget 3 MB).

## Rules

Work in your own git worktree on branch `photos-p02`, made from `main`. Do not edit `docs/backlog.md`, `docs/activity-log.md`, other specs, or anything in `/Users/pax/devbox/pixeldust` (another team; read only). `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; never stop a process that you did not start. No push, no upload, no downloads. Do not copy a release into the main checkout. Stage only the paths that you changed. Stop and ask when a step needs a change of the contract.
