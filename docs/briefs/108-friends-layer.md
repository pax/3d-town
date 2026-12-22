# Brief 108: an encrypted layer of own tracks for friends

**Goal (owner, 2026-12-22):** friends who have a special link see the owner's popular segments on the scene, with switches by activity type. Nobody else sees them, or a sign of them.

**Scenes:** `brasov-mtb`, `poiana-brasov`, `mamaia`, `piatra-craiului`, `bucegi`, `fagaras-mountains`. Never `brasov`; no other scene.

Read first: `CLAUDE.md`; `docs/specs/trails.md` sections 10 to 12; the `tracks.json` part of `docs/specs/scene-contract.md`; `viewer/src/trails.ts`, `routes.ts`, `hash.ts`; `pipeline/pipeline/tracks.py`; `scripts/deploy.sh`.

## Design (decided)

- **A plain flag protects nothing**, because the viewer is public. The data file is encrypted; the key is in the link after `#`, which a browser does not send to the server.
- **Input:** `segments.geojson` files of `trackheat` (`~/xdev/t/gis-toolbench`, `docs/specs/heat.md`), made with `--friends`. Refuse a file without `"audience": "friends"`. Per scene two inputs: the normal kinds, and `--kind ski`. Ski is drawn as segments too: one format, one renderer.
- **Step 1, Python:** `python -m pipeline friends <town.yaml> --segments F [F ...] --out <private folder>` clips to the scene and drapes on the terrain (reuse `load_terrain_of`). Output is plain JSON in a private folder: `{"schema": 1, "segments": [{"n": {"run": 3, "ride": 5}, "xyz": [...]}]}`. Refuse an output inside the repo. Do not use shapely overlay on whole lines if it splits them at self-crossings.
- **Step 2, Node, no new dependency:** `viewer/scripts/friends-pack.mjs` compresses and encrypts it: `F3DT` + version byte + 12-byte random IV + AES-256-GCM of the gzip JSON; the scene id is additional authenticated data. Output: `viewer/public/friends/<id>.bin` (git ignores the folder). One random 32-byte key for all scenes, in a private file (mode 600); the script makes it when it is missing. `--new-key` makes a new one and packs all scenes again.
- **Viewer:** link key `h=<base64url key>`. Only with `h` the viewer fetches `friends/<id>.bin`. A missing file, a wrong key or a broken file: no layer, no message on the page, one `console.debug`. Without `h`: no request and no trace in the page (the public code itself shows that the feature exists; that is accepted).
- `h` stays in the address bar and moves along when the friend changes the scene. The copy-link button leaves it **out**. The key goes nowhere else: no storage, no log, no request. Check each place that reads `location.href` or sends it.
- **Layer row** "Trasee parcurse", on by default when it loads. Type switches (alergare, bicicletă, drumeție, schi, altele): the count of a segment is the sum over the types that are on; 0 hides it. Width and colour grow with the count (log scale); a small legend. A tap on a segment shows the counts by type if the existing pick code makes that simple; else leave it out.
- WebCrypto needs `https` or `localhost`.
- **Deploy:** `friends/` is never sent without `--friends`. With it, each file must start with `F3DT` and belong to the six scenes. No JSON goes out from there. **Do not run a deploy.**

## Tests
Python: refusals, clip, drape, a self-crossing line stays one piece, counts by type. Node/Vitest: pack and unpack, wrong key, wrong scene id, broken file, hash round trip, copy-link without `h`. e2e with a synthetic file on `fixture-area` or a real area scene: no request without `h`; the layer with `h`; the switches change the picture; a scene change keeps `h`; a wrong key shows nothing. The existing tests pass.

## Acceptance
Real files for the six scenes (inputs in `/Volumes/geana/NAS-devbox/gis-toolbench/shots/04/friends/<id>/segments/`; make the ski ones with `trackheat segments --friends --kind ski`). The key and the plain files in `/Volumes/geana/NAS-devbox/gis-toolbench/friends/`. Screenshots of each scene there, desktop and one phone size; look at each one. Report the size of each `.bin`.

Contract: write the text first, with the next free version number, marked "proposed". Report: `docs/briefs/reports/108-friends-layer.md`, with no key, no coordinate and no count of a real place. Commit on `friends-layer`. No merge, no push, no deploy.
