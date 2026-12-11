# Brief 15 — Opus review of the wide Brașov and the landmark set

**For:** Opus. **Output:** `docs/reviews/2026-12-11-opus-review-wide.md` (new, do not commit). Read-only on code.

## Questions

1. Correctness of the tiled release (briefs 09 and 12) against `docs/specs/scene-contract.md` schema 2: tile assignment, stable `fid` and OSM references across tiles, the overview hide/show rule, hashes and stats in the manifest, credits and licence fields, the forest budget.
2. The eight landmark models against `docs/specs/landmarks.md`: for each, verify from the release files and the renders in `/Volumes/geana/NAS-devbox/3d-cities/work/landmarks-12/` that the recognition points hold. Look at the renders the implementer did not open. List each deviation from the spec and judge it.
3. Write the two small spec changes that the implementer proposed, as exact text for `docs/specs/landmarks.md`: one eave level per edge for the ring of Bastionul Țesătorilor, and the narrower clock tower box of Biserica Sfântul Nicolae. Do not edit the spec; put the text in the review.
4. The 261 buildings more than 3 m into the slope: where are they (which tiles), and what rule or data would fix them at 30 m terrain resolution?
5. Claims in reports 09 and 12 that the files do not support. Tests that do not test what their name says.
6. What would a resident of Brașov notice first as wrong, from the screenshots in `/Volumes/geana/NAS-devbox/3d-cities/work/wide-09/shots/final/` and `landmarks-12/shots/`? Rank the five most visible faults.

## Rules

Each finding: severity, file and line, what is wrong, how verified (ran / read / inferred), the fix in one or two sentences. Do not modify code, specs, backlog or log. Two agents work in git worktrees now; do not touch `.claude/worktrees/`. For Python, export `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline` and `UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache`; write only under `/Volumes/geana/NAS-devbox/3d-cities/work/review-15/`. Do not run a build that writes into the repository or rewrites `SOURCES.json`.
