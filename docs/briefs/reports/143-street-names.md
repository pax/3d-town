# Report 143: street names on the maps, streets in the search

2026-12-25, branch `brief-143`. Not pushed, not uploaded.

## Summary

- Every release with a named street has `streets.json` (contract v2.63): 43 of 44 places. Șona has no named street.
- The names are white letters along the street. On the pale look Lut and in winter they are dark.
- The layer "Nume de străzi" switches them. The search finds a street, moves to it and marks its line for 6 s.
- The pictures of Brașov, Sighișoara, Constanța, Iași and Yogyakarta look good: the names lie on the streets, not upside down, not on one another.
- Weak points: a dense quarter with narrow streets has few names; a far view has none; the first choice after a tile load costs up to 86 ms on an M1 Pro.

## Releases

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-143/release/<id>` (44 places). They are hard links to the live release folders, with their own `manifest.json` and the new `streets.json`.
Checked: each manifest differs from its source only by `files.streets`; each other file has the same size; no source folder changed.

## Sizes

43 files, 1.23 MB raw, 445 kB gzip in all. No file needs the reduction of the brief (limit 150 kB gzip).

| Place | streets | bytes | gzip |
|---|---|---|---|
| brasov-mare, brasov-mtb | 675 | 140,199 | 49,881 |
| bucegi-sud | 420 | 111,426 | 43,781 |
| yogyakarta | 997 | 107,534 | 33,995 |
| brasov | 181 | 29,827 | 10,819 |
| sighisoara | 80 | 11,430 | 4,299 |

All places: `work/brief-143/streets-sizes.txt`.

A build and the command give the same bytes (checked on Sighișoara).

## Limits, chosen from pictures

| Limit | Value |
|---|---|
| Class 1, 2, 3 show at most at (metres for one pixel) | 7, 3, 1.3 |
| Same name again | after 400 px |
| Free gap between two names, and to a window or place label | 10 px |
| Bend of the street under a name | 3 px |
| Names on a screen | screen area / 30,000, from 8 to 40 (34 at 1280 x 800, 11 at 390 x 844) |
| Probes under the top and bottom of the letters that may hit a building | 3 of 10; no probe on the centre line may hit |
| Font | 14, 13, 12 px by class, title font, weight 800 |

## Choices that differ from the brief or fill a gap

- Search order: exact name, then a street typed without its type word ("republicii"), then other names, then the other streets, then addresses.
- Parts of one name more than 300 m apart are two entries. The search tells them apart by their place on the map.
- Occlusion uses its own triangle index (`tri-index.ts`): `Raycaster` tests every triangle for every ray.
- The layers button now shows in each scene that has streets.

## Measured

- Frame time while the camera moves, headless Chromium on Metal (Apple M1 Pro), no vsync, 1280 x 800, 240 frames, two rounds:
  - Brașov: median 0.6 to 0.9 ms with names, 0.6 ms without. p95 3.5 to 4.5 ms with, 3.2 to 3.3 ms without.
  - Yogyakarta: median 0.7 to 0.8 ms with, 0.8 to 1.0 ms without. p95 1.7 to 4.4 ms with, 1.6 to 2.0 ms without.
  - The code of the names took 0.3 ms at most in a frame.
- Choice of names when the view rests: 2 to 7 ms. The first choices build the index: at most 43 ms (Brașov), 86 ms (Yogyakarta).

## Tests

- pytest: 1197 passed, 31 skipped.
- Vitest: 276 passed. `tsc --noEmit`: clean.
- e2e: fixture 170, fixture-tiled 223, brasov 330, sighisoara 226, constanta-port 296, yogyakarta 197, all passed.
- iasi: 225 passed, 1 failed ("the names of the looks show beside the button"). The second run passed all 226. The check reads a label that hides after 2.5 s.
- 13 new street checks pass in each of the seven places.

## Faults and gaps

- A neighbour scene that is joined shows no names, and the search does not find its streets.
- The names do not keep free of photo markers, layer pins or route lines.
- A square has a name only along its street ways (Piața Sfatului: its west side).
- A far view of an area has no names (more than 7 m for one pixel, for example the home view of Constanța port).
- On a phone a view can show only two names (Iași home).

## Not checked

- A real phone: speed of the index, and the look on a small screen.
- `scripts/deploy.sh` with the new releases, also as a dry run.
- `thumbs.mjs`, `atlas-pics.mjs` and `movie.mjs` were changed but not run.
- Looks at the releases of the other 39 places.

## For the overseer

- `viewer/scripts/movie.mjs` has one changed line: the style tag also hides `#street-names`. The film session must know this.
- Upload the viewer and the releases together or the viewer first: an old viewer ignores `streets.json`.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-143/pics/`: `bv-*` (Brașov home, close, wide, three looks, photo, phone), `sg-*`, `yk-*`, `ct-home`, `is-*`, `bm-*`, `search-*`.
