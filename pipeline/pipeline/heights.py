"""Height chain: override, OSM height, OSM levels, EUBUCCO match, EUBUCCO area transfer, local type median, default.

The match rule comes from scripts/audit_heights.py: IoU >= 0.65 in EPSG:3035, unique in both directions.
"""
from collections import Counter, defaultdict
import json
import logging
import re
from pathlib import Path
from statistics import median

import numpy as np
from pyproj import Transformer
import pyarrow.compute as pc
import pyarrow.parquet as pq
import shapely
from shapely import STRtree
from shapely.ops import transform

from . import open_buildings
from .features import parse_levels, parse_number
from .roofs import is_flat

log = logging.getLogger("pipeline")

IOU_MIN = 0.65
LEVEL_M = 3.0          # metres per level (Brasov noise study, docs/height-sources.md)
ROOF_ALLOWANCE = 3.0   # most that a pitched roof from floor counts rises above its eave (levels x 3 m)
DEFAULT_M = 8.0
TOWER_DEFAULT_M = 15.0     # a small tower outline (lighthouse, tower, chimney) without a height tag (brief 24, rule 5; assumed)
MIN_TYPE_SAMPLE = 5
MIN_H, MAX_H = 3.0, 150.0
TAG_CHECK_MIN_M = 12.0     # `heights.tag_check`: lower tags stay (the raster error is about 1.5 m)
METHODS = ["override", "landmark_model", "osm_height", "osm_levels", "eubucco_estimate", "eubucco_area", "open_buildings", "default"]
# area-weighted transfer (brief 14)
TRANSFER_MIN_COVER = 0.5     # EUBUCCO polygons must cover at least this share of the outline
TRANSFER_MIN_PIECE_M2 = 1.0  # an overlap smaller than this is a sliver and gives no height
# A EUBUCCO polygon much larger than the outline is a merged block. Its height belongs to the whole block:
# the model's heights grow with the footprint (Brasov: 7 m below 100 m2, 17 m above 1500 m2). Such a polygon gives nothing.
TRANSFER_MAX_ROW_RATIO = 2.0
# EUBUCCO-only footprints (brief 14)
FILL_MAX_OVERLAP = 0.10      # a row that overlaps OSM buildings by more than this share of its area is not new
FILL_MIN_AREA_M2 = 15.0      # smaller machine outlines are sheds and noise
FILL_SIMPLIFY_M = 0.5        # machine outlines are jagged


def load_eubucco(path, bbox_3035):
    """EUBUCCO rows inside the bbox (EPSG:3035). Return a list of dicts with a shapely geometry."""
    x0, y0, x1, y1 = bbox_3035
    cols = ["id", "bbox", "geometry", "height", "height_source", "height_confidence_lower",
            "height_confidence_upper"]
    rows = []
    for batch in pq.ParquetFile(path).iter_batches(columns=cols, batch_size=65536):
        b = batch.column("bbox")
        keep = pc.and_(pc.and_(pc.greater_equal(b.field("xmax"), x0), pc.less_equal(b.field("xmin"), x1)),
                       pc.and_(pc.greater_equal(b.field("ymax"), y0), pc.less_equal(b.field("ymin"), y1)))
        batch = batch.filter(keep)
        if not len(batch):
            continue
        geoms = shapely.from_wkb(batch.column("geometry").to_pylist())
        for i, g in enumerate(geoms):
            h = batch.column("height")[i].as_py()
            lo, hi = batch.column("height_confidence_lower")[i].as_py(), batch.column("height_confidence_upper")[i].as_py()
            if g is None or not g.is_valid or g.area <= 0:
                continue
            # rows without a height stay in: they count in the uniqueness test (review F11) but never give a height
            no_height = h is None or float(h) <= 0
            rows.append({"id": batch.column("id")[i].as_py(), "geom": g, "height": None if no_height else float(h),
                         "source": batch.column("height_source")[i].as_py(),
                         "interval": [float(lo), float(hi)] if lo is not None and hi is not None else None})
    log.info("EUBUCCO: %d candidate rows in the crop, %d without a height", len(rows), sum(r["height"] is None for r in rows))
    return rows


def _unique_pairs(polys_3035, rows):
    """{index into polys_3035: row + iou} for pairs with IoU >= IOU_MIN that are unique in both directions."""
    tree = STRtree([r["geom"] for r in rows])
    left, right, hits = Counter(), Counter(), []
    for i, p in enumerate(polys_3035):
        for j in tree.query(p):
            g = rows[j]["geom"]
            common = p.intersection(g).area
            if common <= 0:
                continue
            iou = common / (p.area + g.area - common)
            if iou >= IOU_MIN:
                hits.append((i, j, iou))
                left[i] += 1
                right[j] += 1
    return {i: {**rows[j], "iou": iou} for i, j, iou in hits if left[i] == right[j] == 1}


