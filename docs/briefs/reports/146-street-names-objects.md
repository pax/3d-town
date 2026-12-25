# Report 146: street names stay off the objects

2026-12-25, branch `brief-146`. Not pushed, not uploaded. No contract change, no new release, no download.

## Summary (second round; it replaces the rule of the first round)

- The first rule (the whole letter box, at most 2 % covered) was too strict: 181 of 681 names stayed. Bare streets lost their names because the edges of the box touched the eaves.
- The rule now judges the band of the letters. **679 names show in the 72 views (681 before).** No view is without a name.
- By the new measure no name is over the limits, and no name has a roof under the middle of a word.
- By the old measure (more than 5 % of the whole box covered) 519 of 679 names count as covered. That measure also counts grazes and tree crowns.
- The names still fade while the camera turns, tilts or zooms. They stay off by default.
- The choice takes 3.5 to 7.7 ms (median for a place). One Iași view took 10.6 ms, over the limit of 10 ms.
- Not done: names and search for the streets of a joined neighbour scene (item 4).

## The rule

- The mask (`viewer/src/street-mask.ts`) is the same as in the first round: the drawn objects at half resolution, the terrain in it.
- Band: 58 % of the line height (the x-height to the capitals), over the real width of the text.
- Buildings, landmarks, town walls, bridges and piers: at most 10 % of the band. A piece is at most 0.7 x the font size long (about one letter). No roof under the middle third of a word.
- A bridge that carries the street is its ground. The viewer says so when the deck lies under the street and does not reach 18 m to its sides. The name then stands at the height of the deck.
- Tree crowns: at most 35 % of the band.
- The choice keeps a margin (7 %, 32 %, 0.6 x the font size), because it reads half resolution.
- Place: each size in turn (the size of the class, then 12 px, then 11 px; no 10 px). At one size, the place with the lowest cover wins; a building counts six times a tree.

## Numbers

`viewer/scripts/street-cover.mjs`, 72 views (6 places; bearings 0, 90, 180, 270; tilts 25, 45, 60; two zooms), 1280 x 800, ground photo off, Metal.

| Place | Names before | First round | Now | Now over 5 % of the whole box | Choice now, median / max ms |
|---|---|---|---|---|---|
| Brașov | 131 | 22 | 113 | 98 | 7.3 / 8.5 |
| Sighișoara | 153 | 29 | 169 | 140 | 6.3 / 7.9 |
| Cluj | 132 | 44 | 131 | 96 | 7.7 / 9.4 |
| Constanța | 127 | 42 | 121 | 80 | 6.3 / 8.8 |
| Iași | 112 | 27 | 121 | 99 | 6.6 / 10.6 |
| Yogyakarta | 26 | 17 | 24 | 6 | 3.5 / 5.1 |
| All | 681 | 181 | 679 | 519 | |

- By tilt 25 / 45 / 60: before 135 / 247 / 299, first round 30 / 63 / 88, now 134 / 238 / 307.
- Sizes now: 14 px 111, 13 px 166, 12 px 291, 11 px 111.
- Cover now: the mean building share of a band is 0.9 %, the largest 8.3 %; the largest tree share is 33 %.
- First choice of a page: 36 to 65 ms (before this brief 38 to 89 ms). Measured at a load average of 12.

### The main streets (views with the name, before and now)

| Street | Before | Now |
|---|---|---|
| Republicii (Brașov) | 6 | 5 |
| Mureșenilor (Brașov) | 8 | 7 |
| Memorandumului (Cluj) | 8 | 6 |
| Regele Ferdinand (Cluj) | 5 | 3 |
| Cuza Vodă (Iași) | 6 | 7 |
| Ștefan cel Mare (Iași) | 6 | 5 |

"Before" includes names that lay on roofs. I looked at the missing views with the rule before its last change: in most, each place that the view allows had a roof under the middle of a word or a piece longer than a letter. Coordinator: these streets are class 2 or 3 in the data, except the two of Cluj (class 1).

## What I looked at

22 pairs (before and now) and 8 single views. No name lies on a roof across a word. Some names touch tree crowns or an eave, as the rule allows. The 11 px names are small.
The sheet of 12 views (before, first round, now): `work/brief-146/pics/sheet-12-views.png`.

