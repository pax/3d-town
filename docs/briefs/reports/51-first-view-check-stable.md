# Report 51 — First-view size check independent of machine load

## Cause

A timer in `viewer/src/main.ts` ended the first view 3 s (`FIRST_VIEW_IDLE_MS`) after the first frame. The timer did not wait for the first tiles. When the first tiles needed more than 3 s, the timer fired during the load. The viewer then asked for the tiles that the budget had held back. The check counts every response until the viewer is quiet, so it counted them too.

This is a viewer defect, not only a measurement defect: a slow link (a phone) loaded the whole town data in the first view.

## Reproduction (measured)

- CPU throttling (`Emulation.setCPUThrottlingRate`) at rates 1, 4, 8, 16, 32, 64: no change. The file list stayed the same. CPU load alone does not delay the tile response past the timer in this setup.
- Network throttling (`Network.emulateNetworkConditions`, 100 ms latency, 300 and 1000 KB/s): Cluj loaded 9 tiles, 4.97 MB, before the fix. Brasov was not affected at these two rates.
- Assumption: the high-load failures of 2026-12-16 and 2026-12-17 came from slow tile responses (a busy dev server and a busy machine), which has the same effect as a slow link. I did not reproduce the exact 5.96 MB and 5.16 MB. I did not record the file list of a failing run in the loaded state.

## Fix (viewer)

`armFirstView` in `viewer/src/main.ts`: poll every 250 ms. Start the 3 s idle wait only when no settle is pending and the tile loader is idle. The first view now ends 3 s after the first tiles have loaded, or at the first interaction. The budget logic in `lod.ts` is unchanged. The 3 MB limit is unchanged.

Before and after, Cluj, 300 and 1000 KB/s: 4.97 MB, 9 tiles, then 2.47 MB, 3 tiles (the same as at low load).

## Table: files at each CPU rate (after the fix, 5 runs each, `scripts/first-view-cpu.mjs`)

| Town | Rate 1 | Rate 4 | Rate 8 | Distinct file lists | Files |
|---|---|---|---|---|---|
| brasov | 2.54 MB x5 | 2.54 MB x5 | 2.54 MB x5 | 1 | overview, buildings, manifest, tiles/2_2 |
| cluj | 2.47 MB x5 | 2.47 MB x5 | 2.47 MB x5 | 1 | overview, buildings, manifest, tiles/0_1, 1_0, 1_1 |

Wire sizes here count the files of the release only (no shell). The e2e check adds the 190 KB shell estimate: Brasov 2.73 MB.

## Tests

- `pnpm test`: 55 passed. `pnpm build`: ok.
- `pnpm e2e`: fixture, fixture-tiled, brasov: ALL PASSED. Cluj: ALL PASSED (first view 2.66 MB, 3 tiles).

## Not verified

- A real phone, and a real GPU. Swiftshader only.
- The exact failing state of 2026-12-17 (the file list was not recorded).
- A tile request that never ends now keeps the held-back tiles back until the visitor touches the view. This is intended on a dead link; I did not test it.
- `PROD=1` (built viewer) e2e.
- The check now still ends at quiet. A harness that waits more than 3 s between "tiles loaded" and the end of the count would count the held-back tiles again. I did not see this.

## Backlog and log lines (for the owner to paste; I did not edit the files)

- Backlog: `[x] 51 First-view size check stable under load: the idle timer waited from the first frame, not from the first tiles; fixed in viewer/src/main.ts; scripts/first-view-cpu.mjs reproduces with --net.`
- Log: `### 2026-12-17 — First view stable on a slow link. Done: idle timer starts after the first tiles load. Hard: CPU throttling did not reproduce; network throttling did (Cluj 4.97 MB, 9 tiles, before; 2.47 MB, 3 tiles, after). Decided: viewer fix, not a measurement hook; limit stays 3 MB.`
