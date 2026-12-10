"""Build one town: fetch, features, heights, terrain, scene, release."""
from collections import Counter
import logging
from pathlib import Path
import time

import numpy as np
from pyproj import Transformer
import shapely
from shapely import STRtree, box
from shapely.ops import transform, unary_union
import yaml

from . import fetch
from .export import write_release
from .features import read_osm, repair, split_features, to_local_transformer
from .landmarks import apply_landmarks
from .heights import assign_heights, load_eubucco, load_overrides, match_eubucco
from .scene import Building, build_scene
from .terrain import Terrain, load_dem_terrain

log = logging.getLogger("pipeline")
REPO = Path(__file__).resolve().parents[2]
CELL_M = 8.0
MIN_PIECE_M2 = 8.0


def _osm_sort_key(osm, seq):
    kind, num = osm.split("/")
    return (0 if kind == "way" else 1, int(num), seq)


def _make_items(feats, half_ctx):
    """Repair footprints, filter by the representative point, attach parts. Return outline items
    and part items (each a dict with osm, tags, poly)."""
    clip = box(-half_ctx, -half_ctx, half_ctx, half_ctx)

    def pieces(raw):
        out = []
        for oid, tags, geom in raw:
            for k, p in enumerate(repair(geom)):
                p = shapely.make_valid(p.simplify(0.1, preserve_topology=True))
                for q in repair(p):
                    rp = q.representative_point()
                    if abs(rp.x) <= half_ctx and abs(rp.y) <= half_ctx:
                        # keep the footprint inside the terrain: no volumes beyond the apron
                        for r in repair(q.intersection(clip), MIN_PIECE_M2):
                            out.append({"osm": oid, "tags": tags, "poly": r})
        return out
    outlines, parts = pieces(feats["buildings"]), pieces(feats["parts"])
    # a part belongs to the outline that holds at least half of its area
    tree = STRtree([o["poly"] for o in outlines])
    attached, orphans = [], []
    for part in parts:
        best, best_cover = None, 0.5
        for j in tree.query(part["poly"]):
            cover = outlines[j]["poly"].intersection(part["poly"]).area / part["poly"].area
            if cover >= best_cover:
                best, best_cover = j, cover
        (attached if best is not None else orphans).append((best, part))
    return outlines, attached, [p for _, p in orphans]


