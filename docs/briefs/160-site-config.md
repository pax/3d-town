# Brief 160: one viewer, several sites (`site.json` and extra layers)

Owner request, 2026-12-30: 3d-town runs on a second site, a server on the LAN of the institute (reached by VPN). The two sites show different information layers. One codebase and one set of releases must serve both.

Worktree and branch `brief-160`. Scratch in `/Volumes/geana/NAS-devbox/3d-cities/work/brief-160/`. The sections Machine, Git and Checks of `docs/briefs/00-place-rules.md` hold. No download is needed.

**Read first:** `docs/specs/scene-contract.md`: v2.72 (the design), v2.23, v2.25 and v2.27 (the layers). Then `viewer/src/layers.ts`, the places in `main.ts` that use `layersCtl` and `photosCtl`, `viewer/src/info.ts` (`addressFor`), `viewer/src/search.ts`, `pipeline/pipeline/layers.py`, and the checks in `scripts/deploy.sh`.

## Part A: the viewer and the deploy gate

1. Add `viewer/public/site.json` (public) and a small loader that validates it. Request it beside the manifest. It must not delay the first view: a slow `site.json` holds back only the layers.
2. Apply `hide` once, where the layers enter `createLayers`, not at each use. Then the menu, search, cards, addresses and links need no change of their own. Check that each of them follows.
3. Load the extra files. One failed extra file does not stop the others or `layers.json`. A town without `files.layers` can still have an extra layer.
4. The menu must show no empty "Straturi" part when all layers are hidden and there is no extra layer.
5. Do the credits, the stale joins and the deploy gate as in v2.72.
6. `site.json` needs `no-cache`. Check that `scripts/htaccess.template` gives this, and that `extra/` files are not cached as immutable.

## Part B: the command that makes an extra file

`python -m pipeline layers-extra <release folder> --from <folder> --layers a,b --set <slug> --out <folder>` writes `<out>/extra/<set>/<town>.json`.

- **Input:** point or polygon layers in the format of GISint (`contract-out.md` v1: a GeoJSON and a `.meta.json` for each file, and `index.json`). Reuse `pick`, `polygon_layer` and the record builder of `layers.py`. Do not copy them.
- **It reads the release, not the sources.** The joins must fit the `fid` values of that release, and the command must run on a server without the OSM and EUBUCCO files. Take the outline of a building from the projected triangles with its `_FEATURE_ID`, the terrain height from the terrain mesh, and the box from the manifest. The `lmi` join takes the building from the joined features of the `lmi` layer in the release.
- **No pins in git:** the command does not write `sources.lock.json`. Internal file names stay out of git. The output holds the name and the sha256 of each input file under `"inputs"`.
- **Licence:** a layer without `licence` or `credit` stops the command. A layer that needs `approval` and has none gives a warning, because the output is not for the public site.
- **Measure before you go on:** run it with the public layers `lmi` and `schools` on Brașov and Iași, and compare with `layers.json` of the same release. Report the equal joins, the different joins and the height differences. If fewer than 98 % of the joins are equal, stop and report the causes.

## Limits

- Do not change a release, the shape of `layers.json`, or the look of the menu.
- Add no login, user or role. Add no settings page. Add no other key to `site.json`.
- Use only public layers as test data. Do not read internal datasets.
- When a step needs another change of the contract, stop and report.

## Tests

- Vitest: the validation of `site.json` (missing, broken, other schema, unknown key), `hide`, an extra layer that is added, one that replaces, and stale joins.
- pytest: `layers-extra` on a fixture release; two runs give the same bytes; the licence stop.
- The deploy gate in a local dry run (a plain path as the target): refused with `extra/`, passed without.
- Browser, headless, on Brașov with three files: the public one; one that hides `overture-places` and `photos`; one with an extra set. Pictures of the open menu at 1280 and 390 px.
- With the public file nothing changes: same menu, same search results, same credits as `main`.

## Deliver

`docs/briefs/reports/160-site-config.md`; one new section "A second site" in `docs/deploy.md` (which files a site owner writes, where they go, how to make an extra file); example files for a LAN site in that section, not in `viewer/public/`; proposed backlog and log lines in the last message. Part A and part B are separate commits, so that A can be merged first.
