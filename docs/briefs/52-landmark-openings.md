# Brief 52 — Painted openings on the landmark models

**For:** Sonnet. **Folders:** `pipeline/pipeline/landmarks.py`, `towns/{brasov,sighisoara}/overrides/landmarks.yaml`, tests, one report. The data disk can be detached at short notice: check the mount before each use, run nothing that you cannot stop in a minute, commit in small chunks.

Read first: `docs/specs/landmarks.md` (§1, §7 primitives `panel`, `slab`, `arch`, and the "not modelled" lists), `docs/specs/scene-contract.md` (windows: v2.11 `_WALL` and the windows shader), the landmark code, and the backlog line "Windows, left".

## Why

Generated buildings have shader windows. The landmark models have blank walls and look bare beside them: Casa Sfatului, Biserica Neagră, Sf. Nicolae, the bastions and gates in Brașov; the clock tower, the churches and the towers in Sighișoara.

## Task

1. Add painted openings (dark recessed-looking panels on the wall face, built from the existing `panel` and `arch` primitives; no new primitive unless you show that one is needed) to the landmark models. Per model, choose the openings from the photos and sources that `docs/specs/landmarks.md` already cites for it, and from Wikimedia Commons photos of the building (state the file name and licence of each photo that you measure from; do not copy a photo into the repository). No Google imagery, no street-level imagery services.
2. Level of detail: rows of windows with the right count, rough size and rhythm per facade; tall lancet windows on the church naves and choirs; the clock faces on the two clock towers as a plain disc; main doors and portals. No tracery, no glazing bars, no statues. A facade that you cannot see in any photo gets the rhythm of the opposite facade, labelled **assumed**.
3. The windows shader must not draw windows on landmark walls (check what it does today on a landmark and keep it off there).
4. Each value in the YAML or the code carries its label as the spec requires: measured (from which photo), published, or assumed.
5. Do the two showcase models first and commit each: Casa Sfatului, then the Sighișoara clock tower. Then Biserica Neagră, then the others in the order of how bare they look in the home view. Stop when the time or the picture quality says so, and list what is left.
6. Size: report the triangle count and the gzip bytes per model before and after. The first view of Brașov and Sighișoara stays at most 3 MB (today 2.73 and 2.78 MB; landmarks sit in the overview, so the margin is small: keep the openings cheap, two triangles per window).

## Checks

1. Two builds identical (`built` line excepted) for Sighișoara. Towns without landmarks: bytes identical to `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (check Cluj or Oradea).
2. Full `uv run pytest -q` alone after your last code change; `pnpm test`; `pnpm e2e` on brasov and sighisoara.
3. Pictures per model, before and after, same camera, at street zoom and in the home view, beside a Commons photo if you can show one in the montage without committing it. Read every PNG; say what is wrong or ugly.
4. Report `docs/briefs/reports/52-landmark-openings.md` with the text to add to `docs/specs/landmarks.md` (per model: openings, labels, sources), backlog and log lines, and what you did not do.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`. Do not change the volumes, heights or roofs of the models. Build into `viewer/public/towns/<id>/` of your worktree. Scratch under `/Volumes/geana/NAS-devbox/3d-cities/work/openings-52/`. Web: Wikimedia Commons and Wikipedia pages only, a few dozen requests, no bulk download. Start no detached process; guard each script with `if __name__ == "__main__":`; stop only programs that you started, by process id. No new dependency. No push, no upload. Another agent (brief 53) builds towns at the same time: run one heavy job at a time.
