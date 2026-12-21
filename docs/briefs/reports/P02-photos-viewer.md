# Report P02: historical photos, viewer layer

Branch `photos-p02`, made from `photos-p01` (P01 is reviewed but not yet merged). Contract v2.34 needed no change.

## What was built

- `viewer/src/photos.ts` (new): loading, menu row, place markers, view cones, cards, building-card section, link handling.
- `viewer/tests/photos.test.ts` (new): 21 unit tests.
- Small hooks: `main.ts` (create the layer, load after the first view, merge `photos` into `l=`, focus and look helpers, Escape, click on a camera point, hook `__town.photos`), `hash.ts` (`f=`, `encodePhotoId`), `types.ts` (`photo`, `files.photos`), `style.css`, `index.html` (menu row, `#photocard`), `scripts/e2e.mjs` (section 19).

## Behaviour

- **Load:** `photos.json` loads after the first view (with `layers.json`), or when the menu opens. A failure or a missing file leaves the viewer as before (tested: `fixture` has no photos).
- **Menu:** row "Fotografii istorice 113" and below it "52 fără loc cunoscut" (`counts.unplaced`, real values only). `l=photos` is merged with the other layer ids in the link. The "Straturi" button also shows for a town that has only photos.
- **Place markers (DOM buttons):** number of photos. Standing = filled disc; approximate = hollow ring; lost = dashed edge. Colour: amber-brown for a real position, violet for an invented one (contract: own style). One marker for each building (`fid`), else for each place, else for each subject point. A photo is at its subject and at each linked place that has a position, so the Olimpia marker says 13 (the place has 13 photos, one has another subject).
- **Camera markers and cones (three.js):** dot, plus a view cone on the ground. `fov` or 50 degrees, 40 m long. The cone height follows the terrain (ray onto the overview terrain, 1.2 m lift) and the cone is drawn without depth test, so it stays readable on a slope and behind walls. Fill fades from the camera point to the far arc.
- **Calm rule for 113 cones (chosen from screenshots):** all cones are faint (fill alpha 0.13, edge 0.42; a catalogue bearing is a little stronger, 0.2 and 0.6). Only the open photo (alpha 0.55, edge 1.0, camera point 13 px, thin line to the subject) and the photo under the mouse get a strong cone. Why: with every cone at full strength the old town turned into a mass of wedges (seen on the first screenshots); at the overview zoom the faint cones almost vanish and only the camera dots and markers show, and cones read well from about zoom 2 (a street, a square). A derived or invented bearing is the lighter value by design; there is no extra fade by zoom.
- **Cards:** a marker opens the list (oldest first, undated last as "fără dată", title in two lines at most). A row opens the photo: title, date text, a placeholder box "Imaginea nu este încă disponibilă", author, credit, licence, places as links, "poziție demonstrativă (inventată)", "poziție aproximativă", "dispărut (an)". The place link opens the list of that place. "Fișa clădirii" in a list opens the building card. The building card has "Fotografii istorice (n)" (also with the switch off); photos whose subject or place is invented are only under "Exemplu demonstrativ (m)".
- **"Privește în direcția fotografiei":** animates to the bearing, tilt 20 (lowest), zoom at least 3, centre 20 m ahead of the camera point. Orthographic camera unchanged. Checked by e2e (b = 90, p = 20 for bearing 90) and on screenshot 10.
- **Link `f=`:** `encodeURIComponent` plus `%27` for the apostrophe; unknown id ignored; a link with a camera keeps it; a link without one centres on the photo. Opening a photo draws its cone and line also when the switch is off.
- **Texts:** every catalogue text goes in with `textContent`; `url` passes `safeHttp`.
- **Demo line:** a pill at the top, below the controls in the z order (never hides one). Desktop: centred. Phone: under the town button, narrower when the sheet is open and the controls wrap into two columns. Text exactly as the contract.
- **Other:** markers hide under the control column and the credit line; a building selection closes the photo card; Escape closes the photo card first.

## Measured

| | result |
|---|---|
| Unit tests (`pnpm test`) | 150 passed, 11 files (21 of them new, in `tests/photos.test.ts`) |
| `pnpm build` (tsc strict + Vite) | ok; main chunk 747.08 kB, gzip 200.07 kB (before: 731.10 kB, gzip 194.65 kB; +5.4 kB gzip) |
| e2e `fixture-tiled` | 139 PASS, 0 FAIL (25 of them in the new section "photos") |
| e2e `fixture` | 111 PASS, 0 FAIL (no photos: row, markers and card stay away) |
| e2e `brasov` (P01 release, 113 photos) | 234 PASS, 0 FAIL (first view 2.76 MB with the 190 kB shell) |
| First view of Brașov, release bytes (gzip level 6) | before 2,565,698 B (with the shell of 190,000 B: 2,755,698 B); after 2,565,698 B (2,755,698 B). Same, because `photos.json` (10.8 kB gzip) loads after the first view and the manifest is unchanged. Budget 3 MB. |
| First view of `fixture-tiled` | 0.41 MB |
| Draw of all cones of Brașov at load (113 cones, about 3,200 terrain rays, software GL) | 241 ms, once |

