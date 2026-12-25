"""The owner's own GPX tracks as a private heat overlay (docs/specs/trails.md section 12, brief T06).

`python -m pipeline tracks <town.yaml> --gpx <folder>` reads GPX files, keeps the parts inside the scene square, and writes
`tracks.json` into a copy of the release. A normal build never reads tracks. The output holds no name, no time stamp and no
activity id: only the kind, the year and the draped line of each piece.

Local arrays in this module are (x east, north) in metres from the scene origin. `trails._flat` turns them into scene
coordinates (x east, y up, z south).
"""
import gzip
import hashlib
import io
import json
import logging
import math
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import shapely
from shapely import LineString, Point, box

from . import trails
from .tiles import halves

log = logging.getLogger("pipeline")

KINDS = ("ride", "hike", "run", "ski", "other")
JUMP_M = 100.0              # a step longer than this between two samples is a GPS jump
JUMP_LOOKAHEAD = 3          # a jump that returns within this many samples is a single bad sample: it is dropped
SIMPLIFY_M = 3.0
MIN_PIECE_M = 5.0           # a piece shorter than this inside the scene is dropped
TRIM_ENDS_M = 200.0
DENSIFY_M = trails.SAMPLE_M
MAX_BYTES = 200_000_000     # one GPX file, after decompression
CIRCLE_RES = 16             # segments of a quarter circle in the erase circle; the radius is widened so that the polygon holds the true circle
# `<type>` of Strava and watches: words first, then the numbers of old Strava exports (assumed from memory, not measured)
KIND_WORDS = (("ride", ("ride", "cycl", "bik", "mtb", "ebike")), ("ski", ("ski", "snowboard")), ("run", ("run", "jog")),
              ("hike", ("hik", "walk", "trek", "snowshoe", "mountaineer")))
KIND_CODES = {"1": "ride", "2": "ski", "3": "ski", "4": "hike", "9": "run", "10": "ski", "12": "ski", "13": "hike", "15": "hike"}


def kind_of(text):
    """The kind of an activity from the GPX `<type>`: ride, hike, run, ski, else other."""
    t = (text or "").strip().lower()
    if t in KIND_CODES:
        return KIND_CODES[t]
    for kind, words in KIND_WORDS:
        if any(w in t for w in words):
            return kind
    return "other"


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def read_bytes(path):
    """The bytes of a `.gpx` or `.gpx.gz` file. A file over `MAX_BYTES` after decompression is refused."""
    path = Path(path)
    f = gzip.open(path, "rb") if path.suffix == ".gz" else open(path, "rb")
    with f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path.name}: more than {MAX_BYTES} bytes after decompression")
    return data


def parse_gpx(data):
    """Read the tracks of one GPX file (standard library only). Return a list of activities, one for each `<trk>`:
    {"kind": str, "year": int or None, "segments": [array (n, 2) of lon, lat]}. A name, a description and a link are not read.
    Routes and waypoints are ignored."""
    acts, stack = [], []
    cur = seg = None
    pt = None
    for ev, el in ET.iterparse(io.BytesIO(data), events=("start", "end")):
        tag = _local(el.tag)
        if ev == "start":
            stack.append(tag)
            if tag == "trk":
                cur = {"kind": "other", "year": None, "segments": []}
            elif tag == "trkseg" and cur is not None:
                seg = []
            elif tag == "trkpt" and seg is not None:
                try:
                    pt = [float(el.get("lon")), float(el.get("lat"))]
                except (TypeError, ValueError):
                    pt = None
            continue
        stack.pop()
        parent = stack[-1] if stack else ""
        if tag == "type" and parent == "trk" and cur is not None:
            cur["kind"] = kind_of(el.text)
        elif tag == "time" and parent == "trkpt" and cur is not None and cur["year"] is None:
            m = re.match(r"\s*(\d{4})-", el.text or "")
            if m:
                cur["year"] = int(m.group(1))
        elif tag == "trkpt":
            if pt is not None and seg is not None and abs(pt[1]) <= 90 and abs(pt[0]) <= 180:
                seg.append(pt)
            pt = None
        elif tag == "trkseg" and cur is not None and seg is not None:
            if len(seg) >= 2:
                cur["segments"].append(np.array(seg, float))
            seg = None
        elif tag == "trk" and cur is not None:
            if cur["segments"]:
                acts.append(cur)
            cur = None
        if tag in ("trkpt", "trkseg", "trk", "wpt", "rtept", "rte", "metadata"):
            el.clear()
    return acts


