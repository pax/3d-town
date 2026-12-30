# Brief 161: install 3d-town on the eptm VPS (`xptm`)

> **Replaced on 2026-12-30, do not carry it out.** The site runs, without Node on the VPS: the Mac builds and the VPS serves ready files. See `docs/deploy.md`, "The site on the eptm VPS".

Owner request, 2026-12-30. For a session that runs on `xptm` as the user `eptm`. The owner's yes for the install must come in that session.

**Goal.** 3d-town answers on port 8093 for the LAN and the VPN, without a login, as GISint does on port 8092. For now it shows the same layers as the public site. Later it gets more: some layers common to both sites, some only here.

**There already:** the clone `~/devbox/3d-town` (pull `main`, at least `b6748ad`); the data in `~/3d-town-data/`, copied from the Mac: `towns/<id>/` (51 built towns, 2.7 GB) and `experiments/<name>/site/` (monument files that git ignores). The file `~/3d-town-data/COPY-DONE` appears when the copy is complete and checked. Do not start the build before that.

**Read first:** `docs/deploy.md` (the headers, and the section "A second site"), `scripts/htaccess.template`, contract v2.72 in `docs/specs/scene-contract.md`, and `~/.config/systemd/user/gisint.service` as the pattern.

**Do:**
1. Install Node and pnpm in the home folder, without sudo. Run `pnpm install --frozen-lockfile` in `viewer/`.
2. Link the towns into `viewer/public/towns/`. Keep the `index.json` of git. Copy the monument files to the same relative paths in the clone.
3. Build with `TOWN3D_DEPLOY_URL` set to the address of this site. The build copies all towns into `dist/` (2.7 GB): serve the towns from `~/3d-town-data/` and remove that copy. Put the monument pages beside the viewer, with the layout that `scripts/deploy.sh --pages` gives.
4. Make one folder outside the clone, `~/3d-town-data/site/`, with `site.json` = `{"schema": 1, "id": "eptm"}` and an empty `extra/`. The server gives these before the files of the build, so that a rebuild never brings back the public `site.json`.
5. Write the server config and a systemd user unit with the name `3d-town.service` (the dashboard card uses this name and port 8093), and keep both in git on a branch. Needed: `model/gltf-binary` for `.glb`; gzip for `.glb`, `.json`, `.js`, `.css`; `no-cache` for HTML, `index.json`, `manifest.json`, `site.json` and `extra/`; answers 304; no folder listing.
6. The firewall can block the new port: the notes of `dash` say that a direct LAN port needs a `ufw` rule by the owner. Test from another machine. If it is blocked, give the owner the exact command, with the same scope as the rule of port 8092. It needs sudo: do not try to get around it.
7. Write one script for an update: pull, build, switch to the new build only when it passed.

**Limits:** `brasov-mtb` is left out because its build holds private tracks. Do not fetch it; check that the menu shows no dead card. Do not use the public deploy target. Do not push to `main`. Do not stop or change the other services (ports 8080, 8090, 8091, 8092).

**Checks:** a town, a monument page and the menu load; types, gzip, `no-cache` and 304 with `curl`; the service starts again after a restart; free disk before and after.

**Report:** the branch, the address, what is not checked.
