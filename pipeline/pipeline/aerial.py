"""Aerial stage (brief 36, docs/specs/aerial-extractor.md): pinned orthophoto windows, alignment to the OSM outlines, roof colour.

Two separate steps:
- `fetch_town` (command `python -m pipeline aerial-fetch towns/<id>/town.yaml`) asks the MApN display service for the scene window,
  one request at a time, and pins the files. It is the only code that touches the network.
- `apply_roof_colour` (called by the build when `aerial: {roof_colour: true}` is set) reads the pinned files only.
With the switch off, nothing here runs and a build is byte-identical to a build without this module.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
import math
import os
import time
from types import SimpleNamespace

import numpy as np
from PIL import Image
import shapely
from scipy import ndimage

from . import fetch
from .features import to_local_transformer

log = logging.getLogger("pipeline")

DATASET = "MApN AIGA Ortoimagini (RGBS42S70)"
SERVICE = "https://inspire.geomil.ro/network/rest/services/Ortofoto/RGBS42S70/MapServer"
IMAGE_DATE = "2017-2020"
PX_M = 0.5                  # pixel size of the pinned files; the service holds about 0.5 m of real detail (report 35)
MAX_PX = 4096               # service limit for one export call
DEFAULT_MARGIN_M = 50.0     # window margin beyond the scene square (the fit and the edge roofs need it)
LICENCE = "CC BY 4.0 (dataset 'Ortoimagini scara 1:5000 pentru teritoriul Romaniei', data.gov.ro); the service itself states no licence"
CREDIT = "Ortoimagini © Agenția de Informații Geospațiale a Apărării (MApN), CC BY 4.0"
CLIENT = "town-pipeline/1.0"
PAUSE_S = 3.0               # between two requests


@dataclass(frozen=True)
class Provider:
    """An orthophoto service (contract v2.71). The id of a pinned set is `<town>` for the MApN service, `<provider>/<town>` for another one."""
    key: str
    dataset: str
    service: str
    image_date: str
    licence: str
    credit: str
    max_px: int
    bbox_key: str           # name of the window in SOURCES.json
    request: str            # the export call after the service URL
    licence_url: str = ""
    caveat: str = ""


MAPN = Provider("mapn-rgbs42s70", DATASET, SERVICE, IMAGE_DATE, LICENCE, CREDIT, MAX_PX, "bbox_epsg3844",
                "/export?bbox={bbox}&bboxSR={sr}&imageSR={sr}&size={w},{h}&format=png24&f=image")
# Yogyakarta (owner, 2026-12-29: use it with a credit). The service and the catalogue state no licence.
BIG = Provider("big-ctsrt-2015", "BIG Citra Tegak Satelit Resolusi Tinggi, Jawa Tengah dan DIY",
               "https://geoservices.big.go.id/raster/rest/services/IMAGERY/CTSRT_2015_JAWA_TENGAH/ImageServer", "2013-2015",
               "none stated by the publisher (public service, copyright text 'Badan Informasi Geospasial'); used with a credit on the owner's decision of 2026-12-29",
               "Citra satelit © Badan Informasi Geospasial (BIG), Indonesia", 2048, "bbox",
               "/exportImage?bbox={bbox}&bboxSR={sr}&imageSR={sr}&size={w},{h}&format=png24&interpolation=RSP_BilinearInterpolation&f=image",
               caveat="serviciul este public, dar editorul nu declară o licență")
PROVIDERS = {p.key: p for p in (MAPN, BIG)}


def provider(town_id):
    head, _, town = town_id.rpartition("/")
    if head and head not in PROVIDERS:
        raise ValueError(f"unknown orthophoto provider {head!r} in aerial.source {town_id!r}; known: {', '.join(PROVIDERS)}")
    return PROVIDERS[head] if head else MAPN


def pin_name(town_id, file):
    return f"{provider(town_id).key}-{town_id.rpartition('/')[2]}-{file}"


def source_dir(town_id):
    return fetch.SOURCES / provider(town_id).key / town_id.rpartition("/")[2]


def source_id(cfg):
    """Name of the pinned set (folder and SOURCES.json keys): the town id, or `aerial.source` when a town needs a second window (brief 101)."""
    return (cfg.get("aerial") or {}).get("source") or cfg["id"]


def window_bbox(cfg, e0, n0):
    """EPSG:3844 window (xmin, ymin, xmax, ymax) of the fetch: the scene (a square, or a rectangle when `size_m` is a pair) plus the margin, on a 0.5 m pixel grid."""
    margin = cfg["buffer_m"] + float((cfg.get("aerial") or {}).get("margin_m", DEFAULT_MARGIN_M))
    sx, sy = (cfg["size_m"] if isinstance(cfg["size_m"], (list, tuple)) else (cfg["size_m"], cfg["size_m"]))
    nx, ny = (2 * math.ceil((s / 2 + margin) / PX_M) for s in (sx, sy))       # pixels per side (even), from the centre outwards
    xmin, ymin = round(e0 / PX_M) * PX_M - nx / 2 * PX_M, round(n0 / PX_M) * PX_M - ny / 2 * PX_M
    return xmin, ymin, xmin + nx * PX_M, ymin + ny * PX_M


def pieces(bbox, max_px=MAX_PX):
    """Cut the window into the fewest equal pieces of at most `max_px` pixels a side (columns and rows count separately for a rectangle).
    Return [(r, c, (xmin, ymin, xmax, ymax), w, h)]."""
    xmin, ymin, xmax, ymax = bbox
    nx, ny = int(round((xmax - xmin) / PX_M)), int(round((ymax - ymin) / PX_M))
    kx, ky = math.ceil(nx / max_px), math.ceil(ny / max_px)
    ex = [round(i * nx / kx) for i in range(kx + 1)]          # pixel edges
    ey = [round(i * ny / ky) for i in range(ky + 1)]
    out = []
    for r in range(ky):                                        # r from the north
        for c in range(kx):
            x0, x1 = xmin + ex[c] * PX_M, xmin + ex[c + 1] * PX_M
            y1, y0 = ymax - ey[r] * PX_M, ymax - ey[r + 1] * PX_M
            out.append((r, c, (x0, y0, x1, y1), ex[c + 1] - ex[c], ey[r + 1] - ey[r]))
    return out


def _piece_url(bbox, w, h, prov=MAPN, sr="3844"):
    return prov.service + prov.request.format(bbox=",".join(f"{v:.2f}" for v in bbox), sr=sr, w=w, h=h)


def fetch_town(town_yaml, max_bytes=300_000_000):
    """Fetch and pin the window of one town. One request at a time, a generic client name, no data about the user.
    Never request the national zip files: the server ignores range requests and sends 10 GB."""
    import requests
    import yaml
    from pathlib import Path
    cfg = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))
    tid = source_id(cfg)
    prov, crs = provider(tid), cfg.get("crs", "EPSG:3844")
    if prov is MAPN and crs != "EPSG:3844":
        raise ValueError("the MApN service covers Romania in EPSG:3844: another crs needs `aerial.source: <provider>/<town>`")
    _, e0, n0 = to_local_transformer(cfg["centre"]["lon"], cfg["centre"]["lat"], *([] if crs == "EPSG:3844" else [crs]))
    bbox = window_bbox(cfg, e0, n0)
    folder = source_dir(tid)
    folder.mkdir(parents=True, exist_ok=True)
    parts = pieces(bbox, prov.max_px)
    kept = _pinned_window(tid, folder, bbox, parts)
    if kept is not None:
        return kept
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    index, total, requests_made = [], 0, 0
    for r, c, bb, w, h in parts:
        name = f"p{r}_{c}.png"
        path = folder / name
        url = _piece_url(bb, w, h, prov, crs.split(":")[1])
        if not path.exists():
            if requests_made:
                time.sleep(PAUSE_S)
            log.info("request %s (%d x %d px)", name, w, h)
            part = path.with_name(f".{name}.{os.getpid()}.part")
            with requests.get(url, headers={"User-Agent": CLIENT}, timeout=300, stream=True) as resp:
                resp.raise_for_status()
                if not resp.headers.get("Content-Type", "").startswith("image/"):
                    raise RuntimeError(f"the service answered {resp.headers.get('Content-Type')}, not an image: {resp.text[:200]}")
                with open(part, "wb") as f:
                    for chunk in resp.iter_content(1 << 20):
                        total += len(chunk)
                        if total > max_bytes:
                            raise RuntimeError("fetch stopped: over the byte limit")
                        f.write(chunk)
            with Image.open(part) as im:
                if im.size != (w, h):
                    raise RuntimeError(f"{name}: size {im.size}, expected {(w, h)}")
            part.replace(path)
            requests_made += 1
        entry = {"url": url, "date": date, "last_modified": None, "sha256": fetch.sha256(path), "bytes": path.stat().st_size,
                 "licence": prov.licence, prov.bbox_key: list(bb), "size_px": [w, h]}
        entry = fetch.pin(fetch.SOURCES / "SOURCES.json", pin_name(tid, name), entry)
        index.append({"file": name, "r": r, "c": c, "bbox": list(bb), "w": w, "h": h, "sha256": entry["sha256"], "bytes": entry["bytes"]})
    (folder / "index.json").write_text(json.dumps({"town": tid, "px_m": PX_M, "crs": crs, "bbox": list(bbox), "pieces": index},
                                                  indent=1) + "\n")
    (folder / "SHA256SUMS").write_text("".join(f"{p['sha256']}  {p['file']}\n" for p in index))
    (folder / "README.md").write_text(_readme(tid, bbox, index, date) if prov is MAPN else _readme_other(prov, tid, crs, bbox, index, date))
    log.info("%s: %d pieces, %d requests, %d bytes", tid, len(index), requests_made, sum(p["bytes"] for p in index))
    return index


def _same_window(a, b):
    return len(a) == len(b) and all(abs(x - y) < 1e-6 for x, y in zip(a, b))


def _pinned_window(tid, folder, bbox, parts):
    """Brief 67: a piece file is named by row and column, so it must never get a new bbox. Compare each existing file with its pin.
    All equal: return None (go on). Some differ and the old window covers the new one: keep the old index.json and return its pieces.
    Some differ and the old window does not cover: stop with an error."""
    registry = fetch._read(fetch.SOURCES / "SOURCES.json")
    bad = []
    for r, c, bb, w, h in parts:
        name = f"p{r}_{c}.png"
        if not (folder / name).exists():
            continue
        entry = registry.get(pin_name(tid, name))
        if entry is None or not _same_window(entry[provider(tid).bbox_key], bb) or list(entry["size_px"]) != [w, h]:
            bad.append(name)
    if not bad:
        return None
    idx_path = folder / "index.json"
    old = json.loads(idx_path.read_text()) if idx_path.exists() else None
    if old:
        o, n = old["bbox"], bbox
        if o[0] <= n[0] and o[1] <= n[1] and o[2] >= n[2] and o[3] >= n[3]:
            log.info("%s: the pinned window %s covers the new scene window %s; the pinned window is reused, index.json is unchanged",
                     tid, o, list(n))
            return old["pieces"]
    raise RuntimeError(f"{tid}: the pinned orthophoto ({', '.join(bad)} in {folder}) does not fit the requested window {list(bbox)}; "
                       f"pinned window: {old['bbox'] if old else 'unknown (no index.json)'}. A pinned piece never changes its coordinates. "
                       f"To fetch a new window, move the old folder aside: `mv {folder} {folder}.old-$(date +%F)`, then run "
                       f"`python -m pipeline aerial-fetch towns/{tid}/town.yaml` again (the pins of the old files stay in SOURCES.json).")


def _readme_other(prov, tid, crs, bbox, index, date):
    return f"""# {prov.dataset}: window of {tid}

