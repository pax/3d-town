# Own tracks: your GPX files as a heat layer

Brief T06 · 19 December 2026 · Spec: `docs/specs/trails.md` section 12

This guide shows how to see your own GPS tracks on a mountain scene (Poiana Brașov). The tracks stay on your computer. Read the privacy rules in section 5 first.

## 1. What you get

A layer **Urmele mele** in the layer menu of the viewer. Each activity is a thin orange line on the terrain. Where you went many times, the lines add up and the colour gets stronger. A filter by kind (bicicletă, drumeție, alergare, schi) shows when the files hold more than one kind.

## 2. Export GPX files

- Use your own data only. Do not download tracks of other people.
- **Strava:** open one activity on the web, open the menu with three dots, choose "Export GPX". For all activities, request your data archive in the account settings. The archive holds the activities as `.gpx`, `.gpx.gz`, `.fit.gz` or `.tcx.gz`. The command reads `.gpx` and `.gpx.gz` only. Menu names can change.
- **Watch or bike computer (Garmin and similar):** open the activity in the vendor web page or app and choose the GPX export. A `.fit` file is not read in this step.
- The kind of an activity comes from the `<type>` of the file (for example `cycling`, `hiking`, `running`, `alpine_ski`). A file without a known type is kind `other`.

## 3. Put the files in a folder outside git

- Use a folder that git ignores, for example `towns/poiana-brasov/private/tracks/` (git ignores `towns/*/private/`). A folder on the data disk is also fine.
- Sub-folders are read. A file that does not parse is skipped, with a warning that names it.

## 4. Run the command and open the viewer

Run in `pipeline/`. Set the three `uv` variables first (see `CLAUDE.md`, section Commands).

```sh
uv run python -m pipeline tracks ../towns/poiana-brasov/town.yaml \
    --gpx ../towns/poiana-brasov/private/tracks \
    --out /Volumes/geana/NAS-devbox/3d-cities/work/my-tracks
ln -s /Volumes/geana/NAS-devbox/3d-cities/work/my-tracks ../viewer/public/towns/poiana-tracks
cd ../viewer && pnpm dev --host
```

Open `http://localhost:5173/#t=poiana-tracks&k=1`.

- The public release of the town must exist first (`viewer/public/towns/poiana-brasov`, or give its folder with `--release`).
- The command copies the public release to `--out` and adds `tracks.json` there. It never writes into the public release. It stops when `--out` is the public folder.
- `--trim-ends-m 200` is the default. Section 5 explains it.
- The release folder `viewer/public/towns/poiana-tracks` is not in `towns/index.json`. The town menu does not list it. Only the link opens it.
- Run the command again after you add files. It replaces `tracks.json`.

## 5. Privacy rules

1. **A release with tracks is private.** Its manifest has `private: true` and `files.tracks`. Never put it on a public host.
2. **The upload script refuses it.** `scripts/deploy.sh` stops when a release lists tracks or holds `tracks.json`. Only `--allow-private` lets such a release pass, and then `tracks.json` is still never sent. Do not use `--allow-private` for a public upload.
3. **Start and end are hidden.** The command erases every point within 200 m of the first and of the last point of each activity, also where the line comes back near them. This hides your home address. Raise the value with `--trim-ends-m` when your start point is on a long street.
4. **The output has no name, no time and no activity id.** It has only the kind, the year and the line. The year can still tell when you were there. Delete it from the file if you share the release.
5. **Do not commit GPX files or `tracks.json`.** Git ignores `*.gpx`, `*.gpx.gz` and `towns/*/private/`. A shared screenshot shows your routes: check it before you share it.
6. **No platform is contacted.** The command reads only the files in your folder.

## 6. Limits

- No `.fit` or `.tcx` files (they need a new dependency).
- No matching of a track to OSM ways and no count for each route.
- A GPS jump of more than 100 m cuts the line. A single bad sample is dropped.
- A track is simplified to 3 m and draped on the 20 m terrain. On a steep slope the line can lie a few metres off the real path.
