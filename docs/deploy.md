# Deploy the viewer and the town releases

> **Publication is not decided.** The releases are an ODbL database (OpenStreetMap, EUBUCCO). The owner has not decided to publish them. Do not upload without the owner's yes. Each upload is a separate decision.

The script `scripts/deploy.sh` builds the viewer and sends it, with the town releases, to a static web host. It uses rsync over SSH. The first host is a DreamHost shared host (Apache, static files and PHP).

## What the script does

- It runs without a flag as a **dry run**. It changes nothing on the host.
- `--go` uploads.
- It never deletes a file on the host. The host keeps each replaced file in `../3d-town-backup-<date>/`, next to the site folder.
- It refuses a town that has a name that starts with `fixture`.

| Flag | Effect |
|---|---|
| (none) | Dry run: run the checks, print what rsync would send, with the size of each file. |
| `--go` | Upload. |
| `--towns brasov,sibiu` | Send only these towns. Default: the towns in `towns/index.json` without fixtures. |
| `--viewer-only` | Send `.htaccess` and the viewer. Send no town. |
| `--towns-only` | Send the towns. Do not send the viewer. |
| `--pages biertan,monument-kit` | Send only these monument pages (`experiments/<name>/site`). `scene` is their common page: send it with, or before, the folders that hold the models. |
| `--replace-newer brasov,viewer` | Let the named parts replace a newer live version. Only on the owner's yes. |
| `--index` | With `--towns`: also send the town menu `towns/index.json`. |
| `--no-build` | Reuse `viewer/dist`. For tests only. |

Without `--towns`, the script also sends `towns/index.json`. It lists every town of the release folder that is not a fixture. With `--towns`, the script leaves the menu unchanged.

## Setup

1. Install `rsync`, `python3`, `pnpm` and Node.
2. Run `pnpm install` in `viewer/`.
3. Copy `scripts/deploy.env.example` to `~/.3d-town-deploy.env`.
4. Set `TOWN3D_DEPLOY_TARGET=user@host:path/` in that file. The folder must hold only this viewer.
5. Set `TOWN3D_DEPLOY_URL` to the public address, for example `https://example.org/3d/`. The script uses it only to print check commands.
6. Make sure that the town releases are in `viewer/public/towns/`. Set `TOWN3D_TOWNS_DIR` to use another folder.
7. Check that SSH works without a password prompt (key login).

Never put the host name, the user or the path in the repository. The file `~/.3d-town-deploy.env` stays in the home folder.

The script stops with a clear message when the target is missing.

## Dry run

```sh
scripts/deploy.sh
```

The dry run prints three parts.

1. **Checks.** One line for each town: file count, raw size, gzip size from the manifest, build time.
2. **Plan.** The order of the steps.
3. **One block for each step.** Each line is `<flags> <bytes> <path>`. `>f+++++++++` is a new file. `>fc.t......` is a changed file. A line with `.d` is a folder. A file that does not appear is unchanged.

The dry run opens an SSH connection to read the file list of the host. It sends nothing.

## Checks before an upload

The script runs these checks in the dry run and in `--go`. Any failure stops the script.

1. `pnpm build` passes (strict `tsc`, then Vite).
2. `viewer/dist` holds no source map.
3. The built page has the credit line, and the built script has the text `OpenStreetMap`.
4. For each town: every file in `manifest.json` exists, and its size and sha256 match.
5. The town folder holds no file that the manifest does not list.
6. The manifest names OpenStreetMap, EUBUCCO and a terrain source (GEDTM30 or Copernicus), each with licence and credit.
7. No fixture town is sent (the viewer `dist/towns` folder, which holds the fixtures, is never sent).

## The live version check

Several sessions build and upload from their own worktrees. The script therefore reads the live site first, in the dry run and in `--go`. It stops when an upload would put an older version over a newer one.

