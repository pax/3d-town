#!/usr/bin/env python3
"""Refuse an upload that would put an older version over a newer one (used by scripts/deploy.sh; rules in docs/deploy.md).

The live site carries the commit of each part: `code.commit` in a town manifest, the commit link in index.html, version.json of a page folder.
An upload may replace a part only when its own commit contains the live commit. A town without a commit is compared by its `built` time.
Prints one line for each part. Exit 1: refused. With --skip-file: writes the towns that have the same files as the live site."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HEX = re.compile(r"/commit/([0-9a-f]{7,40})")


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def contains(root, live, mine):
    """None when `mine` contains `live`, else the reason."""
    if git(root, "cat-file", "-e", f"{live}^{{commit}}").returncode:
        return f"the live version comes from commit {live[:9]}, which this repository does not have (git fetch, then merge)"
    if git(root, "cat-file", "-e", f"{mine}^{{commit}}").returncode:
        return f"this version comes from commit {mine[:9]}, which this repository does not have"
    if git(root, "merge-base", "--is-ancestor", live, mine).returncode:
        where = git(root, "branch", "--contains", live, "--format=%(refname:short)").stdout.split("\n")[0]
        return f"the live version comes from commit {live[:9]}{f' (branch {where})' if where else ''}, which this version ({mine[:9]}) does not contain: merge it, then build again"
    return None


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def signature(m):
    return json.dumps([m.get("files"), (m.get("tiles") or {}).get("list")], sort_keys=True)


def town(root, live, mine):
    """(reason or None, same files)"""
    if live is None:
        return None, False
    if signature(live) == signature(mine) and {**live, "built": 0, "code": 0} == {**mine, "built": 0, "code": 0}:
        return None, True
    a, b = live.get("code"), mine.get("code")
    if b and b.get("dirty"):
        return "it was built from files that are not committed: commit, then build again", False
    if a and not b:
        return f"the live version has a commit ({a['commit'][:9]}) and this one has none: it is an older build", False
    if a and b:
        why = contains(root, a["commit"], b["commit"])
        if why:
            return why, False
    if mine["built"] < live["built"]:
        return f"the live version was built later ({live['built']}) than this one ({mine['built']})", False
    return None, False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--live", type=Path, required=True, help="a copy of the live manifests, index.html, towns/index.json and version.json files")
    p.add_argument("--towns-dir", type=Path)
    p.add_argument("--towns", nargs="*", default=[])
    p.add_argument("--viewer", type=Path, help="the built index.html")
    p.add_argument("--menu", type=Path, help="the towns/index.json that goes up")
    p.add_argument("--pages", nargs="*", default=[], help="<name on the host>=<folder>")
    p.add_argument("--stale-files", type=Path, help="built page files that differ from the live ones and are older")
    p.add_argument("--allow", default="", help="parts that may go back, comma separated")
    p.add_argument("--skip-file", type=Path)
    a = p.parse_args()
    allow, bad, same = set(filter(None, a.allow.split(","))), 0, []

    def report(part, why, ok="ok"):
        nonlocal bad
        if why and part in allow:
            print(f"{part:18} REPLACED ON REQUEST: {why}")
        elif why:
            bad += 1
            print(f"{part:18} REFUSED: {why}")
        else:
            print(f"{part:18} {ok}")

    for t in a.towns:
        why, equal = town(a.root, load(a.live / "towns" / t / "manifest.json"), load(a.towns_dir / t / "manifest.json"))
        if equal:
            same.append(t)
        report(t, why, "same as live" if equal else "ok")
    head = git(a.root, "rev-parse", "HEAD").stdout.strip()
    if a.viewer:
        mine, page = HEX.search(a.viewer.read_text(encoding="utf-8")), a.live / "index.html"
        live = HEX.search(page.read_text(encoding="utf-8")) if page.is_file() else None
        why = None
        if not mine:
            why = "the built page has no commit"
        elif git(a.root, "status", "--porcelain", "--", "viewer", ":!viewer/public").stdout.strip():
            why = "viewer/ has changes that are not committed"
        elif live:
            why = contains(a.root, live[1], mine[1])
        report("viewer", why)
    if a.menu:
        mine = {t["id"] for t in load(a.menu)}
        lost = [t["id"] for t in load(a.live / "towns/index.json") or [] if t["id"] not in mine]
        report("menu", f"these places are in the live menu and not in this one: {', '.join(lost)}" if lost else None)
    stale = a.stale_files.read_text().splitlines() if a.stale_files else []
    for name, folder in (x.split("=", 1) for x in a.pages):
        live, old = load(a.live / name / "version.json"), [f for f in stale if f.startswith(name + "/")]
        why = None
        if git(a.root, "status", "--porcelain", "--", folder).stdout.strip():
            why = f"{folder} has changes that are not committed"
        elif live:
            why = contains(a.root, live["commit"], head)
        if not why and old:
            why = f"the live copy of these built files is newer: {', '.join(old)}"
        report(name, why)
    if a.skip_file:
        a.skip_file.write_text("\n".join(same) + "\n")
    if bad:
        print("Nothing was sent. To go back on purpose, name the parts: --replace-newer <part,part> (only on the owner's yes).", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
