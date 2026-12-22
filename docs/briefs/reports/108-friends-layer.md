# Report 108: encrypted layer of own tracks for friends

Branch `friends-layer`. Not merged, not pushed, not deployed. Contract v2.44 (proposed); v2.43 is taken by the draft of brief 107.

## Built

- `python -m pipeline friends` (`pipeline/pipeline/friends.py`): refusals, clip, drape, plain JSON in a private folder.
- `viewer/scripts/friends-pack.mjs`: gzip, AES-256-GCM, key file (mode 600), `--new-key`.
- Viewer: `friends-data.ts` (decrypt, classes), `friends.ts` (layer, switches, legend, tap), link key in `hash.ts`, `boot.ts`, `main.ts`.
- `scripts/deploy.sh --friends`. The viewer upload step now always excludes `friends/`. Without this, `vite build` copies `public/friends` into `dist/`, and every viewer upload sends the files.
- Real files for the six scenes. The ski inputs are new `trackheat segments --friends --kind ski` runs. `gis-toolbench` is not changed; no defect found.

## Tests

- Python: the full suite, 765 passed, 31 skipped (21 min). `tests/test_friends.py` covers refusals, clip, drape, a self-crossing line, counts by type and the deploy guard.
- Vitest: 201 pass, with `tests/friends.test.ts` (pack and unpack, wrong key, wrong scene, broken file, hash round trip, link without `h`).
- e2e: `node scripts/friends-e2e.mjs` passes (synthetic segments, random key). The existing `pnpm e2e` passes for `fixture` and `fixture-area`.
- A zone check of the six plain files passes: no point lies inside a zone.

## Size of each `.bin` (bytes)

| Scene | Bytes |
|---|---|
| brasov-mtb | 180,590 |
| bucegi | 104,721 |
| fagaras-mountains | 85,484 |
| mamaia | 21,826 |
| piatra-craiului | 100,005 |
| poiana-brasov | 44,269 |

## Wrong key, missing key

- No `h`: no request (not for the file, not for the friends module), no row, no text in the page.
- Wrong key, cut key, missing file, broken file, HTML in place of the file: no layer, no message on the page, one `console.debug`. For a 404 the browser also writes its own network line in the console.

## Where the key can leak, and the check

| Place | State | Check |
|---|---|---|
| Copy-link buttons (clipboard and its fallback) | the link has no `h` | e2e reads the clipboard |
| HTTP requests and headers | a browser does not send the hash | e2e reads all requests |
| Console | one fixed text | e2e reads all lines |
| Storage, cookies, `history.state`, view state, page HTML | no key | e2e |
| Scene change, index of towns | `h` stays in the address only | e2e |
| Git, logs, screenshots | no key | text search for the key; the screenshots have no address bar |
| Pack script | prints the path of the key file only | code |
| Address bar and browser history of the friend | **the key is there** (accepted) | — |

A friend who copies the address bar, not the button, passes the key on. A bookmark or a synced history holds it too.

## Deviations

- The e2e test is its own script. It serves the synthetic file by request routing and writes no file.
- The six-scene rule is in the two tools and in `deploy.sh`, not in the viewer. The viewer asks for a file in each area scene when the link has `h`.
- The `friends` command also refuses a file of another area.
- A change of `h` in an open page reloads the page.
- The menu has a switch only for a type that the scene has.
- The pack script removes `.bin` files that it did not just write.

## Open problems

- The orange and yellow classes look like trail marks and bike lines. Width is the main difference. The route layers can be switched off. A decision on the colours needs the owner's eye.
- The input has `--min-activities 2`: a way used once does not show. Some mountain scenes look sparse.
- A person with the link can copy the data. A new key does not protect a copy that was downloaded before.
- Look at `clusters-outside.geojson` (beside the zones file) before the first link goes out.
- The `.bin` files are in the worktree `3d-town-friends`. The checkout that deploys must make its own (`docs/deploy.md`).
- `friends/logs/.pat` in the private data folder is a second copy of the key (mode 600), made for the leak search. Delete it.