def build_town(town_yaml, out_dir=None):
    t0 = time.time()
    cfg = yaml.safe_load(Path(town_yaml).read_text(encoding="utf-8"))
    town_dir = Path(town_yaml).resolve().parent
    tid, seed = cfg["id"], cfg.get("seed", 1)
    size, buf = cfg["size_m"], cfg["buffer_m"]
    half_det, half_ctx = size / 2, size / 2 + buf
    lon0, lat0 = cfg["centre"]["lon"], cfg["centre"]["lat"]
    out_dir = Path(out_dir) if out_dir else REPO / "viewer/public/towns" / tid

    # 2. fetch
    pbf, osm_src = fetch.ensure(fetch.OSM_URL, fetch.LICENCES["osm"])
    eub, eub_src = fetch.ensure(fetch.EUBUCCO_URL.format(r=cfg["eubucco_region"]), fetch.LICENCES["eubucco"])
    dem, dem_src = fetch.ensure(fetch.dem_url(lon0, lat0), fetch.LICENCES["dem"])
    fwd, e0, n0 = to_local_transformer(lon0, lat0)
    back = Transformer.from_crs(3844, 4326, always_xy=True)
    m = half_ctx + 60
    corners = [back.transform(e0 + sx * m, n0 + sy * m) for sx in (-1, 1) for sy in (-1, 1)]
    bbox = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
    crop = fetch.crop_osm(pbf, bbox, fetch.WORK / tid / f"crop-{osm_src['sha256'][:8]}.osm")

    # 3. features
    raw = read_osm(crop, lon0, lat0)
    feats = split_features(raw, half_ctx)
    outlines, attached, orphans = _make_items(feats, half_ctx)
    outlines += orphans
    log.info("buildings: %d outlines (%d orphan parts), %d attached parts", len(outlines), len(orphans), len(attached))

    # 4. heights
    to3035 = Transformer.from_crs(3844, 3035, always_xy=True)
    def p3035(poly):
        return shapely.transform(poly, lambda c: np.column_stack(to3035.transform(c[:, 0] + e0, c[:, 1] + n0)))
    corners35 = [to3035.transform(e0 + sx * (half_ctx + 100), n0 + sy * (half_ctx + 100)) for sx in (-1, 1) for sy in (-1, 1)]
    box35 = (min(c[0] for c in corners35), min(c[1] for c in corners35), max(c[0] for c in corners35), max(c[1] for c in corners35))
    rows = load_eubucco(eub, box35)
    matches = match_eubucco([p3035(o["poly"]) for o in outlines], rows)
    log.info("EUBUCCO matches: %d of %d outlines", len(matches), len(outlines))
    overrides = load_overrides(town_dir / "overrides")
    assign_heights(outlines, matches, overrides)
    by_idx = {id(o): o for o in outlines}
    # parts: own tags first, else inherit from the parent outline
    part_items = []
    for j, part in attached:
        part["parent"] = outlines[j]
        part_items.append(part)
    pending = assign_heights(part_items, {}, overrides, finish=False)
    for part in pending:
        par = part["parent"]
        part.update(height_m=par["height_m"], eave_hint=par["eave_hint"], levels=par["levels"],
                    height_method=par["height_method"],
                    height_source={**par["height_source"], "inherited_from": par["osm"]})
        part["tags"] = {**part["tags"]}
    # parent remainder: the outline minus its parts
    covered = {}
    for part in part_items:
        covered.setdefault(id(part["parent"]), []).append(part["poly"])
    final = []
    for o in outlines:
        polys = covered.get(id(o))
        pieces = [o["poly"]]
        if polys:
            pieces = [q for q in repair(o["poly"].difference(unary_union(polys)), MIN_PIECE_M2)]
        for q in pieces:
            final.append({**o, "poly": q})
    final += part_items

    # 5. terrain (needed for the origin elevation)
    n_cells = int(np.ceil(2 * half_ctx / CELL_M))
    cell = 2 * half_ctx / n_cells
    elev = load_dem_terrain(dem, lambda X, Y: back.transform(X + e0, Y + n0), half_ctx, cell)
    probe = Terrain(half_ctx, cell, elev, 0.0)
    elevation0 = float(probe.height(0.0, 0.0))
    terrain = Terrain(half_ctx, cell, elev, elevation0)

    # buildings -> contract records
    final.sort(key=lambda it: _osm_sort_key(it["osm"], 0))
    buildings = []
    for k, it in enumerate(final, start=1):
        c = it["poly"].representative_point()
        ctx = abs(c.x) > half_det or abs(c.y) > half_det
        buildings.append(Building(
            fid=k, osm=it["osm"], poly=it["poly"], kind="context" if ctx else "building",
            name=it["tags"].get("name"), tags=it["tags"], height_m=it["height_m"], levels=it["levels"],
            eave_hint=it["eave_hint"], height_method=it["height_method"], height_source=it["height_source"]))

    buildings = apply_landmarks(town_dir / "overrides" / "landmarks.yaml", buildings,
                                [(o["osm"], o["poly"]) for o in outlines + part_items], terrain)

    # surfaces
    terrain_box = box(-half_ctx, -half_ctx, half_ctx, half_ctx)
    def merged(key):
        g = unary_union([x for x in feats[key] if x is not None and not x.is_empty])
        return shapely.make_valid(g).intersection(terrain_box).simplify(0.2) if not g.is_empty else g
    plaza, road, water, green = (merged(k) for k in ("plaza", "road", "water", "green"))
    road = road.difference(plaza)
    surfaces = [("green", "green", green, 0.05), ("water", "water", water, 0.08),
                ("roads", "road", road, 0.12), ("roads", "plaza", plaza, 0.12)]
    layers, bases = build_scene(buildings, terrain, surfaces, feats["trees"], seed)

    # 7. export
    credit = [
        {"name": "OpenStreetMap", "release": f"Geofabrik romania-latest, {osm_src['date']}, sha256 {osm_src['sha256'][:12]}",
         "licence": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": fetch.OSM_URL},
        {"name": "EUBUCCO", "release": f"v0.2 {cfg['eubucco_region']}, sha256 {eub_src['sha256'][:12]}",
         "licence": "ODbL 1.0", "credit": "EUBUCCO v0.2 (Milojevic-Dupont et al.)", "url": eub_src["url"]},
        {"name": "Copernicus DEM GLO-30", "release": f"{dem.name}, sha256 {dem_src['sha256'][:12]}",
         "licence": "Copernicus DEM licence", "credit": "Contains Copernicus DEM GLO-30 data, © DLR e.V. and Airbus Defence and Space GmbH, provided under COPERNICUS by the EU and ESA",
         "url": dem_src["url"]},
    ]
    origin = {"lon": lon0, "lat": lat0, "east": round(e0, 2), "north": round(n0, 2), "elevation": round(elevation0, 2)}
    manifest = write_release(out_dir, cfg, origin, layers, buildings, credit)
    print_summary(manifest, buildings, layers, time.time() - t0, bases)
    return manifest


def print_summary(manifest, buildings, layers, seconds, bases=None):
    s = manifest["stats"]
    print("\n== build summary ==")
    print(f"buildings: {s['buildings']}  (building {sum(b.kind == 'building' for b in buildings)}, "
          f"context {sum(b.kind == 'context' for b in buildings)})")
    print("by height_method:", dict(sorted(s["by_height_method"].items())))
    print("by roof_shape:", dict(sorted(s["by_roof_shape"].items())))
    print("layers (vertices):", {k: len(v[0]) for k, v in layers.items()})
    print(f"scene.glb: {manifest['files']['scene']['bytes']} bytes; buildings.json: {manifest['files']['buildings']['bytes']} bytes")
    if bases:
        buried = np.array([v[1] for v in bases.values()])
        print(f"wall base below terrain (m): median {np.median(buried):.2f}, p95 {np.percentile(buried, 95):.2f}, "
              f"max {buried.max():.2f}; buildings over 3 m: {(buried > 3).sum()}")
    print(f"built in {seconds:.1f} s")
