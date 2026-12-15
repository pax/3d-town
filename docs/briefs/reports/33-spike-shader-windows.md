# Report 33 — Spike: windows and floor bands drawn by the wall shader

Branch `worktree-agent-a47d7a4dcd199d9c1`. Spike only, not pushed. The switch is `?fx=win` in the query string (not the hash: the viewer rewrites the hash and would drop it). Without the switch no new code runs: `FX_WIN` is false, and no material, attribute or shader changes.

## Done

- `viewer/src/fx.ts` (new): the switch, a load-time pass that builds the floor attribute, and the shader patch (`onBeforeCompile`) for the `walls` material.
- `viewer/src/town.ts` (+6 lines): import, call of the attribute pass in `ingest`, patch of the `walls:true` material in `materialFor`. Only the `walls` layer (tiles of schema 2 and `scene.glb` of schema 1) is touched. Landmarks, context, `walls_city` and the overview volumes keep the old material.
- Shots, frame times, selection/overlay check (below). The optional tile pattern on roofs was not done.

## How the shader gets the two coordinates

**Height above the floor.** No pipeline change is needed. The wall bottom of each building is flat at `z_low - 0.3` (roofs.md, scene.py: `base = z_floor`, walls reach down to `z_low - 0.3`), and `buildings.json` has `floor_m = z_floor - z_low`. So at load, per `_feature_id`, the viewer takes the lowest wall vertex `minY` and writes a per-vertex `vec2 aFx = (floorY, topY)` with `floorY = minY + 0.3 + floor_m` and `topY = floorY + eave_m - 0.6` (`height_m` when there is no eave). Cost: one pass over the wall vertices of each tile, plus 8 bytes per wall vertex in memory (not in the download). This is exact for every building that the floor rule produced, also on slopes, because the floor is flat by design. The brief's two fallbacks were weaker: terrain under the fragment is not in the shader, and `fxf=face` (lowest vertex of the triangle, kept as a switch) gives the same wall bottom per face but loses `floor_m`, so on a steep plot the floor line moves down by up to `floor_m` (up to several metres). The two pictures `shots-face/` vs `shots/` differ little on the Brașov slope sample because most `floor_m` there are small.

**Distance along the wall.** `u = dot(world.xz, t) + hash*pitch`, with `t` the horizontal tangent from the world-space vertex normal (`mat3(modelMatrix) * objectNormal`), turned to a canonical sign. The walls have flat per-face normals, so `t` is constant on a face and `u` is continuous. The phase is not tied to the face start, so a face ends with a cut window or an uneven margin at corners (visible, see below).

Other parameters: floor height 3.0 m; window 1.3 m high from 0.85 m above each slab; pitch 2.5 to 3.6 m and window width 36 to 46 % of the pitch, from a hash of `_feature_id`; window tone x(0.92 to 1.08). Window colour: base x (0.62, 0.68, 0.80) at 85 % strength. No window above `eave - 0.6 m`, none below the floor (plinth stays plain), none on faces whose normal is not horizontal. Buildings with usable height above 6.4 m (about 7 m) get a shop level on floor 0: base x 0.86 and wide low windows (72 % of the pitch, 0.45 to 2.3 m). A faint slab line (5 % darker) at each 3.0 m.

**Fade, no moiré.** The camera is orthographic, so distance is no measure. The shader uses the screen derivative: `ppx = max(fwidth(u)/pitch, fwidth(h)/3.0)` (periods per pixel). Full pattern above 10 px per period (`ppx <= 0.10`), no pattern below 3.6 px per period (`ppx >= 0.28`), smoothstep between. When the pattern fades it goes to the mean tone (the average window coverage mixed in), not to the plain colour, so the wall does not jump in brightness. Window edges are anti-aliased with `fwidth`. In practice (`shots-zoom/mosaic.png`, Cluj): at z 1.2 no pattern, at z 1.8 a faint one, clear windows from z 3, full at z 4.5; at the town zoom 0.7 none.

## Measured

Frame time (software renderer, `perf.mjs` orbit adapted to `?fx=win`, 216 steps, median ms; three alternating runs each; the machine was busy with other agents, so noise is about 15 %):

| View | off | on |
|---|---|---|
| Brașov z 2.5 | 113, 92, 88 | 117, 88, 94 |
| Cluj z 6 | 61, 60, 61 | 49, 61, 54 |

No difference can be told from the noise. Draw calls and triangles are identical (56 calls, 333 187 triangles, Brașov). Load time (`loadMs`) about 2.0 s in both. The extra vertex pass was not timed alone; it is one linear loop over the wall positions of each tile.

Unit tests: 5 files, 47 tests passed. Build: `tsc --noEmit` and `vite build` ok. E2E (switch off): `TOWN=fixture pnpm e2e` ALL PASSED; `TOWN=brasov pnpm e2e` ALL PASSED (parts check skipped: no group of three pieces).

Selection and overlay (`check.mjs`, `?fx=win`, Brașov `o=method`, click at the screen position of fid 242): `selected: 242`, `overlay: method`, `highlight {faces: 63, expected: 63}`, no console error. The picture `shots/check-select-overlay-win.png` shows the highlight and the source colours. The windows still show on top of the overlay colours (a darker bluish tint); for a clean overlay the shader should be off while it is on.

## Shots (all in `/Volumes/geana/NAS-devbox/3d-cities/work/spike-33/`, each opened and looked at)

