# Brief 98 — three villages near Făgăraș: Mândra, Calbor, Șona (bare scenes)

**For:** Sonnet. Author: session `3d-ro-1812-hiking`, 2026-12-22. Owner, 2026-12-22: "I would also like to explore some villages around Făgăraș: Mândra, Calbor, Șona".

Read first: `CLAUDE.md`; `docs/briefs/66-viscri.md` and its report (the same task for one village); `towns/viscri/town.yaml` as the pattern; the open backlog items that start with "Villages".

## Task

1. One scene for each village: ids `mandra`, `calbor`, `sona`; names "Mândra", "Calbor", "Șona". Find each village in the pinned OSM extract (place node, church, building cluster). 1.5 km with 500 m tiles; choose the centre so that the church and the main street fit. If more than 15 % of the buildings fall outside, state it and choose a larger size that the code accepts. State the centre and what is cut, in the yaml, as Viscri does.
2. Pin the terrain window and the orthophoto window (`aerial-fetch`) for each. State requests and bytes.
3. Build with the aerial stage on. Choose the EUBUCCO switches by the rules of brief 23 and state the measured shares.
4. Numbers for each village: buildings, share per height method, roofs per class, solver errors, trees, yard green, release size, first view.
5. Pictures for each: home view, the church, one street view, one photo-fit overlay. Read every PNG. Say plainly what is wrong against what the village looks like in the orthophoto.
6. Șona: the earth mounds south of the village ("Guruieții", also named the pyramids of Șona) are its known sight. Say if they are in OSM, if they fall in the window, and if the terrain grid shows them (30 m data: probably not; measure).
7. Add the three scenes to `viewer/public/towns/index.json`; make the thumbnails; a `thumb_camera` on the church.

## Checks

Two builds of one village identical (`built` line excepted). `pnpm e2e` on each scene; first view at most 3 MB. `pnpm test`. No full `pytest` run (no pipeline code changes; the author runs it at the merge).

## Output

Report `docs/briefs/reports/98-fagaras-villages.md`: numbers, picture paths, a plain verdict for each village, the rule gaps ranked, proposed backlog and log lines (the author adds them).

## Rules (also for briefs 99, 100, 101)

- Work only in your own git worktree. Branch as given. Commit in small chunks; stage only your paths; no `git add -A`. No push, no deploy, no upload.
- Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/pipeline/`, `viewer/src/`. If the task cannot be done without such a change, stop that part and describe the exact change in the report.
- Every `uv` command: `UV_PROJECT_ENVIRONMENT=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline UV_CACHE_DIR=/Volumes/geana/NAS-devbox/3d-cities/work/uv-cache UV_NO_SYNC=1 PYTHONPATH=<your worktree>/pipeline`. Without them `uv` writes a 435 MB `.venv` on the internal disk.
- Check that `/Volumes/geana/NAS-devbox/3d-cities/` is mounted before each use. Scratch and pictures under `/Volumes/geana/NAS-devbox/3d-cities/work/brief-<number>/`. A release larger than 100 MB is built there with `--out` and linked into `viewer/public/towns/` with `ln -s`.
- Viewer: do not run `pnpm build` into `viewer/dist`. If `viewer/node_modules` is missing, link it: `ln -s /Users/pax/xdev/l/3d-town/viewer/node_modules viewer/node_modules`; if that fails, `pnpm install --offline`. Use only the port given to you (`PORT=<port> pnpm e2e`). Do not stop a process that you did not start.
- Network: only the pinned-source commands of the pipeline (terrain window, `aerial-fetch`), one request at a time. Limit for one scene: 60 requests and 1.5 GB. Above it, stop and report. No Google, no street-level imagery, no map tile server, no other source.
- Other sessions and three sibling agents build at the same time on this machine. Run one heavy command at a time. Run nothing that you cannot stop in a minute.
- Write documents in Simplified Technical English. Say what you measured and what you assumed.
