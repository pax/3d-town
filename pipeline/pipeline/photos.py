"""Brief P01, contract v2.34: historical photos (`photos-pin`, `photos`, `photos.json`).
The input is the photo catalogue of another team (Pixeldust). A build reads only the pinned copies in `sources/photos/`."""
import gzip
import hashlib
import json
import logging
import math
import os
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import fetch

log = logging.getLogger("pipeline")

PIXELDUST_DEFAULT = Path.home() / "devbox/pixeldust/public/data"
FILES = ("inventory", "places")
SOURCE_NAME = "Fotografii istorice (catalog Pixeldust)"
FILE_CREDIT = "Catalogul de fotografii istorice (echipa Pixeldust)"
FILE_LICENCE = "Licență nestabilită; textele se publică numai cu aprobare"     # the catalogue has no licence yet (brief P01)
CAMERA_COLS = ("Cod inventariere", "Lat (punct fotografiere)", "Lng (punct fotografiere)", "Direcție (grade)")
SUBJECT_COLS = ("Lat (subiect)", "Lng (subiect)", "OSM (subiect)")
NO_TITLE = "Fotografie fără descriere"
APPROX_STATUS = "proposed"
SAME_POINT_M = 0.5        # a camera and a subject closer than this give no direction


# ---- pin -------------------------------------------------------------------------------------------------------------

def photos_dir():
    return fetch.SOURCES / "photos"


def pin_photos(root=None, now=None):
    """`photos-pin`: copy the two catalogue files to `sources/photos/<name>.<stamp>.json` and pin each by sha256. A catalogue that
    equals the newest pinned pair pins nothing new. A pin never changes, so a new catalogue gets a new stamp. Return the stamp."""
    root = Path(root or os.environ.get("PIXELDUST_DATA") or PIXELDUST_DEFAULT)
    registry = fetch.SOURCES / "SOURCES.json"
    srcs = {n: root / f"{n}.json" for n in FILES}
    for n, p in srcs.items():
        if not p.exists():
            raise RuntimeError(f"{p} does not exist (set PIXELDUST_DATA to the folder with inventory.json and places.json)")
    digests = {n: fetch.sha256(p) for n, p in srcs.items()}
    latest = _latest_stamp()
    if latest and all(_registry_entry(f"photos/{n}.{latest}.json")["sha256"] == digests[n] for n in FILES):
        log.info("photos: the catalogue equals the pinned pair %s; nothing to pin", latest)
        return latest
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    photos_dir().mkdir(parents=True, exist_ok=True)
    for n, src in srcs.items():
        dst = photos_dir() / f"{n}.{stamp}.json"
        part = dst.with_name(f".{dst.name}.{os.getpid()}.part")
        shutil.copyfile(src, part)
        os.replace(part, dst)
        entry = {"url": f"pixeldust:public/data/{src.name}", "date": stamp[:8], "sha256": digests[n], "bytes": dst.stat().st_size,
                 "licence": "not stated by the catalogue team; see `approval` in town.yaml"}
        fetch.pin(registry, f"photos/{dst.name}", entry)
        log.info("photos: pinned %s (%d bytes, sha256 %s)", dst.name, entry["bytes"], digests[n][:12])
    return stamp


def _registry_entry(name):
    registry = fetch.SOURCES / "SOURCES.json"
    with fetch.registry_lock(registry):
        return fetch._read(registry).get(name) or {"sha256": None}


def _latest_stamp():
    """The newest stamp that has both files; None without a pin."""
    d = photos_dir()
    if not d.exists():
        return None
    sets = [{p.name.split(".")[1] for p in d.glob(f"{n}.*.json")} for n in FILES]
    both = set.intersection(*sets)
    return max(both) if both else None


def pinned_catalogue():
    """(inventory list, places dict, release text, stamp) of the newest pin; each file must match SOURCES.json."""
    stamp = _latest_stamp()
    if not stamp:
        raise RuntimeError("the photo catalogue is not pinned: run `python -m pipeline photos-pin <town.yaml>` first")
    registry = fetch.SOURCES / "SOURCES.json"
    data, rel = {}, []
    for n in FILES:
        name = f"{n}.{stamp}.json"
        path = photos_dir() / name
        with fetch.registry_lock(registry):
            entry = fetch._read(registry).get(f"photos/{name}")
        if entry is None or entry["sha256"] != fetch.sha256(path):
            raise RuntimeError(f"photos/{name} does not match SOURCES.json")
        fetch.pin(registry, f"photos/{name}", entry)       # the repository lock copy holds it
        data[n] = json.loads(path.read_text(encoding="utf-8"))
        rel.append(f"{n}.json sha256 {entry['sha256'][:12]}")
    return data["inventory"], data["places"], "Pixeldust " + "; ".join(rel) + f"; pinned {stamp}", stamp