- Fetched: {date}, one request at a time, User-Agent `{CLIENT}`, no login, no token. {len(index)} piece(s) of at most {prov.max_px} px.
- Service: `{prov.service}`. The exact URL of each piece is in `SOURCES.json` (`{pin_name(tid, '<file>')}`) and in `pipeline/sources.lock.json`.
- Window ({crs}): {', '.join(f'{v:.1f}' for v in bbox)}; pixel {PX_M} m. Imagery of {prov.image_date}.
- Licence: {prov.licence}.
- Credit: {prov.credit}
"""


def _readme(tid, bbox, index, date):
    return f"""# MApN / AIGA orthophoto, display service `Ortofoto/RGBS42S70`: window of {tid} (brief 36)

- Fetched: {date}, one request at a time, User-Agent `{CLIENT}`, no login, no token. {len(index)} piece(s) of at most {MAX_PX} px.
- Service: `{SERVICE}` (ArcGIS cached map service, EPSG:3844).
- Request: `.../export?bbox=<xmin,ymin,xmax,ymax>&bboxSR=3844&imageSR=3844&size=<w>,<h>&format=png24&f=image`; the exact URL of each
  piece is in `SOURCES.json` (`mapn-rgbs42s70-{tid}-<file>`) and in `pipeline/sources.lock.json`.
- Window (EPSG:3844): {', '.join(f'{v:.1f}' for v in bbox)}; pixel {PX_M} m. The files tile the window; `index.json` holds the bbox of each.
- Date of the imagery: not in the service. The web map that shows it says "Ortofotoimagini perioada {IMAGE_DATE}" (item 6ac3540f196f450d992d3afbe2373902 on gis.geomil.ro).
- Licence: the data.gov.ro dataset "Ortoimagini scara 1:5000 pentru teritoriul Romaniei" (publisher MApN / AIGA) is CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/) and lists the web map of this service as its resource "Aplicatie de vizualizare Ortoimagini".
  **Caveat: the service itself states no licence** (copyrightText empty, no terms page found). The link to the dataset is the only licence basis.
- Credit: {CREDIT}
- Detail: about 0.5 m of real detail (brief 35). Do not request the national zip files: the server ignores range requests and sends 10 GB.
"""


# ---------------------------------------------------------------------------------------------------------------------
# Read the pinned window


GRADE = {}      # town id -> [gain red, green, blue] (brief 50): set by `apply_roof_colour` from `aerial.grade.gain`; every reader of the window sees it


HAZE = {}       # town id -> ([red, green, blue], grid or None): the haze light that `aerial.grade.haze` subtracts before the gain, and its slow change over the window (v2.71)


def set_grade(town_id, grade):
    """`aerial.grade` of town.yaml: `gain`, and `haze` (only with `gain`) with its `haze_map` (the content of the file: {"grid": [row from the north][column][3]})."""
    GRADE.pop(town_id, None)
    HAZE.pop(town_id, None)
    if grade and grade.get("gain"):
        GRADE[town_id] = [float(v) for v in grade["gain"]]
        if grade.get("haze"):
            grid = grade.get("haze_map")
            HAZE[town_id] = ([float(v) for v in grade["haze"]], np.array(grid["grid"], np.float32) if grid else None)
    elif grade and grade.get("haze"):
        raise ValueError("aerial.grade.haze needs aerial.grade.gain")


def _grid_weights(n, start, count, total):
    """(count, n) weights of the bilinear read of `n` cells over `total` pixels, at the pixels start .. start + count."""
    at = np.clip((np.arange(start, start + count) + 0.5) * n / total - 0.5, 0, n - 1)
    lo = np.minimum(at.astype(int), max(n - 2, 0))
    w = np.zeros((count, n), np.float32)
    w[np.arange(count), lo] = 1 - (at - lo)
    if n > 1:
        w[np.arange(count), lo + 1] = at - lo
    return w


def _dehaze(rgb, haze, gain, c0=0, r0=0, size=None):
    """(pixel - haze) * gain for each channel. `haze`: (three numbers, grid or None). With a grid, `rgb` starts at the pixel (c0, r0) of a window of `size` (width, height)."""
    haze, grid = haze
    out = np.empty_like(rgb)
    if grid is not None:
        h, w = rgb.shape[:2]
        across = _grid_weights(grid.shape[1], c0, w, size[0]).T
        for a in range(0, h, 256):
            b = min(h, a + 256)
            down = _grid_weights(grid.shape[0], r0 + a, b - a, size[1])
            for i in range(3):
                out[a:b, :, i] = np.clip(np.rint((rgb[a:b, :, i] - (haze[i] + down @ grid[..., i] @ across)) * np.float32(gain[i])), 0, 255)
        return out
    for i in range(3):
        out[..., i] = np.clip(np.rint((np.arange(256) - haze[i]) * gain[i]), 0, 255).astype(np.uint8)[rgb[..., i]]
    return out


class Ortho:
    """The pinned window of a town as one array. `rgb[row, col]`; pixel centres at +0.5; EPSG:3844 `xmin`, `ymax` at the north-west corner."""

    def __init__(self, town_id):
        folder = source_dir(town_id)
        idx_path = folder / "index.json"
        if not idx_path.exists():
            raise RuntimeError(f"no pinned orthophoto for {town_id}: run `python -m pipeline aerial-fetch towns/{town_id}/town.yaml` "
                               f"(a build never fetches); expected {idx_path}")
        idx = json.loads(idx_path.read_text())
        registry = fetch._read(fetch.SOURCES / "SOURCES.json")
        self.xmin, self.ymin, self.xmax, self.ymax = idx["bbox"]
        self.px = idx["px_m"]
        w, h = round((self.xmax - self.xmin) / self.px), round((self.ymax - self.ymin) / self.px)
        self.rgb = np.zeros((h, w, 3), np.uint8)
        self.files, self.pins = [], []
        for p in idx["pieces"]:
            path = folder / p["file"]
            if not path.exists():
                raise RuntimeError(f"pinned file missing: {path}; run `python -m pipeline aerial-fetch towns/{town_id}/town.yaml`")
            digest = fetch.sha256(path)
            name = pin_name(town_id, p["file"])
            entry = registry.get(name)
            if digest != p["sha256"] or entry is None or entry["sha256"] != digest:
                raise RuntimeError(f"{path}: sha256 {digest} does not match index.json / SOURCES.json")
            if not _same_window(entry[provider(town_id).bbox_key], p["bbox"]) or list(entry["size_px"]) != [p["w"], p["h"]]:
                raise RuntimeError(f"{path}: bbox/size in index.json ({p['bbox']}, {p['w']}x{p['h']}) differ from SOURCES.json "
                                   f"({entry[provider(town_id).bbox_key]}, {entry['size_px']})")
            fetch.pin(fetch.SOURCES / "SOURCES.json", name, entry)       # copy the pin into sources.lock.json when it is missing
            c0, r0 = round((p["bbox"][0] - self.xmin) / self.px), round((self.ymax - p["bbox"][3]) / self.px)
            with Image.open(path) as im:
                self.rgb[r0:r0 + p["h"], c0:c0 + p["w"]] = np.asarray(im.convert("RGB"))
            self.files.append(f"{town_id}/{p['file']}#sha256:{digest[:12]}")
            self.pins.append((p["file"], digest))
        gain, haze = GRADE.get(town_id), HAZE.get(town_id)
        if haze:
            self.rgb = _dehaze(self.rgb, haze, gain, size=(w, h))
        elif gain:      # a flight with a colour cast: a fixed gain for each channel, set in town.yaml with its measurement (no pixel file changes)
            self.rgb = np.clip(np.rint(self.rgb * np.array(gain, np.float32)), 0, 255).astype(np.uint8)
        self.date = min((registry[pin_name(town_id, p["file"])]["date"] for p in idx["pieces"]))

    def to_px(self, x, y):
        """Local metres plus the origin offsets are the caller's: this takes EPSG:3844 east, north and gives float (col, row)."""
        return (np.asarray(x) - self.xmin) / self.px, (self.ymax - np.asarray(y)) / self.px


# ---------------------------------------------------------------------------------------------------------------------
# Alignment (spec section 3, point 3)

FIT_RANGE_M = 5.0           # search +-5 m
FIT_STEP_M = 0.25
FIT_MIN_RATIO = 1.05        # trust rule: the best gradient must beat the zero shift by 5 %
FIT_MIN_SHARP = 1.08        # or the best gradient must beat the mean of the search cells 3 m or more away by 8 % (brief 50). Measured: nine towns
                            # 1.107 to 1.376; outlines moved 90 to 220 m (no real match) 1.010 to 1.033. A true shift near zero cannot beat the zero shift.
FIT_SHARP_FAR_M = 3.0
FIT_MAX_POINTS = 60000
FIT_MAX_HEIGHT_M = 15.0     # a tall building leans in the image: its outline does not meet its roof edge (assumed)


def _gradient(ortho):
    gray = ortho.rgb.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    g = ndimage.gaussian_filter(gray, 0.7)
    return np.hypot(ndimage.sobel(g, 0), ndimage.sobel(g, 1))


def _search(grad, ortho, P, rng_m=FIT_RANGE_M, step=FIT_STEP_M, prior=None, pull=0.0):
    """The shift search of brief 34 on the points P (EPSG:3844, N x 2): coarse grid of 0.5 m, fine grid around the best cell. Return
    (dx, dy, ratio against the zero shift, sharpness, best shift on the border of the search). With `prior` (dx, dy) and `pull` (brief 56)
    the best cell maximises gradient * (1 - pull * distance from the prior in metres); ratio and sharpness stay raw."""
    key = (lambda g: g[0]) if not pull else (lambda g: g[0] * (1.0 - pull * math.hypot(g[1] - prior[0], g[2] - prior[1])))
    def score(dx, dy):
        c, r = ortho.to_px(P[:, 0] + dx, P[:, 1] + dy)
        return float(ndimage.map_coordinates(grad, [r - 0.5, c - 0.5], order=1, mode="nearest").mean())

    coarse = np.arange(-rng_m, rng_m + 1e-9, 0.5)
    grid = [(score(dx, dy), dx, dy) for dy in coarse for dx in coarse]
    best = max(grid, key=key)
    far = [g[0] for g in grid if math.hypot(g[1] - best[1], g[2] - best[2]) >= FIT_SHARP_FAR_M]
    sharp = best[0] / float(np.mean(far)) if far and np.mean(far) > 0 else 1.0
    fine = [(score(best[1] + a, best[2] + b), best[1] + a, best[2] + b)
            for a in np.arange(-0.75, 0.76, step) for b in np.arange(-0.75, 0.76, step)]
    s, dx, dy = max(fine, key=key)
    s0 = score(0.0, 0.0)
    ratio = s / s0 if s0 > 0 else 1.0
    return dx, dy, ratio, sharp, abs(dx) > rng_m - 0.5 or abs(dy) > rng_m - 0.5


