# Report T06: own tracks as a private heat overlay

Brief: `docs/briefs/T06-own-tracks.md` · Branch `trails` · 19 December 2026 · Author: Sonnet 5.5.

No real track existed in this session. Every number and picture below comes from **synthetic** GPX files that I made from the route lines of `routes.json` (jitter of about 2 m, 8 m sampling, different kinds and years, one start outside the scene, one GPS jump). They are in the scratch folder, not in git.

## 1. What changed

| Part | Files |
|---|---|
| Command `python -m pipeline tracks` | `pipeline/pipeline/tracks.py` (new), `__main__.py` (flags `--gpx`, `--release`, `--trim-ends-m`), `terrain.py` (`check_t1` argument, default True) |
| Unit tests | `pipeline/tests/test_tracks.py` (33 tests, 1.1 s) |
| Viewer layer "Urmele mele" | `viewer/src/trails.ts` (`TracksLayer`, `loadTracks`), `routes.ts` (kinds, opacity), `main.ts`, `hash.ts` (`k=1`), `types.ts`, `index.html`, `style.css`; tests in `viewer/tests/routes.test.ts`; e2e section 18 in `viewer/scripts/e2e.mjs` |
| Upload guard | `scripts/deploy.sh` (refusal, flag `--allow-private`, `--exclude tracks.json`); `.gitignore` (`towns/*/private/`, `*.gpx`, `*.gpx.gz`) |
| Docs | `docs/specs/scene-contract.md` (vA.1 paragraph), `docs/specs/trails.md` (section 11 deviations of T06), `docs/guide/own-tracks.md` (owner guide), link in `docs/guide/README.md` |

`tracks.json` and the manifest entry follow section 12 of the spec. Deviations are listed in section 5 below and in `trails.md` (end of section 12).

How the command works: parse GPX (standard library `xml.etree`, `gzip`) → project to the scene → drop GPS jumps → simplify to 3 m → erase the circles around start and end → clip to the square → a vertex at least every 10 m → drape on the terrain (the pinned GEDTM30 window, same grid as the build) → round to 0.1 m → sort → write. It copies the public release to `--out` and adds `tracks.json`, `files.tracks` (`private: true`) and `private: true` in the manifest of the copy.

## 2. Sizes

| Set | Files | Activities with a piece in the scene | Pieces | Points | `tracks.json` | gzip |
|---|---|---|---|---|---|---|
| 5 activities | 5 | 5 | 8 | 2,035 | 42,640 B | 16,101 B |
| 200 activities | 200 (4.4 MB GPX) | 191 | 250 | 66,359 | 1,390,497 B | 502,292 B |

- The 9 missing activities of the 200 set are removed whole by the trim circles (short pieces near start and end). With `--trim-ends-m 0` all 200 stay (280 pieces, 76,560 points, 1,604,919 B).
- Command time: 2.1 s for 200 files (including the terrain load).
- The viewer loads `tracks.json` only when the manifest lists it. A public release is not affected.

## 3. Checks

| Check | Result |
|---|---|
| Build of Poiana Brașov without `tracks` = T05 release | Rebuilt into scratch (24.6 s). `diff -r` against `trails-T05/release`: the only difference is the `built` line of `manifest.json`. All tiles, `overview.glb`, `routes.json`, `places.json`, `buildings.json` are byte-identical. |
| Brașov and Sibiu keep their bytes | Rebuilt into scratch; `diff -r` against `trails-T02/after/<town>`: only the `built` line differs. (`terrain.py` got an argument with a default; the default path is unchanged.) |
| Unit tests | `tests/test_tracks.py`: 33 pass. They cover parsing (namespaces, no namespace, several segments, gzip, bad file, size cap), the kind from `<type>`, the jump filter, clipping at the edge, a start outside the scene, the 3 m simplification, the drape (below 0.06 m), the end trim (no point within the trim distance of start or end, also for a loop and for a pass near home in the middle), no name, time or id in the output, determinism and independence of file order, the release copy and the refusal to write into the public folder. |
| Output holds no name, time or id | Test writes `name`, `desc`, a link and a time stamp in the GPX and searches the JSON text for them. Keys of each record: `kind`, `year`, `xyz`. A year is kept (see section 6). |
| Same input, same bytes | Two runs on the 200 files: `cmp` identical. |
| Deploy guard | Dry run only, local directory as target (no network, no `--go`): a release that lists tracks is refused (`REFUSED`, exit 1, nothing planned); the same release with `--allow-private` passes the check and no rsync step lists `tracks.json`; a release without tracks passes. Test in `test_tracks.py::test_deploy_refuses_a_release_with_tracks_and_never_lists_tracks_json`. |
| Drape check | On the 4,355 vertices of the hiking lines of the T05 release, the terrain that the command loads differs from `routes.json` by 0.09 m at most. |
| Viewer `pnpm test` | 90 pass (6 files; 1 new test file section). `tsc --noEmit` clean. |
| e2e (`TOWN=… PORT=5183 node scripts/e2e.mjs`) | `poiana-tracks`, `poiana-brasov`, `fixture`, `fixture-tiled`, `fixture-area`, `brasov`: all exit 0, no FAIL. New section 18: on `poiana-tracks` 9 checks pass (private mark in the manifest, only kind/year/xyz in the file, off by default, row in the menu, switch sets `k=1`, one batch, filter by kind removes segments: 66,109 → 48,267, link restores layer and winter, no console errors); on `poiana-brasov` the check "no layer, no row, no hook" passes. |
| Full pytest | See section 7. |

