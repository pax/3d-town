"""Brief 95: export the aerial-derived layers (yard green, roof colour, tree crowns) as GISint point/polygon layers.

`python -m pipeline aerial-export towns/<id>/town.yaml --out <dir>` runs the build up to the aerial stages (a hook in `build.py`: nothing
after it runs: no roofs, no scene, no release is written) and writes `<dir>/<town>/<layer>.<town>.<YYYYMMDD>.geojson` + `.meta.json`.
Positions are in the OSM frame: the aerial stage already removes its shift (scene shift plus the per-block field) before it reports a position.
"""
import datetime
import hashlib
import json
import logging
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer

from . import aerial
from .aerial import CREDIT, DATASET, SERVICE

log = logging.getLogger("aerial_export")

DEFAULT_OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/aerial-layers")
DECIMALS = 6
GREEN_SIMPLIFY_M = 0.5
GREEN_MIN_M2 = 20.0
FAMILY_RO = {"red": "roșu", "brown": "brun", "grey": "gri", "light": "deschis"}     # the viewer shows no family names: these are new
LICENCE = ("ODbL 1.0 (decupat și legat de date OpenStreetMap); ortoimagini MApN/AIGA: setul de date are CC BY 4.0, "
           "serviciul nu declară o licență proprie")
POSITION_NOTE = ("Pozițiile sunt în cadrul OSM: etapa aeriană scoate decalajul imaginii (decalaj de scenă plus câmp pe blocuri de 150 m) înainte de a "
                 "raporta o poziție. Eroarea rămasă este de circa 2 m (estimare, nu o măsurătoare pe puncte de control).")
NOT_PUBLIC = ("Licența: proprietarul proiectului a decis la 2026-12-21 să trateze ortoimaginile ca CC BY 4.0, cum spune înregistrarea setului de date "
              "de pe data.gov.ro; serviciul de hărți nu declară o licență proprie. Imaginea însăși nu se publică, doar datele derivate.")


def _hash(*parts):
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:12]


def _round_coords(g):
    return shapely.transform(g, lambda c: c.round(DECIMALS))


def to_wgs(geom, fwd, e0, n0):
    """Local metres -> lon/lat rounded to 6 decimals."""
    g = shapely.transform(geom, lambda c: np.column_stack(fwd.transform(c[:, 0] + e0, c[:, 1] + n0)))
    return _round_coords(g)


def _feature(fid, geom, props):
    return {"type": "Feature", "id": fid, "geometry": json.loads(shapely.to_geojson(geom)), "properties": props}


def _fc(features):
    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------------------------------------------------
# The three layers. Inputs are in local metres (x east, y north of e0, n0); `fwd` maps EPSG:3844 -> EPSG:4326.

def green_features(green, fwd, e0, n0, image_date):
    """Polygons of yard green: parts under 20 m2 are dropped, outlines simplified by 0.5 m. The id is a hash of the centroid (6 decimals) and the area."""
    out = []
    parts = [p for p in shapely.get_parts(green) if p.geom_type == "Polygon"] if green is not None and not green.is_empty else []
    for p in sorted(parts, key=lambda p: (round(p.centroid.x, 2), round(p.centroid.y, 2))):
        s = p.simplify(GREEN_SIMPLIFY_M)
        if s.is_empty or s.geom_type != "Polygon":
            s = max([q for q in shapely.get_parts(shapely.make_valid(s)) if q.geom_type == "Polygon"], key=lambda q: q.area, default=None)
            if s is None:
                continue
        if s.area < GREEN_MIN_M2:
            continue
        g = to_wgs(s, fwd, e0, n0)
        if not g.is_valid:
            g = shapely.make_valid(g)
            if g.geom_type != "Polygon":
                continue
        area = round(s.area)
        c = g.centroid
        out.append(_feature(f"aerial-green:{_hash(round(c.x, DECIMALS), round(c.y, DECIMALS), area)}", g, {
            "title": "Zonă verde", "kind": "green", "kind_label": "Verde nemapat", "coord_quality": "approx",
            "fields": {"Suprafață": f"{area} m²", "An imagine": image_date}, "src": "mapn-ortofoto"}))
    return out