Brașov centre `b=30 p=45..55`; pairs `shots/brasov-<view>-off.png` and `-win.png`; Cluj `shots/cluj-<view>-*.png`; phone `shots/brasov-phone-*.png` (390 x 844); slopes `shots/brasov-slope*-*.png`; per-face floor `shots-face/`; zoom ladder `shots-zoom/mosaic.png` (z 1.2, 1.8, 3, 4.5, on only).

What I saw:

- **Brașov street (z 8) and Piața Sfatului (z 6):** off, the walls are flat cream blocks. On, the long facades read as rows of low-contrast grey-blue windows with a darker shop band; the effect is calm and fits the miniature. The landmark (Casa Sfatului) is unchanged, so it now looks plainer than the houses around it.
- **Brașov block area (z 6):** the 9 to 11 storey blocks get 10 floors of regular windows and a base band. It reads as "block of flats" at once. This is the best case.
- **Cluj street (z 8):** the best picture. The long perimeter blocks and the shopfronts look like a real street. Ground floor bands are good.
- **District (z 2.5):** windows faintly visible on the larger facades; roofs dominate the view, so the gain is modest.
- **Town (z 0.7):** no pattern; the picture equals the off picture except that the average tone is slightly darker (the mean window tone). No moiré, no shimmer seen in `mosaic.png` while crossing the fade (z 1.2 to 3). I did not capture a video; I compared still frames, not frame-to-frame flicker.
- **Phone (390 x 844, z 5):** windows nearly gone (period under 4 px), picture close to off.
- **Slopes (Brașov west hillside, z 6 to 7):** floor lines follow the building floor, windows start above the plinth, the plinth stays plain and reads as a low base. Looks right. Per-face floor looks almost the same here.

Where it looks wrong:

- **Corners:** the grid is not tied to the face start, so a window can be cut at a corner or the end margin is uneven (visible on the Cluj blocks). Small, but a sharp eye sees it.
- **Tiny sheds and one-floor houses:** a building with eave at 2.8 m gets one window row; sheds look like houses. No rule excludes them (the 7 m shop rule does not apply).
- **Party walls and gables:** the part above the eave stays plain; no window sits on a party wall that is hidden, so this is correct but the gable looks blank.
- **Tall blocks with a plinth on a steep plot:** the plinth is plain and tall on the downhill side. Correct, but looks heavy.
- **Overlay mode:** windows tint the source colours (see above).
- **Large landmark-like buildings that are not landmarks** have the same window rhythm as a house; the per-building hash gives variety between buildings, not inside one facade (all floors identical, no balconies, no doors).
- **Windows are not lit or shadowed**; they are only a darker rectangle, so they do not look like openings. At the street zoom this is acceptable.

## Decided

- Switch in the query string, not the hash: `hash.ts` rewrites the hash, and I did not touch it.
- The floor attribute is computed in the browser from the wall mesh and `floor_m`, not in the pipeline. Reason: no pipeline change allowed, and the result is exact.
- Fade by `fwidth`, not by distance: the camera is orthographic.
- Only the `walls` layer, as the brief says. The overview volumes (`ov_`) have no windows; at the zooms where the overview shows, the pattern would be faded anyway.
- Roof tile rows: skipped (optional, not needed to decide).

## Assumed

- `eave_m - 0.6` as the top limit: for a gable end this is below the real wall top. For `eave_m` missing, `height_m` is used.
- The wall bottom is `z_low - 0.3` for every building in `walls`. True by roofs.md; a building with a plinth band keeps the same minimum.
- The test machine renderer (SwiftShader) tells nothing about phones; GPU cost of about 40 ALU ops per wall fragment is small but not measured on a device.

## What a clean version needs

1. From the pipeline: write `floor_y` (or `aFx`-like `FLOOR_Y`) as a vertex attribute of `walls`, or at least list in the contract that the lowest wall vertex is `z_low - 0.3`. Then the load-time pass can go. Today it needs `floor_m` from `buildings.json`.
2. A per-face attribute for the wall coordinate origin and face length (`u0`, `len`), so windows are centred on a face and cut cleanly at corners (whole windows, with a symmetric margin). This is the largest visible gain.
3. A per-building class (house, shop, block, shed, industrial) or at least a floor count, so that sheds and industrial halls get no or other windows; the 3.0 m floor height is a guess for old town houses (3.5 m or more).
4. A rule to switch the shader off while the source overlay is on, and a toggle in the UI (a spec change, not done here).
5. The ground floor: doors, arcades, and no windows on party walls need the party-wall flag per face (the pipeline knows it).

## Open

- Frame time on a real GPU and a phone.
- A video check of flicker during rotation at the fade zoom (stills show none).

## Recommendation

**Change, then ship behind a default-on flag at zooms where it shows.** The pictures at street and block zoom are clearly better than flat walls (Cluj and the Brașov blocks most), the cost is invisible in the measurement, the code is small (about 110 lines, two files), and the default picture is unchanged while the flag is off. But the corner cut and the blank landmarks and sheds need the pipeline items 2 and 3 above first; without them the effect is nice but visibly mechanical. Order: ask for the per-face attribute (2) in the next contract version, keep the load-time floor pass until item 1 lands, and review once more on a GPU. If the owner does not want a contract change, ship as it is for the street zoom only: it is still better than the flat walls. I do not recommend dropping the idea.