| Part | The live site says | The upload is refused when |
|---|---|---|
| Town | `code.commit` in `manifest.json` | its commit does not contain the live commit, it was built from uncommitted files, or its `built` time is older |
| Town without `code` (built before 2026-12-23) | `built` in `manifest.json` | its `built` time is older |
| Viewer | the commit link in `index.html` | its commit does not contain the live commit, or `viewer/` has uncommitted changes |
| Town menu | `towns/index.json` | a place of the live menu is missing |
| Monument page | `<page>/version.json` | the checkout does not contain the live commit, the page has uncommitted changes, or a built file (`*.glb`) is older than the live one |

- One refused part stops the whole upload. Nothing is sent.
- A town with the same files as the live one is not sent.
- **After an upload from a branch, merge the branch soon.** Until then, no other branch can replace that part.
- Merge with a merge commit. A squash or a rebase gives new commits, and the check then refuses the upload.
- After an upload, the script copies the sent towns to the main checkout. It leaves a linked folder and a newer copy as they are, and prints a note.
- **Old worktrees:** the settings file `~/.3d-town-deploy.env` stops a `deploy.sh` that does not have this check, and says so. Merge `main` into the branch, then try again. Keep that block when you edit the file (`scripts/deploy.env.example`).
- **Limit:** a direct `rsync` or `scp` to the host has no check. Always use the script.

## Upload

1. Run the dry run. Read the plan.
2. Run `scripts/deploy.sh --go`.
3. Run the checks after an upload (below).

Run only one upload at a time. The DreamHost account has a process limit. The script stops when another upload runs on the same machine (lock folder in `$TMPDIR`).

The first upload sends about 107 MB (about 35 MB compressed in transit with `-z`).

## Update one town

1. Rebuild the town with the pipeline. The pipeline writes a new `built` time in `manifest.json`.
2. Copy the new release to `viewer/public/towns/<id>/`.
3. Run `scripts/deploy.sh --towns <id> --towns-only` (dry run). The dry run lists only the changed files, because rsync compares checksums.
4. Run the same command with `--go`.

## How an update stays consistent

The order of the steps is fixed.

1. `.htaccess`, then the viewer assets. The asset names carry a content hash. The old `index.html` still works with the old assets, because the script deletes nothing.
2. The data files of all towns: `*.glb`, `buildings.json`. Inside one step, rsync puts the files in place at the end of the step (`--delay-updates`).
3. `manifest.json` of each town. A visitor that sees the old manifest still gets a complete old release until this step.
4. `towns/index.json`.
5. `index.html`.

How the viewer names files (measured in `viewer/src/town.ts`):

- `manifest.json?v=1`: the query is a constant. The server must make the browser check this file again (`Cache-Control: no-cache`).
- Every other file of a town: `?v=<built>`, with the `built` time of the manifest. A new release has new URLs. A browser cache cannot mix an old tile with a new one for the same URL set.
- `towns/index.json` has no query. It is also `no-cache`.

Known limit: a visitor who loads a town in the few seconds between step 2 and step 3 can get the old manifest with new files. A reload fixes it. A tab that stays open during an update can load a new tile under the old `built` time. A reload fixes it. The script cannot close this gap without a change in the pipeline (a folder name that carries the release). The script requires that each rebuild changes `built`. A hand edit of a data file without a new `built` stays in the browser cache for one year. Do not edit the files by hand.

## Rollback

The host keeps each replaced file in `../3d-town-backup-<date>/` (the date of the upload that replaced it). The folder has the same layout as the site.

1. Log in to the host.
2. Copy the data files back first. Replace `<date>` and `<id>`.
   `rsync -a --exclude manifest.json ../3d-town-backup-<date>/towns/<id>/ towns/<id>/`
3. Copy the manifest last.
   `cp ../3d-town-backup-<date>/towns/<id>/manifest.json towns/<id>/manifest.json`
4. For a viewer rollback, copy `index.html` and `.htaccess` from the backup folder.

A file that the upload added is not in the backup folder. A new tile that a rollback leaves in place does no harm: the old manifest does not list it.

Another way: put the old release into `viewer/public/towns/<id>/` and run the upload again.

## Checks after an upload

Use your own address. The examples use `https://example.org/3d/`.