def roof_features(buildings, fwd, e0, n0, image_date):
    """One point for each building with a trusted roof colour and an OSM id (way or relation); the representative point lies inside the outline."""
    seen, out = set(), []
    for b in sorted(buildings, key=lambda b: b.fid):
        a = getattr(b, "aerial", None)
        if a is None or a.method != "trusted" or not b.osm or b.osm in seen or a.family not in aerial.FAMILY_TONES:
            continue
        seen.add(b.osm)
        p = to_wgs(b.poly.representative_point(), fwd, e0, n0)
        hexcode = "#%02x%02x%02x" % aerial.ramp_colour(a.family, 0.5 if a.rank is None else a.rank)
        out.append(_feature(f"osm:{b.osm}", p, {
            "title": "Culoarea acoperișului", "kind": "roof_colour", "kind_label": "Culoarea acoperișului", "osm": b.osm, "coord_quality": "exact",
            "fields": {"Culoarea acoperișului": FAMILY_RO[a.family], "Cod culoare": hexcode, "An imagine": image_date}, "src": "mapn-ortofoto"}))
    return out


def tree_features(trees, fwd, e0, n0, image_date):
    """One point for each detected crown `(x, y, radius)`. The id is a hash of the position (6 decimals)."""
    out = []
    for x, y, r in sorted(trees):
        p = to_wgs(shapely.Point(x, y), fwd, e0, n0)
        out.append(_feature(f"aerial-tree:{_hash(p.x, p.y)}", p, {
            "title": "Arbore (detectat)", "kind": "tree", "kind_label": "Arbore (detectat)", "coord_quality": "approx",
            "fields": {"Diametrul coroanei": f"{round(2 * r)} m", "An imagine": image_date}, "src": "mapn-ortofoto"}))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Files

def _bbox(features):
    xs, ys = [], []
    for f in features:
        b = shapely.from_geojson(json.dumps(f["geometry"])).bounds
        xs += [b[0], b[2]]
        ys += [b[1], b[3]]
    return [min(xs), min(ys), max(xs), max(ys)] if xs else None


