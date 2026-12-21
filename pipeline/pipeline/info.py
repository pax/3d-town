"""Brief 80, contract v2.21: `info.json`, the addresses, allowlisted OSM tags and POIs of each building."""
import gzip
import json

import shapely
from shapely import Point, STRtree

TAG_ALLOW = ("name:ro", "name:hu", "name:de", "old_name", "alt_name", "official_name", "building", "amenity", "shop", "tourism",
             "historic", "heritage", "ref:RO:LMI", "wikidata", "wikipedia", "website", "start_date", "architect",
             "building:architecture", "opening_hours", "description", "inscription")
POI_KEYS = ("amenity", "shop", "tourism", "office", "craft", "healthcare", "historic")      # a node with `name` or one of these is a POI
POI_MAX = 20
STREET_M = 60.0       # brief 92: the nearest named street counts within this distance of the representative point (assumed)
TOL_M = 0.5


def _address(tg):
    """{street, housenumber, postcode?, city?} from `addr:*` tags, or None. `addr:place` stands in for `addr:street`."""
    street, num = tg.get("addr:street") or tg.get("addr:place"), tg.get("addr:housenumber")
    if not street or not num:
        return None
    out = {"street": street, "housenumber": num}
    for key, tag in (("postcode", "addr:postcode"), ("city", "addr:city")):
        if tg.get(tag):
            out[key] = tg[tag]
    return out


def _tags(tg):
    out = {k: tg[k] for k in TAG_ALLOW if k in tg and not (k == "building" and tg[k] == "yes")}      # `building=yes` is no detail (measured: it would give every building a record)
    if "ref:RO:LMI" not in out and "ref:RO:lmi" in tg:
        out["ref:RO:LMI"] = tg["ref:RO:lmi"]
    return out


def _poi(ref, tg):
    kind = next((f"{k}={tg[k]}" for k in POI_KEYS if k in tg), None)
    if kind is None and "name" not in tg:
        return None
    if kind is None:       # a named node without a POI key: the first other tag names the kind
        kind = next((f"{k}={v}" for k, v in sorted(tg.items()) if k != "name" and not k.startswith(("addr:", "source", "note"))), None)
    out = {"osm": ref}
    if tg.get("name"):
        out["name"] = tg["name"]
    if kind:
        out["kind"] = kind
    addr = _address(tg)
    if addr:
        out["addr"] = f"{addr['street']} {addr['housenumber']}"
    if tg.get("website") or tg.get("contact:website"):
        out["website"] = tg.get("website") or tg.get("contact:website")
    if tg.get("opening_hours"):
        out["opening_hours"] = tg["opening_hours"]
    return out


def _osm_num(ref):
    return int(ref.rsplit("/", 1)[1])


def build_info(buildings, points, outline_tags, named_roads=()):
    """Return {"schema": 1, "info": {fid: record}} for `buildings` (Building list). `points`: {"node/<id>": ((x, y), tags)} (features.py).
    `outline_tags`: {OSM id: tags} of the outlines, for a piece with a `parent` and for a landmark without tags.
    `named_roads`: [(name, centreline)] of the named streets (features.py); a record without an address gets `near_street`. Deterministic."""
    roads = sorted(((n, ln) for n, ln in named_roads if n), key=lambda r: (r[0], r[1].wkb))
    road_tree = STRtree([ln for _, ln in roads]) if roads else None
    polys = [b.poly for b in sorted(buildings, key=lambda b: b.fid)]
    order = sorted(buildings, key=lambda b: b.fid)
    tree = STRtree(polys)
    nodes = {b.fid: [] for b in order}
    for ref in sorted(points, key=_osm_num):
        (x, y), tg = points[ref]
        if not tg:
            continue
        pt = Point(x, y)
        hits = [i for i in tree.query(pt.buffer(TOL_M)) if polys[i].distance(pt) <= TOL_M]
        if hits:
            i = min(hits, key=lambda i: (polys[i].area, order[i].fid))
            nodes[order[i].fid].append((ref, tg))
    info = {}
    for b in order:
        own = b.tags or outline_tags.get(b.osm) or {}
        outline = outline_tags.get(b.parent) or {} if b.parent else {}
        rec = {}
        addr = [dict(a, **{"from": "building"}) for a in [_address(own) or _address(outline)] if a]
        seen = {(a["street"], a["housenumber"]) for a in addr}
        pois = []
        for ref, tg in nodes[b.fid]:
            a = _address(tg)
            if a and (a["street"], a["housenumber"]) not in seen:
                seen.add((a["street"], a["housenumber"]))
                addr.append(dict(a, **{"from": ref}))
            p = _poi(ref, tg)
            if p and len(pois) < POI_MAX:
                pois.append(p)
        tags = _tags(own) or _tags(outline)
        if addr:
            rec["addr"] = addr
        elif road_tree is not None:
            pt = b.poly.representative_point()
            near = road_tree.query(pt, predicate="dwithin", distance=STREET_M)
            if len(near):
                rec["near_street"] = roads[min(near, key=lambda i: (roads[i][1].distance(pt), i))][0]
        if tags:
            rec["tags"] = tags
        if pois:
            rec["pois"] = pois
        if rec:
            info[str(b.fid)] = rec
    return {"schema": 1, "info": info}


def info_text(info):
    return json.dumps(info, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_info(out, info):
    """Write `info.json` into the folder `out`. Return the manifest entry {path, sha256, bytes, gzip_bytes}."""
    import hashlib
    data = info_text(info).encode("utf-8")
    (out / "info.json").write_bytes(data)
    return {"path": "info.json", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "gzip_bytes": len(gzip.compress(data, 6))}
