"""Download and pin the source files. Everything goes to the sources folder on the NAS."""
from datetime import datetime, timezone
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


LOCK = Path(__file__).resolve().parents[1] / "sources.lock.json"     # a copy of SOURCES.json that git tracks


def _save(registry_path, registry):
    """Write SOURCES.json on the NAS and its copy in the repository (the NAS file is not in git)."""
    text = json.dumps(registry, indent=2, ensure_ascii=False) + "\n"
    for path in (registry_path, LOCK):        # write only when the content changes: a build of unchanged inputs leaves both files alone (L12)
        if not path.exists() or path.read_text() != text:
            path.write_text(text)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def dem_url(lon, lat):
    la, lo = math.floor(lat), math.floor(lon)
    return DEM_URL.format(ns="N" if la >= 0 else "S", lat=abs(la), ew="E" if lo >= 0 else "W", lon=abs(lo))


def ensure(url, licence):
    """Return the local path of `url`. Download if missing. Check the sha256 against SOURCES.json."""
    SOURCES.mkdir(parents=True, exist_ok=True)
    registry_path = SOURCES / "SOURCES.json"
    registry = json.loads(registry_path.read_text()) if registry_path.exists() else {}
    name = url.rsplit("/", 1)[1]
    path = SOURCES / name
    if not path.exists() and (SOURCES / "eubucco" / name).exists():
        path = SOURCES / "eubucco" / name        # the other EUBUCCO regions are pinned in this subfolder
    if not path.exists():
        log.info("download %s", url)
        tmp = path.with_suffix(path.suffix + ".part")
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            last_modified = r.headers.get("Last-Modified")
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        tmp.rename(path)
        registry[name] = {"url": url, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                          "last_modified": last_modified, "sha256": sha256(path), "bytes": path.stat().st_size,
                          "licence": licence}
    else:
        digest = sha256(path)
        entry = registry.get(name)
        if entry is None:
            log.info("pin existing %s", name)
            date = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d")
            registry[name] = {"url": url, "date": date, "last_modified": None, "sha256": digest,
                              "bytes": path.stat().st_size, "licence": licence}
        elif entry["sha256"] != digest:
            raise RuntimeError(f"{name} changed on disk: sha256 {digest} differs from SOURCES.json {entry['sha256']}")
    _save(registry_path, registry)
    return path, registry[name]


def crop_osm(pbf, bbox, out):
    """Cut the crop with osmium. The smart strategy keeps complete multipolygon relations."""
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_mtime >= pbf.stat().st_mtime:
        return out
    b = ",".join(f"{v:.6f}" for v in bbox)
    cmd = ["osmium", "extract", f"--bbox={b}", "--strategy=smart", "-S", "types=multipolygon",
           "--overwrite", "-o", str(out), str(pbf)]
    log.info("osmium extract (bbox %s)", b)
    subprocess.run(cmd, check=True)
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
    registry = json.loads(registry_path.read_text()) if registry_path.exists() else {}
    name = f"gedtm30_{town_id}_window.tif"
    path = SOURCES / name
    if path.exists() and not _window_covers(path, bounds):
        # the pinned window is too small for this build (a wider scene): pin a second window, named by its bounds
        tag = hashlib.sha1(",".join(f"{b:.5f}" for b in bounds).encode()).hexdigest()[:8]
        name = f"gedtm30_{town_id}_window_{tag}.tif"
        path = SOURCES / name
    if path.exists():
        entry = registry.get(name)
        if entry is None or entry["sha256"] != sha256(path):
            raise RuntimeError(f"{name} does not match SOURCES.json")
        return path, entry
    log.info("read the GEDTM30 window %s", bounds)
    with rasterio.Env(GDAL_HTTP_TIMEOUT=60, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + GEDTM_URL) as src:
            win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
            dem = src.read(1, window=win).astype("float64")
            transform = src.window_transform(win)
            nodata = src.nodata
    if (nodata is not None and (dem == nodata).any()) or not np.isfinite(dem).all() or (dem > 1e6).any():
        raise RuntimeError("the GEDTM30 window holds NoData cells: stop")
    with rasterio.open(path, "w", driver="GTiff", height=dem.shape[0], width=dem.shape[1], count=1,
                       dtype="float32", crs="EPSG:4326", transform=transform, compress="lzw") as dst:
        dst.write(dem.astype("float32"), 1)
    head = requests.head(GEDTM_URL, timeout=60)
    registry[name] = {"url": GEDTM_URL, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                      "window_bounds_lonlat": [round(b, 6) for b in bounds],
                      "etag": head.headers.get("ETag"), "last_modified": head.headers.get("Last-Modified"),
                      "sha256": sha256(path), "bytes": path.stat().st_size, "licence": LICENCES["gedtm30"]}
    _save(registry_path, registry)
    return path, registry[name]
