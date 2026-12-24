# Brief 130: correct diacritics on the BRAȘOV and RÂȘNOV signs

Owner, 2026-12-24: "add correct diacritics to BRASOV and RASNOV signs".

## Facts
- `experiments/tampa/build.py` `sign()` draws "BRASOV" (monument page and `towns/brasov/overrides/tampa-sign.npz` through `--town`). `text()` is in the monument kit.
- `experiments/cetatea-rasnov/build.py` `sign()` draws "RASNOV" from its own strokes `G` (monument page and `towns/rasnov/overrides/cetatea-rasnov.npz` through `--town`).
- `pipeline/pipeline/landmarks.py` `_letter_shapes` has a Ș with a comma already (brief 16).

## Do
1. Ș: a comma below (not a cedilla), Â: a circumflex above the A. Size like a real sign: readable in the opening view of the monument, and not touching the next letter or the ground. Raise the letters or the posts a little where the comma needs room; the frame stays under the letters. No other part moves.
2. Rebuild the page models (`site/*.glb`) and the town meshes (`--town`). Correct the texts that name the sign ("BRASOV"/"RASNOV" as visible words) in these files.
3. Rebuild every town release whose meshes changed (find them: `meshes.yaml`, `landmarks.yaml`; Brașov and Râșnov at least). Write to `/Volumes/geana/NAS-devbox/3d-cities/work/brief-130/release/`. Compare with the release that `viewer/public/towns/<id>` links to: only the sign may differ (buildings.json rows and heights equal). Copy the old `thumb.webp`.
4. Pictures, headless: each sign on its monument page and in its town scene, near and at the opening view. Look at them.
5. Checks: the monument page checks of both, landmark pytest, `ruff` if the project uses it. e2e of rasnov.

## Rules
Work in your worktree only. Commit in small steps, no push, no upload. Stage only your paths. No windows on the Mac (headless browsers). Set `PYTHONPATH` to your worktree's `pipeline/`, `UV_NO_SYNC=1`, and the two uv variables of CLAUDE.md. Use `nice`. Never commit pictures of `tmp/`. Report: `docs/briefs/reports/130-sign-diacritics.md`, at most 40 lines, with what you measured and assumed.
