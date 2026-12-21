# Brief T06 — Area scene: the owner's own tracks as a private heat overlay

**For:** Sonnet (build). **Worktree:** `/Users/pax/xdev/l/3d-town-trails`, branch `trails`. Starts after brief T05 is accepted.

Read first: `CLAUDE.md` (the rule on trail platforms and Strava); `docs/specs/trails.md` §10 and §12; the contract section vA.1; `viewer/src/routes.ts`; `scripts/deploy.sh`.

## Goal

The owner puts GPX files of their own activities in a folder, runs one command, and sees them in the viewer as a heat layer on the mountain. Nothing of it can reach a public upload by accident.

## Work

1. **Command `tracks`** by `trails.md` §12 (GPX and gzip GPX with the standard library; no new dependency).
2. **Viewer layer "Urmele mele"** by §12, with the link key `k=1` and a filter by kind.
3. **Upload guard** in `scripts/deploy.sh` by §12, with a dry-run test. Add `towns/*/private/` to `.gitignore`.
4. **Test data:** no real tracks exist in this session. Make synthetic GPX files in the scratch folder from the route lines of `routes.json` (several passes with a jitter of some metres, different kinds and years, one that starts outside the scene, one with a GPS jump). Do not commit them. A tiny synthetic GPX for the unit tests may be committed under `pipeline/tests/`.
5. **Contract:** add the `tracks.json` paragraph to section vA.1 of `docs/specs/scene-contract.md` exactly as §12 states it (this edit is allowed).
6. **Owner guide:** a short section in `docs/guide/` (or the nearest fitting file): how to export GPX from Strava or a watch, where to put the files, the command, the privacy rules. Simplified Technical English.

## Checks

- A build of Poiana Brașov without the `tracks` command is byte-identical to the T05 release. Brașov and Sibiu keep their bytes.
- Unit tests: parsing, clipping at the scene edge, the jump filter, the end trim (no point within the trim distance of the start and end), no name, time or id in the output, deterministic output.
- The deploy guard refuses a release with tracks (dry run only; do not upload anything).
- Viewer: `pnpm test`; e2e on the fixtures, `brasov` and `poiana-brasov` pass; a new check for the layer on a release with synthetic tracks.
- Pictures to `/Volumes/geana/NAS-devbox/3d-cities/work/trails-T06/shots/`: the heat layer at the massif zoom and close, with 5 and with 200 synthetic activities, summer and winter. Say whether repeated passes read as heat and whether 200 activities cost frame budget (draw calls, triangles).

## Rules

As in brief T05. The release with tracks lives only in your scratch folder; the linked `viewer/public/towns/poiana-brasov` stays the public release of T05 (link the tracks release under another id, for example `poiana-tracks`, not in `index.json`). No fetch from Strava or any platform. Record each deviation in `trails.md` §11.

## Output

`docs/briefs/reports/T06-own-tracks.md`: what changed, sizes, the checks, pictures with what they show, deviations, what you did not check, and what the owner must do to use it. Final message: the commits, the five main findings, each failure, each assumption.
