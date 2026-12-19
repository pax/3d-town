# Brief 77 — Bring `docs/data-sources.md` up to date

**For:** Sonnet. **Folders:** `docs/data-sources.md` only, one report.

Read first: the backlog line "`docs/data-sources.md`: apply the remaining corrections of report 35"; `docs/briefs/reports/35-aerial-sources.md` (its corrections for §5.5 and §5.8 and the missing rows); `CLAUDE.md` "Google" rule (owner decision 2026-12-18); `docs/data-sources.md` as it is.

## Work

1. Apply each correction that report 35 names: §5.5 (Panoramax count: the document says 188 where report 35 measured 92 — check which window each number belongs to and write both with their window; KartaView access is restricted), §5.8 (the new Google clauses), and rows for APIA, Copernicus VHR and OpenAerialMap. Quote report 35 as the source of each change.
2. Bring the Google rows in line with the owner decision of 2026-12-18 in `CLAUDE.md`: Google Open Buildings allowed as an open dataset (licence to confirm on the dataset page before first use; no coverage of Europe); Maps imagery, Street View and 3D tiles need the owner's yes for each use, kept separable. Do not change the rule; only describe it.
3. Add the sources that this project started to use since the document was written, one row each, from the activity log and the specs: the MApN/AIGA orthophoto service (CC BY 4.0 by its dataset page, caveat: the service states no licence; AIGA confirmation pending), the GISint layers of ro3d-meta0 (read `docs/specs/scene-contract.md` v2.23 and v2.25 for what they are; one line each, no evaluation), Wikimedia Commons plans and photos used for landmark specs (licences per file, listed in the specs).
4. Web checks: at most 10 requests, generic client, no personal or project data; only to confirm a licence or an access rule that report 35 or the specs leave open. Mark every fact you did not check again as "as of report 35" or "as of <spec>".

## Output

Report `docs/briefs/reports/77-data-sources-corrections.md`: a list of the changes with their source, and what you did not check. Commit on branch `brief-77`.

## Rules

First run `git checkout -B brief-77 main` in your worktree. Edit only `docs/data-sources.md` and the report. Keep the style of `docs/data-sources.md` (ASD-STE100: short sentences, active voice). No push, no upload.
