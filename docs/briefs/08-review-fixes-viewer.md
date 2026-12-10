# Brief 08 — Viewer fixes from the Opus review

**For:** Sonnet. **Folder:** `viewer/`. **Do not push.**

## Goal

Fix the viewer findings of `docs/reviews/2026-12-10-opus-review.md` and the open points of brief 06.

## Read first

`CLAUDE.md`, `docs/reviews/2026-12-10-opus-review.md` (F2, F3, F4, F22–F26), `docs/specs/scene-contract.md` (v1.2: read the *Changes* section), `docs/briefs/reports/06-viewer-polish.md`, then `viewer/src/`.

## Setup

The releases are git-ignored. Copy `/Users/pax/xdev/l/3d-town/viewer/public/towns/brasov/` and `.../sibiu/` into your worktree (read only at the source). A parallel agent rebuilds both with new manifest fields (`licence`, `licence_url`, per-source `licence_url`, `changes`, `download`) and new building fields (`roof_pitch_deg`, `floor_m`). Your code must work with the old and the new files: treat each new field as optional.

## Tasks

1. **F3 — links by OSM reference**: the viewer writes `s=way/123456` (the `osm` value of the building) and reads both an OSM reference and a number. If the reference is not in the release, load the view without a selection and show a short notice. Unit and end-to-end tests.
2. **F2 — interval wording**: do not present `interval_m` as an error range. Label it "Dispersia modelului" with a one-line explanation, or remove it from the card and keep it in a details row. State which and why.
3. **F26 — source labels**: map `dataset` and other internal strings to Romanian labels. A visitor must not see a file path such as `docs/specs/landmarks.md`.
4. **F23, F24 — credit line**: a short line that never truncates the names: "© OpenStreetMap · EUBUCCO · GEDTM30 · Copernicus DEM · Detalii". "© OpenStreetMap" links to the `url` of the OSM source (fallback `https://www.openstreetmap.org/copyright`). "Detalii" opens the panel. Build the line from `manifest.sources`; do not hard-code the names.
5. **F22, F25 — credits panel**: show the release licence from the manifest ("Conține date OpenStreetMap și EUBUCCO, disponibile sub ODbL 1.0", with the link), and for each source its licence link and its `changes` text when present.
6. **F4 — `FrontSide`** for `walls`, `roofs`, `context`, `landmarks`. Check all screenshots for holes: if a layer shows missing faces, keep `DoubleSide` on that layer and report it as a pipeline winding defect with the building id.
7. **Card on the phone**: when the bottom card is open, shift the view centre so that the selected building stays visible above the card.
8. **Missing town**: when a town file answers with HTML (the dev server fallback), show "Orașul nu este disponibil încă." and not the JSON error.
9. **New fields**: show `roof_pitch_deg` ("Panta acoperișului ≈ 45°") and `floor_m` when over 0.5 m ("Soclu ≈ 1,5 m") in the card details.

## Constraints

- No new runtime dependency. Do not change the contract, `pipeline/`, `towns/` or the releases.
- Interface text in Romanian with diacritics, short sentences.
- Keep render-on-demand.
- The internal disk has about 550 MB free. Keep temp files small. Stop each background process that you start before you report.

## Done when

`pnpm build`, `pnpm test`, `pnpm e2e` (fixture, `TOWN=brasov`, `TOWN=sibiu`) pass. Shots for both towns are correct; look at them (Read tool), with the 390 × 844 size.

## Report

Commit in small chunks. End with `docs/briefs/reports/08-review-fixes-viewer.md` (commit it): **Done / Hard / Decided / Measured / Assumed / Open**. Do not edit `docs/backlog.md` or `docs/activity-log.md`.
