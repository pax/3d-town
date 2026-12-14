"""Brief 21: shared helpers for the height-evidence scripts (OSM window, EUBUCCO match, work paths).

Run every script with the pipeline's Python, not `uv run` (it re-installs the shared editable project):
  PY=/Volumes/geana/NAS-devbox/3d-cities/work/venv-pipeline/bin/python
  $PY -I scripts/he21_osm.py
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "pipeline"))
WORK = Path("/Volumes/geana/NAS-devbox/3d-cities/work/evidence-21")
SRC = Path("/Volumes/geana/NAS-devbox/3d-cities/sources")
EVID = REPO / "docs" / "evidence"
TOWNS = ["brasov", "sibiu", "oradea", "sighisoara"]
EUB_FILE = {"brasov": SRC / "RO12.parquet", "sibiu": SRC / "RO12.parquet",
            "sighisoara": SRC / "RO12.parquet", "oradea": SRC / "eubucco" / "RO11.parquet"}
T_3035 = Transformer.from_crs(4326, 3035, always_xy=True)


def to3035(geom):
    return shapely.transform(geom, lambda c: np.column_stack(T_3035.transform(c[:, 0], c[:, 1])))


def load_window(town):
    """OSM buildings of the 10 km window: list of dicts {ref, kind, tags, version, ts, geom (EPSG:3035)}.
    Built by scripts/he21_osm.py from work/evidence-21/osm/<town>.geojsonseq."""
    with open(WORK / "out" / f"{town}-osm.pkl", "rb") as f:
        return pickle.load(f)


def load_release(town):
    return json.loads((WORK / "rel" / town / "buildings.json").read_text())["buildings"]


def summ(d):
    d = np.asarray(d, float)
    if len(d) == 0:
        return None
    return {"n": int(len(d)), "median": round(float(np.median(d)), 2),
            "median_abs": round(float(np.median(np.abs(d))), 2),
            "p90_abs": round(float(np.percentile(np.abs(d), 90)), 2),
            "mean": round(float(d.mean()), 2), "p10": round(float(np.percentile(d, 10)), 2),
            "p90": round(float(np.percentile(d, 90)), 2)}
