# Brief 140: no false hill under a large building

Backlog, details round (owner, 2026-12-24: "I would rather prioritize details"). **Branch:** `brief-140` from local `main`.

## Known
GEDTM30 has false rises under large buildings: Ploiești, Palatul Culturii 11 m; Craiova theatre 9 m; Timișoara theatre 9 m; the university in Cluj 6 m. Square, street and building then stand on a hill that does not exist. The terrain is built in `pipeline/pipeline/build.py` (`load_terrain`, then `patch_relief`, then `Terrain`), cell 10 m in towns.

## Task
1. **Measure first.** For each town release (not the areas): for each outline or touching group of at least 1,500 m², the rise = median terrain inside minus the plane fitted to the terrain in a ring of 20 to 60 m outside, without cells under other large buildings. List all rises over 2.5 m. Look at 10 of them against the relief around them: which are real (Sighișoara citadel, Râșnov, Tâmpa, Hunedoara, Alba Iulia ramparts)?
2. **Rule.** Proposal: where the rise is false, replace the cells under the group and a 30 m margin with a smooth surface from the ring (a harmonic fill, as in `aerial.py` for the sea), before `Terrain`. It applies only upward (a rise, never a hollow), only when the ring itself is nearly plane (residual under 1.5 m), never on ground with `relief` meshes, ramparts, sea or water. Choose the thresholds from the measurement and say why.
   - An option in `town.yaml`: `terrain.flatten: true`. Default off, so that towns without it keep their bytes. Contract: next free version v2.61.
3. **Floors.** Some landmark models carry a `floor_m` chosen against the false rise (briefs 133 and 137). Check each model in the towns that you switch on; correct what now floats or sinks.
4. Switch it on in Ploiești, Craiova, Timișoara, Cluj and each other town where the measurement shows a false rise over 4 m. Build these towns.

## Checks
Unit tests for the rule (a plain bump goes away, a hill with a sloping ring stays, a hollow stays). Two builds of one town give the same bytes. A town without the key gives the same bytes as before. Pictures before and after from the same camera, for each corrected building: look at each one. Roads and walls near the margin must not float. `pnpm e2e` for each rebuilt town with your own `PORT`, at most two at a time.

## Limits
No push, no upload, no download, no change in the main checkout. Stage only your own paths; no `git stash`. Do not edit the backlog or the activity log: propose lines. Stop only processes that you started. Run nothing heavier than two builds at the same time.

## Deliver
`docs/briefs/reports/140-terrain-under-buildings.md` (summary first, numbers, what is assumed), the rule in `docs/specs/terrain.md`, releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-140/release/<id>` from a clean commit, each with its `thumb.webp`.
