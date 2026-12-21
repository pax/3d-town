# Brief 92 — An address on every building card, with its source

**For:** Sonnet. **Folders:** `pipeline/pipeline/info.py` (and the call in `build.py` only if a new input is needed), `pipeline/tests/`, `viewer/src/info.ts`, `viewer/src/layers.ts` (the pin card and the rows only), `viewer/src/style.css`, viewer tests, `viewer/scripts/e2e.mjs`, `docs/specs/scene-contract.md` (one entry), one report.

Read first: contract v2.21 (`info.json`: `addr`, `tags`, `pois`), v2.23 and v2.30 (`layers.json`, joins, `within`); `pipeline/pipeline/info.py`; `viewer/src/info.ts` (`#card-addr`, `formatAddr`); `viewer/src/layers.ts` (`featureBody`, `joinedTo`); the backlog line "Address on the building card".

## Why

Owner, 2026-12-21 (relayed by the GISint session): "add address to info panel". The card shows an address already, but only when OSM has `addr:*` on the building or on a node in it. Counts by GISint on the releases of 19 December: Brașov 1,456 of 5,710 buildings, Sibiu 761 of 1,077, Cluj 1,175 of 1,795, Viscri 71 of 447. So most cards show no address.

## Work

One address line, always in the same place under the title (`#card-addr`), from the first rule that gives one. Each rule names its source, because only rule 1 is the building's own address.

1. **OSM address** of the building (as today). No source note. Several addresses: the first on the line, the others as today.
2. **Address of a joined layer feature** (viewer side; the data is in `layers.json`, property "Adresă" or the address field of the layer: read the files, do not guess the key).
   - Identity joins (`osm`, `lmi`, `inside`) first: "…, adresă din <short layer name>".
   - Then `within` features: the same, with "(aproximativ)".
   - An address counts only when it has a street and a number (a rule in one function, with tests: "Brașov" alone, a street without number, and a postcode alone do not count). Prefer `lmi` over `overture-places`.
   - A layer that is switched off still supplies the address (the address line does not depend on the layer menu). Say so in the report if you see a reason against it.
3. **Nearest named street** (pipeline side, new optional field `near_street` on an `info.json` record that has no OSM address): the name of the nearest named road centreline within 60 m of the building's representative point, from the road features the build already has. The card shows "lângă <name>". Never a number. Skip unnamed roads, paths, steps and service roads without a name.
4. **Pin card of a free point:** its own address field in the same place under the title, when it passes the rule of step 2.
5. The search does not change in this brief.
6. **Contract:** one entry at the next free version number on `main` when you write it (v2.30 is taken): `near_street` on an `info.json` record; the address rules of the card.
7. **Tests:** pipeline (nearest street: named wins over a nearer unnamed one; none within 60 m gives no field; a record with an OSM address gets no `near_street`); viewer unit tests for the address rule and the order of sources; e2e: a Brașov building of each kind (OSM address, layer address, street only) shows the right line.
8. **Measure and look.** Rebuild Brașov and Viscri into `/Volumes/geana/NAS-devbox/3d-cities/work/brief-92/`. Every `.glb`, `buildings.json` and `layers.json` identical to the release in the main checkout; only `info.json` and `manifest.json` change; give the size of `info.json` before and after (raw and gzip). Count for both towns: buildings with an address by rule 1, 2 (identity), 2 (within), 3, none. Screenshots of one card of each kind at 1280×800 and 390×844. Look at each.

## Output

Report `docs/briefs/reports/92-address-on-the-card.md`. Commit on branch `brief-92`. Do not copy releases into the main checkout.

## Rules

First run `git checkout -B brief-92 main` in your worktree. Do not edit `town.yaml` files, `pipeline/sources.lock.json` (revert any change a build makes), `layers.py`, other specs, `docs/backlog.md`, `docs/activity-log.md`. Set `PYTHONPATH` to the `pipeline/` folder of your worktree and `UV_NO_SYNC=1`. The overseer rebuilds all towns at the same time, so builds are slow: run yours one after another. `pnpm e2e` uses the fixed port 5198: if it cannot bind, wait and try again; do not stop a process you did not start. Dev server port 5196 for screenshots, with symlinks to your build folder (do not commit them). Run the full pytest suite once, not beside browser tests. The Mac has about 8 GB free: keep builds on the data disk. No push, no upload, no new downloads.