def write_layer(folder, layer, town, day, features, meta):
    """Write `<layer>.<town>.<day>.geojson` and its meta; return (geojson path, meta dict)."""
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{layer}.{town}.{day}"
    body = json.dumps(_fc(features), ensure_ascii=False, separators=(",", ":")).encode()
    gj = folder / f"{stem}.geojson"
    gj.write_bytes(body)
    meta = {"id": layer, "extent": town, "bbox": _bbox(features), "count": len(features), **meta, "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
    (folder / f"{stem}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return gj, meta


def _sources(retrieved, osm_date):
    return [
        {"id": "mapn-ortofoto", "title": DATASET, "url": SERVICE, "licence": "CC BY 4.0 (setul de date de pe data.gov.ro); serviciul nu declară o licență",
         "retrieved": retrieved, "used_for": "vegetație, culoarea acoperișurilor, coroane (valori derivate; niciun pixel nu este păstrat)"},
        {"id": "osm", "title": "OpenStreetMap (Geofabrik Romania, PBF)", "url": "https://www.openstreetmap.org", "licence": "ODbL 1.0",
         "retrieved": osm_date, "used_for": "contururi de clădiri, suprafețe cartate (decupare), identificatori"}]


def export(cfg, e0, n0, crs, osm_src, buildings, aerial_extra, out_dir, validation=None, today=None):
    """Write the three layers of a town. `cfg["_aerial"]` is the stats dict of the aerial stage."""
    st = cfg["_aerial"]
    tid = cfg["id"]
    day = (today or datetime.date.today()).strftime("%Y%m%d")
    image_date, retrieved = st["image_date"], st["fetched"]
    fwd = Transformer.from_crs(crs, 4326, always_xy=True)
    folder = Path(out_dir) / tid
    common = {"licence": LICENCE, "credit": f"© contribuitorii OpenStreetMap (ODbL); {CREDIT}", "separable": True,
              "retrieved": retrieved, "sources": _sources(retrieved, osm_src["date"])}
    method = f"{aerial.METHOD} (culoare), trees_green/1 (arbori, verde)"
    common_notes = f"Metoda: {method}. {POSITION_NOTE} Imaginea: {image_date}. {NOT_PUBLIC}"
    note_file = Path(out_dir) / f"{tid}.trees-validation.txt"      # the result of the hand check, written by the person who looked (brief 95 step 4)
    validation = validation or (note_file.read_text(encoding="utf-8").strip() if note_file.exists() else None)
    res = {}
    layers = [
        ("aerial-green", "Verdeață nemapată din ortofoto (zone verzi fără cartare OSM)", green_features((aerial_extra or {}).get("yard"), fwd, e0, n0, image_date),
         "Poligoane de vegetație pe care OSM nu o cartează (curți, maluri), simplificate cu circa 0,5 m; părți sub 20 m² eliminate. "
         "Id: hash al centroidului (6 zecimale) și al suprafeței; stabil între două rulări pe aceleași date."),
        ("aerial-roof-colour", "Culoarea acoperișurilor din ortofoto", roof_features(buildings, fwd, e0, n0, image_date),
         "Un punct pe clădire (punct reprezentativ al conturului OSM), numai acoperișuri cu culoare de încredere; clădirile fără id OSM și acoperișurile "
         "fără încredere sunt omise. coord_quality exact: punctul este un punct al unei clădiri OSM. Familia: roșu, brun, gri, deschis; "
         "Cod culoare este tonul familiei la rangul de luminozitate al acoperișului (aproximativ, nu o culoare măsurată)."),
        ("aerial-trees", "Arbori detectați în ortofoto", tree_features((aerial_extra or {}).get("trees") or [], fwd, e0, n0, image_date),
         "Coroane detectate (centru, diametru) care nu sunt deja arbori OSM (la peste 3 m de un punct OSM) și nu stau pe clădiri, drumuri sau păduri OSM. "
         + (validation or "Verificarea manuală: vezi raportul brief 95.")),
    ]
    for layer, title, feats, notes in layers:
        gj, meta = write_layer(folder, layer, tid, day, feats, {"title": title, **common, "notes": f"{notes} {common_notes}"})
        res[layer] = (gj, meta)
        log.info("aerial-export %s: %d features, %d bytes, %s", layer, meta["count"], meta["bytes"], gj)
    side = Path(out_dir) / f"aerial-stats.{tid}.json"      # for the picture and contact-sheet scripts: the shift and the field
    near = [[[round(x, 2), round(y, 2)] for x, y in p.exterior.coords] for b in buildings if abs(b.poly.centroid.x) < 400 and abs(b.poly.centroid.y) < 400
            for p in shapely.get_parts(b.poly) if p.geom_type == "Polygon"]       # the outlines near the centre, for the overview picture
    side.write_text(json.dumps({"e0": e0, "n0": n0, "crs": crs, "outlines": near,
                                "aerial": {k: v for k, v in st.items() if k in ("shift_m", "shift_field", "fit", "fetched", "image_date")}}))
    return res


def hook(out_dir, validation=None):
    """The function that `build.AERIAL_EXPORT_HOOK` takes."""
    def run(cfg, e0, n0, crs, osm_src, buildings, aerial_extra):
        if not cfg.get("_aerial"):
            raise ValueError("aerial-export needs `aerial: {roof_colour: true}` in town.yaml")
        return export(cfg, e0, n0, crs, osm_src, buildings, aerial_extra, out_dir, validation)
    return run
