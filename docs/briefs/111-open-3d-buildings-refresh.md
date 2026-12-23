# Brief 111 — Open 3D building data: refresh of the survey for ten places

**For:** Sonnet. Author: session `3d-worker-2312` (Opus), 2026-12-23. **Research only. No build, no code change.**

## Why

The owner asked (2026-12-23) for ten places on the map: Rădăuți, Onești, Sibiu (larger), Târgu Mureș, Brăila, Galați, Iași (larger), Băile Herculane, Sfântu Gheorghe (Covasna county), Craiova. The owner wants the research on open 3D building data first. The survey of 2026-12-11 (`docs/data-sources.md`) is the base. Do not repeat it.

## Read first

`docs/data-sources.md` (sections 1, 3, 4 and the rows and parts on EUBUCCO, Overture, Microsoft, GlobalBuildingAtlas, 3D-GloBFP, LiDAR, Urban Atlas, INP), `docs/briefs/reports/21-height-evidence.md`, the *Verified limits* of `docs/backlog.md`, the Google and trail rules in `CLAUDE.md`.

## Questions

1. **What is new or was missed?** Open datasets with building heights, LoD1/LoD2 models, or better footprints that cover Romania. Check for a new release or a licence change of each dataset in the survey (EUBUCCO after v0.2, Overture, GlobalBuildingAtlas, 3D-GloBFP, Microsoft, Urban Atlas building height). Look for datasets that the survey does not name.
2. **Terrain and LiDAR for these places.** Craiova (Dolj) and Băile Herculane (Caraș-Severin / Mehedinți) lie in LAKI III Zone A (0.5 m, published); Rădăuți (Suceava) and Onești (Bacău) in Zone B. Is any of it open for download today? Test the ANCPI hosts once each.
3. **Municipal or institutional 3D data** for each of the ten places: city GIS, digital twin, open-data portal, university scans.
4. **Monument scans with an open licence** for each place (Sketchfab, Commons, INP `cimec`): name, author, licence, link. Metadata only; download no model.

For each finding give: the link, the licence (quote the text), the coverage of the ten places, the format and the size, and a verdict: use now, ask the holder, or reject with the reason.

## Rules

- Say "published" (with the link), "measured" (a command gave it) or "assumed" for each claim. Say when a page did not open.
- Metadata and page reads only: no file over 20 MB, at most 100 MB in total. One request at a time for each host. Stop at a refusal or a 429 of a host.
- No Google Maps imagery, Street View or 3D tiles. No trail platform. No login, no form, no message to any person or institution.
- Put no name, email or project name of the owner in a request.
- Write only `docs/briefs/reports/111-open-3d-buildings-refresh.md` in the worktree given to you. Start it with the answer: what changes for the ten builds, in at most ten lines. Simplified Technical English. Commit only that file. No push.