def match_eubucco(polys_3035, rows):
    """Return {index into polys_3035: row} for matches that are unique in both directions.
    A row without a height takes part in the uniqueness test but never gives a height (review F11).
    `match_eubucco.stats` counts the outlines that the old rule (those rows dropped first) matched
    and the new rule does not."""
    if not rows or not polys_3035:
        match_eubucco.stats = {"matched": 0, "matched_by_old_rule": 0}
        return {}
    found = _unique_pairs(polys_3035, rows)
    matches = {i: r for i, r in found.items() if r["height"] is not None}
    old = _unique_pairs(polys_3035, [r for r in rows if r["height"] is not None])
    match_eubucco.stats = {"matched": len(matches), "matched_by_old_rule": len(old),
                           "lost_to_height_less_rows": len(set(old) - set(matches))}
    return matches


def transfer_heights(polys_3035, rows, max_row_ratio=TRANSFER_MAX_ROW_RATIO):
    """Area-weighted EUBUCCO height for outlines that have no one-to-one match.

    Only the overlap inside the outline counts: the EUBUCCO polygons are cut to the outline, so a
    neighbour or a courtyard gives nothing. The outline needs EUBUCCO polygons with a height that
    cover at least TRANSFER_MIN_COVER of its area (the union of the overlaps, so that overlapping
    rows are not counted twice). A polygon whose whole area exceeds `max_row_ratio` times the outline area is
    left out (merged block). The height is the mean of the row heights, weighted by the overlap area.
    Return {index: {height, ids, covered, spread_m, interval_m}}."""
    cands = [r for r in rows if r["height"] is not None]
    if not cands or not polys_3035:
        return {}
    tree = STRtree([r["geom"] for r in cands])
    out = {}
    for i, p in enumerate(polys_3035):
        if p.area <= 0:
            continue
        parts = []
        for j in tree.query(p):
            piece = p.intersection(cands[j]["geom"])
            if piece.area >= TRANSFER_MIN_PIECE_M2 and cands[j]["geom"].area <= max_row_ratio * p.area:
                parts.append((j, piece))
        if not parts:
            continue
        covered = shapely.union_all([g for _, g in parts]).area / p.area
        if covered < TRANSFER_MIN_COVER:
            continue
        w = np.array([g.area for _, g in parts])
        h = np.array([cands[j]["height"] for j, _ in parts])
        order = sorted(range(len(parts)), key=lambda k: str(cands[parts[k][0]]["id"]))
        out[i] = {"height": float((w * h).sum() / w.sum()), "covered": min(covered, 1.0),
                  "ids": [cands[parts[k][0]]["id"] for k in order],
                  "spread_m": [float(h.min()), float(h.max())],
                  "interval": None}
    return out


def eubucco_only(polys_3035, rows):
    """Indices into `rows` of EUBUCCO polygons that give a new building: a height, an area of at
    least FILL_MIN_AREA_M2, and an overlap with the OSM outlines of at most FILL_MAX_OVERLAP of the row area."""
    if not rows:
        return []
    osm_union = shapely.union_all(polys_3035) if polys_3035 else None
    keep = []
    for j, r in enumerate(rows):
        g = r["geom"]
        if r["height"] is None or g.area < FILL_MIN_AREA_M2:
            continue
        if osm_union is not None and g.intersection(osm_union).area > FILL_MAX_OVERLAP * g.area:
            continue
        keep.append(j)
    return keep


ROOF_OVERRIDE_SHAPES = ("cone", "pyramid", "hip", "gable", "flat")
ROOF_PITCH_RANGE = (20.0, 80.0)


def roof_override(osm, ov):
    """Brief 78: the reviewed roof of one outline, from the optional keys `roof_shape`, `roof_pitch_max_deg`, `roof_colour` of an
    override entry. Return a dict of the keys that are set, or None. A bad value raises: a reviewed value must not be dropped quietly."""
    out = {}
    if "roof_shape" in ov:
        if ov["roof_shape"] not in ROOF_OVERRIDE_SHAPES:
            raise ValueError(f"{osm}: roof_shape {ov['roof_shape']!r} is not one of {ROOF_OVERRIDE_SHAPES}")
        out["roof_shape"] = ov["roof_shape"]
    if "roof_pitch_max_deg" in ov:
        deg = float(ov["roof_pitch_max_deg"])
        if not ROOF_PITCH_RANGE[0] <= deg <= ROOF_PITCH_RANGE[1]:
            raise ValueError(f"{osm}: roof_pitch_max_deg {deg} is outside {ROOF_PITCH_RANGE}")
        out["roof_pitch_max_deg"] = deg
    if "roof_colour" in ov:
        c = str(ov["roof_colour"])
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            raise ValueError(f"{osm}: roof_colour {c!r} is not #rrggbb")
        out["roof_colour"] = c.lower()
    return out or None


