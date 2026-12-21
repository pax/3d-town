# Brief T04 — Area scene, part 3: routes, slopes, lifts and labels in the viewer

**For:** Sonnet (build). **Worktree:** `/Users/pax/xdev/l/3d-town-trails`, branch `trails`. Starts after brief T03 is accepted.

Read first: `CLAUDE.md`; `docs/specs/trails.md` §9 (and §5 for the data); `docs/specs/scene-contract.md` section vA.1; reports T02 and T03; the viewer sources `main.ts`, `town.ts`, `features.ts`, `labels.ts`, `hash.ts`, `camera.ts`.

## Goal

The viewer shows an area scene as a trail and ski map in 3D: route lines of constant screen width, piste bands, lift cables, peak and hut labels, a route card, a layer menu and a winter look. A town scene looks and behaves as before.

## Work

1. **Load** `routes.json` and `places.json` when the manifest lists them. Count them in the first-view budget.
2. **Lines** (`trails.md` §9): `Line2` / `LineSegments2` from `three/examples/jsm/lines` (no new dependency). One batch for each layer and state, not one object for each line. Casing for hiking routes. Lines stay visible on the overview terrain and on loaded tiles and are hidden behind ridges; measure the share of line length that the terrain hides wrongly in three views and give the number.
3. **Layer menu and winter switch**, with the link keys `l=` and `w=1`. Romanian UI copy: short, one term for each concept (Trasee turistice, Pârtii, Instalații pe cablu, Biciclete, Iarnă).
4. **Winter look:** `pistes` white; terrain and forest ground lighter and less saturated; trees with a light tone; hiking routes dimmed. Summer look: bands in the meadow tone, piste lines thin and dimmed. Keep it a colour change only: no new download.
5. **Picking and selection** of routes (`trails.md` §9), together with building picking. `s=relation/<id>` and `s=way/<id>` in the link; "copy link" writes them.
6. **Route card:** name, drawn mark symbol (stripe, cross, triangle, dot, circle in the mark colour on white: SVG or CSS, no image file), kind, lengths, lowest and highest point, climb and descent when present, difficulty for a piste, lift kind and rise for a lift, the OSM link, the terrain note.
7. **Labels** from `places.json`: HTML or sprite labels, at most 24 on screen, priority peak > hut > other, hidden behind terrain, no overlap. Peaks show name and `ele_m`.
8. **Legend:** the marks of the visible hiking routes and the three piste colours, in the info panel or the layer menu; small.
9. **Landing index:** an area entry shows as the towns do; a small tag "zonă montană" if the index has room.

## Checks

- `pnpm test` (new unit tests: link keys, route selection stepping on a shared line, label priority, mark parsing to symbol) and `pnpm build` pass.
- `TOWN=fixture-area pnpm e2e` (or the fixture that T03 made): new Playwright checks for: lines drawn, a click selects a route, the card shows its fields, a layer switch hides lines, the link restores selection, layers and winter. `TOWN=fixture pnpm e2e`, `TOWN=fixture-tiled pnpm e2e` and `TOWN=brasov pnpm e2e` pass unchanged.
- `TOWN=poiana-brasov pnpm e2e` passes.
- Frame cost: triangles and draw calls in the home view with all layers on, against T02.
- Pictures to `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T04/shots/`, summer and winter: home, whole massif, the slopes close, a hiking route selected with its card, a lift in profile, a phone-size view (390 × 844). Look at them and say plainly what is wrong.

## Rules

As in brief T02 (environment, disk, port 5183, no push, no outside platforms, stage only your paths, commit trailer, no backlog or log edits). You may change `viewer/` and its tests. Pipeline code only for a defect in the T03 data that blocks you: report it. Record each deviation from the spec in `trails.md` §11. Stop a step and report when it would change an invariant, another spec or a dependency.

## Output

`docs/briefs/reports/T04-routes-viewer.md`: files changed, the hidden-line measurement, frame cost, tests, pictures with what they show, deviations, what you did not check. Final message: the commits, the five main findings, each failure, each assumption.
