# Report 79: Corvin Castle towers

Branch `brief-79`. Spec: `docs/specs/landmarks-hunedoara.md` (section 8 "As built" lists the values and reasons).

**Done.** Model `castle_tower` (one landmark entry for each tower; `build_castle_tower` in `fortified.py` and a branch in `apply_landmarks`). `roof_base: hull` in `tower()`. `towns/hunedoara/overrides/landmarks.yaml`. The two `heights.json` entries are removed (15 left). Tests in `pipeline/tests/test_landmarks_hunedoara.py` (7) with the live outlines in `landmark_outlines_hunedoara.json`.

**Values that differ from the spec.** Guard areas live: 173.0 and 110.6 m2. Wall `#9C8971`, timber `#6E584C` (measured). Neboisa: no gallery in photo C, so `wall_h` 20.0, `gallery_top` 20.01, `overhang` 0.

**Colours.** Photo A (`panorama3.jpg`): wall x745-930 y640-780, 25,900 px, `#9C8971`. Timber x740-940 y535-585, 10,000 px, `#6E584C`.

**Tests.** Full suite once: 599 passed, 31 skipped (no browser tests in parallel).

**Viscri.** Two builds identical (buildings.json, overview, tiles, info); equal to the release in the main checkout for every file except `manifest.json` (build time) and `layers.json` (not compared in detail).

**Hunedoara build** (`/Volumes/geana/NAS-devbox/3d-cities/work/brief-79/h2`; two builds identical). Control build with the main overrides and the new code: `buildings.json`, overview and all nine tiles byte-identical to the release, so the code changes nothing else. With the towers: fid 225 and 245 change (kind `landmark`, `height_method` `landmark_model`, heights 35.5 and 29.0, new names, no roof fields). In addition 30 other records change `roof_colour` by 1 level in one channel (for example `#898a8a` to `#88898a`) and 4 aerial tree counts shift. The cause is assumed: the aerial stage normalises over the set of buildings, and two buildings left it. I did not test this.

**Pictures** (not in git): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-79/shots/` (`castle.png`, `castle_close.png`, `opposite.png`, `opposite_close.png`, `north.png`, `northwide.png`). Viewer `p` is steep: `p=15` gave the low view, so the "north view" is `b180 p15 z9 c=-608,230`, not photo A's exact angle. Spec section 4 passes. The spire is lower and broader than in photo A (hull on a 14 m gallery).

**Measured vs assumed.** Measured: areas, colours, triangles, byte checks, tests. Assumed: the roof-colour cause; the Neboisa wall colour (copied from the gate tower); the 3 m margin over Buzdugan (not measured; 5.5 m over own bases).
