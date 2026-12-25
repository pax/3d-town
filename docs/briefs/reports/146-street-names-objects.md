# Report 146: street names stay off the objects

2026-12-25, branch `brief-146`. Not pushed, not uploaded. No contract change, no new release, no download.

## Summary

- In a settled view no name lies on a drawn object: 0 of 181 names have more than 5 % of the letter box covered. The baseline was 595 of 681 (87 %).
- **The price is high: 73 % fewer names.** Some views now show one name or none. Trees cause about half of the loss.
- While the camera turns, tilts or zooms, the names fade out and come back when the view rests. They stay during a pure pan.
- The choice takes 3 to 6 ms (median for a place, 7.1 ms at most). Frame times do not change.
- The names stay off by default. The switch, the link token and the search are as before.
- Not done: names and search for the streets of a joined neighbour scene (item 4). It needs a second load, offsets and ground for each scene, so it is not small.

## How it works

- `viewer/src/street-mask.ts` renders the drawn objects once more, at half resolution, one flat value for each kind. The terrain is in it, so a hill hides what is behind it.
- Objects: buildings (also overview volumes), landmarks, trees, town walls, bridges, piers and breakwaters. Flat layers (roads, green, water, forest ground, rails) are free ground.
- `coverShare` (`street-choose.ts`) samples the whole box: edges, corners and middle. A name may have at most 2 % of its box on an object.
- A street is tried at up to 25 places at the size of its class, then at 10 px, then it is left out.
- The mask replaces the rays of brief 143. `tri-index.ts` keeps only the height look-up.
- The mask is made only when the names are on and a name fits the screen.

## Baseline and after

`viewer/scripts/street-cover.mjs`: 12 views for each place (bearings 0, 90, 180, 270; tilts 25, 45, 60; two zooms), 1280 x 800, ground photo off, Metal. It renders the mask at full resolution and counts the pixels of each letter box.

| Place | Before: names over 5 % covered | After | Before: on a building | on a tree | landmark | wall | bridge | Choice before, median / max ms | Choice after |
|---|---|---|---|---|---|---|---|---|---|
| Brașov | 121 of 131 (92 %) | 0 of 22 | 93 | 60 | 2 | 0 | 0 | 2.5 / 2.8 | 5.2 / 6.5 |
| Sighișoara | 144 of 153 (94 %) | 0 of 29 | 88 | 118 | 1 | 2 | 3 | 2.2 / 2.7 | 4.6 / 5.1 |
| Cluj | 113 of 132 (86 %) | 0 of 44 | 90 | 52 | 5 | 0 | 2 | 2.9 / 3.3 | 5.6 / 6.7 |
| Constanța | 100 of 127 (79 %) | 0 of 42 | 64 | 55 | 3 | 0 | 0 | 2.0 / 2.4 | 4.4 / 5.5 |
| Iași | 104 of 112 (93 %) | 0 of 27 | 75 | 90 | 0 | 0 | 0 | 2.0 / 4.2 | 4.2 / 7.1 |
| Yogyakarta | 13 of 26 (50 %) | 0 of 17 | 6 | 7 | 0 | 0 | 0 | 1.3 / 3.0 | 2.9 / 3.9 |

- A name can be on more than one kind, so the kind counts add up to more than the covered names.
- After the fix, 28 of 181 names have more than 1 % covered (all under 5 %). The full-resolution measure sees single pixels that the half-resolution mask misses.
- Names by tilt, 25 / 45 / 60 degrees: before 135 / 247 / 299, after 30 / 63 / 88. A flat view loses most.

### If trees did not count

One extra run, not committed: the choice ignores trees, the measure counts them. 398 names (instead of 181); 222 of them lie on a tree; none on a building. This is the main option for the owner. Numbers: `work/brief-146/notrees.json`.

## While the camera moves: (a) fade, not (b) flat text

I built (b) as a throwaway prototype (canvas texture on a draped strip, depth test) and compared.

