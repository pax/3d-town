"""Brief 143, contract v2.63: `streets.json`, the named streets of a scene, for the names on the map and the search."""
import gzip
import hashlib
import json
import logging
from pathlib import Path

import shapely
from shapely import LineString, box
from shapely.ops import linemerge

from .features import is_named_street, read_osm, to_local_transformer

log = logging.getLogger("pipeline.streets")

CLASS_1 = {"motorway", "trunk", "primary", "secondary", "motorway_link", "trunk_link", "primary_link", "secondary_link"}
CLASS_2 = {"tertiary", "tertiary_link", "pedestrian"}
SIMPLIFY_M = 1.0
APART_M = 300.0       # parts of one name that are farther apart than this are two streets (two villages of an area scene)
MIN_PIECE_M = 5.0     # a shorter piece is a stub of the clip or of a crossing


def street_class(highway):
    return 1 if highway in CLASS_1 else 2 if highway in CLASS_2 else 3


def _clusters(lines):
    """Groups (lists of indexes) of `lines` whose gaps are at most APART_M (single linkage)."""
    group = list(range(len(lines)))

    def root(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i
    tree = shapely.STRtree(lines)
    for i, j in zip(*tree.query(lines, predicate="dwithin", distance=APART_M)):
        a, b = root(int(i)), root(int(j))
        if a != b:
            group[max(a, b)] = min(a, b)
    out = {}
    for i in range(len(lines)):
        out.setdefault(root(i), []).append(i)
    return list(out.values())


def _flat(line):
    """[x, z, x, z, ...] in whole metres (z = -y), without repeated points; one fixed direction."""
    pts = []
    for x, y in line.coords:
        p = (int(round(x)), int(round(-y)))
        if not pts or p != pts[-1]:
            pts.append(p)
    if len(pts) > 1 and pts[-1] < pts[0]:
        pts.reverse()
    return [v for p in pts for v in p]


def build_streets(raw, half):
    """`raw`: the parsed OSM (features.read_osm). `half`: half side of the scene with its buffer, or (half x, half y).
    Return {"schema": 1, "streets": [...]}. Deterministic: the ways go in by id."""
    hx, hy = half if isinstance(half, tuple) else (half, half)
    clip = box(-hx, -hy, hx, hy)
    named = {}
    for wid in sorted(raw["ways"]):
        refs, tg = raw["ways"][wid]
        if not is_named_street(tg):
            continue
        ln = raw["line"](refs)
        if ln is not None:
            named.setdefault(tg["name"], []).append((ln, street_class(tg["highway"])))
    out = []
    for name in sorted(named):
        parts, classes = [], []
        for ln, cls in named[name]:
            for part in shapely.get_parts(ln.intersection(clip)):
                if part.geom_type == "LineString" and part.length > 0:
                    parts.append(part)
                    classes.append(cls)
        if not parts:
            continue
        for group in _clusters(parts):
            merged = linemerge([parts[i] for i in group]) if len(group) > 1 else parts[group[0]]
            flat = [_flat(ln.simplify(SIMPLIFY_M)) for ln in shapely.get_parts(merged) if ln.length >= MIN_PIECE_M]
            lines = sorted(f for f in flat if len(f) >= 4)
            if not lines:
                continue
            length = {}       # the class with the most length in this part of the name
            for i in group:
                length[classes[i]] = length.get(classes[i], 0.0) + parts[i].length
            out.append({"name": name, "class": min(length, key=lambda c: (-length[c], c)), "lines": lines})
    out.sort(key=lambda s: (s["name"], s["lines"][0]))
    return {"schema": 1, "streets": out}


def write_streets(out, doc):
    """Write `streets.json` into the folder `out`. Return the manifest entry {path, sha256, bytes, gzip_bytes}."""
    data = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    (Path(out) / "streets.json").write_bytes(data)
    return {"path": "streets.json", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "gzip_bytes": len(gzip.compress(data, 6))}


def run(town_yaml, out, repo):
    """The `streets` command: write streets.json and its manifest entry into an existing release (default viewer/public/towns/<id>).
    The OSM extract must be the one that built the release. No other file changes."""
    import yaml
    from pyproj import Transformer
    from . import fetch
    from .build import osm_bbox
    from .tiles import halves

    cfg = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))
    out = Path(out) if out else Path(repo) / "viewer/public/towns" / cfg["id"]
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    saved = fetch.LOCK
    if cfg.get("sources_lock"):
        fetch.LOCK = fetch.LOCK.with_name(cfg["sources_lock"])
    try:
        pbf, src = fetch.ensure((cfg.get("osm") or {}).get("url", fetch.OSM_URL), fetch.LICENCES["osm"])
    finally:
        fetch.LOCK = saved
    built_from = next((s["release"] for s in manifest["sources"] if s["name"] == "OpenStreetMap"), "")
    if src["sha256"][:12] not in built_from:
        raise RuntimeError(f"{out}: the release was built from another OSM extract ({built_from}); the pinned file has sha256 {src['sha256'][:12]}")
    crs = cfg.get("crs", "EPSG:3844")
    lon0, lat0 = cfg["centre"]["lon"], cfg["centre"]["lat"]
    fwd, e0, n0 = to_local_transformer(lon0, lat0, crs)
    sx, sy = halves(cfg["size_m"])
    half = (sx / 2 + cfg["buffer_m"], sy / 2 + cfg["buffer_m"])
    bbox, tag = osm_bbox(Transformer.from_crs(crs, 4326, always_xy=True), e0, n0, half)
    crop = fetch.crop_osm(pbf, bbox, fetch.WORK / cfg["id"] / f"crop-{src['sha256'][:8]}-{tag}.osm")
    doc = build_streets(read_osm(crop, lon0, lat0, crs), half)
    if not doc["streets"]:
        log.info("streets: no named street, nothing written")
        return manifest
    manifest["files"]["streets"] = t = write_streets(out, doc)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("streets: %d streets, streets.json %d bytes (gzip %d) in %s", len(doc["streets"]), t["bytes"], t["gzip_bytes"], out)
    return manifest