def fit_shift(ortho, rings, e0, n0, step=FIT_STEP_M, rng_m=FIT_RANGE_M):
    """Shift (east, north) in metres that the OSM outlines (local coordinates; `rings`: shapely rings) take to meet the image edges: the
    shift with the strongest mean gradient along the outlines (method of brief 34). The result is a dict; `trusted` is False when the
    gain over the zero shift is under 5 % or the best shift lies on the border of the search: then the caller uses zero."""
    grad = _gradient(ortho)
    pts = []
    for ring in rings:
        d = np.arange(0.0, ring.length, 1.0)
        pts.append(shapely.get_coordinates(shapely.line_interpolate_point(ring, d)))
    P = np.vstack(pts) + [e0, n0]
    inside = ((P[:, 0] > ortho.xmin + 15) & (P[:, 0] < ortho.xmax - 15) & (P[:, 1] > ortho.ymin + 15) & (P[:, 1] < ortho.ymax - 15))
    P = P[inside]
    if len(P) > FIT_MAX_POINTS:
        P = P[np.linspace(0, len(P) - 1, FIT_MAX_POINTS).astype(int)]
    if len(P) < 500:
        return {"dx": 0.0, "dy": 0.0, "ratio": 1.0, "points": int(len(P)), "trusted": False, "reason": "too few outline points"}

    dx, dy, ratio, sharp, edge = _search(grad, ortho, P, rng_m, step)
    by_ratio = ratio >= FIT_MIN_RATIO
    trusted = (by_ratio or sharp >= FIT_MIN_SHARP) and not edge
    out = {"dx": round(float(dx), 2), "dy": round(float(dy), 2), "ratio": round(ratio, 3), "points": int(len(P)), "trusted": bool(trusted),
           "reason": None if trusted else ("shift on the border of the search" if edge else
                                           f"gradient ratio {ratio:.3f} under {FIT_MIN_RATIO} and sharpness {sharp:.3f} under {FIT_MIN_SHARP}"),
           "sharpness": round(sharp, 3)}
    if trusted and not by_ratio:
        out["accepted_by"] = "sharpness"          # only then the manifest shows the new fields: the bytes of a town the old rule accepts stay as they were
    return out


# Shift field (brief 53, changed in brief 56): the best shift drifts across a scene (measured 2 to 6 m) and in Timișoara it jumps by 8 to 11 m
# along a wobbly line (the lean of roofs away from the nadir of two photo frames, assumed). One shift for each block of about FIELD_BLOCK_M,
# bilinear between the block centres. A block shift is used when it passes the trust rule of brief 50. The search window is FIELD_RANGE_M and
# the search leans towards the scene shift (FIELD_PULL): without the lean, parallel streets give false peaks 4 to 8 m away (Sibiu). A block
# that stands out from its accepted neighbours is refused, unless one of them agrees with it (FIELD_SUPPORT_M): then it is a jump with a
# second block on its side, not a false peak. A refused block takes the mean of the neighbours that lie within 3 m of its nearest accepted
# neighbour (its own side of a jump); the scene shift when it has fewer than two. A scene whose accepted block shifts all lie within
# FIELD_NEAR_M of the scene shift gets no field: the build then runs the single shift of today, byte for byte.

FIELD_BLOCK_M = 150.0
FIELD_MIN_POINTS = 400      # outline points in a block (1 per metre of outline) for its own fit
FIELD_RANGE_M = 10.0        # search window of a block fit (the scene fit keeps FIT_RANGE_M)
FIELD_PULL = 0.02           # share of the gradient that one metre from the scene shift costs (0.03 already hurts Timișoara; 0.01 lets Sibiu alias)
FIELD_OUTLIER_M = 3.0       # a block shift this far (east or north) from the median of its accepted neighbours is refused ...
FIELD_SUPPORT_M = 2.0       # ... unless an accepted neighbour lies within this distance (east and north) of it
FIELD_SIDE_M = 3.0
FIELD_NEAR_M = 0.5


class ShiftField:
    """Shift (east, north) in metres as a smooth function of the local position: bilinear between the block centres, constant outside."""

    def __init__(self, minx, miny, cw, ch, dx, dy):
        self.minx, self.miny, self.cw, self.ch = float(minx), float(miny), float(cw), float(ch)
        self.dx, self.dy = np.asarray(dx, float), np.asarray(dy, float)      # [row (south to north), column]

    def at(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        shape = np.broadcast(x, y).shape
        idx = [np.atleast_1d((y - self.miny) / self.ch - 0.5), np.atleast_1d((x - self.minx) / self.cw - 0.5)]
        return tuple(ndimage.map_coordinates(a, idx, order=1, mode="nearest").reshape(shape) for a in (self.dx, self.dy))

    def to_stats(self):
        return {"origin_m": [self.minx, self.miny], "cell_m": [round(self.cw, 2), round(self.ch, 2)],
                "dx": self.dx.round(2).tolist(), "dy": self.dy.round(2).tolist()}

    @classmethod
    def from_stats(cls, d):
        return cls(d["origin_m"][0], d["origin_m"][1], d["cell_m"][0], d["cell_m"][1], d["dx"], d["dy"]) if d else None


def fit_field(ortho, rings, e0, n0, scene, trace=None):
    """The shift field of a scene, or None when it would add nothing. `scene`: (dx, dy) of the scene fit. `trace`: optional list that
    receives one dict for each block (for the measurement)."""
    P = np.vstack([shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(0.0, r.length, 1.0))) for r in rings])
    minx, miny = P.min(0)
    maxx, maxy = P.max(0)
    nx, ny = max(2, round((maxx - minx) / FIELD_BLOCK_M)), max(2, round((maxy - miny) / FIELD_BLOCK_M))
    cw, ch = (maxx - minx) / nx, (maxy - miny) / ny
    G = P + [e0, n0]
    inside = ((G[:, 0] > ortho.xmin + 15) & (G[:, 0] < ortho.xmax - 15) & (G[:, 1] > ortho.ymin + 15) & (G[:, 1] < ortho.ymax - 15))
    P, G = P[inside], G[inside]
    grad = _gradient(ortho)
    acc = np.full((ny, nx, 2), np.nan)
    info = {}
    for j in range(ny):
        for i in range(nx):
            m = (P[:, 0] >= minx + i * cw) & (P[:, 0] < minx + (i + 1) * cw + (i == nx - 1) * 1e-6) & \
                (P[:, 1] >= miny + j * ch) & (P[:, 1] < miny + (j + 1) * ch + (j == ny - 1) * 1e-6)
            Pb = G[m]
            if len(Pb) < FIELD_MIN_POINTS:
                info[j, i] = {"points": int(len(Pb)), "why": "few points"}
                continue
            if len(Pb) > 20000:
                Pb = Pb[np.linspace(0, len(Pb) - 1, 20000).astype(int)]
            dx, dy, ratio, sharp, edge = _search(grad, ortho, Pb, rng_m=FIELD_RANGE_M, prior=scene, pull=FIELD_PULL)
            ok = (ratio >= FIT_MIN_RATIO or sharp >= FIT_MIN_SHARP) and not edge
            info[j, i] = {"points": int(len(Pb)), "dx": dx, "dy": dy, "ratio": ratio, "sharp": sharp, "why": None if ok else "not trusted"}
            if ok:
                acc[j, i] = (dx, dy)
    raw = acc.copy()
    for j in range(ny):      # a block that stands out from its accepted neighbours, with none that agrees, is refused (decided on the first pass)
        for i in range(nx):
            if np.isnan(raw[j, i, 0]):
                continue
            nb = np.array([raw[b, a] for b in range(max(j - 1, 0), min(j + 2, ny)) for a in range(max(i - 1, 0), min(i + 2, nx))
                           if (a, b) != (i, j) and not np.isnan(raw[b, a, 0])])
            if len(nb) >= 2 and np.any(np.abs(raw[j, i] - np.median(nb, 0)) > FIELD_OUTLIER_M) and not np.any(np.all(np.abs(nb - raw[j, i]) <= FIELD_SUPPORT_M, axis=1)):
                acc[j, i] = np.nan
                info[j, i]["why"] = "outlier"
    ok = ~np.isnan(acc[..., 0])
    full = np.empty_like(acc)
    for j in range(ny):
        for i in range(nx):
            if ok[j, i]:
                full[j, i] = acc[j, i]
                continue
            pos = [(b, a) for b in range(max(j - 1, 0), min(j + 2, ny)) for a in range(max(i - 1, 0), min(i + 2, nx)) if ok[b, a]]
            nb = np.array([acc[b, a] for b, a in pos])
            if len(nb) >= 2:      # the neighbours on the side of the nearest one: across a jump the mean of both sides would fit neither
                nearest = nb[int(np.argmin([math.hypot(b - j, a - i) for b, a in pos]))]
                nb = nb[np.all(np.abs(nb - nearest) <= FIELD_SIDE_M, axis=1)]
            full[j, i] = nb.mean(0) if len(nb) >= 2 else scene
    if trace is not None:
        for (j, i), d in info.items():
            trace.append({"i": i, "j": j, "cx": minx + (i + 0.5) * cw, "cy": miny + (j + 0.5) * ch, **d, "used": [float(v) for v in full[j, i]]})
    if not ok.any() or np.abs(acc[ok] - np.asarray(scene)).max() <= FIELD_NEAR_M:
        return None
    return ShiftField(minx, miny, cw, ch, full[..., 0], full[..., 1])


# ---------------------------------------------------------------------------------------------------------------------
# Shift field of the ground photo (brief 109, `aerial: {ground_shift: field}`). The field of the roof stage above jumps between blocks; a photo warped
# with it would bend quays and rails. This one is slow: one fit for each block of PHOTO_BLOCK_M on the outlines of low buildings, then a regularised
# least squares fit on a node grid (Huber data term, squared differences of neighbour nodes). Far from any building it keeps the value of the nearest
# fitted area. Measured on held-out patches (report 109).

PHOTO_BLOCK_M = 300.0
PHOTO_NODE_M = 200.0
PHOTO_MIN_POINTS = 400          # outline points in a block for its own fit
PHOTO_MAX_POINTS = 20000
PHOTO_MIN_BLOCKS = 4            # fewer trusted blocks: no field, the one shift
PHOTO_WEIGHT_POINTS = 3000      # a block with this many points or more has the weight 1
PHOTO_HUBER_M = 1.0             # a block fit farther than this from the field loses weight
PHOTO_SMOOTH = 0.3              # weight of the smoothness term; it grows until the slope limit holds
PHOTO_MAX_SLOPE = 1.0           # metres of shift for 100 m of distance
PHOTO_ORDER = 3                 # spline order of the resampling (report 109: order 1 loses sharpness)


def field_slope(field):
    """The steepest change of the shift vector of `field`, in metres for 100 m, and the local position of that cell."""
    best, at = 0.0, (0.0, 0.0)
    ux = [np.diff(a, axis=1) / field.cw for a in (field.dx, field.dy)]       # along x, on the south and north edge of each cell
    uy = [np.diff(a, axis=0) / field.ch for a in (field.dx, field.dy)]       # along y, on the west and east edge
    for ex in (slice(None, -1), slice(1, None)):
        for ey in (slice(None, -1), slice(1, None)):
            J = np.stack([np.stack([ux[0][ex, :], uy[0][:, ey]], -1), np.stack([ux[1][ex, :], uy[1][:, ey]], -1)], -2)
            n = np.linalg.norm(J, ord=2, axis=(-2, -1))
            j, i = np.unravel_index(np.argmax(n), n.shape)
            if n[j, i] * 100 > best:
                best, at = float(n[j, i] * 100), (float(field.minx + (i + 1) * field.cw), float(field.miny + (j + 1) * field.ch))
    return best, at


