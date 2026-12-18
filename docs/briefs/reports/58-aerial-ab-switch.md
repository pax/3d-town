# Report 58 — Aerial switches in the viewer

Branch `worktree-agent-a7dff6bd6942eba19`. Brief: `docs/briefs/58-aerial-ab-switch.md`. Date: 2026-12-18.

## What changed

- **Pipeline.** A record in `buildings.json` that has `roof_colour` now also has `roof_palette` (`#rrggbb`): the palette colour of the same roof without the aerial stage. The palette colour is the same function of fid, seed and shape that the build used before brief 36. The existing field `roof_source.method` (`trusted` or `neighbour`) already tells how the colour was chosen, and a record without `roof_colour` is a palette roof. No second field was needed. Files: `pipeline/pipeline/scene.py`, `pipeline/pipeline/export.py`, test in `pipeline/tests/test_aerial.py`.
- **Viewer.** New display menu (button "Detalii din aerofoto", layers icon) with three switches, all on at the start: "Culorile acoperișurilor", "Copacii", "Verdeața curților". A switch shows only in a town that has that data. A fourth box, "Sursa culorii acoperișului", turns on the read-only overlay (blue: din aerofoto, orange: după vecini, grey: din paletă, light: alte clădiri) with a legend and counts. Files: `viewer/index.html`, `viewer/src/town.ts`, `main.ts`, `hash.ts`, `types.ts`, `style.css`.
- **URL.** `x=` lists the switches that are off: `roof`, `trees`, `green`. `o=colour` is the new overlay. A reload keeps both. The switches do not change what is downloaded (checked: the files are the same with and without `x=`).

## Data field: size cost (buildings.json, gzip level 6)

| Town | records with the field | before | after | cost |
|---|---|---|---|---|
| Sighișoara | 2251 | 189 341 | 201 018 | +11.7 KB |
| Constanța | 513 | 39 892 | 42 626 | +2.7 KB |
| Brașov | 4696 | 322 322 | 346 417 | +24.1 KB |

About 5 bytes of gzip for each record. Other towns were not built (the overseer rebuilds them). A smaller encoding was not needed.

Everything else is byte-identical to the baseline: `overview.glb` is the same for the three towns, and the 9 Sighișoara tiles are the same. In `buildings.json` only the new field differs (checked record by record for Sighișoara).

## First view (PROD build, `first-view.mjs`, settled, gzip)

| Town | 1280x800 | 390x844 |
|---|---|---|
| Sighișoara | 2.83 MB | 1.01 MB |
| Constanța | 2.91 MB (before: 2.89) | 0.49 MB |
| Brașov | 2.75 MB | 2.18 MB |

All three stay at or under 3 MB.

## Tests (what I ran)

- Two builds of Sighișoara: identical bytes in every file; only `built` in `manifest.json` differs. The fixture has no aerial data and its code path is not changed (`roof_palette` is written only where `roof_rgb` is set); I did not rebuild it, and the pipeline test suite (fixture-py writer) passed.

- Full `uv run pytest -q` after the last pipeline change: 537 passed, 30 skipped.
- `pnpm test`: 56 passed (new: hash test for `x=` and `o=colour`).
- `pnpm build`: passes (strict tsc).
- `pnpm e2e`: sighisoara all passed (101), constanta all passed (115), brasov all passed (101), fixture all passed after one fix (see below; the fixture has no aerial data, its release is not rebuilt and unchanged). The new block 15 checks: the button shows only with data; roofs start with the photo colour; switch off gives the palette colour on the nearest building with both colours; `x=roof` in the link; switch on again; the overlay colours the building and shows the legend; a link with `x=roof,trees,green` opens with palette roofs; a reload keeps it; no console errors.
- One test fix: the old check "9 buttons with a name" now expects 10 (the display button is always in the page; it is hidden when the town has no aerial data). Sighișoara, Constanța and Brașov were re-run or run with the final value of the check except Constanța and Brașov, which ran with the earlier one (count by data); the fixture ran green with the final value.

## Roof switch time (Brașov, `scripts/perf58.mjs`, headless software GL)

With 12 tiles loaded (`#t=brasov&z=0.7`, wait 15 s): the first switch to palette takes 16 ms of JavaScript (it builds the palette colours of every mesh). Later switches take 0.0-0.2 ms of JavaScript: the switch swaps one colour attribute for each mesh. The time to the next painted frame is 27-282 ms, the same as the time of a normal frame in this software renderer (trees and yard green toggles show 280-340 ms). So the recolour costs about one frame. Only one tile loads at the home view without the wait (the first-view budget); the measure above is with the idle stream finished.

## Pictures (read: all of them)

Folder `/Volumes/geana/NAS-devbox/3d-cities/work/ab-58/pics/`:

- `sighisoara-citadel-{all-on,roof-palette,trees-off,green-off,colour-source}.png`
- `constanta-old-{all-on,roof-palette,trees-off,green-off,colour-source}.png`
- `phone-sighisoara-menu-colour-source.png` (390x844, menu open, overlay on)

