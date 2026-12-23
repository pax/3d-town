"""Ready meshes as landmarks (docs/specs/mesh-landmarks.md): a monument that is built outside the pipeline, for example in `experiments/`,
stands in the town scene as it is. `towns/<id>/overrides/meshes.yaml` names the files. A town without that file builds as before."""
import logging
from pathlib import Path

import numpy as np
import yaml
from shapely.geometry import Polygon

from .scene import Building
from .landmarks import LandmarkError, Model, Parts

log = logging.getLogger("pipeline")
SPEC = "docs/specs/mesh-landmarks.md"
OVERVIEW_SKIP = (1.0, 5.0)     # m2, m: triangles under both (windows, rails, relief) stay out of the overview


def _arrays(parts):
    tri, rgb, part, names = [], [], [], sorted(parts)
    for i, n in enumerate(names):
        for t, c in parts[n]:
            t = np.round(np.asarray(t, float), 2)
            t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-4]
            tri.append(t)
            rgb.append(np.tile([int(c[k:k + 2], 16) for k in (1, 3, 5)], (len(t), 1)))
            part.append(np.full(len(t), i))
    return dict(tri=np.concatenate(tri).astype("<f4"), rgb=np.concatenate(rgb).astype("u1"), part=np.concatenate(part).astype("<u2"), names=np.array(names))


def write_mesh(path, parts, hull, relief=None, overview=None):
    """The writer for the monuments. `parts`: {name: [(triangles (M, 3, 3) in model metres, "#rrggbb"), ...]}; `hull`: outline of the site;
    `relief`: (x0, y0, step, z (rows = y)) ground heights for the town terrain, NaN = keep the terrain; `overview`: lighter parts for the
    overview (a scan needs them: all its triangles are small). The same input gives the same bytes."""
    data = _arrays(parts)
    data["hull"] = np.round(np.asarray(hull, float), 2)
    if relief is not None:
        data.update(relief_x0y0step=np.array(relief[:3], float), relief_z=np.round(relief[3], 2).astype("<f4"))
    if overview is not None:
        data.update({"overview_" + k: v for k, v in _arrays(overview).items()})
    np.savez_compressed(path, **data)


def load_meshes(path, e0, n0, terrain_box=None):
    """The records of `meshes.yaml` with their data. A site that is not whole inside `terrain_box` is left out."""
    path = Path(path)
    out = []
    for key, P in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).items() if path.exists() else ():
        with np.load(path.parent / P["mesh"]) as z:
            d = {k: z[k] for k in z.files}
        shift = np.array([P["east"] - e0, P["north"] - n0])
        site = Polygon(d["hull"] + shift)
        if terrain_box is not None and not terrain_box.buffer(-1).contains(site):
            log.info("mesh %s: outside this scene, left out", key)
            continue
        out.append({"key": key, "P": P, "data": d, "shift": shift, "site": site})
    return out


def patch_relief(meshes, elev, half_x, half_y, cell):
    """Set the terrain nodes under a site to the relief of its model: bilinear between four known values, otherwise the terrain stays."""
    for m in meshes:
        d = m["data"]
        if "relief_z" not in d:
            continue
        x0, y0, step = d["relief_x0y0step"]
        z = d["relief_z"].astype(float)
        X, Y = np.meshgrid(-half_x + cell * np.arange(elev.shape[1]), -half_y + cell * np.arange(elev.shape[0]))
        gx, gy = (X - m["shift"][0] - x0) / step, (Y - m["shift"][1] - y0) / step
        inside = (gx >= 0) & (gy >= 0) & (gx < z.shape[1] - 1) & (gy < z.shape[0] - 1)
        i, j = gx[inside].astype(int), gy[inside].astype(int)
        fx, fy = gx[inside] - i, gy[inside] - j
        v = (z[j, i] * (1 - fx) + z[j, i + 1] * fx) * (1 - fy) + (z[j + 1, i] * (1 - fx) + z[j + 1, i + 1] * fx) * fy + m["P"]["elevation_m"]
        old = elev[inside]
        known = np.isfinite(v)
        elev = elev.copy()
        elev[inside] = np.where(known, v, old)
        log.info("mesh %s: %d terrain nodes set, change %.1f to %.1f m", m["key"], known.sum(), *(f((v - old)[known]) for f in (np.min, np.max)))
    return elev


def _model(d, pre, m, elevation0):
    parts, rgb = Parts(), d[pre + "rgb"]
    for i, name in enumerate(d[pre + "names"]):
        here = d[pre + "part"] == i
        for c in np.unique(rgb[here], axis=0):
            parts.add(str(name), d[pre + "tri"][here & (rgb == c).all(1)].astype(float), "#%02x%02x%02x" % tuple(c))
    model = Model(parts, (*m["shift"], 0.0), m["P"]["elevation_m"] - elevation0)
    model.unlit_prefix = tuple(m["P"].get("unlit") or ())
    return model


def add_meshes(meshes, buildings, elevation0):
    """Replace the generated buildings of each site by the mesh: the ids in `replaces`, and all that stand inside the site (`clear: false`: only the ids)."""
    for m in meshes:
        P, d = m["P"], m["data"]
        model = _model(d, "", m, elevation0)
        if "overview_tri" in d:
            model.overview_model = _model(d, "overview_", m, elevation0)
        else:
            model.overview_skip = OVERVIEW_SKIP
        ids, site = set(P.get("replaces") or []), m["site"]
        gone = [b for b in buildings if b.osm in ids or b.parent in ids or (P.get("clear", True) and site.contains(b.poly.representative_point()))]
        missing = ids - {b.osm for b in gone} - {b.parent for b in gone}
        if missing:
            raise LandmarkError(f"mesh {m['key']}: not in the buildings of the scene: {sorted(missing)}")
        fid = min((b.fid for b in gone), default=max((b.fid for b in buildings), default=0) + 1)
        dead = {id(b) for b in gone}
        buildings = [b for b in buildings if id(b) not in dead]
        top = round(float(P["height_m"]), 2)
        buildings.append(Building(
            fid=fid, osm=P["osm"], poly=site, kind="landmark", name=P["name"], height_m=top, eave_m=round(float(P.get("eave_m", top)), 2),
            roof_shape="landmark", height_method="landmark_model", height_source={"dataset": SPEC, "id": m["key"]}, model=model))
        log.info("mesh %s: fid %d, %d triangles, %d generated buildings replaced (%s)", m["key"], fid, model.triangles, len(gone), ", ".join(b.osm or "-" for b in gone))
    return sorted(buildings, key=lambda b: b.fid)