| Check | Command | Expect |
|---|---|---|
| Compression of a tile | `curl -sI -H 'Accept-Encoding: gzip' 'https://example.org/3d/towns/brasov/tiles/1_1.glb'` | `content-encoding: gzip`, `content-type: model/gltf-binary` |
| Compression of data | `curl -sI -H 'Accept-Encoding: gzip' https://example.org/3d/towns/brasov/buildings.json` | `content-encoding: gzip`, `content-type: application/json` |
| The script | `curl -sI -H 'Accept-Encoding: gzip' https://example.org/3d/assets/` plus the file name from `index.html` | `content-type: text/javascript`, `cache-control: public, max-age=31536000, immutable` |
| No cache for the manifest | `curl -sI https://example.org/3d/towns/brasov/manifest.json` | `cache-control: no-cache` |
| No cache for the menu and page | `curl -sI https://example.org/3d/towns/index.json` and `curl -sI https://example.org/3d/` | `cache-control: no-cache` |
| Revalidation | `curl -sI -H 'If-None-Match: <etag>' https://example.org/3d/towns/brasov/manifest.json` | `304 Not Modified` |
| No folder without slash | `curl -sI https://example.org/3d` | `301` to `/3d/` |
| A missing town | `curl -sI https://example.org/3d/towns/nope/manifest.json` | `404` |

Then open the site in a browser. Check that the town loads, the credit line shows, and a click selects a building. The local test used `viewer/scripts/deploy-smoke.mjs` for this:

```sh
cd viewer
node scripts/deploy-smoke.mjs https://example.org/3d/ brasov,sibiu
```

The script prints one JSON line for each town and exits with 1 on a failure. It reads the transfer sizes from the browser.

## The friends layer

The files `viewer/public/friends/<id>.bin` hold the popular segments of the owner's tracks, encrypted (scene contract v2.44). Without the flag `--friends`, the script sends no file of `friends/`.

1. Make the `.bin` files in the checkout that deploys. Run `python -m pipeline friends` for each scene, then `node scripts/friends-pack.mjs`.
2. Do a dry run: `scripts/deploy.sh --viewer-only --friends`.
3. Upload: `scripts/deploy.sh --viewer-only --friends --go`.

A link for a friend is the scene link plus `&h=` plus the line in the key file. Send it only to people that you trust.
To end the access, pack with `--new-key` and upload again. The old files go to the backup folder on the host, which is outside the site folder.

## The `.htaccess` file

The template is `scripts/htaccess.template`. The script uploads it as `.htaccess` in the site folder. It replaces an existing `.htaccess` there (the backup folder keeps the old one). Use a folder for this site only.

| Rule | Reason |
|---|---|
| `AddType model/gltf-binary .glb` | The server must send the correct type for `.glb`. |
| `AddOutputFilterByType DEFLATE ...` for `.glb`, `.json`, `.js`, `.css`, `.html` | gzip on the fly. Needs `mod_deflate` and `mod_filter`. |
| `Cache-Control: no-cache` for all files | `index.html`, `index.json` and `manifest.json` are checked again on each visit. A 304 answer costs no body. |
| `Cache-Control: public, max-age=31536000, immutable` for `.glb`, `.js`, `.css`, `buildings.json` | These URLs carry a hash or `?v=<built>`. |
| `Options -Indexes` | No folder listing. |
| Brotli block (commented out) | `mod_brotli` is not confirmed on DreamHost. |
| Basic auth block (commented out) | A private preview. Create the password file with `htpasswd`. |

Each block sits in `<IfModule>`. A missing module switches the block off. It does not give HTTP 500.

## Base path

The Vite setting is `base: './'`. The viewer finds `towns/` relative to the page. The site works in the root or in a subfolder without a setting. The tests used `/3d/` and `/deep/er/path/`. The folder address needs the final slash. Apache redirects `/3d` to `/3d/` for a real folder. `TOWN3D_DEPLOY_URL` needs no setting for the build.

## DreamHost and GitHub Pages