What the pictures show: the switches do what the labels say. In the roof-palette pictures, some roofs are grey and pitched (Constanța: the big building at the bottom; Sighișoara: some roofs in the upper right). These are roofs that the tile hint kept pitched: their palette colour is the flat grey tone (see "Choices").

## Choices

1. **Palette colour of a tile-hint roof is the flat tone.** Without the aerial stage such a roof would be flat and grey. The switch shows that colour on the pitched shape. Reason: the owner compares what the photo changed. Cost of the alternative (the clay tone of the pitched rule): the palette view would hide that part of the change. One line in `scene.py` changes it.
2. **Roof vertices in the overview are found by colour.** The overview mesh holds walls and roofs together. A roof vertex is a vertex with exactly the aerial colour of its building (within 1 step of 8 bits). Walls are plaster tones. The alternative (a new vertex attribute) would change every GLB; this change does not touch any GLB.
3. **The colour overlay paints the whole building**, as the height overlay does. Reason: no roof detection needed, and the same code path.
4. **A switch row is hidden when the town has no data for it.** Roofs: any record has `roof_palette`. Trees: `stats.aerial.trees_green.trees_kept > 0`. Yard green: `tint_png_bytes > 0`.
5. **Palette colours build when first needed**, and at once for a tile that loads while the switch is off. Reason: no memory or time cost for a viewer who never touches the switch.
6. **URL key `x`**, values `roof`, `trees`, `green`, comma separated, off values only. Reason: short, and the default (all on) adds nothing to the link.
7. **Phone:** the open menu sits below the title, and the legend hides while it is open (they overlapped in the first picture; fixed and read again).
8. **The overlay opens from the menu**, not from `btn-overlay`; that button keeps its meaning (height source). The two overlays exclude each other.

## Proposed contract text (v2.20)

> ## v2.20: palette roof colour and viewer switches for aerial details (from brief 58)
>
> - `buildings.json` record, optional: `roof_palette` (`#rrggbb`). It exists exactly when `roof_colour` exists. It is the palette colour that the roof would have without the aerial stage (the flat grey tone when `roof_reason` is `aerial_tile`). The scene never uses it. The viewer shows it when the roof switch is off.
> - The viewer reads: `roof_colour`, `roof_palette`, `roof_source.method` (the source of the colour: `trusted` is the photo, `neighbour`, or no `roof_colour`: palette), `manifest.stats.aerial.trees_green.trees_kept` and `.tint_png_bytes` (whether a town has aerial trees and yard green).
> - Viewer: the display menu has three switches (roof colours, trees, yard green) and the overlay "sursa culorii". Link: `x=` lists the switches that are off (`roof`, `trees`, `green`); `o=colour` is the overlay. A switch changes colour or visibility only. It does not change the roof shape or the download.
> - Changes line: `v2.20 (2026-12-18): optional roof_palette; viewer switches and link key x=.`

## Backlog and log lines (for the overseer to add)

- Backlog: `[x] Switch for aerial roof colours, trees and yard green in the viewer; overlay "sursa culorii" (brief 58).` Open: rebuild the nine towns so that all show the field; decide the default of each switch after the owner has compared.
- Log: `2026-12-18 — Aerial switches in the viewer. Done: roof_palette on records with roof_colour (+11.7 KB gzip Sighișoara, +2.7 KB Constanța, +24.1 KB Brașov); display menu with three switches and the overlay "sursa culorii"; link key x=. Hard: the overview mixes walls and roofs in one mesh, so roof vertices are matched by exact colour. Decided: the palette colour of a tile-hint roof is the flat tone (honest A/B, but those roofs show grey on a pitched shape).`

## Links for the owner (dev server on your own port; hash after `#`)

- All on: `http://localhost:5173/#t=sighisoara&b=200&p=45&z=3&c=0,0`
- Roofs from the palette: `http://localhost:5173/#t=sighisoara&b=200&p=45&z=3&c=0,0&x=roof`
- No aerial trees: `...&x=trees`; no yard green: `...&x=green`; all three off: `...&x=roof,trees,green`
- Source of colour: `...&o=colour`
- Constanța old town: `http://localhost:5173/#t=constanta&b=30&p=55&z=3&c=0,0` plus the same keys.

## Not verified

- Only Sighișoara, Constanța and Brașov were built. The other six towns, `luxembourg` and the `fixture-*` releases were not rebuilt. Sibiu and Oradea use schema 1 (one `scene.glb`); the switch code path for schema 1 was not run in a browser with aerial data (the code is the same `ingest`, but I did not test it).
- No test on a real GPU or on a real phone. Frame times are from software GL.
- The yard-green switch removes the tint texture from the terrain material. I checked it in pictures (Constanța, Sighișoara) and not with a pixel test.
- Safari and Firefox were not tried.
- A building whose roof colour equals a wall colour within 1 step would be recoloured on its walls in the overview. I did not find one; I did not check all towns.
