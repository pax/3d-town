"""Brief 62: shared loaders. Footprints (local metres, x east, y north), release records, photo, shift field.
Run with the pipeline venv, in pipeline/, PYTHONPATH set (see report)."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shift53_measure import load, BASE
from pipeline import aerial

OUT = Path("/Volumes/geana/NAS-devbox/3d-cities/work/shadow-62")


class Town:
    def __init__(self, tid):
        self.tid = tid
        self.cfg, self.rings, self.e0, self.n0 = load(tid)
        gain = (self.cfg.get("aerial") or {}).get("grade", {}).get("gain")
        aerial.GRADE.pop(tid, None)
        if gain:
            aerial.GRADE[tid] = gain
        self.o = aerial.Ortho(tid)
        m = json.loads((BASE / tid / "manifest.json").read_text())
        self.field = aerial.ShiftField.from_stats(m["stats"]["aerial"].get("shift_field"))
        self.shift = m["stats"]["aerial"]["shift_m"]
        self.b = json.loads((BASE / tid / "buildings.json").read_text())["buildings"]
        self.gray = (self.o.rgb.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32))

    def shift_at(self, x, y):
        if self.field:
            return self.field.at(x, y)
        return np.full(np.shape(x), self.shift[0]), np.full(np.shape(x), self.shift[1])

    def px(self, x, y):
        """local metres (x east, y north) -> float (col, row) of the photo, no shift"""
        return self.o.to_px(self.e0 + np.asarray(x), self.n0 + np.asarray(y))

    def sample(self, img, x, y):
        from scipy import ndimage
        c, r = self.px(x, y)
        return ndimage.map_coordinates(img, [np.asarray(r) - 0.5, np.asarray(c) - 0.5], order=1, mode="nearest")

    def crop(self, x0, y0, x1, y1):
        c0, r0 = self.px(x0, y1); c1, r1 = self.px(x1, y0)
        c0, r0, c1, r1 = int(c0), int(r0), int(c1), int(r1)
        return self.o.rgb[r0:r1, c0:c1]


def load_items(tid):
    """Outline items with osm id: list of dict(osm, poly) in local metres (same filter as scripts/shift53_measure.load)."""
    import glob, yaml
    from pipeline import build
    from pipeline.features import read_osm, split_features
    from shift53_measure import ROOT
    cfg = yaml.safe_load((ROOT / f"towns/{tid}/town.yaml").read_text())
    half = cfg["size_m"] / 2 + cfg["buffer_m"]
    crop = max(glob.glob(f"/Volumes/geana/NAS-devbox/3d-cities/work/{tid}/crop-*.osm"), key=lambda p: Path(p).stat().st_size)
    raw = read_osm(crop, cfg["centre"]["lon"], cfg["centre"]["lat"], "EPSG:3844")
    feats = split_features(raw, half, forest=bool(cfg.get("forest")), wall_polygons=bool(cfg.get("tile_m") and cfg.get("walls")))
    outlines, attached, orphans = build._make_items(feats, half)
    return outlines + orphans


def sun_dir(az_deg):
    """Unit vector (east, north) towards the sun for compass azimuth az_deg; the shadow goes the other way."""
    a = np.radians(az_deg)
    return np.array([np.sin(a), np.cos(a)])


def match_records(T, items):
    """Attach the release record to each item: same osm id and the record centroid (x, -z) nearest to the item's representative point.
    Return list of (item, fid, rec, dist_m) for the items that match within 3 m (inside the polygon counts as 0)."""
    from shapely.geometry import Point
    by = {}
    for fid, v in T.b.items():
        by.setdefault(v["osm"], []).append((fid, v))
    out = []
    for it in items:
        cands = by.get(it["osm"] if isinstance(it["osm"], str) else str(it["osm"]), [])
        if not cands:
            continue
        best = None
        for fid, v in cands:
            p = Point(v["centroid"][0], -v["centroid"][1])
            d = 0.0 if it["poly"].contains(p) else it["poly"].distance(p)
            if best is None or d < best[0]:
                best = (d, fid, v)
        if best[0] <= 3.0:
            out.append((it, best[1], best[2], best[0]))
    return out
