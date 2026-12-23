# Brief 118: landmark models for the new places, first six

**For:** Sonnet. **Author:** session `3d-worker-2312` (Opus), 2026-12-23. **Branch and worktree:** `brief-118`.
**Folders:** `pipeline/pipeline/landmarks.py`, `pipeline/tests/`, `towns/{iasi,targu-mures,sibiu,onesti}/overrides/landmarks.yaml` (and `town.yaml` only for views), `docs/specs/landmarks-ten-places.md` (new), one report.

## Which six, in this order

| # | Place | Building | OSM |
|---|---|---|---|
| 1 | Iași | Palatul Culturii | `relation/399268` |
| 2 | Târgu Mureș | Palatul Culturii | `relation/5437041` |
| 3 | Sibiu | Catedrala Evanghelică | `way/585720583` |
| 4 | Sibiu | Turnul Sfatului | `way/40253784` |
| 5 | Iași | Turnul Goliei | `way/48994676` |
| 6 | Onești | Catedrala Ortodoxă (today a 48 m block) | `way/1145644476` |

Finish and commit each one before the next. Four good models are better than six weak ones: if the evidence for one is poor, say so and leave it out.

## Read first

`docs/specs/landmarks.md` sections 1, 5 and 7 (frames, primitives, how to measure from photos, budgets); `docs/specs/landmarks-new-towns.md` sections with the evidence ratings; the `MODELS` table in `landmarks.py` and one recent override (`towns/iasi/overrides/landmarks.yaml` exists: extend it). Reuse an existing model with parameters when it fits (the church and tower models). Add a new model only when none fits.

## How

1. Evidence for each: OSM outline and tags, published dimensions with a source, Wikimedia Commons photos, the pinned orthophoto. Write a short facts table for each building in the new spec: measured, published or assumed for each number.
2. The silhouette matters most: the central tower and the wings of the Palace in Iași, the coloured roof of the Palace in Târgu Mureș, the tall tower with the four corner turrets of the cathedral in Sibiu, the passage and the roof of Turnul Sfatului.
3. Rules of the spec: suppressed objects, terrain foot, triangle budgets, closed meshes.
4. A photo is for measuring only. Commit no photo. Record the file name, author and licence of each photo that you used.

## Limits

- Network: Wikimedia Commons, Wikipedia and Wikidata only: at most 60 requests and 100 MB. No Google imagery, no Street View, no Sketchfab download. Never put a name, an email address or the project name in a request; use a generic client name.
- Never edit `towns/*/town.yaml` keys that change other buildings.
- Do not edit the contract, the backlog or the activity log. No push, no upload.

## Checks

- Tests for each new model or parameter set, as in `tests/test_landmarks_new_towns.py`.
- Only the buildings that you model change in `buildings.json`; the other towns with landmarks keep their bytes (check one, for example `sighisoara`).
- Two builds of one town with the same bytes, except the `built` line. First view at most 3 MB gzip for each town.
- `TOWN=<id> pnpm e2e` for the four towns, two runs side by side at most, each with its own `PORT`.
- Pictures in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-118/pics/`: each model from two sides at street height and from above, next to a reference view if possible. Look at each one, and say honestly what does not look like the building.

## Deliver

`docs/briefs/reports/118-landmarks-first-six.md`: summary first, one row for each building (evidence, triangles, verdict), downloads, what you did not check, proposed backlog and log lines. Releases in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-118/release/<id>`, built from a clean commit.
