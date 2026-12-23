"""scripts/deploy.sh never puts an older version over a newer one (docs/deploy.md, "The live version check")."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import pytest

REPO = Path(__file__).resolve().parents[2]


def git(repo, *args):
    env = {**os.environ, **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "t"), ("EMAIL", "t@example.org"))}}
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


@pytest.fixture
def site(tmp_path):
    """A small repository with the two scripts, one town, one page; a host folder; a main checkout folder."""
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    for f in ("deploy.sh", "live_guard.py", "htaccess.template"):
        shutil.copy(REPO / "scripts" / f, repo / "scripts" / f)
    (repo / "experiments/demo/site").mkdir(parents=True)
    (repo / "experiments/demo/site/index.html").write_text("page")
    (repo / ".gitignore").write_text("*.glb\nviewer/dist\n")
    (repo / "viewer").mkdir()
    (repo / "viewer/a.ts").write_text("1")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "one")
    shutil.copytree(REPO / "viewer/public/towns/fixture", tmp_path / "towns/demo")
    (tmp_path / "towns/index.json").write_text('[{"id":"demo","name":"Demo"}]')
    (tmp_path / "main").mkdir()
    return tmp_path


def commit(site, name):
    (site / "repo" / name).write_text(name)
    git(site / "repo", "add", name)
    git(site / "repo", "commit", "-q", "-m", name)
    return git(site / "repo", "rev-parse", "HEAD")


def release(site, commit=None, built="2026-01-02T00:00:00Z", text="x", **code):
    """Write the town: `text` changes its files."""
    import hashlib
    root = site / "towns/demo"
    m = json.loads((root / "manifest.json").read_text())
    data = json.dumps({"schema": 1, "buildings": {}, "t": text}).encode()
    (root / "buildings.json").write_bytes(data)
    m["files"]["buildings"].update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    m["built"] = built
    m.pop("code", None)
    if commit:
        m["code"] = {"commit": commit, **code}
    (root / "manifest.json").write_text(json.dumps(m))


def deploy(site, *flags):
    env = {**os.environ, "TOWN3D_DEPLOY_ENV": "/dev/null", "TOWN3D_DEPLOY_TARGET": f"{site}/host/", "TOWN3D_TOWNS_DIR": f"{site}/towns",
           "TOWN3D_MAIN_TOWNS_DIR": f"{site}/main", "TMPDIR": str(site)}
    return subprocess.run(["bash", str(site / "repo/scripts/deploy.sh"), "--go", *flags], env=env, capture_output=True, text=True)


def live(site):
    return json.loads((site / "host/towns/demo/buildings.json").read_text()).get("t")


TOWN = ("--towns-only", "--towns", "demo")


def test_a_release_from_a_later_commit_goes_up_and_reaches_the_main_checkout(site):
    release(site, git(site / "repo", "rev-parse", "HEAD"), text="old")
    assert deploy(site, *TOWN).returncode == 0 and live(site) == "old"
    release(site, commit(site, "two"), "2026-01-03T00:00:00Z", text="new")
    r = deploy(site, *TOWN)
    assert r.returncode == 0, r.stderr
    assert live(site) == "new" and json.loads((site / "main/demo/buildings.json").read_text())["t"] == "new"
    assert "demo" + " " * 15 + "same as live" in deploy(site, *TOWN).stdout


def test_an_equal_town_sends_only_a_newer_picture(site):
    release(site, commit(site, "b"))
    pic, live = site / "towns/demo/thumb.webp", site / "host/towns/demo/thumb.webp"
    pic.write_text("old")
    assert deploy(site, *TOWN).returncode == 0
    pic.write_text("new")
    os.utime(pic, (2e9, 2e9))
    assert deploy(site, *TOWN).returncode == 0
    assert live.read_text() == "new"
    pic.write_text("older")
    os.utime(pic, (1e9, 1e9))
    assert deploy(site, *TOWN).returncode == 0
    assert live.read_text() == "new"


def test_a_fresh_build_from_a_branch_without_the_live_commit_is_refused(site):
    """The case of 2026-12-23: a later `built` time does not help."""
    one = git(site / "repo", "rev-parse", "HEAD")
    release(site, commit(site, "castle"), text="castle")
    assert deploy(site, *TOWN).returncode == 0
    git(site / "repo", "switch", "-q", "-c", "other", one)
    release(site, commit(site, "blocks"), "2027-01-01T00:00:00Z", text="blocks")
    r = deploy(site, *TOWN)
    assert r.returncode != 0 and "REFUSED" in r.stdout and "branch main" in r.stdout and live(site) == "castle"
    assert deploy(site, *TOWN, "--replace-newer", "viewer").returncode != 0 and live(site) == "castle"
    assert deploy(site, *TOWN, "--replace-newer", "demo").returncode == 0 and live(site) == "blocks"


@pytest.mark.parametrize("mine", [dict(built="2026-01-01T00:00:00Z"), dict(built="2027-01-01T00:00:00Z", commit="HEAD", dirty=True),
                                  dict(built="2027-01-01T00:00:00Z", commit="f" * 40)])
def test_an_older_an_uncommitted_and_an_unknown_build_are_refused(site, mine):
    head = git(site / "repo", "rev-parse", "HEAD")
    release(site, None if "commit" not in mine else head, text="live")
    assert deploy(site, *TOWN).returncode == 0
    release(site, **{**mine, **({"commit": head} if mine.get("commit") == "HEAD" else {})}, text="mine")
    r = deploy(site, *TOWN)
    assert r.returncode != 0 and "REFUSED" in r.stdout and live(site) == "live"


def test_a_build_without_a_commit_does_not_replace_one_with_a_commit(site):
    release(site, git(site / "repo", "rev-parse", "HEAD"), text="live")
    assert deploy(site, *TOWN).returncode == 0
    release(site, None, "2027-01-01T00:00:00Z", text="mine")
    assert deploy(site, *TOWN).returncode != 0 and live(site) == "live"


def test_a_linked_town_folder_goes_up_as_files(site):
    shutil.move(site / "towns/demo", site / "disk")
    (site / "towns/demo").symlink_to(site / "disk")
    r = deploy(site, *TOWN)
    assert r.returncode == 0, r.stderr
    assert (site / "host/towns/demo/scene.glb").is_file() and not (site / "host/towns/demo").is_symlink()


def test_the_main_checkout_keeps_a_newer_copy_and_a_link(site):
    release(site, text="sent")
    shutil.copytree(site / "towns/demo", site / "main/demo")
    m = json.loads((site / "main/demo/manifest.json").read_text())
    (site / "main/demo/manifest.json").write_text(json.dumps({**m, "built": "2028-01-01T00:00:00Z"}))
    assert "is newer than the live version" in deploy(site, *TOWN).stdout
    assert json.loads((site / "main/demo/manifest.json").read_text())["built"].startswith("2028")
    shutil.move(site / "main/demo", site / "elsewhere")
    (site / "main/demo").symlink_to(site / "elsewhere")
    assert "is a link to another version" in deploy(site, *TOWN).stdout and (site / "main/demo").is_symlink()


def test_a_menu_that_loses_a_live_place_is_refused(site):
    assert deploy(site, *TOWN, "--index").returncode == 0
    (site / "host/towns/index.json").write_text('[{"id":"demo"},{"id":"arad"}]')
    r = deploy(site, *TOWN, "--index")
    assert r.returncode != 0 and "arad" in r.stdout


def viewer(site, commit):
    d = site / "repo/viewer/dist"
    (d / "assets").mkdir(parents=True, exist_ok=True)
    (d / "assets/a.js").write_text("OpenStreetMap")
    (d / "index.html").write_text(f'<p id="credit-line"><a href="https://github.com/x/y/commit/{commit[:7]}">v</a></p>')
    return deploy(site, "--viewer-only", "--no-build")


def test_the_viewer_needs_the_live_commit_and_a_clean_folder(site):
    one = git(site / "repo", "rev-parse", "HEAD")
    looks = commit(site, "looks")
    assert viewer(site, looks).returncode == 0
    r = viewer(site, one)
    assert r.returncode != 0 and "REFUSED" in r.stdout and looks[:7] in (site / "host/index.html").read_text()
    (site / "repo/viewer/a.ts").write_text("2")
    r = viewer(site, looks)
    assert r.returncode != 0 and "not committed" in r.stdout


def test_pages(site):
    repo, page = site / "repo", site / "repo/experiments/demo/site"
    one = git(repo, "rev-parse", "HEAD")
    (page / "m.glb").write_text("new")
    new = commit(site, "later")
    assert deploy(site, "--pages", "demo").returncode == 0
    assert json.loads((site / "host/demo/version.json").read_text())["commit"] == new and (site / "host/demo/m.glb").read_text() == "new"
    (page / "m.glb").write_text("old")                       # a built file that is older than the live one
    os.utime(page / "m.glb", (1, 1))
    r = deploy(site, "--pages", "demo")
    assert r.returncode != 0 and "demo/m.glb" in r.stdout
    (page / "m.glb").write_text("new")
    git(repo, "switch", "-q", "--detach", one)               # a checkout without the live commit
    assert deploy(site, "--pages", "demo").returncode != 0
    git(repo, "switch", "-q", "main")
    (page / "index.html").write_text("edited")
    r = deploy(site, "--pages", "demo")
    assert r.returncode != 0 and "not committed" in r.stdout and (site / "host/demo/index.html").read_text() == "page"


def test_the_settings_file_stops_an_old_script(site):
    settings = site / "settings.env"
    shutil.copy(REPO / "scripts/deploy.env.example", settings)
    settings.write_text(settings.read_text().replace("USER@HOST:PATH/OF/SITE/", f"{site}/host/"))
    env = {**os.environ, "TOWN3D_DEPLOY_ENV": str(settings), "TOWN3D_TOWNS_DIR": f"{site}/towns", "TMPDIR": str(site)}
    env.pop("TOWN3D_LIVE_CHECK", None)
    script = site / "repo/scripts/deploy.sh"
    (site / "repo/pipeline/pipeline").mkdir(parents=True)
    (site / "repo/pipeline/pipeline/build.py").write_text("")
    git(site / "repo", "add", "."), git(site / "repo", "commit", "-q", "-m", "marker")
    run = lambda: subprocess.run(["bash", str(script), "--go", *TOWN], env=env, capture_output=True, text=True)
    new = script.read_text()
    script.write_text(new.replace("TOWN3D_LIVE_CHECK=1\n", ""))
    r = run()
    assert r.returncode != 0 and "out of date" in r.stderr and not (site / "host").exists()
    script.write_text(new)
    r = run()
    assert r.returncode == 0 and live(site) is None, r.stderr


def test_the_settings_file_lets_other_projects_read_it(tmp_path):
    """CFR, GISint and Zeus take the host from the same file (it stopped the CFR uploads on 2026-12-23)."""
    other = tmp_path / "scripts/refresh.sh"
    other.parent.mkdir()
    other.write_text(f'set -euo pipefail\n. "{REPO}/scripts/deploy.env.example"\necho "$TOWN3D_DEPLOY_TARGET"\n')
    env = {k: v for k, v in os.environ.items() if k != "TOWN3D_LIVE_CHECK"}
    r = subprocess.run(["bash", str(other)], env=env, capture_output=True, text=True)
    assert r.returncode == 0 and "USER@HOST" in r.stdout, r.stderr


def test_a_contract_version_is_used_once():
    """Two sessions took the same number twice in December 2026."""
    heads = re.findall(r"^#+ v(2\.\d+)\b", (REPO / "docs/specs/scene-contract.md").read_text(encoding="utf-8"), re.M)
    assert heads and sorted(set(heads)) == sorted(heads)


def test_a_release_names_its_commit(tmp_path):
    from pipeline import export
    code = export._code("brasov")["code"]
    assert code["commit"] == git(REPO, "rev-parse", "HEAD") and set(code) <= {"commit", "dirty"}
