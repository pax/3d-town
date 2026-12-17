# Brief 54 — Painted openings on the Sighișoara landmark models

**For:** Sonnet. **Folders:** `towns/sighisoara/overrides/landmarks.yaml`, `pipeline/pipeline/landmarks.py` only if a model needs it, tests, one report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit after each model.

Read first: `docs/specs/landmarks.md` §25 (painted openings, brief 52) and the sections of the Sighișoara models, `docs/briefs/52-landmark-openings.md` and its report, the `openings` and `clocks` entries of the clock tower in the YAML.

## Task

1. Add `openings` (and `clocks` where the building has one) to the Sighișoara landmark models that have none, in this order: the gate buildings under the clock tower, Biserica din Deal, Biserica Mănăstirii, then the wall towers in the order of how visible they are in the home view. Same rules as brief 52: values from the sources that the spec cites and from Wikimedia Commons photos (state file name and licence; copy no photo into the repository); each value labelled measured, published or assumed; a facade that no photo shows gets the rhythm of the opposite one, labelled assumed. No Google imagery, no street-level imagery services.
2. Level of detail as in brief 52: window rows with the right count and rhythm, lancets on the churches, main doors, loopholes on the towers only where they read at street zoom. A round head must read as round at street zoom: use enough arc points for a portal (brief 52 cut them and the Casa Sfatului portals read as gables); if the cost allows, give the two Casa Sfatului portals round heads again **only if** the 500 m Brașov test scene stays under its limit (see rules).
3. Report triangles and gzip bytes per model before and after, and the first view of Sighișoara (today 2.78 MB; limit 3 MB).

## Checks

1. Two Sighișoara builds identical (`built` line excepted). Oradea identical to `/Users/pax/xdev/l/3d-town/viewer/public/towns/oradea/`.
2. Full `uv run pytest -q` alone after your last code change; `pnpm test`; `pnpm e2e` on sighisoara (and brasov if you touched it).
3. Pictures per model, before and after, same camera, at street zoom and one home view of the citadel. Read every PNG; say what is wrong or ugly.
4. Report `docs/briefs/reports/54-sighisoara-landmark-openings.md` with the text for `docs/specs/landmarks.md`, backlog and log lines, what is left.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. **Do not change the 3 MiB limit in `pipeline/tests/test_release.py`**; the 500 m Brașov test scene is 596 bytes under it, so leave the Brașov models alone unless your change makes that scene smaller or equal. Do not change volumes, heights or roofs. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/openings-54/`; fetched photos go there, each batch in its own folder. Web: Wikimedia Commons and Wikipedia only, a few dozen requests, generic client name, no project or personal data. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No new dependency. No push, no upload.