## 4. Pictures and what they show

Folder: `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T06/shots/`. Sub-folders `5-summer`, `5-winter`, `200-summer`, `200-winter`. In each: `massif` (home view, layer on), `massif-heat` (same, hiking layer off), `close` and `close-heat` (resort, zoom 1.3), `closer` (zoom 4), `off` (layer off). I opened these and looked at them: 200-summer `massif`, `massif-heat`, `close-heat`; 200-winter `close`, `massif-heat`; 5-summer `massif`, `massif-heat`; 5-winter `massif`. I did not open every file (`closer` after the opacity change, `off`).

What I see:

- **Repeated passes read as heat at close zoom.** In `200-summer/close-heat` and `200-winter/close` the line along a road is a soft orange band: the jitter of the passes spreads over about 10 m and the opacity adds up. A lightly used way is pale, a busy way is strong. This is the heat look the brief asks for.
- **At the massif zoom with the hiking layer on** (`200-summer/massif`), the colour of each marked route moves from its own colour (blue) through purple to red-orange with the number of passes. This reads well.
- **At the massif zoom with the hiking layer off** (`massif-heat`), most routes of the 200 set are saturated orange. I assume the cause is the set itself: 200 activities on 25 routes give 8 to 25 passes for each route, and the opacity is 0.1 (100 passes would be needed to see a difference among the busy ones; not tested). A real set has a few very busy routes and many with one or two passes. I did not test this with real data.
- **5 activities at the massif zoom with hiking lines on** are faint: a tint on a few marked routes (`5-summer/massif`). With the hiking layer off they show as thin orange lines (`5-summer/massif-heat`). A single pass on a marked route is therefore hard to see at this zoom. The opacity is 0.49 for 5 activities.
- **The first version drew the heat under the hiking lines** (render order 0.5). The tracks of the synthetic set follow the routes, and the 3 px hiking line hid them completely. I changed the order to 2.5 (over the hiking core, under the lifts). This is the reason for the draw-order rule in `trails.md`.
- **Opacity by activity count.** At a fixed 0.3 the 200 set was saturated on every route (first pictures, not kept). The rule `clamp(1.1 / sqrt(n), 0.1, 0.5)` is my choice, not measured on real tracks.
- **Winter:** orange on the pale terrain and on the white pistes is clear. Ski activities on the white pistes (`200-winter/massif-heat`) are readable.
- **What looks wrong or weak:** (a) the saturation at the massif zoom (above); (b) the trim circle of 200 m removes a large part of a short activity; this is the intended privacy effect, and I did not look for it in a picture; (c) pieces of 3 to 16 points (a few metres) remain after the trim in the 5 set (data, not seen in a picture).

### Frame cost

Measured in headless Chromium with software GL (swiftshader), same view, layer off and on by the menu switch (`work/trails-T06/cost.mjs`, log `logs/cost.log`):

| Set | Segments | Triangles added | Frame time on / off (software GL) |
|---|---|---|---|
| 5 activities | 2,027 | 12,162 (6 for each segment; measured +8,156 at massif) | 299 / 257 ms (massif); 647 / 596 ms (slopes); 225 / 212 ms (close) |
| 200 activities | 66,109 | 396,654 (6 for each segment; measured +392,648 at massif) | 1,255 / 348 ms (massif); 1,202 / 492 ms (slopes); 718 / 228 ms (close) |

- **Draw calls:** the layer is one object (`LineSegments2`, checked in e2e: `objects() === 1`): +1 draw call. The `renderer.info.render.calls` values in my cost log differ by view and by tile state (shadow pass, tile loading) and do not show the +1; I do not use them.
- **Triangles:** 200 activities add about 0.4 M triangles to a frame of 0.14 to 0.32 M. This is 1.2 to 2.8 times the triangles of the scene without the layer.
- **Frame time:** software GL is bound by the CPU raster, and it is not a GPU time. 200 activities cost 3.6 times the frame at the massif zoom there. I did **not** measure on a real GPU. A phone is not tested. If the cost matters, the cheapest step is a coarser simplification (for example 6 m) or a vertex step of 20 m; I did not try them.

