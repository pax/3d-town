# Brief 106 — A saturation slider for the ground photo, in place of the switch "Alb-negru"

**For:** Sonnet. **Folders:** `viewer/index.html` (the one row), `viewer/src/main.ts` (the ortho rows of the two menus, `state.fx`, the reads of the link state), `viewer/src/hash.ts` and its test, `viewer/src/town.ts` (`setOrthoLook` signature only, if needed), `viewer/scripts/e2e.mjs` (the checks of that row), `docs/specs/scene-contract.md` only if the link tokens are described there, one short report. No pipeline change. No release is rebuilt.

Read first: every use of `orthoBw` / `orthobw` (`grep -n "orthobw\|orthoBw" viewer/src viewer/index.html viewer/scripts viewer/tests`); `uOrthoBw` in `town.ts` (it is already a float mix between the photo and its grey value); the strength slider of the same layer (`data-fx="ortho"`), which is the pattern to copy.

## Why

Owner, 2026-12-22, on the harbour scene with the photo at 85 % and "Alb-negru" on: "I like the alb-negru ortophoto effect - would it be difficult to have a saturation range too?" Today the choice is all or nothing. The owner wants the range between.

## Work

1. **Control.** Replace the checkbox "Alb-negru" with a slider "Saturație", 0 to 100 %, step 5, with the value shown as the other sliders show it. 100 % is the colour photo, 0 % is today's "Alb-negru". It shows only when "Ortofoto" is on, in both menus that have the photo rows (area scenes: the layers menu; town scenes: the display menu, brief 102). Keyboard and phone use as the strength slider.
2. **Shader.** No new uniform: `uOrthoBw` = 1 − saturation / 100. Check both patches that use it (ground and the parked roof patch).
3. **Link state.** A token `orthosat:NN` beside `ortho:NN`, written only when the saturation is not 100. An old link with `orthobw` must still open in grey (saturation 0); the viewer then writes the new token. State name: choose one (`orthoSat` as a number 0 to 100 is suggested) and use it everywhere; do not keep a boolean and a number side by side.
4. **Default.** 100 % (unchanged look for a visitor who never touches it). Make the default one constant, so that the owner can change it in one place after trying the slider.
5. **Tests.** `hash.test.ts`: the new token round-trips; `orthobw` reads as 0; 100 writes nothing. e2e: update the checks that click the grey switch (area block and the town block 16 of brief 102) to move the slider; check that `look().orthoBw` (or its new name) follows the slider at 0, 50 and 100, that the link carries the value and a reload restores it, and that an old `orthobw` link opens grey. Run `pnpm test`, `pnpm build`, e2e on `fixture`, `fixture-area` and `poiana-brasov` (a release with the photo).
6. **Pictures.** Poiana Brașov or the fixture with the photo at 85 %, saturation 100, 50, 25, 0, and the menu open. Look at them; say at which value the photo stops competing with the red roofs.

## Output

Report `docs/briefs/reports/106-ortho-saturation.md` (short). Commit on branch `brief-106`.

## Rules

First run `git checkout -B brief-106 main` in your worktree. Session 3dro-2212-outdoors edits `applyOrtho` in `main.ts` and the photo shader in `town.ts` (brief 105, photo by tile): keep your edits to the rows, the state and the token; do not restructure `applyOrtho` or the shader; say exactly which lines you changed. Merge `main` into your branch before the final test run. Symlink the releases of the main checkout into your worktree's `viewer/public/towns/`; do not commit the links; write nothing into them. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again. Dev server port 5193 for pictures. Pictures go to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-106/`. Stop only processes you started. No network, no push, no upload.
