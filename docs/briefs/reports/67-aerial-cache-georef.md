# Report 67 — The aerial cache keeps its georeferencing on refetch

Branch `brief-67`, code in `pipeline/pipeline/aerial.py`, tests in `pipeline/tests/test_aerial.py`.

## Change
- `fetch_town` calls the new `_pinned_window` before any request. It compares each existing piece file with its pin in `SOURCES.json` (`bbox_epsg3844`, `size_px`).
  - All equal: the old flow.
  - Some differ and the old `index.json` bbox covers the new scene window: (a) keep `index.json` unchanged, log it, return the old pieces. No file is written.
  - Some differ and it does not cover (or there is no `index.json`): (b) `RuntimeError` with town, differing files, new bbox, old bbox and the `mv` command.
  - An existing piece file with no pin counts as a difference (it cannot be checked).
- `Ortho.__init__` compares `bbox`, `w`, `h` of each piece with the pin. A difference is an error like a sha256 mismatch.

## Tests (no network, temporary folder, `fetch.SOURCES` and `fetch.LOCK` patched, `requests.get` blocked on the second fetch)
- covering window (centre 100 m north, smaller margin): `index.json` bytes unchanged, `Ortho` reads.
- uncovered window (500 m north): clear error, `index.json` unchanged.
- hand-edited `index.json` bbox: `Ortho` fails.
- `tests/test_aerial*.py`: 29 passed (26 before + 3). I did not run the full suite.

## Step 4: read check
`Ortho(tid)` passes for all 14 towns with aerial data on disk: alba-iulia, brasov, cluj, constanta, fagaras, hunedoara, iasi, oradea, ploiesti, rasnov, sibiu, sighisoara, timisoara, viscri. (The worktree base has no `towns/viscri`; I read it with `Ortho('viscri')`, which needs no yaml: 3200 x 3200 px.)

## Step 5: byte compare
Sibiu and Timisoara rebuilt into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-67/<id>` and compared with `viewer/public/towns/<id>` of the main checkout. `scene.glb` / `overview.glb`, all nine Timisoara tiles, `buildings.json` identical; `manifest.json` identical without `built`. `thumb.webp` exists only in the old releases (`build` does not write it), so it is not compared.

## Not checked
- A real refetch against the service (no network allowed).
- Case of the grid changing from 1 to several pieces (logic covers it as a difference; no test).
- Running builds and `Ortho` rewrote `pipeline/sources.lock.json` (new pins copied in); I reverted that file, as it is outside the brief.