def _smooth_field(pos, val, weight, half, smooth):
    """A ShiftField over the scene (`half`: half width and half depth) from the block fits `val` (N x 2) at `pos` (N x 2, local metres)."""
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    (hx, hy) = half
    nx, ny = (max(2, math.ceil(2 * h / PHOTO_NODE_M)) for h in (hx, hy))
    cw, ch = 2 * hx / nx, 2 * hy / ny
    fx = np.clip((pos[:, 0] + hx) / cw - 0.5, 0, nx - 1.000001)
    fy = np.clip((pos[:, 1] + hy) / ch - 0.5, 0, ny - 1.000001)
    i, j = fx.astype(int), fy.astype(int)
    a, b = fx - i, fy - j
    cols = np.stack([j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1], 1).ravel()
    vals = np.stack([(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b], 1).ravel()
    A = sparse.csr_matrix((vals, (np.repeat(np.arange(len(pos)), 4), cols)), (len(pos), nx * ny))
    step = lambda n: sparse.identity(n, format="csr")[1:] - sparse.identity(n, format="csr")[:-1]
    R = sparse.vstack([sparse.kron(sparse.identity(ny), step(nx)), sparse.kron(step(ny), sparse.identity(nx))]).tocsr()
    Q = smooth * (R.T @ R) + 1e-9 * sparse.identity(nx * ny)
    mean = np.average(val, axis=0, weights=weight)
    w = weight
    for _ in range(8):          # iteratively reweighted: Huber
        u = spsolve((A.T @ sparse.diags(w) @ A + Q).tocsc(), A.T @ (w[:, None] * val) + 1e-9 * mean)
        w = weight * np.minimum(1.0, PHOTO_HUBER_M / np.maximum(np.linalg.norm(A @ u - val, axis=1), 1e-6))
    u = u.round(2)               # the field that is applied is the field in the manifest
    return ShiftField(-hx, -hy, cw, ch, u[:, 0].reshape(ny, nx), u[:, 1].reshape(ny, nx))


def photo_field(ortho, outlines, e0, n0, size_m):
    """The shift field of the ground photo, or None when too few blocks are trusted. `outlines`: [(shapely ring in local metres, building height)].
    Only buildings up to FIT_MAX_HEIGHT_M count: a tall roof leans in the photo, the ground does not."""
    sx, sy = size_m if isinstance(size_m, (list, tuple)) else (size_m, size_m)
    blocks = {}
    for ring, height in outlines:
        if height <= FIT_MAX_HEIGHT_M:
            c = ring.centroid
            P = shapely.get_coordinates(shapely.line_interpolate_point(ring, np.arange(0.0, ring.length, 1.0)))
            blocks.setdefault((math.floor(c.x / PHOTO_BLOCK_M), math.floor(c.y / PHOTO_BLOCK_M)), []).append(P)
    pos, val, weight = [], [], []
    for key in sorted(blocks):
        P = np.vstack(blocks[key])
        G = P + [e0, n0]
        inside = ((G[:, 0] > ortho.xmin + 15) & (G[:, 0] < ortho.xmax - 15) & (G[:, 1] > ortho.ymin + 15) & (G[:, 1] < ortho.ymax - 15))
        P, G = P[inside], G[inside]
        if len(P) < PHOTO_MIN_POINTS:
            continue
        if len(P) > PHOTO_MAX_POINTS:
            keep = np.linspace(0, len(P) - 1, PHOTO_MAX_POINTS).astype(int)
            P, G = P[keep], G[keep]
        pad = FIELD_RANGE_M + 5.0          # the gradient of the whole window needs several GB: one crop for each block
        c0, r0 = (max(0, int(v)) for v in ortho.to_px(G[:, 0].min() - pad, G[:, 1].max() + pad))
        c1, r1 = (int(math.ceil(v)) for v in ortho.to_px(G[:, 0].max() + pad, G[:, 1].min() - pad))
        sub = SimpleNamespace(rgb=ortho.rgb[r0:r1, c0:c1], px=ortho.px, xmin=ortho.xmin + c0 * ortho.px, ymax=ortho.ymax - r0 * ortho.px)
        sub.to_px = lambda x, y, sub=sub: ((np.asarray(x) - sub.xmin) / sub.px, (sub.ymax - np.asarray(y)) / sub.px)
        dx, dy, ratio, sharp, edge = _search(_gradient(sub), sub, G, rng_m=FIELD_RANGE_M)
        if (ratio >= FIT_MIN_RATIO or sharp >= FIT_MIN_SHARP) and not edge:
            pos.append(P.mean(0))
            val.append((dx, dy))
            weight.append(min(len(P), PHOTO_WEIGHT_POINTS) / PHOTO_WEIGHT_POINTS)
    if len(pos) < PHOTO_MIN_BLOCKS:
        log.info("ortho shift field: %d of %d blocks trusted, fewer than %d: the one shift is used", len(pos), len(blocks), PHOTO_MIN_BLOCKS)
        return None
    pos, val, weight = np.array(pos), np.array(val, float), np.array(weight)
    smooth = PHOTO_SMOOTH
    for _ in range(30):
        field = _smooth_field(pos, val, weight, (sx / 2, sy / 2), smooth)
        slope, at = field_slope(field)
        if slope <= PHOTO_MAX_SLOPE:
            break
        smooth *= 1.3
    miss = np.hypot(*(np.array(field.at(pos[:, 0], pos[:, 1])) - val.T))
    log.info("ortho shift field: %d of %d blocks trusted, smoothness %.2f, steepest %.2f m for 100 m at x %.0f y %.0f, east %.2f to %.2f, north %.2f to %.2f m; "
             "block fit minus field: median %.2f m, 90 %% %.2f m", len(pos), len(blocks), smooth, slope, *at, field.dx.min(), field.dx.max(), field.dy.min(), field.dy.max(),
             float(np.median(miss)), float(np.percentile(miss, 90)))
    return field


def _warp(window, size, field, x0, y1, w, h, origin, order=None):
    """The pinned pixels for a grid of h x w source-sized pixels whose north-west corner is at the local position (x0, y1): each pixel takes the image
    at its own place plus the field shift. `window(c, r, w, h)` reads the pinned window; `size`: (width, height) of it; `origin`: (e0, n0, xmin, ymax, px).
    Return (float32 h x w x 3 interpolated, uint8 h x w x 3 nearest source pixel)."""
    e0, n0, xmin, ymax, px = origin
    X, Y = np.meshgrid(x0 + (np.arange(w) + 0.5) * px, y1 - (np.arange(h) + 0.5) * px)
    dx, dy = field.at(X, Y)
    col = (e0 + X + dx - xmin) / px - 0.5
    row = (ymax - (n0 + Y + dy)) / px - 0.5
    del X, Y, dx, dy
    if col.min() < -0.5 or row.min() < -0.5 or col.max() > size[0] - 0.5 or row.max() > size[1] - 0.5:
        raise RuntimeError("the pinned orthophoto does not cover the scene with its shift field")
    pad = 12          # the spline filter of an order above 1 reaches this far (below 1e-6 of a level)
    c0, r0 = max(0, int(col.min()) - pad), max(0, int(row.min()) - pad)
    c1, r1 = min(size[0], int(col.max()) + pad + 1), min(size[1], int(row.max()) + pad + 1)
    src = window(c0, r0, c1 - c0, r1 - r0)
    col -= c0
    row -= r0
    out = np.empty((h, w, 3), np.float32)
    for k in range(3):
        ndimage.map_coordinates(src[..., k].astype(np.float32), [row, col], output=out[..., k], order=PHOTO_ORDER if order is None else order, mode="mirror")
    near = src[np.clip(np.rint(row).astype(np.int32), 0, r1 - r0 - 1), np.clip(np.rint(col).astype(np.int32), 0, c1 - c0 - 1)]
    return np.clip(out, 0, 255, out=out), near


# ---------------------------------------------------------------------------------------------------------------------
# Sampling (spec section 4.1)

SHRINK_M = 1.0              # the outline moves 1 m inward before sampling (wall faces and the eave shadow lie outside)
TALL_M = 25.0               # a building over this height leans in the image: it samples its inner half only (assumed)
MIN_PX = 40                 # clean roof pixels at 0.5 m (spec: 40)
VEG_EXG = 14.0              # excess green 2G - R - B (0-255 scale) above this is a tree or a lawn
SHADOW_REL = 0.5            # a pixel darker than this share of the roof's bright level is a cast shadow
SHADOW_ABS = 38.0           # ... or darker than this luminance
MAX_VEG_SHARE, MAX_SHADOW_SHARE = 0.30, 0.40
LUM = np.array([0.299, 0.587, 0.114])


def srgb_to_lab(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = (c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def roof_pixels(ortho, poly, e0, n0, shift, height_m):
    """RGB pixels (N, 3) of the roof of `poly` (local metres) in the image, the outline moved by `shift` and shrunk. Empty when the
    outline is too small."""
    from shapely import affinity
    g = poly.buffer(-SHRINK_M)
    if g.is_empty:
        g = poly.buffer(-0.5)
    if g.is_empty:
        return np.zeros((0, 3), np.uint8)
    if height_m > TALL_M:
        g = affinity.scale(poly, 0.7, 0.7, origin="centroid").intersection(poly)
    g = shapely.transform(g, lambda a: np.column_stack(ortho.to_px(a[:, 0] + e0 + shift[0], a[:, 1] + n0 + shift[1])))
    x0, y0, x1, y1 = g.bounds
    H, W = ortho.rgb.shape[:2]
    c0, c1, r0, r1 = max(int(np.floor(x0)), 0), min(int(np.ceil(x1)), W), max(int(np.floor(y0)), 0), min(int(np.ceil(y1)), H)
    if c1 <= c0 or r1 <= r0:
        return np.zeros((0, 3), np.uint8)
    cc, rr = np.meshgrid(np.arange(c0, c1) + 0.5, np.arange(r0, r1) + 0.5)
    m = shapely.contains_xy(g, cc, rr)
    return ortho.rgb[r0:r1, c0:c1][m]


def sample_pixels(px):
    """Statistics of a roof's pixels: the masks, the counts and the sunlit median colour. `px`: (N, 3) uint8."""
    n = len(px)
    out = {"n": n, "clean": 0, "veg": 0.0, "shadow": 0.0, "rgb": None, "lum_iqr": None}
    if n == 0:
        return out
    p = px.astype(float)
    veg = (2 * p[:, 1] - p[:, 0] - p[:, 2]) > VEG_EXG
    lum = p @ LUM
    ref = np.percentile(lum[~veg], 90) if (~veg).any() else 0.0
    shadow = (~veg) & ((lum < SHADOW_REL * ref) | (lum < SHADOW_ABS))
    clean = ~veg & ~shadow
    out.update(veg=float(veg.mean()), shadow=float(shadow.mean()), clean=int(clean.sum()))
    if clean.sum() == 0:
        return out
    q, lq = p[clean], lum[clean]
    out["lum_iqr"] = float(np.subtract(*np.percentile(lq, [75, 25])))
    sun = lq >= np.median(lq)                     # the lit half: the photo bakes the shadow of the shaded slope in; the viewer lights the roof again
    out["rgb"] = [float(v) for v in np.median(q[sun], axis=0)]
    lab = srgb_to_lab(q)
    hi = lab[:, 1] >= np.percentile(lab[:, 1], 65)          # the most reddish third: tile pixels in a roof of tile and shade
    out["lab_med"] = [float(v) for v in np.median(srgb_to_lab(q[sun]), axis=0)]
    out["lab_hi"] = [float(v) for v in np.median(lab[hi], axis=0)]
    lit = lq >= np.percentile(lq, 66)                        # the brightest third: the lit slope of a roof that is half in shade
    out["lab_lit"] = [float(v) for v in np.median(lab[lit], axis=0)]
    return out


# Family from the Lab colour of the reddest third of the clean roof pixels. Thresholds are set on the Brașov and Timișoara samples
# (see report 36); the 0.5 m service is warm but of low chroma (a* 99th percentile about 12).
RED_A, BROWN_A = 8.0, 3.0
GREY_C = 7.0
LIGHT_L = 68.0
WARM_A, WARM_B = 1.0, 3.4     # below GREY_C a colour with a >= 1 and b >= 3.4 is brown: in the audit the seen-grey roofs all have b < 3, four seen-brown roofs have b >= 3.5
DARK_L = 50.0         # a neutral colour darker than this is shade (a roof in the shade of a tree or a wall reads blue-grey), not a grey roof


def family(lab_hi, rgb_unused=None):
    """'red', 'brown', 'grey', 'light', or None when the colour fits no roof family (a green or violet cast: not trusted).
    'dark' is never set from one image: a shaded or bitumen roof cannot be told apart (spec 4.1)."""
    L, a, b = lab_hi
    C = float(np.hypot(a, b))
    h = float(np.degrees(np.arctan2(b, a)) % 360)
    if L < DARK_L and C < GREY_C:
        return None                     # dark and neutral: shade, bitumen or a failed mask: never a family from one image. A dark WARM roof is brown.
    if C < GREY_C or b < 1.0:
        if L >= LIGHT_L and C < 10.0:
            return "light"
        if a >= WARM_A and b >= WARM_B:
            return "brown"              # a warm cast on a pale-chroma roof: a brown roof in half shade, not slate (audit, brief 38)
        return "grey" if (a > -3.0 and C < 10.0) else None
    if a >= RED_A and 25 <= h <= 68:
        return "red"
    if a >= BROWN_A and 35 <= h <= 88:
        return "brown"
    return None


# ---------------------------------------------------------------------------------------------------------------------
# Trust rule, scene colour, fallbacks

LUM_IQR_CAP = 70.0          # luminance IQR of the clean pixels; the spec start value 25 rejected three roofs in four on Brașov (a roof has a lit and a shaded slope)
NEIGHBOUR_M = 30.0
NEIGHBOUR_MIN = 2           # trusted neighbours needed for a family vote
METHOD = "roof_colour/1"

# Family tones: the palette of scene.py, grouped. The scene colour is a mix of two neighbouring tones of the family (`ramp_colour`), chosen by the
# lightness of the roof in the photo, so that it stays inside the family: no pink, purple or olive roof can come out.
FAMILY_TONES = {
    "red": [((176, 82, 58), 0.30), ((150, 66, 48), 0.18), ((198, 110, 72), 0.14), ((140, 62, 56), 0.08)],
    "brown": [((100, 64, 50), 0.15), ((124, 78, 60), 0.30), ((148, 94, 68), 0.35), ((172, 128, 94), 0.20)],     # two tones are new: the photo shows aged, darker clay
    "grey": [((104, 106, 112), 0.50), ((126, 128, 131), 0.35), ((152, 151, 146), 0.15)],
    "light": [((174, 168, 156), 0.20), ((196, 190, 178), 0.20)],
}


def lab_to_srgb(lab):
    L, a, b = [float(v) for v in lab]
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200
    f = lambda t: t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787
    xyz = np.array([f(fx) * 0.95047, f(fy), f(fz) * 1.08883])
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    c = np.clip(np.linalg.inv(M) @ xyz, 0, 1)
    c = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    return tuple(int(v) for v in np.clip(np.round(c * 255), 0, 255))


def family_tone(fid, seed, fam):
    """A tone of the family, a function of the fid (a tile and the overview agree)."""
    tones = FAMILY_TONES[fam]
    rng = np.random.default_rng([seed, fid, 3])
    tone = tones[rng.choice(len(tones), p=np.array([w for _, w in tones]) / sum(w for _, w in tones))][0]
    k = rng.uniform(-0.06, 0.06)
    return tuple(int(np.clip(x * (1 + k), 0, 255)) for x in tone)


def tone_ramp(fam):
    """The tones of the family sorted by lightness, with the centre of each tone's share of the pool: [(position 0..1, Lab)]."""
    tones = sorted(FAMILY_TONES[fam], key=lambda t: srgb_to_lab(np.array(t[0], float))[0])
    total, acc, out = sum(w for _, w in tones), 0.0, []
    for t, w in tones:
        out.append(((acc + w / 2) / total, srgb_to_lab(np.array(t, float))))
        acc += w
    return out


def ramp_colour(fam, rank):
    """The colour on the lightness ramp of the family at `rank` (0 darkest .. 1 lightest roof of the family in the photo): a mix of two
    neighbouring tones of the family in Lab. A mix of two in-family tones is in the family: no pink, purple or olive roof can come out."""
    ramp = tone_ramp(fam)
    r = float(np.clip(rank, ramp[0][0], ramp[-1][0]))
    for (p0, l0), (p1, l1) in zip(ramp, ramp[1:]):
        if r <= p1:
            return lab_to_srgb(l0 + (l1 - l0) * ((r - p0) / (p1 - p0)))
    return lab_to_srgb(ramp[-1][1])


def scene_colour(fid, seed, fam, rank=None):
    """No `rank`: a random tone of the family (as the palette). With `rank` (the lightness of the roof in the photo, as the share of the
    roofs of its family that are darker): the colour at that place on the ramp of the family, with a small brightness variation per fid."""
    if rank is None:
        return family_tone(fid, seed, fam)
    k = np.random.default_rng([seed, fid, 4]).uniform(-0.04, 0.04)
    return tuple(int(np.clip(x * (1 + k), 0, 255)) for x in ramp_colour(fam, rank))


def nearest_family(rgb):
    """Brief 78: the family whose palette tone is nearest (Lab distance) to `rgb`."""
    lab = srgb_to_lab(np.array(rgb, float))
    return min(FAMILY_TONES, key=lambda f: min(float(np.linalg.norm(lab - srgb_to_lab(np.array(t, float)))) for t, _ in FAMILY_TONES[f]))


@dataclass
class RoofColour:
    """The aerial result of one building. `method`: trusted | fallback_neighbour | fallback_palette. `rank`: lightness rank in its family."""
    method: str
    family: str | None = None
    rank: float | None = None
    px: int = 0
    score: float = 0.0

    def rgb(self, fid, seed, shape):
        """The scene colour, or None when the palette decides (no family, or a flat roof without a photo sample)."""
        if self.method == "fallback_palette" or self.family is None:
            return None
        if self.method == "fallback_neighbour" and shape == "flat":
            return None             # a flat roof keeps the grey palette rule where the photo gives no sample of its own
        return scene_colour(fid, seed, self.family, self.rank)

    def source(self):
        if self.method == "override":       # brief 78: a reviewed colour from towns/<id>/overrides/heights.json
            return {"method": "override"}
        if self.method == "fallback_palette":
            return None
        d = {"method": f"{METHOD}:{'trusted' if self.method == 'trusted' else 'neighbour'}"}
        if self.method == "trusted":
            d.update(px=self.px, score=self.score)
        return d


CLAY_B = -6.0         # with `clay_a`: a bluer colour is painted metal, not clay


def judge(s, clay_a=None):
    """Apply the trust rule to the statistics of `sample_pixels`. Return (family, score) or (None, 0).
    `clay_a` (contract v2.71, `aerial.clay_a`): a roof that reads as grey or as nothing is brown clay when its Lab a* is at least this."""
    if s["clean"] < MIN_PX or s["rgb"] is None or s["veg"] >= MAX_VEG_SHARE or s["shadow"] >= MAX_SHADOW_SHARE or s["lum_iqr"] > LUM_IQR_CAP:
        return None, 0.0
    fam = family(s["lab_hi"])
    if fam is None and s["lab_hi"][0] < DARK_L and family(s["lab_lit"]) == "brown":
        fam = "brown"       # a dark neutral roof whose lit slope is warm and not dark: a brown roof in half shade (audit, brief 38)
    if clay_a is not None and fam in (None, "grey") and s["lab_hi"][1] >= clay_a and s["lab_hi"][2] >= CLAY_B:
        fam = "brown"
    if fam is None:
        return None, 0.0
    score = min(1.0, s["clean"] / (5 * MIN_PX)) * (1 - 0.5 * max(s["veg"] / MAX_VEG_SHARE, s["shadow"] / MAX_SHADOW_SHARE, s["lum_iqr"] / LUM_IQR_CAP))
    return fam, round(float(max(score, 0.0)), 2)


def _rank(sorted_values, v):
    """Share of the values that are darker than v (ties count half): 0 darkest .. 1 lightest."""
    if len(sorted_values) == 0:
        return 0.5
    return float((np.searchsorted(sorted_values, v, "left") + np.searchsorted(sorted_values, v, "right")) / 2 / len(sorted_values))


def apply_roof_colour(buildings, e0, n0, town_id, ortho=None, debug_dump=None, grade=None, stable=None, field=None, clay_a=None):
    """Sample the pinned orthophoto for every generated building (not a landmark, not context) and set `Building.aerial`.
    `stable`: the buildings before the landmark replacements (default: `buildings`). The fit, the field, the lightness ranks and the
    neighbour votes use them, so that a landmark edit changes none of these; the counts in the result name `buildings` only.
    `field` (contract v2.71, `aerial.roof_shift: field`): a ShiftField of `photo_field` in place of the fit of the whole scene and its block field.
    Return the `manifest.stats.aerial` dict. Reads pinned files only."""
    from shapely import STRtree
    t0 = time.time()
    set_grade(town_id, grade)
    ortho = ortho or Ortho(town_id)
    pool = buildings if stable is None else stable
    cand = [b for b in pool if b.kind == "building" and b.model is None and not getattr(b, "tank", False)]
    rings = [p.exterior for b in pool for p in ([b.poly] if b.poly.geom_type == "Polygon" else list(b.poly.geoms))]
    fit = fit_shift(ortho, rings, e0, n0)
    shift = (fit["dx"], fit["dy"]) if fit["trusted"] else (0.0, 0.0)
    if field is None and fit["trusted"]:
        field = fit_field(ortho, rings, e0, n0, shift)
    log.info("aerial %s: shift east %+.2f north %+.2f m (gradient ratio %.3f, %d points)%s", town_id, shift[0], shift[1], fit["ratio"], fit["points"],
             "" if fit["trusted"] else f"; NOT TRUSTED ({fit['reason']}): zero shift used")
    trusted, rows = {}, {}
    for b in cand:
        polys = [b.poly] if b.poly.geom_type == "Polygon" else list(b.poly.geoms)
        px = np.vstack([roof_pixels(ortho, g, e0, n0, shift if field is None else tuple(float(v) for v in field.at(g.centroid.x, g.centroid.y)), b.height_m)
                        for g in polys])
        s = sample_pixels(px)
        fam, score = judge(s, clay_a)
        rows[b.fid] = s
        if fam is not None:
            b.aerial = RoofColour("trusted", fam, None, s["clean"], score)
            trusted[b.fid] = b
    Ls = {f: np.sort([rows[fid]["lab_med"][0] for fid, b in trusted.items() if b.aerial.family == f]) for f in FAMILY_TONES}
    for fid, b in trusted.items():
        b.aerial.rank = _rank(Ls[b.aerial.family], rows[fid]["lab_med"][0])
    # neighbours: the plurality family of the trusted roofs within 30 m (at least two), else the palette
    tb = list(trusted.values())
    tree = STRtree([b.poly.representative_point() for b in tb]) if tb else None
    for b in cand:
        if b.fid in trusted:
            continue
        fam = None
        if tree is not None:
            idx = tree.query(b.poly.representative_point().buffer(NEIGHBOUR_M))
            votes = [tb[i].aerial.family for i in sorted(idx) if tb[i].aerial.family != "light"]
            if len(votes) >= NEIGHBOUR_MIN:
                top, n = max(((f, votes.count(f)) for f in sorted(set(votes))), key=lambda t: t[1])
                if n * 2 > len(votes):
                    fam = top
        if not fam:
            b.aerial = RoofColour("fallback_palette")
            continue
        own = rows[b.fid].get("lab_med")        # the family comes from the neighbours, the lightness from the roof's own pixels when it has any
        rank = _rank(Ls[fam], own[0]) if own is not None and rows[b.fid]["clean"] >= MIN_PX // 2 else float(np.median([tb[i].aerial.rank for i in sorted(idx) if tb[i].aerial.family == fam]))
        b.aerial = RoofColour("fallback_neighbour", fam, rank)
    present = {id(b) for b in buildings}
    cand = [b for b in cand if id(b) in present]      # a replaced building takes no part in the counts
    by = {k: sum(b.aerial.method == k for b in cand) for k in ("trusted", "fallback_neighbour", "fallback_palette")}
    fams = {f: sum(b.aerial.family == f for b in cand if b.aerial.method == "trusted") for f in FAMILY_TONES}
    if debug_dump:
        json.dump({str(b.fid): {**rows[b.fid], "method": b.aerial.method, "family": b.aerial.family} for b in cand}, open(debug_dump, "w"))
    log.info("aerial %s: %d buildings, %s, trusted families %s, %.1f s", town_id, len(cand), by, fams, time.time() - t0)
    prov = provider(town_id)
    return {"dataset": prov.dataset, "service": prov.service, "image_date": prov.image_date, "fetched": ortho.date, "method": METHOD, "pinned": ortho.files,
            "shift_m": [shift[0], shift[1]], "fit": {k: fit[k] for k in ("dx", "dy", "ratio", "points", "trusted", "reason") + (("sharpness", "accepted_by") if fit.get("accepted_by") else ())},
            **({"shift_field": field.to_stats()} if field else {}),
            **({"grade_gain": GRADE[town_id]} if town_id in GRADE else {}), **({"grade_haze": HAZE[town_id][0], "grade_haze_map": HAZE[town_id][1] is not None} if town_id in HAZE else {}), "buildings": len(cand), "by_result": by, "trusted_by_family": fams}


GROUND_PX_M = 2.0           # brief T07: metres of ground for one pixel of the ground photo of an area scene
GROUND_QUALITY = 80         # WebP quality


def ground_photo(town_id, e0, n0, size_m, px_m=GROUND_PX_M, quality=GROUND_QUALITY, shift=(0.0, 0.0), reference=None, grade_mode="palette", field=None, sea=None, gain=None):
    """Brief T07 part C: the pinned orthophoto of a scene as one image over the scene square, for the viewer layer "Ortofoto". The pinned window has `Ortho.px`
    metres for one pixel; each output pixel is the mean of `px_m / Ortho.px` squared source pixels (the crop starts on a source pixel: a shift under
    `Ortho.px / 2`). Row 0 is the north edge.
    `shift` (east, north) in metres (brief T07 part D): the shift that `fit_shift` finds, that is, the image shows what lies at the OSM position plus `shift`. The crop starts that far
    away, in whole source pixels, so that the image meets the OSM lines. `reference` (brief T07 part D): the RGBA array of the overview land cover texture (alpha = wooded share).
    With it, the photo gets a colour grade (`grade_ground`) so that the wooded and the open ground have the palette tones. Return {"webp": bytes,
    `grade_mode` (town.yaml `aerial.ground_grade`): "palette" (default: `grade_ground`, needs `reference`), "none" (the pixels as fetched) or "neutral" (`grade_neutral`: one white balance
    and a mild tone curve for the whole image, no pull to the palette). Where the service has no photo (flat 253 grey, `nodata_mask`) the pixels take the palette water colour in every mode
    and do not count in the grade; the share is in "nodata_share". The default mode on a scene without nodata gives the same bytes as before.
    `gain` (town.yaml `aerial.ground_gain`, mode neutral only): a fixed white balance [red, green, blue] in place of the measured one, so that scenes that join have the same colours.
    `sea` (contract v2.53): the open water of the scene (local metres, without piers and breakwaters). With it, a hole takes the sea colour of the photo beside it (`sea_fill`), not the palette colour.
    "cut": what `ground_tiles` needs to cut tile images with the same crop, grade and no-data areas (not for the manifest),
    `field` (brief 109, a ShiftField): each source pixel is read at its place plus the field shift; `shift` is then only reported ("shift_m").
    "box": (x0, y0, x1, y1) local metres, "px_m", "size": pixels a side (a square scene) or [width, depth] (a rectangle, `size_m` a pair; WebP allows 16,383 px a side), "quality", "pinned": [...], "date", "shift_m", "grade"}."""
    import io
    ortho = Ortho(town_id)
    k = int(round(px_m / ortho.px))
    sx, sy = size_m if isinstance(size_m, (list, tuple)) else (size_m, size_m)
    nx, ny = int(round(sx / px_m)), int(round(sy / px_m))
    if max(nx, ny) > 16383:
        raise RuntimeError(f"ground photo of {nx} x {ny} px: WebP allows 16,383 px a side; raise ground_px_m")
    hx, hy = sx / 2, sy / 2
    c0, r0 = int(round((e0 - hx + shift[0] - ortho.xmin) / ortho.px)), int(round((ortho.ymax - (n0 + hy + shift[1])) / ortho.px))
    if abs(px_m - k * ortho.px) > 1e-9:      # brief 148: a rounded factor showed a part of the scene stretched over all of it
        raise ValueError(f"aerial.ground_px_m {px_m} is no multiple of the source pixel of the orthophoto ({ortho.px} m); use for example {ortho.px:g}, {2 * ortho.px:g} or {4 * ortho.px:g}")
    if field is None and (c0 < 0 or r0 < 0 or c0 + nx * k > ortho.rgb.shape[1] or r0 + ny * k > ortho.rgb.shape[0]):
        raise RuntimeError(f"the pinned orthophoto of {town_id} does not cover the scene")
    if gain is not None and (grade_mode != "neutral" or len(gain) != 3):
        raise ValueError(f"aerial.ground_gain needs three numbers and ground_grade neutral, not {gain!r} with {grade_mode!r}")
    undo = None
    if town_id in HAZE and grade_mode == "neutral":
        raise ValueError("aerial.grade.haze corrects the ground photo too: use ground_grade none")
    if grade_mode != "palette" and GRADE.get(town_id) and town_id not in HAZE:      # `aerial.grade.gain` (roof colour, brief 50) is applied to the whole window; the modes none and neutral start from the pixels as fetched
        undo = np.array(GRADE[town_id], np.float32)
    out = np.zeros((ny, nx, 3), np.uint8)
    empty = np.zeros((ny, nx), np.float32)          # share of the source pixels of each output pixel that the service left empty
    for i in range(0, ny, 128):          # bands: the float copy of the whole crop would need 2 GB
        j = min(ny, i + 128)
        if field is None:
            src = ortho.rgb[r0 + i * k:r0 + j * k, c0:c0 + nx * k]
            band = near = src.astype(np.float32)
        else:
            band, near = _warp(lambda c, r, w, h: ortho.rgb[r:r + h, c:c + w], ortho.rgb.shape[1::-1], field, -hx, hy - i * px_m, nx * k, (j - i) * k,
                               (e0, n0, ortho.xmin, ortho.ymax, ortho.px))
            near = near.astype(np.float32)
        if undo is not None:
            band = np.minimum(band / undo, 255.0)
            near = np.minimum(near / undo, 255.0)
        out[i:j] = np.rint(band.reshape(j - i, k, nx, k, 3).mean((1, 3))).astype(np.uint8)
        hole = (near.min(2) >= NODATA_MIN) & (near.max(2) - near.min(2) <= NODATA_SPREAD) & (provider(town_id) is MAPN)      # only MApN marks a hole with flat grey
        empty[i:j] = hole.reshape(j - i, k, nx, k).mean((1, 3))
    nodata = nodata_mask(empty, px_m)
    valid = ~nodata
    grade = None
    if grade_mode == "palette":
        if reference is not None:
            out, grade = grade_ground(out, reference, valid if nodata.any() else None)
    elif grade_mode == "neutral":
        out, grade = grade_neutral(out, valid, gain)
    elif grade_mode == "none":
        grade = {"mode": "none"}
    else:
        raise ValueError(f"aerial.ground_grade must be palette, none or neutral, not {grade_mode!r}")
    curve = grade.pop("_curve", None) if grade else None
    fill = sea_fill(out, nodata, px_m, sea, (-hx, hy)) if sea is not None and nodata.any() else None
    if fill:
        for i in range(0, ny, 256):
            j = min(ny, i + 256)
            out[i:j] = _blend_fill(out[i:j], fill, np.arange(i, j) + 0.5, np.arange(nx) + 0.5)
    elif nodata.any():
        out[nodata] = NODATA_FILL
    buf = io.BytesIO()
    Image.fromarray(out, "RGB").save(buf, "WEBP", quality=quality, method=6)
    return {"webp": buf.getvalue(), "box": (-hx, -hy, hx, hy), "px_m": px_m, "size": nx if nx == ny else [nx, ny], "quality": quality, "pinned": ortho.files, "date": ortho.date,
            "shift_m": [round(float(shift[0]), 2), round(float(shift[1]), 2)], "grade": grade,
            "cut": {"c0": c0, "r0": r0, "undo": undo, "curve": curve, "nodata": nodata, "px_m": px_m, "fill": fill,
                    **({"field": field, "centre": (e0, n0), "half": (hx, hy)} if field is not None else {})},
            **({"shift_field": field.to_stats()} if field is not None else {}),
            **({"nodata_share": round(float(nodata.mean()), 4)} if nodata.any() else {}), **({"nodata_fill": "sea"} if fill else {})}


class _Pieces:
    """Brief 105: a window of the pinned orthophoto, read from the piece files that it crosses; the last CACHE pieces stay in memory. The pixels are those of `Ortho.rgb`
    (the same gain). The hashes are not checked again: `ground_photo` has read every piece through `Ortho` before."""

    CACHE = 12      # a row of 1 km tiles crosses two rows of five pieces at most on the widest scene so far

    def __init__(self, town_id):
        self.folder = source_dir(town_id)
        idx = json.loads((self.folder / "index.json").read_text())
        self.xmin, self.ymin, self.xmax, self.ymax = idx["bbox"]
        self.px = idx["px_m"]
        self.gain, self.haze = GRADE.get(town_id), HAZE.get(town_id)
        self.parts = [(round((p["bbox"][0] - self.xmin) / self.px), round((self.ymax - p["bbox"][3]) / self.px), p["w"], p["h"], p["file"]) for p in idx["pieces"]]
        self.cache = {}

    def _piece(self, name):
        a = self.cache.pop(name, None)
        if a is None:
            with Image.open(self.folder / name) as im:
                a = np.asarray(im.convert("RGB"))
        self.cache[name] = a              # the order of the dict is the order of use
        while len(self.cache) > self.CACHE:
            del self.cache[next(iter(self.cache))]
        return a

    def window(self, c0, r0, w, h):
        out = np.zeros((h, w, 3), np.uint8)
        for pc, pr, pw, ph, name in self.parts:
            x0, y0, x1, y1 = max(c0, pc), max(r0, pr), min(c0 + w, pc + pw), min(r0 + h, pr + ph)
            if x0 < x1 and y0 < y1:
                out[y0 - r0:y1 - r0, x0 - c0:x1 - c0] = self._piece(name)[y0 - pr:y1 - pr, x0 - pc:x1 - pc]
        if self.haze:
            out = _dehaze(out, self.haze, self.gain, c0, r0, (round((self.xmax - self.xmin) / self.px), round((self.ymax - self.ymin) / self.px)))
        elif self.gain:
            out = np.clip(np.rint(out * np.array(self.gain, np.float32)), 0, 255).astype(np.uint8)
        return out


def ground_tiles(town_id, cut, tiling, px_m, quality=GROUND_QUALITY):
    """Brief 105: the ground photo of each scene tile at `px_m`, on the exact tile square, row 0 north. `cut` is `ground_photo(...)["cut"]`: the crop origin (the shift), the tone
    curve and the no-data mask of the whole-scene photo, so that the tiles and the whole photo agree in place and colour. No tile gets its own grade. Return {tile id: WebP bytes};
    a tile that has no photo at all has no entry. A pixel is without photo when the whole-scene mask says so, or when the service left it empty next to such an area."""
    import io
    pieces = _Pieces(town_id)
    n, k = tiling.tile_m / px_m, px_m / pieces.px
    if abs(n - round(n)) > 1e-9 or abs(k - round(k)) > 1e-9 or round(k) < 1:
        raise ValueError(f"aerial.ground_tiles_px_m {px_m}: the tile ({tiling.tile_m} m) and the pixel must be whole numbers of source pixels ({pieces.px} m)")
    n, k = int(round(n)), int(round(k))
    if n > 16383:
        raise RuntimeError(f"ground photo tile of {n} px: WebP allows 16,383 px a side")
    nodata, undo, curve = cut["nodata"], cut["undo"], cut["curve"]
    near = ndimage.binary_dilation(nodata, np.ones((3, 3), bool))
    at = lambda i, size: np.minimum(((i * n + np.arange(n) + 0.5) * px_m / cut["px_m"]).astype(int), size - 1)     # whole-photo pixel of each tile pixel
    size = (round((pieces.xmax - pieces.xmin) / pieces.px), round((pieces.ymax - pieces.ymin) / pieces.px))
    out = {}
    for i, j in tiling.all():
        sel = np.ix_(at(j, nodata.shape[0]), at(i, nodata.shape[1]))
        mask = nodata[sel]
        if mask.all():
            continue
        field = cut.get("field")
        if field is None:
            src = pieces.window(cut["c0"] + i * n * k, cut["r0"] + j * n * k, n * k, n * k)
        img = np.zeros((n, n, 3), np.uint8)
        hole = np.zeros((n, n), bool)
        for a in range(0, n, 256):          # bands, as in `ground_photo`
            b = min(n, a + 256)
            if field is None:
                band = near_px = src[a * k:b * k].astype(np.float32)
            else:
                (e0, n0), (hx, hy) = cut["centre"], cut["half"]
                band, near_px = _warp(pieces.window, size, field, -hx + i * tiling.tile_m, hy - j * tiling.tile_m - a * px_m, n * k, (b - a) * k,
                                      (e0, n0, pieces.xmin, pieces.ymax, pieces.px))
                near_px = near_px.astype(np.float32)
            if undo is not None:
                band = np.minimum(band / undo, 255.0)
                near_px = np.minimum(near_px / undo, 255.0)
            mean = np.rint(band.reshape(b - a, k, n, k, 3).mean((1, 3))).astype(np.uint8)
            hole[a:b] = ((near_px.min(2) >= NODATA_MIN) & (near_px.max(2) - near_px.min(2) <= NODATA_SPREAD)).reshape(b - a, k, n, k).mean((1, 3)) > 0.5
            img[a:b] = mean if curve is None else np.rint(_tone(mean.astype(np.float64), *curve)).astype(np.uint8)
        fill = mask | (hole & near[sel])
        if fill.all():
            continue
        if cut.get("fill"):      # the same sea colour and the same soft edge as the whole photo
            s = px_m / cut["px_m"]
            img[fill] = 0
            for a in range(0, n, 256):
                b = min(n, a + 256)
                img[a:b] = _blend_fill(img[a:b], cut["fill"], (j * n + np.arange(a, b) + 0.5) * s, (i * n + np.arange(n) + 0.5) * s, hole=fill[a:b])
        else:
            img[fill] = NODATA_FILL
        buf = io.BytesIO()
        Image.fromarray(img, "RGB").save(buf, "WEBP", quality=quality, method=6)
        out[tiling.id(i, j)] = buf.getvalue()
        log.debug("ortho tile %s: %d bytes, %.1f %% without photo", tiling.id(i, j), len(out[tiling.id(i, j)]), 100 * fill.mean())
    return out


NODATA_MIN, NODATA_SPREAD = 250.0, 3.0      # the service paints a flat grey (253, 253, 253) outside its coverage (measured: 32 % of the window of constanta-port-v2)
NODATA_MIN_M2 = 8000.0                      # a smaller region is a pale roof or a car park, not a hole (an area, not a pixel count: a town photo has 0.5 m pixels)
NODATA_FILL = (120, 160, 182)               # scene.PALETTE["water"]: the hole is nearly all sea


def nodata_mask(empty, px_m):
    """Output pixels where more than half of the source pixels are empty and that lie in a region of at least NODATA_MIN_M2."""
    m = empty > 0.5
    if not m.any():
        return m
    lab, n = ndimage.label(m)
    sizes = np.bincount(lab.ravel())
    keep = sizes * px_m ** 2 >= NODATA_MIN_M2
    keep[0] = False
    return keep[lab]


FILL_CELL_M = 32.0          # cell of the coarse sea colour
FILL_BAND_M = 400.0         # the photo within this distance of a hole gives the colour
FILL_FRINGE_M = 10.0        # the first metres beside a hole can hold half-empty pixels: not used, and covered
FILL_FEATHER_M = 200.0      # from here on the photo is untouched
FILL_KEEP_M = 40.0          # the photo stays whole this near to land, a pier or a breakwater ...
FILL_KEEP_RAMP_M = 40.0     # ... and gives way over the next metres


def sea_fill(img, nodata, px_m, sea, corner):
    """Contract v2.53: the colour of the open sea where the photo has a hole. `img`: the graded photo; `sea`: the open water (local metres); `corner`: (x west, y north) of the image.
    The mean colour of the sea pixels in coarse cells beside the hole, smoothed, continues into the hole as a harmonic surface (Laplace; no flux through the scene edge): no step at the
    rim and no invented detail. Return {"colour": (rows, cols, 3) float32, "cell": pixels, "keep": uint8 share of the photo for each pixel (0 in the hole, 255 = untouched)}, or None
    when no sea pixel lies beside the hole."""
    from PIL import ImageDraw
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import splu
    ny, nx = nodata.shape
    im = Image.new("1", (nx, ny))
    draw = ImageDraw.Draw(im)
    to_px = lambda ring: [((x - corner[0]) / px_m, (corner[1] - y) / px_m) for x, y in np.asarray(ring.coords)[:, :2]]
    for p in shapely.get_parts(sea):
        if p.geom_type == "Polygon" and not p.is_empty:
            draw.polygon(to_px(p.exterior), fill=1)
            for ring in p.interiors:
                draw.polygon(to_px(ring), fill=0)
    water = np.asarray(im)
    far = ndimage.distance_transform_edt(~nodata).astype(np.float32) * px_m
    clear = ndimage.distance_transform_edt(water | nodata).astype(np.float32) * px_m      # distance to land, a pier or a breakwater
    use = water & (far > FILL_FRINGE_M) & (far <= FILL_BAND_M) & (clear > FILL_KEEP_M)
    if not use.any():
        return None
    c = int(round(FILL_CELL_M / px_m))
    my, mx = -(-ny // c), -(-nx // c)
    cell = (np.arange(ny)[:, None] // c * mx + np.arange(nx)[None] // c)
    count = np.bincount(cell[use], minlength=my * mx).astype(np.float64)
    total = np.stack([np.bincount(cell[use], weights=img[..., k][use], minlength=my * mx) for k in range(3)], 1)
    known = count >= c * c / 4
    if not known.any():
        return None
    blur = lambda a: ndimage.gaussian_filter(a.reshape(my, mx), 3.0, mode="constant").ravel()
    w = blur(np.where(known, count, 0.0))
    colour = np.zeros((my * mx, 3))
    for k in range(3):
        colour[known, k] = (blur(np.where(known, total[:, k], 0.0)) / np.maximum(w, 1e-9))[known]
    free = np.flatnonzero(~known)
    if len(free):
        idx = np.full(my * mx, -1)
        idx[free] = np.arange(len(free))
        r, q = np.divmod(free, mx)
        rows, cols, vals, diag, rhs = [], [], [], np.zeros(len(free)), np.zeros((len(free), 3))
        for dr, dq in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            ok = (r + dr >= 0) & (r + dr < my) & (q + dq >= 0) & (q + dq < mx)
            nb = (r[ok] + dr) * mx + q[ok] + dq
            here = np.flatnonzero(ok)
            diag[here] += 1
            inner = ~known[nb]
            rows.append(here[inner]), cols.append(idx[nb[inner]]), vals.append(np.full(inner.sum(), -1.0))
            rhs[here[~inner]] += colour[nb[~inner]]
        rows.append(np.arange(len(free))), cols.append(np.arange(len(free))), vals.append(diag)
        a = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(len(free),) * 2).tocsc()
        colour[free] = splu(a).solve(rhs)
    step = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))
    keep = np.maximum(step((far - FILL_FRINGE_M) / (FILL_FEATHER_M - FILL_FRINGE_M)), 1 - step((clear - FILL_KEEP_M) / FILL_KEEP_RAMP_M))
    keep[far <= FILL_FRINGE_M] = 0      # the hole and its fringe
    return {"colour": colour.reshape(my, mx, 3).astype(np.float32), "cell": c, "keep": np.rint(keep * 255).astype(np.uint8)}


def _blend_fill(img, fill, rows, cols, hole=None):
    """Lay the sea colour of `sea_fill` over a part of the photo. `rows`, `cols`: the pixel centres of `img` in pixels of the whole photo. `hole`: pixels that take the sea colour whole."""
    keep = fill["keep"][np.ix_(np.minimum(rows.astype(int), fill["keep"].shape[0] - 1), np.minimum(cols.astype(int), fill["keep"].shape[1] - 1))].astype(np.float32) / 255
    if hole is not None:
        keep[hole] = 0
    if (keep == 1).all():
        return img
    at = np.meshgrid(rows / fill["cell"] - 0.5, cols / fill["cell"] - 0.5, indexing="ij")
    sea = np.stack([ndimage.map_coordinates(fill["colour"][..., k], at, order=1, mode="nearest") for k in range(3)], 2)
    return np.where((keep == 1)[..., None], img, np.clip(np.rint(img * keep[..., None] + sea * (1 - keep[..., None])), 0, 255)).astype(np.uint8)


def _tone(x, gain, gamma, knee=None):
    """The tone curve of both grades: `y = 255 * (gain * x / 255) ** gamma`, clipped to 0..255. With `knee`, a curve that passes 255 bends above `knee`; the brightest channel meets
    255 at x = 255: pale ground keeps its detail in place of a flat white. All channels take the same bend, so that a balanced grey stays grey. It starts with slope 1: no step."""
    if knee is None:
        return np.clip(255.0 * np.power(np.clip(gain * x / 255.0, 0, 1), gamma), 0, 255)
    y = 255.0 * np.power(np.maximum(gain * x / 255.0, 0), gamma)
    top = float((255.0 * np.power(gain, gamma)).max())          # the value of the brightest channel at x = 255
    if top <= 255.0:
        return y
    span = top - knee
    s = span / (255.0 - knee)
    t = np.clip((y - knee) / span, 0, 1)
    return np.clip(np.where(y > knee, knee + (255.0 - knee) * s * t / (1.0 + (s - 1.0) * t), y), 0, 255)


NEUTRAL_TARGET, NEUTRAL_GAMMA, NEUTRAL_SPREAD, NEUTRAL_TOP, NEUTRAL_MIN = 232.0, 0.9, 20.0, 0.10, 1000
NEUTRAL_KNEE = 140.0        # measured on the old town of Constanța: pixels with all channels >= 245: raw 2.0 %, no knee 16.3 %, knee 170 7.8 %, 140 6.4 %, 110 5.3 % (flatter)


def grade_neutral(img, valid, fixed=None):
    """One white balance for the whole image and a mild tone curve; no pull to the land cover palette (`aerial.ground_grade: neutral`). Pale grey surfaces (concrete, quays, white roofs) are
    the valid pixels with a spread (max - min of the channels) of at most NEUTRAL_SPREAD, in the brightest NEUTRAL_TOP share of their luminance; the mean of each channel over them goes
    to NEUTRAL_TARGET (a percentile of all pixels would follow yellow sand and roofs). With fewer than NEUTRAL_MIN grey pixels, all valid pixels are used. Then `y = 255 * (x / 255) ** NEUTRAL_GAMMA`, with a soft bend above NEUTRAL_KNEE (`_tone`).
    Gain is limited to 0.6..2. `fixed`: use this gain and measure nothing for it. Return (image, {"mode", "gain", "gamma", "pale_before", "pale_pixels", "mean_before", "mean_after"})."""
    x = img.astype(np.float64)
    v = x[valid]
    grey = v[(v.max(1) - v.min(1)) <= NEUTRAL_SPREAD]
    base = grey if len(grey) >= NEUTRAL_MIN else v
    lum = base @ np.array([0.299, 0.587, 0.114])
    pale = base[lum >= np.quantile(lum, 1.0 - NEUTRAL_TOP)]
    m = pale.mean(0)
    gain = np.clip(NEUTRAL_TARGET / m, 0.6, 2.0) if fixed is None else np.array(fixed, np.float64)
    y = _tone(x, gain, NEUTRAL_GAMMA, NEUTRAL_KNEE)
    rep = lambda a, d=1: [round(float(t), d) for t in a]
    return np.rint(y).astype(np.uint8), {"mode": "neutral", "_curve": (gain, NEUTRAL_GAMMA, NEUTRAL_KNEE), "gain": rep(gain, 3), "gamma": NEUTRAL_GAMMA, "knee": NEUTRAL_KNEE, "pale_before": rep(m), "pale_pixels": int(len(pale)),
                                          "mean_before": rep(v.mean(0)), "mean_after": rep(y[valid].mean(0))}


GRADE_WOODED = 200          # alpha of the land cover texture from this value: wooded ground
GRADE_GAMMA = (0.8, 1.6)    # limits of the tone curve exponent


def grade_ground(img, reference, valid=None):
    """Brief T07 part D item 4a: colour of the ground photo. The photo is bluish and dark (measured on Poiana Brașov: wooded ground R 62 G 80 B 87 against the palette
    forest 86 120 76). For each channel, `y = 255 * (gain * x / 255) ** gamma`: the two numbers are chosen so that the mean of the wooded ground of `img` meets the mean of the
    wooded ground of `reference` (the overview land cover texture, RGBA, alpha = wooded share) and, as far as the limits of gamma allow, the mean of the open ground meets
    the open palette too. The curve is smooth and monotone: no detail of the photo is lost. Return (graded image, {"gain", "gamma", "wooded": {...}, "open": {...}} as measured)."""
    from PIL import Image as _I
    ny, nx = img.shape[:2]
    ref = np.dstack([np.asarray(_I.fromarray(np.ascontiguousarray(reference[..., k])).resize((nx, ny), _I.BILINEAR)) for k in range(4)]).astype(np.float64)      # each channel alone: PIL resizes RGBA with premultiplied alpha
    wood = ref[..., 3] >= GRADE_WOODED
    opn = ~wood
    if valid is not None:          # pixels where the service has no photo do not count
        wood, opn = wood & valid, opn & valid
    x = img.astype(np.float64)
    xw, xo = x[wood].mean(0), x[opn].mean(0) if opn.any() else x[wood].mean(0)
    tw, to = ref[wood][:, :3].mean(0), (ref[opn][:, :3].mean(0) if opn.any() else ref[wood][:, :3].mean(0))
    gain, gamma = np.ones(3), np.ones(3)
    for k in range(3):
        g = (np.log(tw[k]) - np.log(to[k])) / (np.log(xw[k]) - np.log(xo[k])) if abs(np.log(xw[k]) - np.log(xo[k])) > 0.02 else 1.0
        g = float(np.clip(g, *GRADE_GAMMA))
        gamma[k] = g
        lo, hi = 0.2, 6.0       # the mean of the curve is not the curve of the mean: the gain is found by bisection, so that the wooded mean meets its target (90 % of the scene)
        xs = x[wood][::7, k]
        for _ in range(40):
            gain[k] = (lo + hi) / 2
            if (255.0 * np.power(np.clip(gain[k] * xs / 255.0, 0, 1), g)).mean() < tw[k]:
                lo = gain[k]
            else:
                hi = gain[k]
    y = _tone(x, gain, gamma)
    out = np.rint(y).astype(np.uint8)
    rep = lambda a: [round(float(v), 1) for v in a]
    return out, {"_curve": (gain, gamma), "gain": rep(gain), "gamma": rep(gamma), "before": {"wooded": rep(xw), "open": rep(xo)},
                 "after": {"wooded": rep(y[wood].mean(0)), "open": rep(y[opn].mean(0)) if opn.any() else None},
                 "palette": {"wooded": rep(tw), "open": rep(to)}}


def ground_shift_mean(groups):
    """Brief T07 part D item 4b: one shift for the whole image, the mean of the trusted fits of `ground_shift` weighted by their outline points. Return (east, north, used groups)
    or (0, 0, 0) when no fit is trusted."""
    ok = [g for g in groups if g["trusted"]]
    if not ok:
        return 0.0, 0.0, 0
    w = np.array([g["points"] for g in ok], float)
    return float(np.average([g["dx"] for g in ok], weights=w)), float(np.average([g["dy"] for g in ok], weights=w)), len(ok)


def ground_shift(ortho, e0, n0, rings, groups=3, seed=1, pad_m=80.0):
    """Brief T07 part C item 5: the shift of the image against the OSM building outlines (`rings`, local metres) at `groups` places, by the fit of brief 34 (`fit_shift`).
    The outlines are grouped by k-means on their centres, and each fit reads only the crop of the image round its group (the gradient of the whole window needs several GB).
    Return [{"centre": [x, y], "outlines": n, ...fit_shift result}]."""
    from scipy.cluster.vq import kmeans2
    centres = np.array([[r.centroid.x, r.centroid.y] for r in rings])
    _, label = kmeans2(centres, groups, seed=seed, minit="++")
    h, w = ortho.rgb.shape[:2]
    out = []
    for g in range(groups):
        sel = [r for r, lab in zip(rings, label) if lab == g]
        if not sel:
            continue
        x0, y0, x1, y1 = shapely.total_bounds([r for r in sel])
        c0, c1 = max(0, int((x0 + e0 - pad_m - ortho.xmin) / ortho.px)), min(w, int(math.ceil((x1 + e0 + pad_m - ortho.xmin) / ortho.px)))
        r0, r1 = max(0, int((ortho.ymax - (y1 + n0 + pad_m)) / ortho.px)), min(h, int(math.ceil((ortho.ymax - (y0 + n0 - pad_m)) / ortho.px)))
        sub = SimpleNamespace(rgb=ortho.rgb[r0:r1, c0:c1], px=ortho.px, xmin=ortho.xmin + c0 * ortho.px, ymax=ortho.ymax - r0 * ortho.px)
        sub.xmax, sub.ymin = sub.xmin + (c1 - c0) * sub.px, sub.ymax - (r1 - r0) * sub.px
        sub.to_px = lambda x, y, sub=sub: ((np.asarray(x) - sub.xmin) / sub.px, (sub.ymax - np.asarray(y)) / sub.px)
        c = centres[label == g].mean(0)
        out.append({"centre": [round(float(c[0])), round(float(c[1]))], "outlines": len(sel), **fit_shift(sub, sel, e0, n0)})
    return out


def credit_entry(stats):
    """The `manifest.sources` entry of the imagery. `stats["ground_photo"]` (brief T07): the release holds a down-sampled copy of the image, not only values read from it."""
    photo = stats.get("ground_photo")
    prov = next((p for p in PROVIDERS.values() if p.dataset == stats.get("dataset")), MAPN)
    changes = ("Culorile acoperișurilor: familia fiecărui acoperiș citită din imagine (culoarea mediană a pixelilor acoperișului, fără copaci și umbre), "
               "redată ca un ton din paletă apropiat de mostră; niciun pixel din imagine nu este păstrat")
    if photo:
        changes = (f"Imaginea terenului (stratul „Ortofoto”): ortofotografia redusă la {photo['px_m']:g} m pe pixel și comprimată (WebP), afișată ca textură a terenului; "
                   "pixelii imaginii sunt păstrați în fișierul ortho.webp" + ("; " + changes if stats.get("by_result") is not None else ""))
    if prov is not MAPN:
        return {"name": prov.dataset, "release": f"{stats['image_date']}; fetched {stats['fetched']}; pinned {len(stats['pinned'])} files, {stats['pinned'][0]} ...",
                "licence": "nedeclarată de editor", **({"licence_url": prov.licence_url} if prov.licence_url else {}), "credit": prov.credit, "url": prov.service,
                "changes": changes, "caveat": prov.caveat}
    return {"name": DATASET, "release": f"{stats['image_date']}; fetched {stats['fetched']}; pinned {', '.join(stats['pinned'])}",
            "licence": "CC BY 4.0", "licence_url": "https://creativecommons.org/licenses/by/4.0/", "credit": CREDIT, "url": SERVICE,
            "changes": changes,
            "caveat": "setul de date are licența CC BY 4.0; serviciul de afișare nu declară o licență proprie",
            **({"changes_trees_green": "Copaci și verdeața curților: pozițiile coroanelor și petele verzi de teren citite din imagine (mască de vegetație, fără "
                                       "umbre) și desenate ca geometrie; niciun pixel din imagine nu este păstrat"} if stats.get("trees_green") else {})}