- Settled view: (b) is almost as sharp. It is a little softer for small letters at device pixel ratio 1, and equal at ratio 2 (`pics/ab-cluj-crop.png`).
- Turned view: buildings cut the words ("Strada Memoran…ului"). See `pics/ab-cluj-turned-b.png`.
- (b) also needs work that the prototype does not have: turn a name that is upside down, keep its size when the tilt changes, and follow the ground across a slope.

The brief says to prefer (b) if it looks as sharp. Sharpness alone does not decide against it. I chose (a) because broken words look like a fault and (b) costs more code.

A zoom also fades the names (the brief names rotation and tilt). The letters keep their size in a zoom, so they would grow over the objects.

## Frame times

Headless Chromium on Metal (Apple M1 Pro), no vsync, 240 frames for each move, two rounds, all variants in turn in the same minutes. Other agents used the Mac.

| Place, move | names off | before (143) | (a) | (b) prototype |
|---|---|---|---|---|
| Brașov turn, median / p95 ms | 0.8 / 3.6 to 4.7 | 1.0 / 1.6 to 3.5 | 1.0 / 1.9 to 2.5 | 1.1 / 3.0 to 4.6 |
| Brașov pan | 0.4 / 2.6 to 3.0 | 0.7 / 3.2 to 3.3 | 0.5 / 0.9 to 1.0 | 0.4 / 2.4 to 2.5 |
| Yogyakarta turn | 0.9 / 1.2 to 1.6 | 1.0 to 1.2 / 1.4 to 2.4 | 0.9 to 1.0 / 1.3 to 1.5 | 0.7 to 0.9 / 4.0 to 6.6 |
| Yogyakarta pan | 0.6 to 0.8 / 1.0 to 1.8 | 0.8 / 1.2 to 1.3 | 0.8 / 1.2 to 1.3 | 0.9 / 1.2 |

- The code of the names takes 0.2 ms at most in a frame.
- The first choice of a page (height index and shaders): 34 to 57 ms, before 38 to 89 ms.

## Tests

- Vitest: 281 passed (5 new). `tsc --noEmit`: clean.
- pytest: 1197 passed, 31 skipped, 28 min (no pipeline change).
- e2e: fixture 174 passed; sighisoara 230 passed; constanta-port 300 passed; brasov 334 passed on the last run.
- The first two full runs of brasov failed one check, "the names of the looks show beside the button". The check reads a label that hides after 2.5 s. A full run of the code before this brief passed it, and 3 short repeats passed on both. The third full run passed. Report 143 saw the same check fail once on Iași. I read it as load, not as this change.
- 3 new e2e checks: no shown name covered over 5 %; the names are away while the camera turns; they come back.

## Faults and gaps

- Few names, as above. In the measured views Iași at tilt 45 can show none, and Brașov old town one.
- A name fades out in 80 ms. In that time it moves with the camera and can cross an object.
- A new tile under a shown name (during a long pan) is seen at the next choice, about 0.2 s after the view rests.
- With the ground photo at 70 % or more the scene trees are hidden, so a name can lie on the trees in the photo.
- A street behind a hill with no object there can still have its name on the hill, as before.
- Names still do not keep free of photo markers, layer pins and route lines.

## Assumed

- "Covered" means a drawn object is nearest to the camera at that pixel. A shadow is not a cover.
- The measure uses the same kind list as the choice. A layer that is missing from the list is missed by both. I checked the node names of the six places and looked at some of the pictures.

## Not checked

- A real phone or a weak GPU: the mask reads pixels back from the GPU, which can cost much more there.
- A joined scene in pictures (the mask follows its clip planes; only the e2e runs saw it).
- Winter and the Lut look with the new small letters.
- Not every one of the 144 before and after pictures.

## Time of the phases (local, approximate)

20:09 reading; 20:12 baseline; 20:15 fix and measure; 20:18 comparison of (a) and (b); 20:20 to 21:35 e2e and pytest.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-146/pics/`: `before/` and `after/` (72 each), `ab-*.png`. Numbers: `work/brief-146/baseline.json`, `after.json`, `notrees.json`.
