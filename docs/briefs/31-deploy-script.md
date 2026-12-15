# Brief 31 — Deploy and update script for a static web host

**For:** Sonnet. **Folder:** `scripts/deploy.sh`, `viewer/` (build settings only), `docs/deploy.md`. **Do not upload anything. Do not push.**

## Goal

One script that builds the viewer and uploads it, with the town releases, to a static web host by rsync over SSH. The first target is a DreamHost shared host (Apache, static files and PHP, no agent runs there). The owner decides each upload: the script never uploads without an explicit flag.

## Reuse first

The owner's project gov2.ro has the pattern to copy: `scripts/deploy.sh`, dry run by default, `--go` uploads, target in an env file in the home folder (see `~/xdev/zeus/docs/catalog/gov2.ro.md` for the repository path; read that script, do not change it). Keep the same flags and the same behaviour, so that the owner has one habit. `~/xdev/zeus/docs/machines.md` says: run one upload at a time on DreamHost (process limit).

## Requirements

1. `scripts/deploy.sh` (bash, macOS and Linux): dry run by default (prints what rsync would send, with sizes); `--go` uploads; `--towns brasov,sibiu` limits the towns (default: the towns in `viewer/public/towns/index.json`, without the fixtures); `--viewer-only` and `--towns-only`. Target (`user@host:path`, optional base URL path) from `~/.3d-town-deploy.env`; the script stops with a clear message when the file is missing. Never store a host name, a user or a path in the repository; commit `scripts/deploy.env.example` with placeholders.
2. Before an upload the script checks: `pnpm build` passes; each town's `manifest.json` hashes and sizes match its files; no fixture and no source map is sent; the attribution (OSM, EUBUCCO, terrain) is in the built page.
3. Update safety: the viewer must not show a half-updated town. Upload the tile and data files first and `manifest.json` last, or upload to a new folder and switch. Measure whether file names carry a hash or version today; if a changed tile keeps its name, a browser cache can mix old and new files: propose the smallest fix (for example a version query from the manifest) and build it only if it is a few lines in the viewer.
4. Compression and caching on Apache: a committed `.htaccess` template that the script uploads: gzip or brotli for `.glb` (`model/gltf-binary`), `.json`, `.js`, `.css`; correct MIME type for `.glb`; long cache for hashed assets, short cache for `manifest.json`, `index.json` and `index.html`. Optional block, commented out, for HTTP basic auth (a private preview). Say how to test each header with `curl -I`.
5. Base path: the site may live in a subfolder (`https://example.org/3d/`). Check that the Vite build and the town fetches work under a base path; add a `BASE` setting if they do not.
6. Measure and report: raw and gzip size of each town and of the viewer build; the first-view transfer of each town with and without compression; the total.
7. `docs/deploy.md` (Simplified Technical English, one instruction per sentence): setup, a dry run, an upload, an update of one town, a rollback, the checks after an upload. One section compares DreamHost with GitHub Pages for this project with facts you verify from the GitHub documentation (site size limit, file size limit, bandwidth limit, whether `.glb` is compressed, private access, where the build output must live); say what you could not verify.
8. Test without a server: run the script against a local folder target (`rsync` to a temp directory under `/Volumes/geana/NAS-devbox/3d-cities/work/deploy-31/`), then serve that folder with a local static server under a base path and run the viewer e2e check against it for one tiled and one single-file town, if the e2e script can take a URL; if it cannot, open the page with Playwright and check that a town loads and a click selects a building.

## Constraints

- No upload to any real host, no SSH connection, no DNS or host setting. No push. The release is an ODbL database and the owner has not decided on publication: `docs/deploy.md` says so at the top.
- Do not run pipeline builds; use the releases in `/Users/pax/xdev/l/3d-town/viewer/public/towns/` (read only; copy what you need).
- Do not edit `docs/backlog.md`, `docs/activity-log.md` or `docs/specs/`. Commit on your branch. End with `docs/briefs/reports/31-deploy-script.md`: **Done / Hard / Decided / Measured / Assumed / Open**.
