# Brief 110: harbour cranes and raised breakwaters (report)

Date: 2026-12-23. Branch: `brief-110-cranes-breakwaters`. Local work only: no push, no upload, no download.

## What the scene has now

- 124 cranes from a reviewed list, `towns/constanta-port/overrides/cranes.yaml`.
- Breakwaters are sloped rock bodies, behind `sea: {breakwater: body}` in `town.yaml`. Digul de Larg reads as one mole with a road between the two rock slopes.
- With "Ortofoto" on, the photo lies on the bodies.

## Cranes

| kind | count | what it is |
|---|---|---|
| portal | 97 | level-luffing quay and shipyard cranes |
| yard | 13 | blue gantries over the container stacks |
| sts | 7 | 5 blue at the container terminal, 2 yellow south of the basin |
| gantry | 7 | 2 shipyard goliaths, 3 unloading bridges, 1 coal bridge, 1 small gantry near the canal |

**Left out as unsure: about 25.** This number is a count from the survey notes, not an exact inventory. The cases are:
dark or small shapes on the docks, cranes beside ships that can be deck cranes, overhead gantries over steel racks in the shipyard, ship loaders at the silo quay, and a cluster on the coal quay.
The list also has no floating cranes, deck cranes, crawler or tower cranes, stacker-reclaimers or conveyor loaders: these are not among the four kinds.

## Measured

- **Position and direction** of each crane: read from the 0.5 m ortho photo, then drawn back onto the photo and checked. I assume an error of 5 to 10 m at the legs, and more for the bearing of a short jib.
- Span of the container cranes: about 31 m, from the two rails on the photo. Goliath span: about 125 m, from the photo.
- Digul de Larg: each rock slope is 12 to 17 m wide and the road between is 8 to 13 m wide (read from the photo).
- 9 records carry an OSM node (`man_made=crane`, at most 30 m away). OSM has 22 such nodes on the layer list; many are old.
- First view: `overview.glb` grows from 1,284,325 to 1,321,998 bytes gzip, **+37,673 bytes** (limit 150,000). The other overview files do not change.
- All tiles together: gzip 27,464,018 to 28,009,465 bytes (+545 KB over 135 tiles).
- `buildings.json` is byte-identical to the release `work/ships-2212/release/constanta-port`.
- Without the new keys: the three fixtures and a `constanta` build give the same bytes before and after (the `built` time aside).

## Assumed

- **All crane heights.** I did not calibrate the shadow ratio: no object of the scene has a surveyed height. Defaults: sts 40 m (legs, mast to 60 m), portal 38 m (jib tip), gantry 30 m, yard 22 m, goliath 70 m, canal gantry 9 m, coal bridge 18 m. The OSM tag of 110 m for a goliath is not used.
- **Breakwater crest: 5 m above the sea, slope 1 to 1.5.** No terrain node, survey or clear shadow gives it. A strip narrower than 15 m makes a lower ridge.
- The road on a mole: the area that closing two strips (less than 18 m apart) adds, in one asphalt colour.

## Choices

- A crane in a tile goes into the existing layer `piers`; a tall crane (over 30 m) also goes into the overview node `ovw_<tile>`. So the viewer needs no change for cranes.
- The viewer changes only for the new layer `breakwaters` (`viewer/src/town.ts`): flat shading, shadow caster, photo.
- The overview body goes into `ovs_<tile>`, which already takes the photo.
- The body keeps 4 m from each building (12 buildings stand on a mole), so no building is buried. Around these buildings the slope goes down to the ground.
- Piers and quays keep their flat prisms; they are cut out of the body.

## Tests

- `uv run pytest -q`: 815 passed, 31 skipped (23 min). `tests/test_cranes.py` is new: 34 tests.
- `pnpm test` (viewer): 201 passed, 17 files. `tsc --noEmit`: no error.
- `TOWN=constanta-port pnpm e2e`: 196 pass, 6 fail. The 6 failures are the `aerial: roof ...` checks; the e2e run of the earlier scene (ships change) has the same 6. A link to the `brasov` release of the main checkout was needed for the landing check.

## Release and pictures

- Release: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-110/release/constanta-port`
- Pictures, photo off (`-plain`) and on (`-photo`): `/Volumes/geana/NAS-devbox/3d-cities/work/brief-110/pics/` (`home`, `sud`, `vechi`, `moluri`, `digul`, `canal`, `quay`, `shipyard`, `seaside`, `coalsts`, `bulk`)

## What still looks wrong

- With the photo on, each crane also shows as its own leaning image and shadow on the ground, beside the model.
- Each kind has one simple shape. A portal crane looks the same in the shipyard and on a quay; the unloading bridges are plain girders.
- The rock shading has some long light facets near the inner crest.
- The mole road is a flat colour, without markings, and it does not ramp onto the land road: at the root of a mole the body slopes down to the ground.
- The crest height and the crane heights are guesses. One surveyed or published height per type would settle them.

## Proposed contract text (v2.48)

> **v2.48 (brief 110).**
> **Cranes.** A town can have `overrides/cranes.yaml` with a list `cranes`. Each record: `kind` (`sts`, `portal`, `gantry`, `yard`), `at` ([x, y] local metres, the centre of the legs), `bearing` (0 to 359, clockwise from north), `colour` (`blue`, `yellow`, `red`, `orange`, `grey`), and optionally `boom` (`up` or `down`, `sts` only), `span_m`, `height_m`, `reach_m` and `back_m` (`gantry` only), `source`. A bad record stops the build. All heights are estimates. A crane is not a building: no `_FEATURE_ID`, no record in `buildings.json`. It belongs to the tile of `at`, in the layer `piers`. A crane higher than 30 m is also in the overview node `ovw_<tile>` (no NORMAL, flat-shaded).
> **Breakwater bodies.** With `sea: {breakwater: body}` in `town.yaml`, breakwaters are sloped bodies (crest 5 m above the sea, run 7.5 m, both assumed) in place of the flat prisms. Tiles have the layer `breakwaters` (vertex colours, no NORMAL, flat-shaded; the viewer lays the photo on it and it casts shadows). The overview body is part of `ovs_<tile>`. Both keys need a tiled scene. Without them a build gives the same bytes as before.
