# Report 40 — Reproduction guide (first version)

## Done

- New folder `docs/guide/` with three files. No code changed.
  - `README.md`: requirements, disk space, the steps from clone to a town in the viewer, how to add a town (`town.yaml` keys, `index.json`, `heights.json`, landmarks), how to check a build, how to publish, the licences of a release, and what was not tested.
  - `sources-worldwide.md`: for footprints, heights, terrain and the aerial image, what Romania uses and what replaces it in the EU and outside Europe. Each claim is marked checked (URL and date), measured, from project docs, or not checked.
  - `porting-gaps.md`: 13 gaps with file and function, the effect, and the smallest change as a proposal.
- Commands run on 15 December 2026, in this worktree, without the external disk:
  - `uv sync` (offline, from the local `uv` cache; environment in a scratch folder, 412 MB by `du`) and `uv run pytest -q`: **483 passed, 37 skipped, 104 s**. The skips need pinned sources or macOS arm64.
  - `python -m pipeline --fixture --out <scratch>` twice: all 13 files identical, manifests included (the fixture has a fixed `built`). `scene.glb` sha256 `25d6abd7…` equals the committed `viewer/public/towns/fixture-py/scene.glb`.
  - `pnpm install --offline` (123 MB by `du`), `pnpm test` (**55 passed**), `pnpm build` (passed; script 661 KB, 171 KB gzip).
  - `TOWN=fixture pnpm e2e`: **fails**. 32 PASS lines, then a Playwright time-out in "menu entry of a missing town shows the error message".
- Web checks: 17 page fetches and 5 HEAD or API requests, with a generic client name and no project detail.

## Measured

- Disk, from `pipeline/sources.lock.json`: OSM Romania 335 MB; six EUBUCCO files 1,344 MB (137 to 310 MB each); nine GLO-30 tiles 383 MB; ten GEDTM30 windows 90 KB; five aerial pieces 62 MB. Total pinned 2.13 GB. One town (Brașov without aerial): about 0.57 GB.
- Stereo 70 distortion away from Romania (`pyproj.Proj("EPSG:3844").get_factors`): scale 1.0012 and grid rotation −4.3° in Budapest; 1.016 and −15.3° in Amsterdam; 1.053 and −23.4° in Lisbon; 1.44 and −77.7° in New York; 7.7 and 31° in Sydney.
- **Defect:** `roofs.HERITAGE_KEYS` holds `ref:RO:LMI`. OSM has 0 objects with that key and 2,748 with `ref:RO:lmi` (taginfo API, 2026-12-15). The heritage roof rule never fires on the LMI code alone.
- **Gap:** `heights.load_eubucco` does not read `geometry_source`. EUBUCCO publishes two non-ODbL sources (Prague CC BY-SA, Abruzzo CC BY-NC) and says to filter them with that column. No effect in Romania.
- HEAD requests (2026-12-15): GEDTM30 global file 200, 432,407,644,715 bytes, Last-Modified 2026-09-23; a GLO-30 tile over Amsterdam 200; EUBUCCO `NL33.parquet` 200.

## Hard

- The worktree branch started at `3eccf5b`, 141 commits behind `main`; the brief was not in it. I fast-forwarded the branch to `main` (`ee499f7`) before the work. The branch had no own commits, so nothing was lost.
- The backlog asks to "run the guide once on a town outside Romania" before writing. That is not possible without the data disk and without downloads. The guide marks every untested step "(not run)", and `porting-gaps.md` is from reading the code.
- Some primary pages did not answer or did not give the fact: Zenodo API timed out (the HTML pages answered); the French IGN orthophoto page renders only with JavaScript; the Overture fixed credit line, the CRS of the 3D-GloBFP shapefiles, the licences of the non-European 3D-GloBFP records and the GEDTM30 DOI in the code (`10.5281/zenodo.14900180` against the v1.2.0 record `18887460`) stay not checked.

## Decided

- **Three files, not a README section.** The brief named the folder. The root `README.md` is a research index; a long guide there would bury it. Cost of the alternative: one file to find, but mixed audiences.
- **Proposals keep Romanian bytes.** Each new `town.yaml` key defaults to today's value, so the nine towns rebuild to the same bytes. A proposal that changes them (the `ref:RO:lmi` fix) is marked as needing its own brief and screenshots.
- **Keep the EUBUCCO match in EPSG:3035.** It is the native CRS of EUBUCCO and is equal-area in Europe. Moving the match to the town CRS can flip border cases and change the Romanian bytes.
- **UTM for new towns.** A town-centred transverse Mercator would be marginally better, but an EPSG code is simpler to write, to check and to store in `origin.crs`.
- **Google Open Buildings: licence stated, use not recommended.** The project rule on Google covers it. The guide also warns that Overture contains Google footprints, which must be filtered out under the same rule.
- **No WIP note.** The task was one session of documentation; the caller asked for no backlog or log edits.

## Proposed lines (for the owner or Opus to add)

**`docs/backlog.md`, under "Owner direction, 2026-12-16", replace the guide line with:**

```
- [~] Reproduction guide, worldwide: first version in `docs/guide/` (brief 40, report 40). Not yet tested on a town outside Romania: needs the data disk and the code changes of `docs/guide/porting-gaps.md` (gaps 1 to 3) first.
- [ ] Brief: `crs` and `osm.url` keys in `town.yaml` (porting gaps 1 and 2). Defaults keep the nine towns byte-identical.
- [ ] Brief: `heights: {source: none}`, credits only for used sources, deploy check without EUBUCCO when no height uses it, EUBUCCO `geometry_source` licence filter (porting gaps 3 and 10).
- [ ] Test build of the guide on one EU town and one town outside Europe, after the two briefs above. Record each failing step in `docs/guide/porting-gaps.md`.
- [ ] Bug: `roofs.HERITAGE_KEYS` has `ref:RO:LMI`; the OSM key is `ref:RO:lmi` (0 against 2,748 objects, taginfo 2026-12-15). The fix can change Romanian roofs: rebuild and look at screenshots.
- [ ] Bug: `TOWN=fixture pnpm e2e` fails on a clean machine (no town built): time-out in "menu entry of a missing town shows the error message" (porting gap 12).
- [ ] GLO-30 mosaic for a scene that crosses a whole-degree line (porting gap 4; assumed, not tested).
```

**`docs/activity-log.md`, a new section `## Reproduction guide` with this entry:**

```
### 2026-12-15 — Brief 40: reproduction guide, first version (Opus; docs only)
- **Done:** `docs/guide/README.md`, `sources-worldwide.md`, `porting-gaps.md`. Without the data disk: `uv run pytest -q` 483 passed, 37 skipped (104 s); fixture built twice, 13 files identical, `scene.glb` equals the committed one; `pnpm test` 55 passed; `pnpm build` passed; `pnpm e2e` on the fixture fails at the missing-town menu step.
- **Hard:** no real town and no town outside Romania could be built (disk not mounted, no downloads); every such step is marked "not run". The worktree branch was 141 commits behind `main` (fast-forwarded).
- **Decided:** new `town.yaml` keys default to today's values, so Romanian releases stay byte-identical; the EUBUCCO match stays in EPSG:3035; UTM zones for new towns. Measured: Stereo 70 scale 1.016 and grid rotation −15° at Amsterdam, 1.44 and −78° at New York. Found: `ref:RO:LMI` in `roofs.HERITAGE_KEYS` matches no OSM object (the key is `ref:RO:lmi`, 2,748 objects); `load_eubucco` does not filter the two non-ODbL EUBUCCO sources.
```
