"""Download and pin the source files. Everything goes to the sources folder on the NAS."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import subprocess

import requests

log = logging.getLogger("pipeline")

ROOT = Path(os.environ.get("TOWN3D_ROOT", "/Volumes/geana/NAS-devbox/3d-cities"))
SOURCES, WORK = ROOT / "sources", ROOT / "work"

OSM_URL = "https://download.geofabrik.de/europe/romania-latest.osm.pbf"
EUBUCCO_URL = "https://s3.eubucco.com/eubucco/v0.2/buildings/parquet/nuts_id={r}/{r}.parquet"
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM/"
           "Copernicus_DSM_COG_10_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif")
GEDTM_URL = ("https://s3.opengeohub.org/global/dtm/v1.2/"
             "gedtm_rf_m_30m_s_20060101_20151231_go_epsg.4326.3855_v1.2.tif")
LICENCES = {"osm": "ODbL 1.0, © OpenStreetMap contributors",
            "eubucco": "ODbL 1.0 (EUBUCCO v0.2)",
            "gedtm30": "CC BY 4.0 (GEDTM30 v1.2, doi:10.5281/zenodo.14900180)",
            "dem": "Copernicus DEM GLO-30, free licence with attribution (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA)"}


LOCK = Path(__file__).resolve().parents[1] / "sources.lock.json"     # a copy of the pins that builds of this repository use; git tracks it


def _dump(registry):
    return json.dumps(registry, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def _read(path):
    return json.loads(path.read_text()) if path.exists() else {}


def _write_atomic(path, text):
    """Write `text` to a temporary file in the same folder and rename it: a reader sees the old or the new file, never half of one."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


