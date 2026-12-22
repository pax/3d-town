"""Personal MTB trails as bike routes in a private copy of a release (docs/specs/trails.md section 14).

`python -m pipeline mtb <town.yaml> --trails <trails.geojson>` reads the file of `scripts/mtb_trails.py`, keeps the parts inside the
scene square, drapes them on the terrain of the release, and adds them to `routes.json` of the copy as lines and routes of kind `bike`.
The lines are derived from Trailforks: the copy has `private: true`, and `scripts/deploy.sh` refuses it. A normal build never reads them.
"""
import gzip
import hashlib
import json
import logging
import re
import shutil
from pathlib import Path

import numpy as np
from shapely import box

from . import trails
from .tiles import halves
from .tracks import load_terrain_of

log = logging.getLogger("pipeline")

# Trailforks grade number -> grade word of the viewer. Read from the symbols of the site (green, blue, red, black); 1 and 7 are access roads and links.
GRADES = {3: "easy", 4: "intermediate", 9: "advanced", 10: "expert", 1: "access", 7: "access"}


def add_trails(routes, features, to_local, half, terrain, elevation0):
    """Add the trails to the content of `routes.json` (changed in place). Return the number of trails that touch the scene."""
    hx, hy = halves(half)
    scene, used = box(-hx, -hy, hx, hy), 0
    nid = max((int(k) for k in routes["lines"]), default=-1) + 1
    for n, f in enumerate(features):
        p = f["properties"]
        ll = np.array(f["geometry"]["coordinates"], float)
        pieces = trails._pieces(np.column_stack(to_local(ll[:, 0], ll[:, 1])), scene)
        if not pieces:
            continue
        used += 1
        key = f"trailforks/{p['tf_id']}" if p.get("tf_id") else f"trailforks/x{n}"
        ids, profs = [], []
        for c in pieces:
            pts, dist = trails._profile(c, terrain)
            routes["lines"][str(nid)] = {"kind": "bike", "osm": "", "xyz": trails._flat(pts[trails.simplify3(pts, trails.SIMPLIFY_M)]),
                                         "len_m": round(float(dist[-1]), 1), "routes": [key]}
            ids.append(nid)
            profs.append((dist, pts[:, 2]))
            nid += 1
        h = np.concatenate([z for _d, z in profs]) + elevation0
        rec = {"kind": "bike", "name": p["name"], "source": "Trailforks", "difficulty": GRADES.get(p.get("difficulty")),
               "len_m": int(round(sum(float(d[-1]) for d, _z in profs))), "min_m": int(round(float(h.min()))), "max_m": int(round(float(h.max())))}
        if re.fullmatch(r"#[0-9a-f]{6}", p.get("color") or ""):
            rec["colour"] = p["color"]
        url = p.get("url") or (f"https://www.trailforks.com/goto/trail/{int(p['tf_id'])}" if p.get("tf_id") else None)
        if url:      # the id page of the site (owner's saved trail list, 2026-12-21); a saved slug address wins
            rec["url"] = url
        if len(ids) == 1:       # one piece in the drawing direction of the source: it is its own chain
            up, down = trails.climb_descent(profs)
            rec.update(chain=[[ids[0], 0]], climb_m=int(round(up)), descent_m=int(round(down)))
        rec["lines"] = ids
        routes["routes"][key] = rec
    return used


def run(town_yaml, trails_file, release, out):
    """The `mtb` command: copy `release` to `out` and add the trails there. `out` must be another folder."""
    release, out = Path(release).resolve(), Path(out).resolve()
    if release == out:
        raise ValueError("--out is the public release folder; use another folder for the private copy")
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    fwd, e0, n0, half, terrain = load_terrain_of(town_yaml, manifest)

    def to_local(lon, lat):
        e, n = fwd.transform(lon, lat)
        return np.asarray(e) - e0, np.asarray(n) - n0
    features = json.loads(Path(trails_file).read_text(encoding="utf-8"))["features"]
    routes = json.loads((release / "routes.json").read_text(encoding="utf-8"))
    used = add_trails(routes, features, to_local, half, terrain, terrain.origin_elevation)
    shutil.copytree(release, out, dirs_exist_ok=True)
    b = json.dumps(routes, ensure_ascii=False, separators=(",", ":")).encode()
    (out / "routes.json").write_bytes(b)
    manifest.update(id=out.name, private=True)
    manifest["sources"].append({"name": "Trailforks (MTB trails)", "release": "saved by the owner", "licence": "no open licence; private preview only",
                                "credit": "Trasee MTB: Trailforks", "url": "https://www.trailforks.com/"})
    manifest["files"]["routes"] = {"path": "routes.json", "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "gzip_bytes": len(gzip.compress(b, 6))}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("mtb: %d of %d trails touch the scene; routes.json %d bytes in %s", used, len(features), len(b), out)
    return manifest
