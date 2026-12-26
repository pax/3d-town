# Brief 153: a search bar that is always visible (trial for the owner)

General rules (git, machine, checks): `docs/briefs/00-place-rules.md`. Worktree and branch `brief-153`; output in `work/brief-153/`. Viewer only, no contract change.

**Owner's words:** "a search bar for streets or landmarks, places" (2026-12-25). Earlier: the controls "shouldn't be too buttony, on the contrary, remove the button border/boxes", "somewhat print like, while still visible"; white symbols and titles with a thin outline and a shadow.

**Build two variants behind a switch**, off by default, so that nothing changes for visitors: `?bara=1` and `?bara=2` (kept for the session).
1. **Line under the title:** a thin underlined field like "Caută un loc" on the start page, white with the outline of the title, under the town name and its small links. Placeholder "Caută o stradă sau un loc".
2. **Line at the bottom centre:** the same style, above the credit line.

- It uses the search that exists (`viewer/src/search.ts`): the same results, keys, highlight and data loading. Streets load only at the first focus. No second search code.
- The magnifier button stays for phones; at 700 px width or less no bar shows. On a wider screen the bar replaces the button.
- The result list opens beside the field, never under the controls or over the title. Escape closes, `/` focuses the field if no other key uses it.
- It must not cover names, the legend or the joined-scene links at 1280 × 720. It must stay readable on the light and the dark looks (normal, Rețea, Lut) and on the orthophoto.
- Labels for screen readers; focus visible.

**Deliver:** pictures of both variants (1440 × 900, 1280 × 720; Brașov, Yogyakarta, Mamaia joined, Lut look; list open and closed), your recommendation in three sentences, and the report `docs/briefs/reports/153-search-bar-trial.md`.
**Checks:** `tsc`, Vitest, e2e on `fixture` and `brasov` without the switch, and a short check of the switch added to `e2e.mjs`.