## Screenshots

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/photos-P02/shots/`. Each name exists as `-1280x800.png` and `-390x844.png`.

- `01-fixture-cones`: `fixture-tiled` with the layer on: markers, camera dots, faint cones, demo line.
- `02-fixture-open-photo`: open photo with a given `fov` (P12): strong cone, line to the subject, card.
- `03-brasov-layer`: Brașov overview with the layer on (the calm rule at the home zoom).
- `04-brasov-square-zoom`: Piața Sfatului at zoom 2.4: faint cones, camera dots, markers.
- `05-olimpia-card`: building card of the Olimpia (marker 13, section "Fotografii istorice (13)"; on the phone the section is below the fold of the sheet).
- `06-lost-place`: the list of the lost Casa Asociației de Tir ("dispărut (1916)", invented position, 5 photos, dashed marker).
- `07-brasov-open-photo`: photo card with the placeholder, demo texts and "Privește în direcția fotografiei".
- `08-menu`: the "Straturi" menu with the photo row and "52 fără loc cunoscut".
- `09-photo-list`: list of the 13 photos of the Olimpia.
- `10-look-direction`: view after "Privește în direcția fotografiei" (lowest tilt).

## What looks weak

- At the Brașov home zoom the 50 markers overlap around Piața Sfatului (on the phone more). A marker with a high count is on top, but a "1" can hide under a "3". No clustering was built.
- At the overview zoom the cones are nearly invisible by the calm rule. That is the intent; the person must zoom in. The demo may need a first view with a closer zoom (see the links below).
- A marker is a DOM element and ignores occlusion: a marker behind a tall building still shows (the same as a layer pin).
- On a phone the building card is long: "Fotografii istorice" is below the first sheet height; the user scrolls.
- The cone is 40 m. A subject 80 m away is far beyond its tip. The length is a guess; change `CONE_M`.
- Photo markers and the demo line are not hidden while a card covers part of the map; markers behind the translucent sheet show faintly.
- The title of some photos is a whole paragraph; the list cuts it at two lines, the card shows all of it.
- The first draw of the cones takes 241 ms on the main thread (once, after the first view).

## What I assumed

- The cone length of 40 m and the colours (amber-brown real, violet invented) are my choice.
- "Lighter cone for an assumed or derived value": any bearing that is not `bearing_from: "catalogue"` (derived from the subject, local, or invented). `fov` is never in the data, so it cannot be the criterion.
- The menu number "fără loc cunoscut" is `counts.unplaced` (real values), also when `demo` is on: for Brașov it says 52 though every photo has an invented position. The demo line explains it.
- A photo is also listed at each linked place with a position, not only at its subject (the contract says "the photos of the building"; P01 gives a photo one subject only).
- The building card counts a photo as real when any real route (subject or real place) leads to the building; invented routes only count under "Exemplu demonstrativ".
- A lost place keeps its marker style also when the demo style applies (dashed edge, violet).
- Opening a photo from the UI zooms to at least 2.2 so that the 40 m cone is visible.

## Good links for the demo (on the preview site, replace the host)

- Square with cones: `#t=brasov&b=30&p=50&z=2.4&c=0,-60&l=photos`
- Open photo: `#t=brasov&b=30&p=50&z=2.2&c=31,-164.2&l=photos&f=1_PGE_0001_an1918`
- Building card with 13 photos: `#t=brasov&s=296&z=2.2&l=photos`
- Lost place (click the dashed marker): `#t=brasov&z=2.5&c=294,-284&l=photos`
- Look in the direction: open the photo above and press "Privește în direcția fotografiei".

## Not done

- No clustering of markers, no hover on a marker, no search of photos (not in the brief).
- No image: the placeholder only (`image` is reserved in the contract).
- Not run: the e2e of other towns. `pnpm e2e` was run with `PORT` set to a free port (5613 to 5616); the dev server for screenshots ran on 5611 and was stopped.

Logs: `/Volumes/geana/NAS-devbox/3d-cities/work/photos-P02/e2e-final-*.log`.