## While the camera moves: (a) fade, not (b) flat text

I built (b) as a throwaway prototype (canvas texture on a draped strip, depth test) and compared.

- Settled view: (b) is almost as sharp. It is a little softer for small letters at device pixel ratio 1, and equal at ratio 2 (`pics/ab-cluj-crop.png`).
- Turned view: buildings cut the words ("Strada Memoran…ului"). See `pics/ab-cluj-turned-b.png`.
- (b) also needs work that the prototype does not have: turn a name that is upside down, keep its size when the tilt changes, and follow the ground across a slope.

The brief says to prefer (b) if it looks as sharp. Sharpness alone does not decide against it. I chose (a) because broken words look like a fault and (b) costs more code.

A zoom also fades the names (the brief names rotation and tilt). The letters keep their size in a zoom, so they would grow over the objects.

## Frame times (measured in the first round; `frame()` did not change)

Headless Chromium on Metal (Apple M1 Pro), no vsync, 240 frames for each move, two rounds, all variants in turn in the same minutes. Other agents used the Mac.

| Place, move | names off | before (143) | (a) | (b) prototype |
|---|---|---|---|---|
| Brașov turn, median / p95 ms | 0.8 / 3.6 to 4.7 | 1.0 / 1.6 to 3.5 | 1.0 / 1.9 to 2.5 | 1.1 / 3.0 to 4.6 |
| Brașov pan | 0.4 / 2.6 to 3.0 | 0.7 / 3.2 to 3.3 | 0.5 / 0.9 to 1.0 | 0.4 / 2.4 to 2.5 |
| Yogyakarta turn | 0.9 / 1.2 to 1.6 | 1.0 to 1.2 / 1.4 to 2.4 | 0.9 to 1.0 / 1.3 to 1.5 | 0.7 to 0.9 / 4.0 to 6.6 |
| Yogyakarta pan | 0.6 to 0.8 / 1.0 to 1.8 | 0.8 / 1.2 to 1.3 | 0.8 / 1.2 to 1.3 | 0.9 / 1.2 |

- The code of the names takes 0.2 ms at most in a frame.

## Tests

- Vitest: 284 passed. `tsc --noEmit`: clean.
- pytest: 1197 passed, 31 skipped (run in the first round; no pipeline change since).
- e2e: fixture 174, cluj 229, sighisoara 230 and brasov 334 passed.
- brasov passed on the third run. The first two runs of this round failed one check, "the names of the looks show beside the button": the label hides after 2.5 s, and the runs had a load average of 12. The names are off in that check. Report 143 saw the same failure on Iași.
- e2e checks of this brief: no shown name is over the limits of the band; the names are away while the camera turns; they come back.

## Faults and gaps

- A name fades out in 80 ms. In that time it moves with the camera and can cross an object.
- A new tile under a shown name (during a long pan) is seen at the next choice, about 0.2 s after the view rests.
- With the ground photo at 70 % or more the scene trees are hidden, so a name can lie on the trees in the photo.
- A street behind a hill with no object there can still have its name on the hill, as before.
- Names still do not keep free of photo markers, layer pins and route lines.
- One Iași view takes 10.6 ms for the choice.
- A crossing bridge wider than 36 m would count as carrying the street.

## Assumed

- "Covered" means a drawn object is nearest to the camera at that pixel. A shadow is not a cover.
- The measure uses the same kind list and the same band as the choice. A layer that is missing from the list is missed by both.
- The bridge rule follows from the geometry. I did not check a picture of a street on a bridge.

## Not checked

- A real phone or a weak GPU: the mask reads pixels back from the GPU, which can cost much more there.
- A joined scene in pictures.
- Winter and the Lut look with the small letters.
- Frame times again after the second round.
- Not every one of the 72 pictures.

## Time of the phases (local, approximate)

First round 20:09 to 21:35. Second round 21:36 to 22:20: rule and measure 21:36 to 21:45; e2e 21:45 to 22:16.

## Pictures

`/Volumes/geana/NAS-devbox/3d-cities/work/brief-146/pics/`: `before/`, `round1/`, `round2/` (72 each), `sheet-12-views.png`, `ab-*.png`. Numbers: `work/brief-146/baseline.json`, `round1.json`, `round2.json`, `notrees.json` (first round).