Facts marked **(verified)** come from the GitHub documentation on 2026-12-15. Facts marked **(not verified)** were not found there.

| Topic | DreamHost shared host | GitHub Pages |
|---|---|---|
| Site size | Plan quota. Not checked here. The release is about 107 MB. | **(verified)** A published site may be at most 1 GB. The source repository has a recommended limit of 1 GB. The release fits. |
| File size | No limit that matters here. The largest file is 4.2 MB. | **(verified)** Git warns above 50 MiB and blocks above 100 MiB. The largest file is 4.2 MB. The release fits. |
| Bandwidth | Plan terms. Not checked here. | **(verified)** A soft limit of 100 GB per month. One first view of one town is 1 to 5 MB compressed. 100 GB is about 20 000 to 100 000 first views. |
| `.glb` compression | Yes, with our `.htaccess` (tested on a local Apache 2.4: gzip on). Not tested on DreamHost itself. | **(not verified)** The documentation says nothing about compression, `.glb` MIME type or headers. Without compression the first view is about 3 times larger (see the sizes). |
| Cache and headers | Full control with `.htaccess`. | **(not verified)** The documentation does not describe custom headers. A `.htaccess` file has no effect (GitHub Pages is not Apache). The viewer uses `?v=` for data, so the cache still works. The manifest check relies on the default cache time of the service (not verified). |
| Private access | HTTP basic auth block in `.htaccess` (tested only as a template, not run). | **(verified)** Private sites exist only for organizations on GitHub Enterprise Cloud. **(not verified)** Whether a site of a public repository is always public. |
| Where the build output lives | Anywhere on the host. The script sends it by rsync. | **(verified)** A branch (root or `/docs`), a dedicated branch such as `gh-pages`, or a GitHub Actions artifact (`actions/upload-pages-artifact`, `actions/deploy-pages`). The 107 MB release is git-ignored today. It would need the Actions route or a branch. |
| Deploy time | rsync, minutes. | **(verified)** A deployment times out after 10 minutes. |
| Use policy | Hosting terms. Not checked here. | **(verified)** Not for a commercial business or a commercial SaaS. The project is not that. |
| ODbL licence | Same duty on any host: keep attribution (the viewer shows it). | Same. A public repository or site makes the data public. |

Result: both hosts fit the size limits. DreamHost gives control of compression and cache, and private access with basic auth. GitHub Pages gives private access only with Enterprise Cloud, and the compression of `.glb` is unknown. For the first (private) preview, use DreamHost.

## Sizes

See `docs/briefs/reports/31-deploy-script.md` for the measured sizes of each town.

## Link previews

A chat application does not see the part of a link after `#`. The build therefore writes one small page for each scene: `t/<town>/` and `m/<monument>/` (`sharePages` in `viewer/vite.config.ts`). The page holds the title, the size and the picture, and opens the scene at once. The buttons "Copiază linkul" copy these addresses.

- The pictures are in `viewer/public/og/` (JPEG, 1200 × 630, the camera of the cards). For a new place, run `viewer/scripts/og-pics.mjs`, then `og-pack.py`. A place without a picture shows `landing.jpg`.
- The full addresses use `TOWN3D_DEPLOY_URL`.
- A link that a visitor copies from the address bar has a `#` and shows the general preview.
- Chat applications keep an old preview for some time.

## A second site

The same viewer build and the same town releases can serve another site, for example a server on a LAN (contract v2.72). The other site shows other information layers. `scripts/deploy.sh` serves the public site only.

A hidden layer is not protected. Its data stays in the release, and each visitor of that site can download it. An extra layer file is protected only by the network of the site. Do not put it on the public site.

### The files that a site owner writes

Put these files on the server, beside `index.html`. Keep them outside git.

```
index.html, assets/, towns/     from the same build and releases as the public site
site.json                       replaces the public file
extra/<set>/<town>.json         one file for each town of a set
```

