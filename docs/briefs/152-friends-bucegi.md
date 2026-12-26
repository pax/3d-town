# Brief 152: the friends layer for the wide Bucegi

Read brief 108 and its report, `docs/specs/trails.md` and the general rules (git, machine, checks) in `docs/briefs/00-place-rules.md`. Worktree and branch `brief-152`; output in `work/brief-152/`.

**Goal.** The encrypted friends layer exists for the small scene `bucegi`. Make it for `bucegi-sud` and `bucegi-nord`, which are shown as one joined view.

**Privacy rules, stronger than everything else:**
- The plain segments and the key stay in the private folders of brief 108. Never print the key, a coordinate, a place name of a start, or a part of a plain file. Never copy them to git, to the scratchpad, to `work/` or into a picture with an address bar. Pass the key only by the path of its file. Do not make a new key: friends hold links with the old one.
- The exclusion zones of `trackheat --friends` hold also for the new area. Run the zone check of report 108 on the new plain files: no point inside a zone. Report only pass or fail and counts.
- `~/xdev/t/gis-toolbench` is another project: run its tool, write only into the private output folder of brief 108, change no code there and commit nothing. If the tool needs a change, stop and report.

**Do:**
1. Make the segment inputs for the two scenes (normal and `ski`), then drape and pack them. The segments that cross the border of the two scenes must meet there (compare height and position of the cut ends; report the largest gap).
2. Add the two scenes to the list in `friends.py`, `friends-pack.mjs` and `deploy.sh`, with the tests. `bucegi` stays.
3. Viewer: in a joined view the layer of both scenes must show, with one switch and one legend; a scene that loads later brings its own layer. Without the link key: no request, no row, no text (the rule of brief 108).
4. Put the new `.bin` files beside the other ones (`viewer/public/friends` of the place where the six are; find it, do not guess; if you do not find them, stop and report).

**Checks:** pytest for friends and deploy, Vitest, `tsc`, `scripts/friends-e2e.mjs`, `pnpm e2e` on `bucegi-sud`. No upload.
**Report:** `docs/briefs/reports/152-friends-bucegi.md`: sizes, counts by type, gaps at the border, frame time, what was not checked. No private data in it.