def drop_jumps(seg):
    """Split a sample series at GPS jumps. A jump longer than `JUMP_M` that returns to the old position within `JUMP_LOOKAHEAD`
    samples is a bad sample: it is dropped and the line goes on. Else the line is cut there. Return the pieces with 2 or more points."""
    pieces, cur = [], [seg[0]]
    i, n = 1, len(seg)
    while i < n:
        p = seg[i]
        if math.hypot(*(p - cur[-1])) <= JUMP_M:
            cur.append(p)
            i += 1
            continue
        back = next((k for k in range(i + 1, min(i + 1 + JUMP_LOOKAHEAD, n)) if math.hypot(*(seg[k] - cur[-1])) <= JUMP_M), None)
        if back is not None:
            i = back
            continue
        pieces.append(np.array(cur))
        cur, i = [p], i + 1
    pieces.append(np.array(cur))
    return [p for p in pieces if len(p) >= 2]


def _circle(p, r):
    """A polygon that holds the whole circle of radius `r` (the 64-gon is widened by its sagitta), plus 0.1 m for the rounding of the output."""
    return Point(float(p[0]), float(p[1])).buffer(r / math.cos(math.pi / (4 * CIRCLE_RES)) + 0.1, quad_segs=CIRCLE_RES)


def process_activity(segments, half, terrain, trim_m=TRIM_ENDS_M):
    """One activity: `segments` are arrays (n, 2) of local (x, north) in metres. Return a list of pieces, each an (m, 3) array
    of local (x, north, height) draped on the terrain. Steps: drop jumps, simplify to 3 m, erase the circles of `trim_m` around the
    first and the last sample of the activity (every point of the output lies at least `trim_m` from both), clip to the square,
    densify, drape."""
    pieces = [p for s in segments for p in drop_jumps(s)]
    if not pieces:
        return []
    first, last = pieces[0][0], pieces[-1][-1]
    lines = [LineString(p).simplify(SIMPLIFY_M) for p in pieces]
    geom = shapely.union_all(lines) if len(lines) > 1 else lines[0]
    if trim_m > 0:
        geom = geom.difference(_circle(first, trim_m).union(_circle(last, trim_m)))
    hx, hy = halves(half)
    geom = geom.intersection(box(-hx, -hy, hx, hy))
    out = []
    for g in shapely.get_parts(geom):
        if g.geom_type != "LineString" or g.length < MIN_PIECE_M:
            continue
        d = trails._densify(np.array(g.coords), DENSIFY_M)
        out.append(np.column_stack([d, terrain.height(d[:, 0], d[:, 1])]))
    return out


def build_tracks(activities, fwd, e0, n0, half, terrain, trim_m=TRIM_ENDS_M):
    """The `tracks.json` content for the parsed `activities` of all files. Order does not depend on file order or names."""
    tracks, used = [], 0
    for a in activities:
        segs = []
        for s in a["segments"]:
            e, n = fwd.transform(s[:, 0], s[:, 1])
            segs.append(np.column_stack([np.asarray(e) - e0, np.asarray(n) - n0]))
        pieces = process_activity(segs, half, terrain, trim_m)
        used += bool(pieces)
        tracks += [{"kind": a["kind"], "year": a["year"], "xyz": trails._flat(p)} for p in pieces]
    tracks.sort(key=lambda t: (KINDS.index(t["kind"]), t["year"] or 0, t["xyz"]))
    return {"schema": 1, "private": True, "source": "owner GPX", "activities": used, "tracks": tracks}


def read_folder(folder):
    """All activities of the `.gpx` and `.gpx.gz` files in `folder` and its sub-folders. A file that does not parse is logged by name and skipped."""
    files = sorted(p for p in Path(folder).rglob("*") if p.is_file() and (p.suffix == ".gpx" or p.name.endswith(".gpx.gz")))
    acts, bad = [], 0
    for p in files:
        try:
            acts += parse_gpx(read_bytes(p))
        except (ET.ParseError, ValueError, OSError, EOFError) as e:
            bad += 1
            log.warning("tracks: %s skipped (%s)", p.name, e)
    log.info("tracks: %d files, %d unreadable, %d activities", len(files), bad, len(acts))
    return acts