## 5. Deviations from the brief and the spec (all in `trails.md`)

- `--out` is a new folder; the command reads the public release (`--release`) and copies it. The spec says `--out <release>`. Reason: a tracks file in the public release folder can reach an upload.
- The end trim is a circle around the first and the last sample, applied after the simplification. Section 12 says "cuts the first and last metres". Reason: a loop or a pass near home.
- The opacity depends on the activity count; draw order 2.5.
- `deploy.sh` flag name: `--allow-private`. With the flag, a release that lists tracks passes, but `tracks.json` is not sent (the manifest on the host still lists it; the layer then shows the notice "Urmele nu s-au putut încărca.").
- The year stays in `tracks.json` as section 12 states. It is a time information (see section 6).
- `.gitignore` also ignores `*.gpx` and `*.gpx.gz` (with an exception for `pipeline/tests/`), not only `towns/*/private/`.
- I did not commit a GPX file: the tests build their GPX text in code.

## 6. What I did not check (assumed)

- **Real tracks.** None existed. The kind codes of old Strava exports (`1` ride, `4` hike, `9` run, `2`, `3`, `10`, `12` ski, `13`, `15` hike) come from my memory, not from a file. A wrong code gives a wrong kind in the filter only.
- **The Strava export menu names** in the guide are from memory.
- **GPX of other tools:** extensions (heart rate, power), `<trkpt>` without `<time>`, GPX 1.0 files with other tags. The parser reads only `trkpt lat/lon`, the first `time` and the `type` of a `trk`. A file with a `<type>` in another place gives `other`. Tested only on synthetic GPX 1.1 and a file without a namespace.
- **Jump values** (100 m, 3 samples) are assumed, not tuned. A real GPS track with long pauses (autopause) or a tunnel can give jumps of more than 100 m between true samples and then cuts the line there.
- **Trim radius 200 m** is the value of the spec. I did not check that it hides a real home address.
- **The year in the output is a leak** when the owner shares the release. The guide says it.
- **GPU frame time and phones** (section 4).
- **Memory of a big real set** (for example 2,000 activities, 15 MB JSON): not tested. 200 activities load as 1.4 MB.
- **`tracks.json` loaded twice** by a reload: the file is cached by its `sha256` in the query; not checked in a real browser cache.
- **Several pieces of one activity** are separate records; a filter by kind counts pieces, not activities.
- Heat saturation in the synthetic set (section 4).

## 7. Full test suite

`uv run pytest -q` (whole suite, 19 minutes, log `work/trails-T06/logs/pytest-full.log`): **616 passed, 31 skipped, 0 failed**. The skips are the same marked tests as before (not caused by T06; I did not look at each reason).

## 8. What the owner does to see their own tracks

The same steps are in `docs/guide/own-tracks.md`.

1. Export your activities as `.gpx` or `.gpx.gz` (Strava: one activity, menu with three dots, "Export GPX", or the data archive; a watch: the vendor export). `.fit` and `.tcx` are not read.
2. Put the files in a folder that git ignores, for example `towns/poiana-brasov/private/tracks/`.
3. In `pipeline/` set the three `uv` variables (`CLAUDE.md`, section Commands), then:
   ```sh
   uv run python -m pipeline tracks ../towns/poiana-brasov/town.yaml \
       --gpx ../towns/poiana-brasov/private/tracks \
       --out /Volumes/geana/NAS-devbox/3d-cities/work/my-tracks
   ln -s /Volumes/geana/NAS-devbox/3d-cities/work/my-tracks ../viewer/public/towns/poiana-tracks
   ```
   (`viewer/public/towns/poiana-brasov` must exist, or give `--release <folder>`.)
4. `cd ../viewer && pnpm dev --host`, open `http://localhost:5173/#t=poiana-tracks&k=1`. Or open the layer menu and switch on "Urmele mele".
5. Check the picture before you share it. Never upload `poiana-tracks`. `scripts/deploy.sh` refuses it unless `--allow-private` is given, and then it still does not send `tracks.json`.

The demo release with synthetic tracks (200 activities) is linked as `viewer/public/towns/poiana-tracks` (not in `index.json`); the 5-activity release is `poiana-tracks-5`. Both point into `work/trails-T06/` (`rel200`, `rel5`). The public `poiana-brasov` link is unchanged.
