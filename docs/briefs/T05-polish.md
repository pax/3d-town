# Brief T05 — Area scene: polish batch

**For:** Sonnet (build). **Worktree:** `/Users/pax/xdev/l/3d-town-trails`, branch `trails`.

Read first: `CLAUDE.md`; `docs/specs/trails.md` (all, with §11); reports T03 (§5 lift clearance) and T04 (picture notes, what is weak).

## Work, in this order; each item is its own commit

1. **Lift cable under the ground.** Postăvarul Expres has a clearance of −0.9 m on a 474 m span. Rule: after the supports of `trails.md` §5.2, when a span has a clearance under 3 m, add supports on that span (first at the lowest-clearance point, then again) until each span has at least 3 m or the span is shorter than 60 m. An added support is marked `added: true` in the code path and counted in `stats.routes` (`supports_added`). Report the clearance table before and after. This changes the Poiana Brașov bytes only.
2. **Winter bands at the home zoom.** In the winter look the white bands read weakly against the pale ground. Make the slopes read at the massif zoom: for example keep the forest clearly darker than the bands in winter, or give the band a thin darker edge. Compare three variants in pictures and keep one.
3. **Label overlap.** Labels near the summit overlap (Postăvaru, Yager Chalet, Cabana Postăvaru). Add a collision test in screen space by priority; a hidden label shows again when there is room.
4. **Elevation profile in the route card** for a route with a `chain`: a small SVG (distance on x, elevation on y, min and max labelled), built from the line vertices in chain order. A hover or tap on the profile marks the point on the route in the scene. No profile without a chain.
5. **Phone:** the route card hides the lower part of the route. On a narrow screen the card is a bottom sheet of limited height, and the view moves so that the selected route is visible above it. Frame a selected route on desktop too when it is mostly off screen.
6. **Legend size:** 13 marks plus 3 piste colours is large. Show only the marks of routes that are on screen now, or fold the legend.
7. **`fixture-area`:** one phone e2e check fails because the three buildings sit above the card. Move a building in the fixture writer so that the check passes; rebuild the fixture.
8. **Piste lines in summer:** check that a hiking route that runs on a piste way stays readable (line order: hiking over piste).

## Checks

- Byte identity of Brașov and Sibiu against `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T02/after/` (item 1 touches the pipeline). The old fixtures keep their bytes; `fixture-area` changes (item 7): say so.
- Pipeline tests for item 1 (run the touched test files; the full suite once at the end, in the background, with a log file). Viewer: `pnpm test`; e2e on `fixture`, `fixture-tiled`, `fixture-area`, `brasov`, `poiana-brasov`.
- Pictures before and after for items 1 to 6, summer and winter, desktop and phone (390 × 844), to `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T05/shots/`. Look at them and say plainly what is still wrong.
- The final release of Poiana Brașov at `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T05/release/`, linked as `viewer/public/towns/poiana-brasov`.

## Rules

As in brief T04 (environment variables for each `uv` command, disk limits, no `viewer/dist` left behind, port 5183, no push, no outside platforms, stage only your paths, commit trailer, no backlog or log edits). A dev server of the main session runs on port 5184 from this worktree: do not stop it. Record each deviation in `trails.md` §11. Stop a step and report when it would change an invariant, another spec or a dependency. An item that turns out large: do the simple version, and report what is left.

## Output

`docs/briefs/reports/T05-polish.md`: one section for each item (what changed, the measurement, the picture), tests, deviations, what you did not do. Final message: the commits, the result of each item in one line, each failure, each assumption.
