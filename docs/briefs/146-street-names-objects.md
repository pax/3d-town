# Brief 146: street names stay off the objects

Owner, 2026-12-25, about brief 143: "keep street names unchecked/hidden by default, they sometimes are rendered on top of objects. it's a good start, we'll work on it later"; then "go with details". **Branch:** `brief-146`. Machine, git and check rules: `00-place-rules.md`. Read brief 143 with its report, `viewer/src/streets.ts`, `street-choose.ts`, `tri-index.ts`.

**Goal:** no name lies on a building, a landmark, a tree crown or a bridge in a settled view, and none slides over one while the camera moves. The names stay off by default; the owner decides later.

1. **Find the cases first.** A script that turns names on, takes about 12 views in each of Brașov, Sighișoara, Cluj, Constanța, Iași and Yogyakarta (four bearings, tilts 25, 45 and 60, two zooms), and compares the depth of the scene with the ground under each letter box, over the whole box and not only its centre line. Report the share of names with more than 5 % of the box covered, by kind of object. This is the baseline.
2. **Fix the choice:** test the whole box (corners, edges, middle), and all drawn things: buildings, landmark meshes, instanced trees, walls, bridges. Try other anchors on the street, then a smaller size, then leave the name out.
3. **While the camera moves:** compare two ways and choose with pictures and frame times: (a) names fade out at the start of a rotation or a tilt and fade in when the view settles, and stay during a pure pan; (b) names as flat text on the ground with a depth test, so that objects hide them. If (b) looks as sharp as today, prefer it. Otherwise (a).
4. The streets of a joined neighbour scene: names and search, only if it is small.
5. The panel switch, the link token and the search stay as they are.

**Limits:** no change of the contract. The choice may cost at most 10 ms in a settled view, and a frame at most 0.5 ms more.
**Checks:** the baseline again after the fix (target: under 1 % of the names), Vitest, `tsc`, e2e on fixture, brasov, sighisoara, constanta-port. No new release is needed.
Report: `docs/briefs/reports/146-street-names-objects.md`, with before and after pictures in `work/brief-146/pics/`.
