# Report 106: saturation slider for the ground photo

Branch `brief-106`. The slider "Saturație" (0 to 100 %, step 5) replaces the checkbox "Alb-negru".

- State: `fx.orthoSat` (number 0 to 100; the boolean `orthoBw` is gone). Default: `ORTHO_SAT_DEFAULT = 100` in `viewer/src/hash.ts`.
- Link token: `orthosat:NN`, written only when the photo is on and NN is not 100. The token `orthobw` is read only: an old link opens with `orthoSat = 0`, and the viewer then writes `orthosat:0`.
- Shader: no new uniform. `uOrthoBw` = 1 - saturation / 100, set by `setOrthoLook(mix, bw, roof)` (`bw` is now a number). The ground patch and the roof patch read the same uniform; `applyOrtho` and the shader code are unchanged.
- Also changed: `viewer/src/types.ts` (type of `fx`), outside the brief's list, needed for the state name.
- Tests: vitest 196 of 196; `pnpm build` passes; e2e ALL PASSED on `fixture` (132), `fixture-area` (158), `poiana-brasov` (210). The saturation checks run in the `poiana-brasov` run (far view) and in the town block (`fixture-ortho` copy).
- Pictures: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-106/poiana-sat{100,50,25,0}.png` (Poiana Brașov, photo 85 %, layers menu open).
- Observation: at 100 the forest is saturated green; at 50 it is muted; at 25 it is nearly grey-green; at 0 it is plain grey. Roofs are small in this view and are not coloured by the photo (roof patch is parked), so the competition with red roofs was not measurable here. A value near 50 looks like a good default if the owner wants less colour; 100 is kept.
- Open: the two sliders under "Ortofoto" have no visible label (as before); the owner may want the word "Saturație" beside the second one.
