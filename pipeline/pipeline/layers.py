"""Brief 81, contract v2.23: information layers from GISint (`layers-pin`, `layers.json`).
A build reads only the pinned copies in `sources/layers/`; it never reads GISint."""
import gzip
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import unicodedata
import shutil

import numpy as np
import shapely
from pyproj import Transformer
from shapely import Point, STRtree
from shapely import box as sbox
from shapely.ops import unary_union

from . import fetch
from .tiles import halves

log = logging.getLogger("pipeline")

GISINT_DEFAULT = Path.home() / "xdev/g2/GISint/data/out"
COVER_OK = 0.995          # a file set that covers this share of the town box counts as "covers the town box"
COUNTY = re.compile(r"^[a-z]{1,2}$")
FILE_RE = re.compile(r"^(?P<layer>[a-z0-9-]+)\.(?P<extent>[a-z0-9-]+)\.(?P<date>\d{8}[a-z]?)\.geojson$")


def layers_dir():
    return fetch.SOURCES / "layers"


def town_box(cfg):
    """(lon_min, lat_min, lon_max, lat_max) of the scene square (with the buffer ring) of a town."""
    lon0, lat0, crs = cfg["centre"]["lon"], cfg["centre"]["lat"], cfg.get("crs", "EPSG:3844")
    fwd = Transformer.from_crs(4326, crs, always_xy=True)
    back = Transformer.from_crs(crs, 4326, always_xy=True)
    e0, n0 = fwd.transform(lon0, lat0)
    hx, hy = (h / 2 + cfg.get("buffer_m", 0) for h in halves(cfg["size_m"]))
    cs = [back.transform(e0 + sx * hx, n0 + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
    return (min(c[0] for c in cs), min(c[1] for c in cs), max(c[0] for c in cs), max(c[1] for c in cs))


def _covered(cands, box):
    area = sbox(*box)
    got = unary_union([sbox(*c["bbox"]) for c in cands]).intersection(area).area
    return got / area.area


def pick(cands, town_id, box):
    """Choose the files of one layer (contract v2.23). `cands`: [{"extent", "bbox", ...}], the newest file of each extent.
    Order: the town id, the county files that touch the box, `ro`, a named sample box. Return (files, coverage 0..1)."""
    groups = []
    groups.append([c for c in cands if c["extent"] == town_id])
    groups.append([c for c in cands if COUNTY.match(c["extent"]) and _covered([c], box) > 0])
    groups.append([c for c in cands if c["extent"] == "ro"])
    for c in sorted(cands, key=lambda c: c["extent"]):
        if c["extent"] != town_id and c["extent"] != "ro" and not COUNTY.match(c["extent"]):
            groups.append([c])
    groups = [g for g in groups if g]
    if not groups:
        return [], 0.0
    scored = [(g, _covered(g, box)) for g in groups]
    for g, cov in scored:
        if cov >= COVER_OK:
            return g, cov
    best = max(scored, key=lambda s: s[1])
    return best if best[1] > 0 else ([], 0.0)      # a file set with no cover of the box is no file set


def _gisint_candidates(root, layer_id):
    index = json.loads((root / "index.json").read_text(encoding="utf-8"))
    out = []
    for e in index["layers"]:
        if e["id"] != layer_id:
            continue
        meta = json.loads((root / e["meta"]).read_text(encoding="utf-8"))
        out.append({"extent": e["extent"], "bbox": meta["bbox"], "file": root / e["file"], "meta": root / e["meta"], "sha256": e["sha256"]})
    return out


def pin_layers(cfg, root=None):
    """`layers-pin`: copy the chosen GISint files of the town into `sources/layers/` and pin each by sha256. Return a list of
    {layer, files, coverage} for the log."""
    root = Path(root or os.environ.get("GISINT_OUT") or GISINT_DEFAULT)
    box = town_box(cfg)
    registry = fetch.SOURCES / "SOURCES.json"
    layers_dir().mkdir(parents=True, exist_ok=True)
    report = []
    for lid in cfg.get("layers") or []:
        cands = _gisint_candidates(root, lid)
        files, cov = pick(cands, cfg["id"], box)
        if not cands:
            raise RuntimeError(f"layer {lid}: no file in {root}/index.json")
        if not files:
            log.warning("layer %s: no file covers the town box; not pinned", lid)
            report.append({"layer": lid, "files": [], "coverage": 0.0})
            continue
        if cov < COVER_OK:
            log.warning("layer %s: the files %s cover only %.0f %% of the town box", lid, [f["extent"] for f in files], cov * 100)
        for f in files:
            for src in (f["file"], f["meta"]):
                dst = layers_dir() / src.name
                digest = fetch.sha256(src)
                if dst.exists() and fetch.sha256(dst) != digest:
                    raise RuntimeError(f"{dst} differs from {src}: GISint never changes a file")
                if not dst.exists():
                    part = dst.with_name(f".{dst.name}.{os.getpid()}.part")
                    shutil.copyfile(src, part)
                    os.replace(part, dst)
                entry = {"url": f"gisint:{src.relative_to(root)}", "date": json.loads(f["meta"].read_text(encoding="utf-8"))["retrieved"],
                         "sha256": digest, "bytes": dst.stat().st_size, "licence": "see the meta file"}
                fetch.pin(registry, f"layers/{dst.name}", entry)
        report.append({"layer": lid, "files": [f["file"].name for f in files], "coverage": round(cov, 4)})
        log.info("layer %s: %s, covers %.1f %% of the town box", lid, [f["file"].name for f in files], cov * 100)
    return report


def _pinned(name):
    """The path of a pinned copy; the file must match SOURCES.json. Pin it again so that the repository lock copy holds it."""
    path = layers_dir() / name
    registry = fetch.SOURCES / "SOURCES.json"
    with fetch.registry_lock(registry):
        entry = fetch._read(registry).get(f"layers/{name}")
    if entry is None or not path.exists():
        raise RuntimeError(f"{name} is not pinned: run `python -m pipeline layers-pin <town.yaml>` first")
    if entry["sha256"] != fetch.sha256(path):
        raise RuntimeError(f"{name} does not match SOURCES.json")
    fetch.pin(registry, f"layers/{name}", entry)
    return path, entry


def _pinned_candidates(layer_id):
    best = {}
    for p in sorted(layers_dir().glob(f"{layer_id}.*.geojson")) if layers_dir().exists() else []:
        m = FILE_RE.match(p.name)
        if not m or m["layer"] != layer_id:
            continue
        if m["extent"] not in best or m["date"] > best[m["extent"]]["date"]:
            meta = layers_dir() / p.name.replace(".geojson", ".meta.json")
            best[m["extent"]] = {"extent": m["extent"], "date": m["date"], "file": p, "meta": meta,
                                 "bbox": json.loads(meta.read_text(encoding="utf-8"))["bbox"]}
    return list(best.values())


def _parts(geom):
    """The scene point of a source geometry: a Point as is, a Polygon by a point inside it."""
    t = geom.get("type")
    if t == "Point":
        return geom["coordinates"][:2]
    if t == "Polygon":
        from shapely.geometry import shape
        p = shape(geom).representative_point()
        return [p.x, p.y]
    return None


def _lmi_codes(tags):
    for k, v in tags.items():
        if k.lower() == "ref:ro:lmi":
            return [c.strip() for c in str(v).split(";") if c.strip()]
    return []


def _other_code(b, lmi, outline_tags):
    """True when the building has LMI codes and `lmi` is not one of them (contract v2.25)."""
    own = b.tags or outline_tags.get(b.osm) or {}
    codes = _lmi_codes(own) or _lmi_codes(outline_tags.get(b.parent) or {})
    return bool(codes) and (not lmi or lmi not in codes)


NAME_STOP = {"casa", "casei", "casele", "muzeul", "muzeu", "biserica", "bisericii", "palatul", "ansamblul", "cladirea", "cladire",
             "strada", "piata", "scoala", "liceul", "colectia", "monument", "monumentul", "statuia", "fosta", "fostul", "sediul", "hotel",
             "hotelul", "imobil", "locuinta"}


def _words(text):
    """The distinctive words of `text`: lower case, without diacritics, at least 4 letters, not in NAME_STOP."""
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return {w for w in re.findall(r"[a-z]+", t) if len(w) >= 4 and w not in NAME_STOP}


def _other_name(b, title):
    """True when the building has a name that shares no distinctive word with the feature title (contract v2.25, rule 3; the same
    rule GISint uses to move an LMI node to a building). Brașov: the node of `BV-II-m-A-1142` (parish house) lies in the Black Church."""
    name = b.name or b.parent_name
    return bool(name) and not (_words(name) & _words(title))


_FREE_DIST = []
WITHIN_NEAR_M = 5.0      # assumed (half a narrow street): a point this close to an outline joins it by `within`
WITHIN_MAX_PRECISION_M = 50.0      # assumed value (overseer, 2026-12-21): a point that GISint marks as off by more than this joins by no position


# Contract v2.33: how a layer joins its features to buildings. `identity` (default): osm, lmi, inside, then within. `place`: a hit
# by osm, lmi or inside is written as `within` (the feature is located at the building, it is not the building). `none`: no join.
JOIN_MODE = {"stops": "none", "permits": "place", "schools": "place"}


def join_all(feats, buildings, outline_tags, mode="identity"):
    """Set `fid` and `join` on each feature dict (keys `osm`, `lmi`, `coord_quality`, `p` = Point in local metres). First rule that
    matches: osm, lmi, inside (exact points only), within (any quality, v2.30: located in, not identity). Return the Counter-like dict of joins."""
    order = sorted(buildings, key=lambda b: b.fid)
    by_osm, by_parent, by_code = {}, {}, {}
    for b in order:
        if b.osm:
            by_osm.setdefault(b.osm, []).append(b)
        if b.parent:
            by_parent.setdefault(b.parent, []).append(b)
        own = b.tags or outline_tags.get(b.osm) or {}
        for code in _lmi_codes(own) or _lmi_codes(outline_tags.get(b.parent) or {}):
            by_code.setdefault(code, []).append(b)
    largest = lambda bs: max(bs, key=lambda b: (b.poly.area, -b.fid))
    polys = [b.poly for b in order]
    tree = STRtree(polys)
    n = {"osm": 0, "lmi": 0, "inside": 0, "within": 0, "free": 0}
    for f in feats:
        hit, how = None, None
        if mode == "none":
            pass
        elif f.get("osm") and (by_osm.get(f["osm"]) or by_parent.get(f["osm"])):
            hit, how = largest(by_osm.get(f["osm"]) or by_parent[f["osm"]]), "osm"
        elif f.get("lmi") and by_code.get(f["lmi"]):
            hit, how = largest(by_code[f["lmi"]]), "lmi"
        elif f["coord_quality"] == "exact":
            # v2.25: a building with another LMI code, or with a name unlike the title, is not a candidate (a monument node can lie in
            # another monument's outline)
            ins = [i for i in tree.query(f["p"]) if polys[i].covers(f["p"]) and not _other_code(order[i], f.get("lmi"), outline_tags)
                   and not _other_name(order[i], f.get("title"))]
            if ins:
                hit, how = order[min(ins, key=lambda i: (polys[i].area, order[i].fid))], "inside"
        if mode == "place" and hit is not None:
            how = "within"      # an osm match of the source is kept whatever `precision_m` says: the source matched the address
        if hit is None and mode != "none" and not ((f.get("precision_m") or 0) > WITHIN_MAX_PRECISION_M):
            # v2.30: any point in an outline (not a context volume) belongs to the smallest such building; no code or name guard,
            # because `within` claims the place only
            cov = [i for i in tree.query(f["p"]) if order[i].kind != "context" and polys[i].covers(f["p"])]
            if cov:
                hit, how = order[min(cov, key=lambda i: (polys[i].area, order[i].fid))], "within"
            else:       # a point on the pavement by the facade: the nearest outline within WITHIN_NEAR_M (overseer, 2026-12-21)
                near = [(polys[i].distance(f["p"]), order[i].fid, i) for i in tree.query(f["p"].buffer(WITHIN_NEAR_M)) if order[i].kind != "context"]
                near = [t for t in near if t[0] <= WITHIN_NEAR_M]
                if near:
                    hit, how = order[min(near)[2]], "within"
        if hit is not None:
            rp = hit.poly.representative_point()
            f["fid"], f["join"], f["top"], f["rp"] = hit.fid, how, hit.height_m, (rp.x, rp.y)
            n[how] += 1
        else:
            n["free"] += 1
            if polys and os.environ.get("LAYERS_FREE_DIST"):       # debug: how far the free points lie from the nearest outline
                _FREE_DIST.append(round(float(polys[int(tree.nearest(f["p"]))].distance(f["p"])), 1))
    return n


POLYGON_LAYERS = {"uat-ancpi", "protected-areas", "neighbourhoods"}      # contract v2.27: drawn as lines on the terrain
LINE_SIMPLIFY_M, LINE_SIMPLIFY_FALLBACK_M, LINE_SAMPLE_M, LINE_LIFT_M = 2.0, 5.0, 5.0, 1.5
LABEL_EDGE_M = 30.0
LINE_BUDGET_GZIP = 100_000
# Brief T10: a sample step finer than the terrain mesh only adds points (Faragas: 123,000 points per layer at 5 m on a 20 m mesh). The tolerance does
# little there (5 m to 20 m saves 3 %); the step does. Half the cell keeps every line above the ground (measured: 20 m, a full cell, sinks it by up to 1.2 m).
LINE_SAMPLE_CELL_SHARE = 0.5


def _line_parts(g):
    """The LineStrings of a shapely geometry (a collection can also hold points)."""
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    if g.geom_type in ("MultiLineString", "GeometryCollection"):
        return [p for sub in g.geoms for p in _line_parts(sub)]
    return []


def polygon_record(g, shape, terrain, half, simplify_m, sample_m=None):
    """One polygon feature (`g`: GeoJSON feature, `shape`: its geometry in local metres, y north) as a v2.27 record, or ("around", rec)
    when the polygon holds the whole box without a boundary inside it, or None when it does not touch the box."""
    hx, hy = halves(half)
    area = sbox(-hx, -hy, hx, hy)
    if not shape.intersects(area):
        return None
    pr = g["properties"]
    head = {"id": str(g["id"]), "title": pr["title"], "kind": pr["kind"]}
    if pr.get("kind_label"):
        head["kind_label"] = pr["kind_label"]
    cut = shape.boundary.intersection(area)
    lines = []
    for ln in _line_parts(cut):
        ln = shapely.segmentize(ln.simplify(simplify_m), sample_m or LINE_SAMPLE_M)
        xy = np.asarray(ln.coords)
        if len(xy) < 2:
            continue
        ys = np.asarray(terrain.height(xy[:, 0], xy[:, 1])) + LINE_LIFT_M
        lines.append([[round(float(x), 2), round(float(y), 2), round(float(-z), 2)] for (x, z), y in zip(xy, ys)])
    if not lines:
        return ("around", head) if shape.contains(area) else None
    rec = {**head, "fields": pr.get("fields") or {}}
    if pr.get("url"):
        rec["url"] = pr["url"]
    rec["lines"] = lines
    inner = sbox(-hx + LABEL_EDGE_M, -hy + LABEL_EDGE_M, hx - LABEL_EDGE_M, hy - LABEL_EDGE_M)
    clip = shape.intersection(area)
    if not clip.is_empty:
        rp = clip.representative_point()
        if inner.covers(rp):
            rec["label"] = [round(rp.x, 2), round(float(terrain.height(rp.x, rp.y)) + LINE_LIFT_M, 2), round(-rp.y, 2)]
    return ("lines", rec)


def polygon_layer(lid, geoms, terrain, half, fwd, e0, n0):
    """The records of a polygon layer. `geoms`: {id: GeoJSON feature} in WGS 84. Return (records, around, stats). Simplification 2 m;
    5 m when the lines of the layer exceed LINE_BUDGET_GZIP gzip; then, if they still do, the sample step grows from 5 m to half the terrain cell
    (a 20 m mesh: 10 m; a 10 m mesh: no change)."""
    from shapely.geometry import shape as to_shape

    def proj(c):
        e, n = fwd.transform(c[:, 0], c[:, 1])
        return np.column_stack([e - e0, n - n0])

    shapes = {}
    for fid in sorted(geoms):
        s = shapely.transform(to_shape(geoms[fid]["geometry"]), proj)
        shapes[fid] = s.buffer(0) if not s.is_valid else s
    tol, step = LINE_SIMPLIFY_M, LINE_SAMPLE_M
    while True:
        recs, around = [], []
        for fid, s in shapes.items():
            r = polygon_record(geoms[fid], s, terrain, half, tol, step)
            if r is None:
                continue
            (recs if r[0] == "lines" else around).append(r[1])
        size = len(gzip.compress(json.dumps([r["lines"] for r in recs], separators=(",", ":")).encode(), 6))
        coarse = max(LINE_SAMPLE_M, LINE_SAMPLE_CELL_SHARE * terrain.cell)
        if size <= LINE_BUDGET_GZIP or (tol >= LINE_SIMPLIFY_FALLBACK_M and step >= coarse):
            break
        if tol < LINE_SIMPLIFY_FALLBACK_M:
            log.info("layer %s: lines are %d bytes gzip (over %d): simplification grows to %g m", lid, size, LINE_BUDGET_GZIP, LINE_SIMPLIFY_FALLBACK_M)
            tol = LINE_SIMPLIFY_FALLBACK_M
        else:
            log.info("layer %s: lines are %d bytes gzip (over %d) at %g m: the sample step grows to %g m", lid, size, LINE_BUDGET_GZIP, tol, coarse)
            step = coarse
    stats = {"in_box": len(recs), "around": len(around), "vertices": sum(len(l) for r in recs for l in r["lines"]), "lines_gzip": size,
             "simplify_m": tol, "sample_m": step, "labels": sum(1 for r in recs if "label" in r)}
    return recs, around, stats


def point_changes(feats):
    """The `changes` text of a point layer source (Romanian): only the join rules that a feature of the layer can use (v2.23)."""
    rules = []
    if any(f.get("osm") for f in feats):
        rules.append("referință OSM")
    if any(f.get("lmi") for f in feats):
        rules.append("cod LMI")
    if any(f["coord_quality"] == "exact" for f in feats):
        rules.append("poziția punctelor exacte")
    if any(f.get("join") == "within" for f in feats):
        rules.append("punct aflat în conturul clădirii, fără identitate")
    base = "Puncte proiectate pe grila scenei"
    return f"{base} și legate de clădiri ({', '.join(rules)})" if rules else base


def polygon_changes(simplify_m):
    return f"Contururi decupate la oraș, simplificate la {simplify_m:g} m și așezate pe teren"


def build_layers(cfg, buildings, terrain, outline_tags, fwd, e0, n0):
    """Return {"layers": {"schema": 1, "layers": [...]}, "sources": [manifest source entries], "stats": {...}} for the layers in
    town.yaml, or None without `layers:`. Deterministic."""
    ids = cfg.get("layers")
    if not ids:
        return None
    box = town_box(cfg)
    hx, hy = (h / 2 + cfg.get("buffer_m", 0) for h in halves(cfg["size_m"]))
    half = hx if hx == hy else (hx, hy)
    out, sources, stats = [], [], {}
    for lid in ids:
        cands = _pinned_candidates(lid)
        files, cov = pick(cands, cfg["id"], box)
        if not cands:
            raise RuntimeError(f"layer {lid} is not pinned: run `python -m pipeline layers-pin {cfg['id']}/town.yaml`")
        if not files:
            log.warning("layer %s: no pinned file covers the town box; the layer is left out", lid)
            continue
        if cov < COVER_OK:
            log.warning("layer %s covers only %.0f %% of the town box (files: %s)", lid, cov * 100, [f["extent"] for f in files])
        seen, feats, meta0, rel = {}, [], None, []
        poly = lid in POLYGON_LAYERS
        pgeoms, skipped = {}, 0
        for c in sorted(files, key=lambda c: c["extent"]):
            path, _ = _pinned(c["file"].name)
            _, mentry = _pinned(c["meta"].name)
            meta = json.loads(c["meta"].read_text(encoding="utf-8"))
            meta0 = meta0 or meta
            rel.append(f"{path.name}, sha256 {fetch.sha256(path)[:12]}")
            for g in json.loads(path.read_text(encoding="utf-8"))["features"]:
                if poly:
                    t = g["geometry"]["type"]
                    if t == "Point" and lid == "neighbourhoods":
                        skipped += 1
                    elif t not in ("Polygon", "MultiPolygon"):
                        raise RuntimeError(f"layer {lid} mixes geometry types ({t} feature {g['id']}): a polygon layer holds polygons only")
                    else:
                        pgeoms.setdefault(g["id"], g)
                    continue
                if g["id"] in seen:
                    continue
                ll = _parts(g["geometry"])
                if ll is None:
                    continue
                e, n_ = fwd.transform(ll[0], ll[1])
                x, y = e - e0, n_ - n0
                if abs(x) > hx or abs(y) > hy:
                    continue
                pr = g["properties"]
                seen[g["id"]] = {"id": str(g["id"]), "title": pr["title"], "kind": pr["kind"], "coord_quality": pr["coord_quality"],
                                 "precision_m": pr.get("precision_m"), "fields": pr.get("fields") or {}, "url": pr.get("url"),
                                 "lmi": pr.get("lmi"), "osm": pr.get("osm"), "kind_label": pr.get("kind_label"), "x": x, "y": y, "p": Point(x, y)}
        if poly:
            recs, around, pst = polygon_layer(lid, pgeoms, terrain, half, fwd, e0, n0)
            pst["points_skipped"] = skipped
            out.append({"id": meta0["id"], "title": meta0["title"], "licence": meta0["licence"], "credit": meta0["credit"],
                        "separable": bool(meta0.get("separable", True)), "count": len(recs), "geometry": "polygon",
                        **({"around": around} if around else {}),
                        **({"approval": meta0["approval"]} if meta0.get("approval") else {}), "features": recs})
            src = (meta0.get("sources") or [{}])[0]
            sources.append({"name": meta0["title"], "release": "GISint " + "; ".join(rel), "licence": meta0["licence"],
                            "credit": meta0["credit"], **({"url": src["url"]} if src.get("url") else {}),
                            **({"licence_url": lu} if (lu := licence_url(meta0["licence"])) else {}),
                            "changes": polygon_changes(pst["simplify_m"])})
            stats[lid] = {**pst, "coverage": round(cov, 4), "files": [f["extent"] for f in files],
                          "around_ids": [a["id"] for a in around], "crossing": [r["title"] for r in recs]}
            log.info("layer %s: %d polygons with lines, %d around, %d vertices, lines %d bytes gzip, %d point features skipped", lid,
                     pst["in_box"], pst["around"], pst["vertices"], pst["lines_gzip"], skipped)
            continue
        feats = sorted(seen.values(), key=lambda f: f["id"])
        j = join_all(feats, buildings, outline_tags, JOIN_MODE.get(lid, "identity"))
        recs = []
        for f in feats:
            px, py = f["rp"] if "fid" in f else (f["x"], f["y"])      # v2.25: a joined pin stands on the building
            ground = float(terrain.height(px, py))
            top = ground + (f["top"] if "fid" in f else 0.0)
            r = {"id": f["id"], "title": f["title"], "kind": f["kind"], "coord_quality": f["coord_quality"]}
            if f["kind_label"]:
                r["kind_label"] = f["kind_label"]
            if f["precision_m"] is not None:
                r["precision_m"] = f["precision_m"]
            r["fields"] = f["fields"]
            for k in ("url", "lmi", "osm"):
                if f[k]:
                    r[k] = f[k]
            r["xz"] = [round(px, 2), round(-py, 2)]
            r["y"] = round(top, 2)
            if "fid" in f:
                r["fid"], r["join"] = f["fid"], f["join"]
                r["src_xz"] = [round(f["x"], 2), round(-f["y"], 2)]
            recs.append(r)
        out.append({"id": meta0["id"], "title": meta0["title"], "licence": meta0["licence"], "credit": meta0["credit"],
                    "separable": bool(meta0.get("separable", True)), "count": len(recs),
                    **({"approval": meta0["approval"]} if meta0.get("approval") else {}), "features": recs})
        src = (meta0.get("sources") or [{}])[0]
        sources.append({"name": meta0["title"], "release": "GISint " + "; ".join(rel), "licence": meta0["licence"],
                        "credit": meta0["credit"], **({"url": src["url"]} if src.get("url") else {}),
                        **({"licence_url": lu} if (lu := licence_url(meta0["licence"])) else {}),
                        "changes": point_changes(feats)})
        stats[lid] = {"in_box": len(recs), "joined": j, "coverage": round(cov, 4), "files": [f["extent"] for f in files]}
        log.info("layer %s: %d features in the town box, joins %s, coverage %.0f %%", lid, len(recs), j, cov * 100)
    return {"layers": {"schema": 1, "layers": out}, "sources": sources, "stats": stats}


LICENCE_URLS = [("ODbL", "https://opendatacommons.org/licenses/odbl/1-0/"), ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
                ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"), ("CC0", "https://creativecommons.org/publicdomain/zero/1.0/"),
                ("CDLA-Permissive-2.0", "https://cdla.dev/permissive-2-0/"), ("Apache-2.0", "https://www.apache.org/licenses/LICENSE-2.0")]


def licence_url(licence):
    """URL of the first known public licence named in `licence` (a combined licence lists several), else None (contract v2.25)."""
    best = None
    for key, url in LICENCE_URLS:
        i = licence.find(key)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, url)
    return best[1] if best else None


def layers_text(layers):
    return json.dumps(layers, ensure_ascii=False, separators=(",", ":"))     # key order is fixed by the builder; `fields` keeps its display order


def write_layers(out, layers):
    data = layers_text(layers).encode("utf-8")
    (Path(out) / "layers.json").write_bytes(data)
    return {"path": "layers.json", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "gzip_bytes": len(gzip.compress(data, 6))}
