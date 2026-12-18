# Brief 59 — Painted openings on the other Brașov landmark models

**For:** Sonnet. **Folders:** `towns/brasov/overrides/landmarks.yaml`, `pipeline/pipeline/landmarks.py` only if a model needs it, tests, one report. Check the mount of the data disk before each use; run nothing that you cannot stop in a minute; commit after each model.

Owner, 2026-12-18: finish the landmark openings; the raw size limit of the test scene is now 8 MiB.

Read first: `docs/specs/landmarks.md` §25 and the sections of the Brașov models, `docs/briefs/52-landmark-openings.md`, `54-sighisoara-landmark-openings.md` and the report of 52, the `openings` and `clocks` entries already in the two YAML files.

## Task

1. Round heads (key `arc`, 7 points) for the two Casa Sfatului portals and any other round opening of brief 52 that reads as a gable.
2. Add `openings` (and `clocks`) to the Brașov models that have none, in this order: Sf. Nicolae, Biserica Adormirea Maicii Domnului, Sfinții Petru și Pavel, Poarta Ecaterinei, Poarta Șchei, the parish house, Bastionul Țesătorilor, Turnul Alb, Turnul Negru, then the rest. Same rules as briefs 52 and 54: values from the sources that the spec cites and from Wikimedia Commons photos (state file name and licence; copy no photo into the repository); each value labelled measured, published or assumed; a facade that no photo shows gets the rhythm of the opposite one, labelled assumed. If you cannot tell which face a photo shows, leave that face without openings and say so. No Google imagery, no street-level imagery services.
3. The Biserica Neagră dials are plain blue octagons: check the photos and give the dials the real base colour and, if cheap, a rim.
4. Sizes: triangles and gzip bytes per model before and after; the Brașov `overview.glb`; the first view of Brașov on the final build (today 2.73 MB; limit 3 MB: this is the real limit, keep the openings cheap).

## Checks

1. Two Brașov builds identical (`built` line excepted). Oradea identical to `/Users/pax/xdev/l/3d-town/viewer/public/towns/oradea/`.
2. Full `uv run pytest -q` alone after your last change; `pnpm test`; `pnpm e2e` on brasov.
3. Pictures per model, before and after, same camera, at street zoom, and one home view of Piața Sfatului. Read every PNG; say what is wrong or ugly.
4. Report `docs/briefs/reports/59-brasov-landmark-openings.md` (write the file) with the text for `docs/specs/landmarks.md`, backlog and log lines, what is left.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Do not change volumes, heights or roofs. A per-model triangle budget in the tests may rise by at most a third when the openings need it; say which. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/openings-59/`; fetched photos go there. Web: Wikimedia Commons and Wikipedia only, a few dozen requests, generic client name, no project or personal data. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No new dependency. No push, no upload.
