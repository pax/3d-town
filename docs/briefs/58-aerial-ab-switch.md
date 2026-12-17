# Brief 58 — A switch in the viewer: roof colours from the photo, or from the palette

**For:** Sonnet. **Folders:** `pipeline/` (`aerial.py`, `export.py` or where `buildings.json` is written, tests), `viewer/src` (the overlay menu, `town.ts`), one report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit in small chunks.

Owner request (2026-12-18), about the roof colours of Sighișoara and about Constanța: "how does this work, can you show some of this things with a switch so I can decide?"

Read first: `docs/specs/scene-contract.md` (v2.10 aerial roof colour, v2.13 `roof_reason`, v2.15 `aerial_trees`, v2.16 tint texture; the height-source overlay), `viewer/src/town.ts` and the code of the existing source-colour overlay (it recolours buildings by `_feature_id`), `pipeline/pipeline/aerial.py`.

## Task

1. **Data.** For each building whose roof colour comes from the photo or from a neighbour, the release also records the palette colour that the roof had without the aerial stage, in `buildings.json` (a short optional field, for example `roof_palette: "#rrggbb"`), and how the colour was chosen if that is not there yet (`trusted`, `neighbour`, `palette`). Measure the growth of `buildings.json` (gzip) per town; the first view of each town stays at most 3 MB (Constanța is at 2.89 MB: if the field does not fit there, propose a smaller encoding, for example an index into the palette).
2. **Switch.** The display menu of the viewer gets one new group "Detalii din aerofoto" with three independent switches, all on by default: roof colours (photo / palette), trees from the photo (layer `aerial_trees` on / off), yard green (the tint texture on / off). They only show in a town that has the data. The roof switch recolours the roof vertices of the buildings in the loaded tiles and in the overview, and applies to tiles that load later. A roof whose shape changed by the tile hint keeps its shape: say in the UI text or the report that the switch changes colour only.
3. The state goes into the URL hash (a short key, off values only), so that the owner can send a link of each variant. A reload keeps it. The switches do not change what is downloaded.
4. A second, read-only mode for judging: an overlay "sursa culorii" that paints roofs by how the colour was chosen (photo, neighbour, palette), with a legend, like the height-source overlay.
5. Romanian UI copy, short; one term for each concept.

## Checks

1. Two builds identical (`built` line excepted) for Sighișoara. A town without aerial data (the `fixture`) is unchanged in bytes.
2. Full `uv run pytest -q` alone after your last pipeline change; `pnpm test`; `pnpm build`; `pnpm e2e` on sighisoara, constanta, brasov (add a check that the roof switch changes roof colours and that the URL key restores it).
3. Pictures: Sighișoara citadel and Constanța old town, each with all on, roofs from the palette, trees off, green off, and the "sursa culorii" overlay; phone size once. Read every PNG.
4. Frame time of the toggle on Brașov (how long the recolour takes with all home tiles loaded).
5. Report `docs/briefs/reports/58-aerial-ab-switch.md` with the proposed contract text (v2.20), backlog and log lines, the example links for the owner (`http://localhost:5173/#t=…`), and what you did not check.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Do not change the fit, the colours or the tree rules: this brief only records and displays. Build into `viewer/public/towns/<id>/` of your worktree; baselines in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only). Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/ab-58/`. Another agent (brief 57) changes the start-up, the town menu and `index.html`: keep your change to the display menu, the overlay code and `town.ts`, and keep diffs in shared files small. Use your own port, not 5173. No new dependency. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No push, no upload.
