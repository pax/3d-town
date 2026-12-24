# Report 130: diacritics on the BRAȘOV and RÂȘNOV signs

Branch `brief-130`, local only. No push, no upload.

## Result
- BRAȘOV: a detached comma under the Ș (0.04 letter height below, 0.18 high) on a short strut. The whole sign stands 1.0 m higher, so that the comma clears the ground.
- RÂȘNOV: a chevron above the Â and a comma under the Ș, each on a short strut. No letter moved.
- Releases: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-130/release/{brasov,rasnov}` (brasov from `20b50e3`, rasnov from `edd2ad1`), old `thumb.webp` copied. The worktree links them.
- Page models: `experiments/{tampa,cetatea-rasnov}/site/*.glb` (git ignores them). Copies in `work/brief-130/site/`.
- Only these two towns use the two meshes.

## Checks
| Check | Result |
|---|---|
| Rebuild before the edit | same `.glb`, `trees.json` and `.npz` bytes |
| `buildings.json`, brasov and rasnov | identical to the brief-129 releases; 5,704 and 1,899 buildings |
| `ortho.webp`, `trees.json` of the pages | identical |
| Changed triangles, brasov | only the sign record (node/11151033893), tile 3_4 and its overview |
| Changed triangles, rasnov | 0 removed, 68 added (citadel record, at the sign), tile 2_1 |
| Release bytes | brasov +6,279; rasnov +7,344 |
| Monument kit ground check | "in the air: nothing" for both |
| `experiments/scene/check.mjs` | 402 of 402 |
| pytest landmarks and meshes | 401 passed, 30 skipped |
| e2e rasnov | 208 PASS, 0 FAIL, 3 SKIP |
| ruff | the project does not use it |

A wrong turn: the first Râșnov build put the two struts 37 m from the sign (a reused variable). The triangle comparison found it; the ground check did not.

## Pictures
`/Volumes/geana/NAS-devbox/3d-cities/work/brief-130/shots/`: monument pages `tampa-{open,literele,town,near,comma}.png`, `rasnov-{open,near,marks}.png`; town scenes `brasov-{home,sign,sign-rete,sign-far}.png`, `rasnov-{home,sign,sign-rete}.png`.

## Limits and assumptions
- The sizes of the marks are a design choice. No photo of a real sign with these marks was measured.
- Tâmpa opens on the restaurant, so its opening view does not show the sign. The view "Literele" shows it well. Both town home views do not show the signs.
- In the opening view of Râșnov a tree hides the V (the trees did not change).
- The page thumbnails in `experiments/scene/site/thumbs/` are not redrawn (not in the brief).
- The parametric sign in `pipeline/pipeline/landmarks.py` is not changed: the town replaces it with the mesh.

## Proposed backlog line
- `[x]` Diacritics on the BRAȘOV and RÂȘNOV signs (brief 130). Waits for owner: upload.