def load_overrides(folder):
    path = Path(folder) / "heights.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def assign_heights(items, matches, overrides, finish=True, half_det=None, transfers=None, raster=None, tag_check=None):
    """Apply the chain. `raster`: {index: height} of open_buildings.heights, for a town without EUBUCCO. `transfers`: result of transfer_heights (None: the rule is off). `half_det`: half the side of the detailed square; an item whose representative
    point lies outside it is a context volume and is always flat, so it gets no roof allowance. `items`: list of dicts with keys osm, tags, poly (local). Mutates each item:
    height_m, eave_hint, levels, height_method, height_source. Items without a known height are
    returned in `pending`; with finish=True they receive the type median or the default."""
    if half_det is not None and not isinstance(half_det, (tuple, list)):
        half_det = (half_det, half_det)      # a number is a square; a pair is (half width, half depth), brief T09
    known_by_type, pending = defaultdict(list), []
    for k, it in enumerate(items):
        tags = it["tags"]
        ov = overrides.get(it["osm"])
        h_tag = parse_number(tags.get("height"))
        levels = parse_levels(tags.get("building:levels"))
        it.update(levels=levels, eave_hint=None)
        roof = roof_override(it["osm"], ov) if ov else None
        if roof:
            it["roof_ov"] = roof
        if ov and "height_m" in ov:       # an entry with roof keys only (brief 78) leaves the height chain alone
            it.update(height_m=float(ov["height_m"]), height_method="override",
                      height_source={"dataset": "towns overrides", "note": ov.get("note", "")})
            if ov.get("eave_m"):
                it["eave_hint"] = float(ov["eave_m"])
        elif h_tag and tag_check and raster and h_tag >= TAG_CHECK_MIN_M and raster.get(k, h_tag) < tag_check * h_tag:     # brief 159: the tag is about twice the measured height
            floors = (levels or 0) * LEVEL_M
            it.update(height_m=max(raster[k], floors), height_method="osm_levels" if floors > raster[k] else "open_buildings",
                      height_source={"dataset": "OpenStreetMap" if floors > raster[k] else "Open Buildings 2.5D",
                                     "rule": f"{open_buildings.RULE}; the OSM tag height={tags['height']} is rejected: the measured {raster[k]:g} m is less than {tag_check:g} of it"
                                             + (f"; {LEVEL_M:g} m for each of {levels:g} floors is higher" if floors > raster[k] else "")})
        elif h_tag and MIN_H <= h_tag <= MAX_H:
            it.update(height_m=h_tag, height_method="osm_height",
                      height_source={"dataset": "OpenStreetMap", "tag": f"height={tags['height']}"})
        elif levels and 0 < levels <= 60:
            rp = it["poly"].representative_point()
            context = half_det is not None and (abs(rp.x) > half_det[0] or abs(rp.y) > half_det[1])
            pitched = not context and not is_flat(it["poly"], tags)
            eave = levels * LEVEL_M
            it.update(height_m=eave + (ROOF_ALLOWANCE if pitched else 0.0), eave_hint=eave if pitched else None,
                      height_method="osm_levels",
                      height_source={"dataset": "OpenStreetMap", "tag": f"building:levels={tags['building:levels']}",
                                     "rule": f"{LEVEL_M:g} m per level" + (f", roof rises up to {ROOF_ALLOWANCE:g} m above the eave" if pitched else "")})
        elif k in matches:
            m = matches[k]
            it.update(height_m=m["height"], height_method="eubucco_estimate",
                      height_source={"dataset": "EUBUCCO v0.2", "id": m["id"], "iou": round(m["iou"], 3),
                                     "interval_m": m["interval"], "source": m["source"]})
        elif transfers and k in transfers:
            t = transfers[k]
            it.update(height_m=t["height"], height_method="eubucco_area",
                      height_source={"dataset": "EUBUCCO v0.2", "ids": t["ids"], "covered": round(t["covered"], 3),
                                     "spread_m": [round(v, 1) for v in t["spread_m"]],
                                     "rule": f"mean of the overlapping heights, weighted by the overlap area; "
                                             f"EUBUCCO covers at least {TRANSFER_MIN_COVER:.0%} of the outline"})
        elif raster and k in raster:
            it.update(height_m=raster[k], height_method="open_buildings", height_source={"dataset": "Open Buildings 2.5D", "rule": open_buildings.RULE})
        else:
            pending.append(it)
            continue
        it["height_m"] = float(np.clip(it["height_m"], MIN_H, MAX_H))
        known_by_type[tags.get("building", "yes")].append(it["height_m"])
    if not finish:
        return pending
    for it in pending:
        if it.get("small_tower"):
            it.update(height_m=TOWER_DEFAULT_M, height_method="default",
                      height_source={"dataset": "default", "rule": f"{TOWER_DEFAULT_M:g} m, small tower without a height tag"})
            continue
        kind = it["tags"].get("building", "yes")
        sample = known_by_type.get(kind, [])
        if len(sample) >= MIN_TYPE_SAMPLE:
            med = round(median(sample), 1)
            it.update(height_m=med, height_method="default",
                      height_source={"dataset": "local type median", "building": kind, "n": len(sample)})
        else:
            it.update(height_m=DEFAULT_M, height_method="default",
                      height_source={"dataset": "default", "rule": f"{DEFAULT_M:g} m, levels unknown"})
    return pending