# ---- values ----------------------------------------------------------------------------------------------------------

def _num(v):
    """A finite float, or None for an empty value. A value that is no number raises ValueError."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, bool):
        raise ValueError(f"{v!r} is no number")
    x = float(v.strip().replace(",", ".")) if isinstance(v, str) else float(v)
    if not math.isfinite(x):
        raise ValueError(f"{v!r} is no number")
    return x


def _latlng(lat, lng, code, bad):
    """(lat, lng) floats, or None when one of them is missing. A bad value goes to `bad` (a list of messages) and gives None."""
    try:
        la, lo = _num(lat), _num(lng)
    except (ValueError, TypeError) as e:
        bad.append(f"{code}: {e}")
        return None
    if la is None or lo is None:
        if la is not None or lo is not None:
            bad.append(f"{code}: only one of lat and lng")
        return None
    if not (-90 <= la <= 90 and -180 <= lo <= 180):
        bad.append(f"{code}: coordinate ({la}, {lo}) out of range")
        return None
    return la, lo


def _bearing(v, code, bad):
    try:
        b = _num(v)
    except (ValueError, TypeError) as e:
        bad.append(f"{code}: bearing {e}")
        return None
    if b is None:
        return None
    if not 0 <= b <= 360:
        bad.append(f"{code}: bearing {b} outside 0 to 360")
        return None
    return round(b % 360, 1)


def _refs(v):
    """OSM references of a catalogue value: a string (`;` separated) or a list."""
    if not v:
        return []
    items = v if isinstance(v, list) else str(v).split(";")
    return [s.strip() for s in items if isinstance(s, str) and s.strip()]


def derived_bearing(cam, sub):
    """Degrees 0..360, 0 = north, clockwise, from the camera to the subject (scene `xz`, north is -z); None for the same point."""
    dx, dz = sub[0] - cam[0], sub[1] - cam[1]
    if math.hypot(dx, dz) < SAME_POINT_M:
        return None
    return round(math.degrees(math.atan2(dx, -dz)) % 360, 1)


# ---- the scene -------------------------------------------------------------------------------------------------------

class Scene:
    """The release as the photos see it: buildings.json (OSM id to building, groups), the terrain, the box and the projection."""

    def __init__(self, buildings_json, terrain, to_local, half):
        self.terrain, self.to_local, self.half = terrain, to_local, half
        self.b = buildings_json["buildings"]
        self.groups = buildings_json.get("groups") or {}
        self.by_osm = {}
        for fid in sorted(self.b, key=int):
            rec = self.b[fid]
            if rec.get("osm") and rec.get("kind") != "context":
                self.by_osm.setdefault(rec["osm"], int(fid))

    def ground(self, x, north):
        return float(self.terrain.height(x, north))

    def point(self, lat, lng):
        """{"xz", "y"} of a WGS 84 point on the ground, or None outside the box."""
        e, n = self.to_local(lng, lat)
        if abs(e) > self.half or abs(n) > self.half:
            return None
        return {"xz": [round(e, 2), round(-n, 2)], "y": round(self.ground(e, n), 2)}

    def building(self, ref):
        """{"fid", "xz", "y"} of an OSM reference: the main piece of a group, else the building. None when the release lacks it."""
        g = self.groups.get(ref)
        fid = (g.get("main", g.get("top")) if g else self.by_osm.get(ref))
        if fid is None or str(fid) not in self.b:
            return None
        rec = self.b[str(fid)]
        x, z = rec["centroid"]
        return {"fid": int(fid), "xz": [round(x, 2), round(z, 2)], "y": round(self.ground(x, -z) + rec["height_m"], 2)}


def _resolve(scene, refs, latlng, lost, code, bad):
    """First position of a source (an OSM reference, else a point): ({"xz","y","fid"?}, how) or (None, None)."""
    if not lost:
        for r in refs:
            hit = scene.building(r)
            if hit:
                return hit, "osm"
            bad.append(f"{code}: {r} is not in the release")
    if latlng:
        hit = scene.point(*latlng)
        if hit:
            return hit, "point"
        bad.append(f"{code}: point {latlng[0]:.5f}, {latlng[1]:.5f} lies outside the town box")
    return None, None


# ---- the core ----------------------------------------------------------------------------------------------------------

def build_photos(cfg, inventory, places, local_places, local_cameras, scene):
    """Return (doc, report). `doc`: the content of photos.json. `report`: the facts for the data team (see `log_report`).
    `local_places`: {id: {...}} from photo-places.yaml. `local_cameras`: {code: {column: value}} from photo-cameras.csv. Deterministic."""
    cat_places = {p["id"]: p for p in (places.get("entities") or [])}
    cat_places.update({s["id"]: s for s in (places.get("streets") or [])})
    kind_of = {**{i: "entity" for i in (e["id"] for e in places.get("entities") or [])},
               **{i: "street" for i in (s["id"] for s in places.get("streets") or [])}}
    bad, replaced, unknown = [], [], []
    for pid in sorted(local_places):
        if pid not in cat_places:
            unknown.append(f"photo-places.yaml: {pid}")
    codes = {p["code"] for p in inventory}
    for code in sorted(local_cameras):
        if code not in codes:
            unknown.append(f"photo-cameras.csv: {code}")

    # photos of each place
    used = {}
    for p in inventory:
        for pid in list(p.get("entityIds") or []) + list(p.get("streetIds") or []):
            if pid in cat_places:
                used.setdefault(pid, []).append(p["code"])

    out_places = {}
    for pid in sorted(used):
        c, loc = cat_places[pid], local_places.get(pid) or {}
        typ = kind_of[pid]
        gone = c.get("gone") if isinstance(c.get("gone"), int) else None
        lost = typ == "entity" and (gone is not None or bool(loc.get("lost")))
        cat_ll = _latlng(c.get("lat"), c.get("lng"), pid, bad)
        loc_ll = _latlng(loc.get("lat"), loc.get("lng"), f"photo-places.yaml {pid}", bad)
        if lost and (_refs(c.get("osm")) or _refs(loc.get("osm"))):
            log.info("photos: %s is lost; its OSM reference is not used (the building that stands there is another one)", pid)
        steps = [("catalogue", _refs(c.get("osm")), None), ("catalogue", [], cat_ll), ("local", _refs(loc.get("osm")), None), ("local", [], loc_ll)]
        pos, who = None, None
        for who_, refs, ll in steps:
            if not refs and not ll:
                continue
            hit, _ = _resolve(scene, refs, ll, lost, pid if who_ == "catalogue" else f"photo-places.yaml {pid}", bad)
            if hit:
                pos, who = hit, who_
                break
        if who == "catalogue":
            for k in ("osm", "lat", "lng"):
                if loc.get(k) not in (None, ""):
                    replaced.append(f"{pid}: local {k} {loc[k]!r} replaced by the catalogue")
        names = c.get("altNames") or [h["name"] for h in c.get("historicalNames") or []]
        title = c.get("name")
        if not title:
            old = [h["name"] for h in c.get("historicalNames") or []]
            title = f"{old[-1]} (nume actual necunoscut)" if old else pid
        rec = {"id": pid, "type": typ, "title": title}
        if names:
            rec["alt"] = "; ".join(names)
        if typ == "entity":
            for k in ("built", "gone"):
                if isinstance(c.get(k), int):
                    rec[k] = c[k]
        if lost:
            rec["lost"] = True
        if pos:
            if "fid" in pos and not lost:
                rec["fid"] = pos["fid"]
            rec["xz"], rec["y"], rec["position"] = pos["xz"], pos["y"], who
            if typ == "street" or (who == "local" and (loc.get("status") or APPROX_STATUS) == APPROX_STATUS):
                rec["approx"] = True
        rec["photos"] = sorted(used[pid])
        out_places[pid] = rec

    out_photos = []
    counts = Counter()
    for p in sorted(inventory, key=lambda p: p["code"]):
        code = p["code"]
        extra = p.get("extra") or {}
        loc = local_cameras.get(code) or {}
        plist = [i for i in list(p.get("entityIds") or []) + list(p.get("streetIds") or []) if i in cat_places]
        # camera
        cam_c = p.get("camera") or {}
        cat_ll = _latlng(cam_c.get("lat"), cam_c.get("lng"), code, bad)
        loc_ll = _latlng(loc.get(CAMERA_COLS[1]), loc.get(CAMERA_COLS[2]), f"photo-cameras.csv {code}", bad)
        if cat_ll and loc_ll:
            replaced.append(f"{code}: local camera point replaced by the catalogue")
        pt, cwho = None, None
        for ll, who in ((cat_ll, "catalogue"), (loc_ll, "local")):
            if ll:
                pt = scene.point(*ll)
                if pt:
                    cwho = who
                    break
                bad.append(f"{code}: camera point {ll[0]:.5f}, {ll[1]:.5f} lies outside the town box; dropped")
        cat_b = _bearing(cam_c.get("bearing"), code, bad)
        loc_b = _bearing(loc.get(CAMERA_COLS[3]), f"photo-cameras.csv {code}", bad)
        if cat_b is not None and loc_b is not None:
            replaced.append(f"{code}: local bearing replaced by the catalogue")
        bearing, bwho = (cat_b, "catalogue") if cat_b is not None else (loc_b, "local") if loc_b is not None else (None, None)
        # subject: catalogue, local file, first linked entity with a position
        sub = None
        for src, who in ((extra, "catalogue"), (loc, "local")):
            ref = _refs(src.get(SUBJECT_COLS[2]))
            ll = _latlng(src.get(SUBJECT_COLS[0]), src.get(SUBJECT_COLS[1]), f"{code} (subiect)" if who == "catalogue" else f"photo-cameras.csv {code} (subiect)", bad)
            hit, _ = _resolve(scene, ref, ll, False, code, bad)
            if hit:
                sub = {"xz": hit["xz"], "y": hit["y"], **({"fid": hit["fid"]} if "fid" in hit else {}), "position": who}
                break
        if sub is None:
            for pid in plist:
                pl = out_places.get(pid)
                if pl and pl["type"] == "entity" and "xz" in pl:
                    sub = {"xz": pl["xz"], "y": pl["y"], **({"fid": pl["fid"]} if "fid" in pl else {}), "place": pid, "position": pl["position"],
                           **({"approx": True} if pl.get("approx") else {})}
                    break
        camera = None
        if pt:
            camera = {"xz": pt["xz"], "y": pt["y"]}
            if bearing is not None:
                camera["bearing"], camera["bearing_from"] = bearing, bwho
            elif sub:
                d = derived_bearing(pt["xz"], sub["xz"])
                if d is not None:
                    camera["bearing"], camera["bearing_from"] = d, "subject"
            camera["position"] = cwho
        rec = {"id": code, "title": _photo_title(p, plist, out_places, cat_places)}
        d = p.get("date") or {}
        if d.get("from") is not None:
            rec["date"] = {"text": d.get("raw") or str(d["from"]), "from": d["from"], "to": d.get("to", d["from"]), "precision": d.get("precision") or "year"}
        if p.get("author"):
            rec["author"] = p["author"]
        credit = p.get("sourceCanonical") or p.get("source")
        if credit:
            rec["credit"] = credit
        if p.get("license"):
            rec["licence"] = p["license"]
        if str(p.get("sourceUrl") or "").startswith(("http://", "https://")):
            rec["url"] = p["sourceUrl"]
        rec["places"] = plist
        if camera:
            rec["camera"] = camera
        if sub:
            rec["subject"] = sub
        out_photos.append(rec)
        counts["camera"] += bool(camera)
        counts["subject"] += bool(sub)
        counts["both"] += bool(camera and sub)
        if not camera and not sub:
            if any(out_places.get(i, {}).get("type") == "street" and "xz" in out_places[i] for i in plist):
                counts["street"] += 1
            else:
                counts["unplaced"] += 1
    doc = {"schema": 1, "title": "Fotografii istorice", "credit": FILE_CREDIT, "licence": FILE_LICENCE}
    if (cfg.get("photos") or {}).get("approval"):
        doc["approval"] = cfg["photos"]["approval"]
    doc["counts"] = {"photos": len(out_photos), "camera": counts["camera"], "subject": counts["subject"], "both": counts["both"],
                     "street": counts["street"], "unplaced": counts["unplaced"]}
    doc["places"] = [out_places[i] for i in sorted(out_places)]
    doc["photos"] = out_photos
    report = {"counts": doc["counts"], "places": len(out_places), "places_placed": sum("xz" in r for r in out_places.values()),
              "no_position": sorted((pid, len(r["photos"])) for pid, r in out_places.items() if "xz" not in r),
              "replaced": replaced, "unknown": unknown, "bad": bad}
    return doc, report


def _photo_title(p, plist, out_places, cat_places):
    if p.get("description"):
        return p["description"]
    if p.get("addressHistoric"):
        return p["addressHistoric"]
    for i in plist:
        if i in out_places:
            return out_places[i]["title"]
    return NO_TITLE


def log_report(rep):
    c = rep["counts"]
    log.info("photos: %d photos; camera %d, subject %d, both %d, street only %d, unplaced %d", c["photos"], c["camera"], c["subject"], c["both"], c["street"], c["unplaced"])
    log.info("photos: %d places with photos, %d with a position", rep["places"], rep["places_placed"])
    for pid, n in rep["no_position"]:
        log.warning("photos: place %s has no position (%d photos)", pid, n)
    for s in rep["replaced"]:
        log.info("photos: %s", s)
    for s in rep["unknown"]:
        log.warning("photos: unknown id in %s", s)
    for s in rep["bad"]:
        log.warning("photos: skipped: %s", s)


# ---- files -----------------------------------------------------------------------------------------------------------

def read_local(town_dir):
    """(photo-places dict, photo-cameras dict) of `towns/<id>/overrides/`; a file that is absent gives {}."""
    import csv
    import yaml
    ov = Path(town_dir) / "overrides"
    pp = ov / "photo-places.yaml"
    places = (yaml.safe_load(pp.read_text(encoding="utf-8")) or {}) if pp.exists() else {}
    cams = {}
    pc = ov / "photo-cameras.csv"
    if pc.exists():
        with open(pc, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                code = (row.get(CAMERA_COLS[0]) or "").strip()
                if code:
                    cams[code] = {k: v for k, v in row.items() if k and v not in (None, "")}
    return places, cams


def photos_text(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"))


def write_photos(out, doc, release_text, manifest):
    """Write photos.json into the release `out` and update `manifest` (dict): files.photos, stats.photos, the source entry. Return the manifest."""
    data = photos_text(doc).encode("utf-8")
    (Path(out) / "photos.json").write_bytes(data)
    manifest["files"]["photos"] = {"path": "photos.json", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                                   "gzip_bytes": len(gzip.compress(data, 6))}
    rep = doc["counts"]
    manifest.setdefault("stats", {})["photos"] = {**rep, "places": len(doc["places"]), "places_placed": sum("xz" in p for p in doc["places"])}
    src = {"name": SOURCE_NAME, "release": release_text, "licence": FILE_LICENCE, "credit": FILE_CREDIT,
           "changes": "Pozițiile proiectate pe grila scenei; clădirile legate după referința OSM; textele sunt cele ale catalogului"}
    srcs = [s for s in manifest.get("sources", []) if s.get("name") != SOURCE_NAME]
    manifest["sources"] = srcs + [src]
    return manifest


def manifest_text(manifest):
    return json.dumps(manifest, ensure_ascii=False, indent=2)


def run(town_yaml, out=None, repo=None):
    """The `photos` command: write photos.json and its manifest entries into an existing release (default viewer/public/towns/<id>).
    No other file changes. Needs buildings.json, the manifest and the pinned terrain."""
    import yaml
    from .tracks import load_terrain_of
    t0 = datetime.now()
    town_yaml = Path(town_yaml)
    cfg = yaml.safe_load(town_yaml.read_text(encoding="utf-8"))
    if not cfg.get("photos"):
        raise RuntimeError(f"{town_yaml}: no `photos:` key")
    towns = (Path(repo) / "viewer/public/towns") if repo else town_yaml.resolve().parents[2] / "viewer/public/towns"
    out = Path(out) if out else towns / cfg["id"]
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    bj = json.loads((out / manifest["files"]["buildings"]["path"]).read_text(encoding="utf-8"))
    fwd, e0, n0, _half, terrain = load_terrain_of(town_yaml, manifest)
    half = manifest["size_m"] / 2 + manifest.get("buffer_m", 0)
    o = manifest["origin"]

    def to_local(lng, lat):
        e, n = fwd.transform(lng, lat)
        return e - o["east"], n - o["north"]

    scene = Scene(bj, terrain, to_local, half)
    inv, places, release, _stamp = pinned_catalogue()
    lp, lc = read_local(town_yaml.resolve().parent)
    doc, rep = build_photos(cfg, inv, places, lp, lc, scene)
    log_report(rep)
    write_photos(out, doc, release, manifest)
    (out / "manifest.json").write_text(manifest_text(manifest), encoding="utf-8")
    t = manifest["files"]["photos"]
    log.info("photos: photos.json %d bytes (gzip %d) in %s, %.1f s", t["bytes"], t["gzip_bytes"], out, (datetime.now() - t0).total_seconds())
    return manifest