def _ref(path):
    b = path.read_bytes()
    return {"path": path.name, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "gzip_bytes": len(gzip.compress(b, 6)), "private": True}


def write_release(release, out, content):
    """Copy the release folder `release` to `out`, write `tracks.json` there and list it in the manifest (`files.tracks`, `private: true`).
    `out` must be another folder: the public release never gets tracks."""
    release, out = Path(release).resolve(), Path(out).resolve()
    if release == out:
        raise ValueError("--out is the public release folder; use another folder for the release with tracks")
    shutil.copytree(release, out, dirs_exist_ok=True)
    (out / "tracks.json").write_text(json.dumps(content, separators=(",", ":")), encoding="utf-8")
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    manifest["id"] = out.name
    manifest["private"] = True
    manifest["files"]["tracks"] = _ref(out / "tracks.json")
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def load_terrain_of(town_yaml, manifest):
    """The terrain of a release as the build made it: the pinned GEDTM30 or GLO-30 window, the same grid, the same origin height.
    The T1 test is skipped: the build has passed it."""
    import yaml
    from . import fetch
    from .features import to_local_transformer
    from pyproj import Transformer
    from .terrain import Terrain, load_terrain

    cfg = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))
    if (cfg.get("terrain") or {}).get("flatten"):      # the flattened ground needs the outlines of the build (terrain.md section 13)
        raise NotImplementedError("tracks, mtb, photos and friends cannot read the ground of a town with terrain.flatten: true yet")
    crs = cfg.get("crs", "EPSG:3844")
    sx, sy = halves(cfg["size_m"])
    hx, hy = sx / 2, sy / 2
    half = hx if hx == hy else (hx, hy)       # a rectangle (contract v2.38) keeps both half sides
    cell_m = float((cfg.get("terrain") or {}).get("cell_m", 10))
    fwd, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"], crs)
    back = Transformer.from_crs(crs, 4326, always_xy=True)
    src = (cfg.get("terrain") or {}).get("source", "gedtm30")

    def window(m):
        cs = [back.transform(e0 + ux * (hx + m), n0 + uy * (hy + m)) for ux in (-1, 1) for uy in (-1, 1)]
        return (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs))

    dem, _ = fetch.ensure_dem_tiles(window(150))
    if src == "gedtm30":
        gedtm_path, _ = fetch.ensure_gedtm30((cfg.get("terrain") or {}).get("window", cfg["id"]), window(150))
    else:
        pinned = fetch.SOURCES / f"gedtm30_{(cfg.get('terrain') or {}).get('window', cfg['id'])}_window.tif"
        gedtm_path = pinned if pinned.exists() else None
    elev = load_terrain(src, gedtm_path, dem, e0, n0, half, cell_m, crs, check_t1=False)
    elevation0 = float(Terrain(half, cell_m, elev, 0.0).height(0.0, 0.0))
    return fwd, e0, n0, half, Terrain(half, cell_m, elev, elevation0)


def run(town_yaml, gpx_folder, release=None, out=None, trim_m=TRIM_ENDS_M, repo=None):
    """The `tracks` command. `release`: the public release (default viewer/public/towns/<id>). `out`: the release with tracks
    (default viewer/public/towns/<id>-tracks; git ignores it). Return the manifest of `out`."""
    import yaml
    cfg = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))
    towns = Path(repo) / "viewer/public/towns" if repo else Path(town_yaml).resolve().parents[2] / "viewer/public/towns"
    release = Path(release) if release else towns / cfg["id"]
    out = Path(out) if out else towns / f"{cfg['id']}-tracks"
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    fwd, e0, n0, half, terrain = load_terrain_of(town_yaml, manifest)
    content = build_tracks(read_folder(gpx_folder), fwd, e0, n0, half, terrain, trim_m)
    m = write_release(release, out, content)
    t = m["files"]["tracks"]
    log.info("tracks: %d activities inside the scene, %d pieces, %d points; tracks.json %d bytes (gzip %d) in %s",
             content["activities"], len(content["tracks"]), sum(len(x["xyz"]) // 3 for x in content["tracks"]), t["bytes"], t["gzip_bytes"], out)
    return m