- A copy of the viewer brings the public `site.json` again. After each copy, put the `site.json` of the site back, or exclude it from the copy (`rsync --exclude /site.json --exclude /extra/`).
- Make the server send `Cache-Control: no-cache` for `site.json` and `extra/`. `scripts/htaccess.template` does this on Apache. The viewer also asks the server again for these files on each visit.

Example `site.json` of a LAN site:

```json
{"schema": 1, "id": "lan",
 "layers": {
   "hide": ["overture-places", "photos"],
   "extra": [{"set": "institute", "towns": ["brasov", "iasi"]}]
 }}
```

- `hide`: layer ids of the release that the site does not show. `photos` hides the historical photos.
- `extra`: the sets, and the towns that have a file in each set.
- A missing or wrong file gives the public behaviour and one warning in the browser console.

### How to make an extra file

The input is a folder with point or polygon layers in the GISint format (`contract-out.md` v1): `index.json`, and a `.geojson` with a `.meta.json` for each layer. Each `.meta.json` needs `licence` and `credit`.

Run the command in `pipeline/`. It needs the release folder and the input folder. It does not need the OSM or EUBUCCO files.

```sh
uv run python -m pipeline layers-extra ../viewer/public/towns/brasov --from /path/to/layers --layers my-points,my-areas --set institute --out /path/to/site
```

The command writes `/path/to/site/extra/institute/brasov.json`.

- Make the file again after each new release of the town. An older file still shows its features, but not on buildings.
- A layer with the id of a release layer replaces that layer on this site.
- The command warns when a layer needs `approval` and has none.

Example `my-points.meta.json`:

```json
{"id": "my-points", "title": "Puncte ale institutului", "bbox": [25.55, 45.62, 25.65, 45.68],
 "licence": "CC BY 4.0", "credit": "Institutul, 2026"}
```

Example of one feature of `my-points.<extent>.<date>.geojson`:

```json
{"type": "Feature", "id": "p1", "geometry": {"type": "Point", "coordinates": [25.589, 45.642]},
 "properties": {"title": "Un punct", "kind": "example", "coord_quality": "exact", "fields": {"Stare": "bună"}}}
```

Example of `index.json`:

```json
{"layers": [{"id": "my-points", "extent": "brasov", "file": "my-points.brasov.20261230.geojson",
  "meta": "my-points.brasov.20261230.meta.json", "sha256": "<sha256 of the .geojson>"}]}
```

### The site on the eptm VPS

Address: `http://192.168.57.40:8093/` (LAN and VPN, no login; since 2026-12-30). The VPS builds nothing and needs no Node: the Mac builds, the VPS serves files. `scripts/serve_site.py` (Python standard library) is the web server, `scripts/3d-town.service` its systemd user unit. The public host does not use them.

| Folder in `~/3d-town-data/` | Holds | An update |
|---|---|---|
| `www/` | the built viewer and the monument pages | replaces it |
| `towns/` | the releases and `index.json` (no drafts, no `brasov-mtb`) | replaces the changed towns |
| `site/` | `site.json` and `extra/` of this site | never touches it |
| `bin/` | `serve_site.py` | replaces it, then restart the service |

To update the viewer, build in `viewer/` with `TOWN3D_DEPLOY_URL=http://192.168.57.40:8093/`. Copy `dist/` to `www/` without `towns/`, `friends/` and `site.json`. Copy each `experiments/<name>/site/` to `www/<name>/` (`monument_kit` becomes `monument-kit`). Send `index.html` last. To update a town, copy its release folder to `towns/<id>/`, with `manifest.json` last. Never send a release with private tracks (`files.tracks` in the manifest).

Two traps, both met on 2026-12-30:

- **Git ignores the monument models** (`*.glb`, `scan.bin`, `atlas-*.webp`, `trees*.json` in `experiments/<name>/site/`). A copy from a checkout without them gives pages that say "Modelul nu s-a încărcat". The main checkout has them all since that day.
- **The town folders of the main checkout can be older than the public site.** Compare `built` and `files` of each manifest with the public one before you copy a town.

After an update, compare the sha256 of all files with the public host, and open each page of `scene/` and each town in a headless browser.