@contextmanager
def registry_lock(registry_path):
    """An exclusive lock on `<registry>.lock` (flock): two builds on the same machine pin one after the other."""
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    with open(registry_path.with_name(registry_path.name + ".lock"), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _merge(registry_path, name, entry):
    """The body of `pin`; the caller holds `registry_lock` (the lock is not reentrant)."""
    registry = _read(registry_path)
    old = registry.get(name)
    if old is not None and old["sha256"] != entry["sha256"]:
        raise RuntimeError(f"{name} is pinned with sha256 {old['sha256']}, not {entry['sha256']}")
    copy = _read(LOCK)
    held, new = copy.get(name), (old if old is not None else entry)
    if held is not None and held["sha256"] != new["sha256"]:       # checked before any write: neither file changes
        raise RuntimeError(f"{name}: {LOCK} pins sha256 {held['sha256']}, but {registry_path} has {new['sha256']}. "
                           f"The lock in git is the truth for a replay. An update of an input is a deliberate change of the lock in git.")
    if old is None:
        registry[name] = entry
        _write_atomic(registry_path, _dump(registry))
    entry = registry[name]
    if copy.get(name) != entry:
        copy[name] = entry
        _write_atomic(LOCK, _dump(copy))
    return entry


def pin(registry_path, name, entry):
    """Record `entry` under `name`. Under the lock: read SOURCES.json again, merge the entry, write a temporary file and rename it,
    keys sorted (brief 27, review M3). A name that is pinned with another sha256 is an error: a pin never changes. The copy in the
    repository (`LOCK`) gets only the entries that this build uses, not the whole registry of the machine, so that a branch does not
    pick up the pins of other work. Nothing is written when both files already hold the entry (a build of unchanged inputs, L12).
    Return the entry that the registry holds."""
    with registry_lock(registry_path):
        return _merge(registry_path, name, entry)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def dem_url(lon, lat):
    la, lo = math.floor(lat), math.floor(lon)
    return DEM_URL.format(ns="N" if la >= 0 else "S", lat=abs(la), ew="E" if lo >= 0 else "W", lon=abs(lo))


def dem_urls(bounds):
    """The GLO-30 tile URLs that touch `bounds` (lon_min, lat_min, lon_max, lat_max), south-west first, rows then columns.
    A bound on a whole degree belongs to the tile that starts there, as in `dem_url`."""
    lo0, la0 = math.floor(bounds[0]), math.floor(bounds[1])
    lo1, la1 = math.floor(bounds[2]), math.floor(bounds[3])
    return [dem_url(lo + 0.5, la + 0.5) for la in range(la0, la1 + 1) for lo in range(lo0, lo1 + 1)]


def ensure(url, licence):
    """Return the local path of `url`. Download if missing. Check the sha256 against SOURCES.json."""
    SOURCES.mkdir(parents=True, exist_ok=True)
    registry_path = SOURCES / "SOURCES.json"
    registry = _read(registry_path)
    name = url.rsplit("/", 1)[1]
    path = SOURCES / name
    if not path.exists() and (SOURCES / "eubucco" / name).exists():
        path = SOURCES / "eubucco" / name        # the other EUBUCCO regions are pinned in this subfolder
    if not path.exists():
        log.info("download %s", url)
        tmp = path.with_suffix(path.suffix + f".{os.getpid()}.part")
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            last_modified = r.headers.get("Last-Modified")
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        tmp.rename(path)
        entry = {"url": url, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                 "last_modified": last_modified, "sha256": sha256(path), "bytes": path.stat().st_size,
                 "licence": licence}
    else:
        digest = sha256(path)
        entry = registry.get(name)
        if entry is None:
            log.info("pin existing %s", name)
            date = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d")
            entry = {"url": url, "date": date, "last_modified": None, "sha256": digest,
                     "bytes": path.stat().st_size, "licence": licence}
        elif entry["sha256"] != digest:
            raise RuntimeError(f"{name} changed on disk: sha256 {digest} differs from SOURCES.json {entry['sha256']}")
    return path, pin(registry_path, name, entry)


def ensure_dem_tiles(bounds):
    """Pin the GLO-30 tiles that touch `bounds`. Return (list of paths, list of pins). A tile that does not exist (404: open
    sea) is left out; the build stops when no tile exists."""
    paths, pins = [], []
    for url in dem_urls(bounds):
        try:
            path, entry = ensure(url, LICENCES["dem"])
        except requests.HTTPError as e:
            if e.response is None or e.response.status_code not in (403, 404):
                raise
            log.info("no GLO-30 tile at %s (open sea?)", url)
            continue
        paths.append(path)
        pins.append(entry)
    if not paths:
        raise RuntimeError(f"no GLO-30 tile covers the terrain window {bounds}")
    return paths, pins


def crop_osm(pbf, bbox, out):
    """Cut the crop with osmium. The smart strategy keeps complete multipolygon relations."""
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_mtime >= pbf.stat().st_mtime:
        return out
    b = ",".join(f"{v:.6f}" for v in bbox)
    part = out.with_name(f"{out.name}.{os.getpid()}.part")      # a second build of the town never reads half a crop
    cmd = ["osmium", "extract", f"--bbox={b}", "--strategy=smart", "-S", "types=multipolygon",
           "--overwrite", "-f", "osm", "-o", str(part), str(pbf)]
    log.info("osmium extract (bbox %s)", b)
    try:
        subprocess.run(cmd, check=True)
        os.replace(part, out)
    finally:
        part.unlink(missing_ok=True)
    return out


def _window_covers(path, bounds):
    """True when the saved window holds `bounds` (lon_min, lat_min, lon_max, lat_max), give or take one cell: the
    window was cut at whole cells, so it can be one cell smaller than the bounds that made it."""
    import rasterio
    tol = 0.0005
    with rasterio.open(path) as src:
        west, south, east, north = src.bounds
    return west <= bounds[0] + tol and south <= bounds[1] + tol and east >= bounds[2] - tol and north >= bounds[3] - tol


def ensure_gedtm30(town_id, bounds):
    """Pin a window of the GEDTM30 cloud file (docs/specs/terrain.md section 4). `bounds` is
    (lon_min, lat_min, lon_max, lat_max). Later builds read the saved window, not the URL.
    The raw values are metres: the file scale tag (0.1) is not applied."""
    import numpy as np
    import rasterio
    from rasterio.windows import from_bounds

    SOURCES.mkdir(parents=True, exist_ok=True)
    registry_path = SOURCES / "SOURCES.json"
    name = f"gedtm30_{town_id}_window.tif"
    path = SOURCES / name
    if path.exists() and not _window_covers(path, bounds):
        # the pinned window is too small for this build (a wider scene): pin a second window, named by its bounds
        tag = hashlib.sha1(",".join(f"{b:.5f}" for b in bounds).encode()).hexdigest()[:8]
        name = f"gedtm30_{town_id}_window_{tag}.tif"
        path = SOURCES / name
    if path.exists():
        with registry_lock(registry_path):      # a window that another build has just renamed is pinned before the lock opens
            entry = _read(registry_path).get(name)
        if entry is None or entry["sha256"] != sha256(path):
            raise RuntimeError(f"{name} does not match SOURCES.json")
        return path, pin(registry_path, name, entry)
    log.info("read the GEDTM30 window %s", bounds)
    with rasterio.Env(GDAL_HTTP_TIMEOUT=60, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + GEDTM_URL) as src:
            win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
            dem = src.read(1, window=win).astype("float64")
            transform = src.window_transform(win)
            nodata = src.nodata
    if (nodata is not None and (dem == nodata).any()) or not np.isfinite(dem).all() or (dem > 1e6).any():
        raise RuntimeError("the GEDTM30 window holds NoData cells: stop")
    part = path.with_name(f"{path.name}.{os.getpid()}.part")        # written beside the target, renamed when complete
    try:
        with rasterio.open(part, "w", driver="GTiff", height=dem.shape[0], width=dem.shape[1], count=1,
                           dtype="float32", crs="EPSG:4326", transform=transform, compress="lzw") as dst:
            dst.write(dem.astype("float32"), 1)
        head = requests.head(GEDTM_URL, timeout=60)
        entry = {"url": GEDTM_URL, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                 "window_bounds_lonlat": [round(b, 6) for b in bounds],
                 "etag": head.headers.get("ETag"), "last_modified": head.headers.get("Last-Modified"),
                 "sha256": sha256(part), "bytes": part.stat().st_size, "licence": LICENCES["gedtm30"]}
        with registry_lock(registry_path):      # rename and pin in one step: a second build never sees a window without its pin
            os.replace(part, path)
            entry = _merge(registry_path, name, entry)
    finally:
        part.unlink(missing_ok=True)
    return path, entry
