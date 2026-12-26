# Brief 151: false high blocks in Bârlad, Baia Mare and Brăila

Read `docs/briefs/00-place-rules.md` (all rules hold) and report 148 section 6 first. Worktree and branch `brief-151`; output in `work/brief-151/`.

**Problem.** The EUBUCCO fill draws one high flat slab over a group of small houses, or on empty ground. Candidates in report 148: Bârlad 61, Baia Mare 53, Brăila 34. No automatic rule works (verified limit): the result is a reviewed list.

**Do, for each town:**
1. List the candidates again from the current release (the rule of report 148; also look at flat fill outlines of 8 m or more on squares, parks, water or roads). Make a numbered sheet: orthophoto with the outline, and the scene.
2. Judge each one by looking: (a) real large building, keep; (b) empty ground, remove with `eubucco_fill_skip`; (c) small houses under one outline, give the height of the houses round it (median of the OSM buildings and good fill within 50 m, at most 7 m without other evidence) through `overrides/heights.json`; (d) not sure, keep and list.
   Before you start, find out if `heights.json` reaches a fill outline (it has no OSM id). If it does not, add the smallest change that lets it, with a test. Do not split outlines.
3. Write the reason in one short sentence for each entry. All heights are estimates.
4. Rebuild the three towns. Compare with the current release: only the listed buildings may change. Landmarks and views stay. Pictures before and after from the home view and from two close views for each town.

**Downloads:** none (use the pinned orthophotos). The owner's pictures in `/Users/pax/xdev/l/3d-town/tmp/images/barlad` may be looked at for measuring; never copy them into git or a release.
**Checks:** as in the shared rules; e2e on the three towns, one at a time (two other agents work on this Mac).
**Stop and report** if more than a third of the candidates are (d).
