# Brief 51 — Make the first-view size check independent of machine load

**For:** Sonnet. **Folders:** `viewer/scripts/` (`e2e.mjs`, `lib.mjs`, `first-view.mjs`), `viewer/src` only for a test hook, one report. No pipeline change.

## Problem

The check `first view: at most 3 MB compressed` in `viewer/scripts/e2e.mjs` gives a different number when the machine is busy. Measured on 2026-12-17 with a load average of about 25: Brașov 5.96 MB and Cluj 5.16 MB (FAIL), Timișoara FAIL. Reruns at a lower load: 2.73, 2.66 and 2.53 MB (PASS), with the same release. The same happened on 2026-12-16 (5.79 MB, then PASS). The check counts every response until `openView` returns.

## Task

1. Find the cause. Reproduce it with CPU throttling in Playwright (CDP `Emulation.setCPUThrottlingRate`, rates 1, 4, 8) and print which files the first view loads at each rate. State why more tiles are requested when frames are slow (for example: the first frame has a wrong camera or screen-error estimate, a timer-based tile rule, or the count includes requests after the first view).
2. If the viewer requests more data on a slow device, that is a viewer defect and matters on a phone: fix it in `viewer/src` with the smallest change, and say what a slow phone loaded before and after. If only the measurement is wrong, fix the measurement (for example a hook that marks "first view complete", and count the responses up to that mark).
3. The check must give the same file list at throttling rates 1, 4 and 8, in five runs each, for brasov and cluj. Report the table.
4. `pnpm test`, `pnpm build`, `pnpm e2e` on fixture, fixture-tiled, brasov, cluj. Report `docs/briefs/reports/51-first-view-check-stable.md` with backlog and log lines.

## Rules

Do not edit `docs/specs/`, `docs/backlog.md`, `docs/activity-log.md`, `pipeline/`. Do not raise the 3 MB limit. Use your own port, not 5173. Start no detached process; stop only programs that you started, by process id. No push, no upload. Two other agents build towns at the same time; that load is useful for the reproduction, but the throttling test is the proof.
