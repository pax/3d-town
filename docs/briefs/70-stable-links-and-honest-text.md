# Brief 70 — Stable links, and a viewer that says what it draws

**For:** Sonnet. **Folders:** `pipeline/pipeline/` (`build.py`, the export of `buildings.json` and `manifest.json`), `pipeline/tests/`, `viewer/src/` (`features.ts`, `landing.ts`, `labels.ts`, `hash.ts` only), `viewer/tests/`, `docs/specs/scene-contract.md` (only the v2.22 section below), one report. Check the mount of the data disk before each use.

Read first: `docs/reviews/2026-12-18-project-audit.md` findings 3 (last two paragraphs) and 5; `docs/specs/scene-contract.md` (`buildings.json`, `manifest.json`, v2.7, v2.21); `pipeline/pipeline/build.py` (the record loop near "buildings -> contract records", the `credit` list); `viewer/src/features.ts` (`selectedFid`, `linkReference`).

Another session (ro3d-meta0, brief 80) adds `info.json` (contract v2.21) and an info section to the card. Do not touch `info.json`, the card layout or `main.ts`. Rebase on `main` before the last commit if `main` moved.

## Contract v2.22 (decided by the overseer; write this section into the contract as given, then implement it)

- **Source id.** A record without an OSM reference (`osm: null`, an EUBUCCO-only footprint) gets `src: "eub/<EUBUCCO id>"`. A record with an OSM reference gets no `src`. The id is the EUBUCCO polygon id of the pinned release; the release itself is named in `manifest.sources`.
- **Link.** The viewer writes `s=eub/<id>` for such a record and reads it back through the same index as `way/…`. A link `s=<number>` (a bare `fid`) stays readable for old links, but the viewer no longer writes it for a record that has an OSM reference or a `src`. A bare `fid` that does not exist in the release gives the existing "unknown reference" notice.
- **Counts.** `manifest.stats.selections`: the number of things a visitor can select inside the detailed square: one for each group, plus one for each record without a `parent`, with `kind: building` only (no context). The landing card shows this number when present, else `stats.buildings`.
- **Credits from counts.** The EUBUCCO `changes` text is built from the counts of the build: heights matched (n), heights by area transfer (n), footprints added without an OSM building (n). A part with n = 0 is left out. The sentence "the footprints are not used" appears only when no footprint was added.
- A release without `src` or `stats.selections` stays valid; the viewer falls back.

## Work

1. Implement v2.22 in the pipeline and the viewer, with unit tests: a link to an EUBUCCO-only record survives a rebuild in which a new outline is inserted before it (the `fid` moves, `s=eub/…` still selects the same footprint); the credit text for a town with fill on and off; `stats.selections` on the Sibiu numbers of the audit (310 grouped selections inside the detailed square, 1,077 rows; check that your count reproduces 310, or explain the difference).
2. **Card text** (`labels.ts`): heights from levels (`height_method` for levels, see `heights.py`) are a conversion at 3 m a level plus up to 3 m for a roof. Show that in Romanian on the card ("Calculată din numărul de etaje: 3 m pe etaj"), next to the existing estimate notes. Do not move technical ids.
3. **Aerial caveat:** the aerial source entry has a `caveat` (v2.10). Check that the credits panel shows it; if not, show it.
4. **Rebuild all 14 places** into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-70/<id>/`. Compare with the releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only): every `.glb` must be byte-identical; `buildings.json` and `manifest.json` differ only in the new keys and the credit text. Two builds of one town give the same bytes. Give `stats.selections` and the new credit text for each place in the report.
5. `pnpm build`, `pnpm test`, `pnpm e2e` (fixture) and the pipeline tests that do not rebuild every town must pass.

## Output

Report `docs/briefs/reports/70-stable-links-and-honest-text.md`: the change, the tests, the table of step 4, and what you did not check. Commit on branch `brief-70`. Do not copy the rebuilt releases into the main checkout; the overseer does that.

## Rules

Do not edit `docs/backlog.md`, `docs/activity-log.md`, any `town.yaml`, other spec sections, or files outside the folders above. No network request. No new dependency. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. Do not run the full test suite beside browser tests. Dev server port 5186 if you need one. Revert any change to `pipeline/sources.lock.json` that a build makes. No push, no upload.
