"""A tiny synthetic release for viewer tests. Everything here is invented: no real data."""
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely import Polygon, LineString, box, unary_union
from shapely.affinity import rotate, translate

from . import forest
from .export import write_release, write_tiled_release
from .streets import write_streets
from .scene import Building, build_scene
from .terrain import Terrain
from .tiled import build_overview, build_tiles
from .tiles import Tiling

TOWN = {"id": "fixture", "name": "Fixture (synthetic)", "size_m": 120, "buffer_m": 30,
        "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}}
LON, LAT = 25.589, 45.642


def _rect(cx, cy, w, d, angle=0):
    return rotate(box(cx - w / 2, cy - d / 2, cx + w / 2, cy + d / 2), angle, origin=(cx, cy))


# Brief 80: invented details (v2.21) for three fixture buildings: an address, a POI, a wikipedia tag.
FIXTURE_INFO = {"schema": 1, "info": {
    "1": {"addr": [{"street": "Strada Exemplu", "housenumber": "12", "postcode": "500001", "city": "Fixture", "from": "building"}]},
    "2": {"pois": [{"osm": "node/9100", "name": "Cafeneaua Sintetică", "kind": "amenity=cafe", "addr": "Strada Exemplu 14", "opening_hours": "Mo-Su 08:00-20:00"}],
          "addr": [{"street": "Strada Exemplu", "housenumber": "14", "from": "node/9100"}]},
    "5": {"tags": {"historic": "tower", "wikipedia": "ro:Turnul Sintetic", "start_date": "1450"}},
}}


def build_fixture(out_dir, seed=1):
    half, cell = TOWN["size_m"] / 2 + TOWN["buffer_m"], 3.0
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 600 + 0.12 * Y + 1.5 * np.sin(X / 25.0)          # a slope towards the north
    centre = float(600 + 1.5 * np.sin(0))
    terrain = Terrain(half, cell, elev, centre)

    court = _rect(-20, -30, 30, 24).difference(_rect(-20, -30, 10, 8))
    l_shape = Polygon([(-5, -10), (15, -10), (15, 0), (5, 0), (5, 8), (-5, 8)])
    rows = [
        # fid, poly, kind, name, tags, height, levels, method, source
        (1, _rect(-30, 20, 14, 9, 8), "building", "Gabled house", {}, 11.5, 3, "osm_levels", {"dataset": "OpenStreetMap", "rule": "3 levels x 3 m + 2.5 m roof"}),
        (2, _rect(10, 28, 12, 12), "building", "Hipped house", {"roof:shape": "hipped"}, 13.2, None, "osm_height", {"dataset": "OpenStreetMap", "tag": "height=13.2"}),
        (3, l_shape, "building", None, {}, 14.1, None, "eubucco_estimate",
         {"dataset": "EUBUCCO v0.2", "id": "RO12_synthetic_0001", "iou": 0.91, "interval_m": [11.5, 16.8]}),
        (4, court, "building", "Courtyard block", {}, 15.0, None, "override", {"dataset": "towns/fixture/overrides", "note": "synthetic review"}),
        (5, _rect(32, -30, 8, 8), "landmark", "Synthetic tower", {"roof:shape": "pyramidal"}, 28.0, None, "landmark_model",
         {"dataset": "parametric", "note": "synthetic model"}),
        (6, _rect(45, 5, 8, 6), "building", None, {}, 8.0, None, "default", {"dataset": "default", "rule": "8 m, levels unknown"}),
        (7, _rect(-70, 10, 16, 12), "context", None, {}, 12.0, None, "eubucco_estimate",
         {"dataset": "EUBUCCO v0.2", "id": "RO12_synthetic_0002", "iou": 0.8, "interval_m": [9.0, 15.0]}),
        (8, _rect(70, -20, 20, 10), "context", None, {}, 9.0, None, "default", {"dataset": "default", "rule": "8 m, levels unknown"}),
        (9, _rect(10, 75, 14, 14), "context", None, {}, 16.0, None, "osm_height", {"dataset": "OpenStreetMap", "tag": "height=16"}),
    ]
    buildings = [Building(fid=r[0], osm=f"way/{9000 + r[0]}", poly=r[1], kind=r[2], name=r[3], tags=r[4],
                          height_m=r[5], levels=r[6], height_method=r[7], height_source=r[8]) for r in rows]
    road = LineString([(-90, -5), (90, -5)]).buffer(4, cap_style="flat")
    plaza = _rect(30, 45, 30, 20)
    green = _rect(-45, -10, 24, 18)
    surfaces = [("green", "green", green, 0.05), ("roads", "road", road, 0.10), ("roads", "plaza", plaza, 0.10)]
    trees = [(-45, -10), (-40, -14), (-50, -6), (25, 40), (35, 50)]
    layers, _ = build_scene(buildings, terrain, surfaces, trees, seed)

    e, nn = Transformer.from_crs(4326, 3844, always_xy=True).transform(LON, LAT)
    origin = {"lon": LON, "lat": LAT, "east": round(e, 2), "north": round(nn, 2), "elevation": centre}
    sources = [{"name": "Synthetic fixture", "release": "none", "licence": "CC0 (invented geometry)",
                "credit": "Synthetic data for viewer tests", "url": ""}]
    return write_release(out_dir, {**TOWN, "_info": FIXTURE_INFO}, origin, layers, buildings, sources, built="2026-01-01T00:00:00Z")


TOWN_TILED = {"id": "fixture-tiled", "name": "Fixture, tiled (synthetic)", "size_m": 360, "buffer_m": 0,
              "home_camera": {"bearing": 30, "tilt": 50, "zoom": 1.0}}


def build_tiled_fixture(out_dir, seed=1):
    """A tiny synthetic release of schema 2: 3 x 3 tiles of 120 m. The centre tile holds the buildings of the fixture,
    two more stand in the tiles to the east and north-west. A small wood lies in the north-west tile."""
    tiling = Tiling(360, 120)
    half, cell = 180.0, 4.0
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 600 + 0.12 * Y + 1.5 * np.sin(X / 25.0)
    terrain = Terrain(half, cell, elev, 600.0)
    buildings = _tiled_buildings()
    wood = _rect(-120, 120, 90, 90)
    surfaces = [("roads", "road", LineString([(-178, -5), (178, -5)]).buffer(3, cap_style="flat"), 0.10),
                ("green", "green", _rect(-60, -10, 24, 18), 0.05), ("forest", "forest", wood, 0.05)]
    points = forest.scatter(wood, 9.0, seed, 300)
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], points, seed, tiling)
    overview, _ = build_overview(buildings, terrain, tiling, {"forest": wood}, seed)
    e, nn = Transformer.from_crs(4326, 3844, always_xy=True).transform(LON, LAT)
    origin = {"lon": LON, "lat": LAT, "east": round(e, 2), "north": round(nn, 2), "elevation": 600.0}
    sources = [{"name": "OpenStreetMap", "release": "synthetic", "licence": "ODbL 1.0", "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/",
                "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/copyright", "changes": "Invented geometry, no real data"},
               {"name": "EUBUCCO", "release": "synthetic", "licence": "ODbL 1.0", "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/",
                "credit": "EUBUCCO v0.2 (invented values)", "url": "https://eubucco.com"}]
    manifest = write_tiled_release(out_dir, TOWN_TILED, tiling, origin, overview, tiles, buildings, sources, built="2026-01-01T00:00:00Z")
    write_fixture_photos(out_dir)
    return write_fixture_streets(out_dir)


# Brief 143, contract v2.63: invented streets of the tiled fixture. The first one lies on the road of the fixture.
FIXTURE_STREETS = {"schema": 1, "streets": [
    {"name": "Bulevardul Sintetic", "class": 1, "lines": [[-175, 100, 175, 100]]},
    {"name": "Piața Republicii", "class": 2, "lines": [[-60, -160, -60, 160]]},
    {"name": "Strada Exemplu", "class": 3, "lines": [[-178, 5, 178, 5]]},
]}


def write_fixture_streets(out_dir):
    """Add `streets.json` to an existing fixture release; changes only the manifest and streets.json."""
    import json
    from pathlib import Path
    out = Path(out_dir)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    manifest["files"]["streets"] = write_streets(out, FIXTURE_STREETS)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _tiled_buildings():
    src = {"dataset": "Valoare implicită", "id": "8 m"}
    return [
        Building(fid=1, osm="way/9001", poly=_rect(-30, 20, 14, 9, 8), name="Gabled house", height_m=11.5, levels=3,
                 height_method="osm_levels", height_source={"dataset": "OpenStreetMap", "id": "building:levels=3"}),
        Building(fid=2, osm="way/9002", poly=_rect(10, 28, 12, 12), name="Hipped house", tags={"roof:shape": "hipped"},
                 height_m=13.2, height_method="osm_height", height_source={"dataset": "OpenStreetMap", "id": "height tag"}),
        Building(fid=3, osm="way/9003", poly=Polygon([(-5, -10), (15, -10), (15, 0), (5, 0), (5, 8), (-5, 8)]), height_m=14.1,
                 height_method="eubucco_estimate", height_source={"dataset": "EUBUCCO v0.2", "id": "RO12-100037", "iou": 0.9, "interval_m": [11.5, 16.8]}),
        Building(fid=4, osm="way/9004", poly=_rect(45, 5, 8, 6), height_m=8.0, height_method="default", height_source=src),
        Building(fid=5, osm="way/9005", poly=_rect(-130, -130, 16, 10), name="Far north-west house", height_m=9.0, height_method="default", height_source=src),
        Building(fid=7, osm="way/9007", poly=_rect(-4, -38, 9, 6), name="Southern shed", height_m=6.0, height_method="default", height_source=src),
        Building(fid=6, osm="way/9006", poly=_rect(150, 10, 18, 12), name="Far east house", height_m=10.0, height_method="default", height_source=src),
    ]


# Brief P01, contract v2.34: invented photo catalogue for the tiled fixture. Points are given in scene metres (x east, north) and converted to
# WGS 84, so that the data looks like the real catalogue. The branches: a place on a building, lost, local (approximate), without position,
# street; with demo positions on (every photo gets what is missing, marked `demo`; the real counts show the branches); a photo with camera and bearing, camera and derived bearing, `fov` (set by hand below: the catalogue has no such column),
# camera only, subject only (own point, OSM reference, entity), both, by street, unplaced, undated. A group has no fixture building: the
# unit tests cover it.
PHOTO_APPROVAL = {"by": "fixture", "date": "2026-12-21", "scope": "synthetic photos.json of the fixture", "note": "invented data"}


def write_fixture_photos(out_dir):
    """Add `photos.json` to an existing tiled fixture release; it reads the manifest and buildings.json that are there, and changes only the
    manifest and photos.json (the committed fixture is not rebuilt: its tiles come from an older engine)."""
    import json
    from pathlib import Path
    from .photos import CAMERA_COLS, SUBJECT_COLS, Scene, build_photos, write_photos, manifest_text
    fwd = Transformer.from_crs(4326, 3844, always_xy=True)
    back = Transformer.from_crs(3844, 4326, always_xy=True)

    def ll(x, north):
        lng, lat = back.transform(o["east"] + x, o["north"] + north)
        return round(lat, 6), round(lng, 6)

    def pt(x, north):
        return dict(zip(("lat", "lng"), ll(x, north)))

    out = Path(out_dir)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    o = manifest["origin"]
    half, cell = 180.0, 4.0                       # the terrain of `build_tiled_fixture`
    ax = -half + cell * np.arange(int(2 * half / cell) + 1)
    X, Y = np.meshgrid(ax, ax)
    terrain = Terrain(half, cell, 600 + 0.12 * Y + 1.5 * np.sin(X / 25.0), 600.0)
    bj = json.loads((out / "buildings.json").read_text(encoding="utf-8"))
    scene = Scene(bj, terrain, lambda lng, lat: (lambda e, n: (e - o["east"], n - o["north"]))(*fwd.transform(lng, lat)), half)
    places = {"entities": [
        {"id": "E-HOUSE", "name": "Casa cu fronton", "altNames": ["Gabled house"], "built": 1890, "gone": None, "osm": "way/9001", "lat": None, "lng": None},
        {"id": "E-LOST", "name": "Pavilionul dispărut", "altNames": [], "built": 1880, "gone": 1935, "osm": "way/9002", **pt(-60, -40)},
        {"id": "E-LOCAL", "name": "Hala cu poziție locală", "altNames": [], "built": None, "gone": None, "osm": "", "lat": None, "lng": None},
        {"id": "E-POINT", "name": "Fântâna", "altNames": [], "built": None, "gone": None, "osm": "", **pt(20, -25)},
        {"id": "E-NOPOS", "name": "Clădire fără poziție", "altNames": [], "built": None, "gone": None, "osm": "", "lat": None, "lng": None},
        {"id": "E-UNUSED", "name": "Fără fotografii", "altNames": [], "built": None, "gone": None, "osm": "", **pt(0, 0)}],
        "streets": [{"id": "S-MAIN", "name": "Strada Exemplu", "osm": [], **pt(-100, 8), "historicalNames": []},
                    {"id": "S-NOPOS", "name": "", "osm": [], "lat": None, "lng": None, "historicalNames": [{"name": "Gasse", "lang": "de"}]}]}
    date = {"raw": "1930", "from": 1930, "to": 1930, "precision": "year"}
    nodate = {"raw": "", "from": None, "to": None, "precision": "unknown"}

    def photo(code, **kw):
        return {"code": code, "description": kw.pop("description", f"Fotografie {code}"), "date": kw.pop("date", date), "author": "Autor Sintetic",
                "sourceCanonical": "Colecție sintetică", "license": "", "sourceUrl": "", "camera": None, "entityIds": [], "streetIds": [],
                "oldName": "SECRET-old-name.jpg", "oldNameClean": "SECRET-old-name.jpg", "search": "secret", "flags": [], "row": 1, **kw}

    inventory = [
        photo("P01_CAM_BEARING", camera={**pt(-100, -60), "bearing": 90}, entityIds=["E-HOUSE"]),
        photo("P02_CAM_DERIVED", entityIds=["E-HOUSE"]),
        photo("P03_CAM_ONLY", camera={**pt(60, -70), "bearing": None}),
        photo("P04_SUBJECT_POINT", extra={SUBJECT_COLS[0]: str(ll(40, 40)[0]), SUBJECT_COLS[1]: str(ll(40, 40)[1])}),
        photo("P05_SUBJECT_OSM", extra={SUBJECT_COLS[2]: "way/9004"}),
        photo("P06_BOTH", camera=pt(-20, -75), extra={SUBJECT_COLS[2]: "way/9003"}, entityIds=["E-POINT"]),
        photo("P07_LOST", entityIds=["E-LOST"]),
        photo("P08_LOCAL_PLACE", entityIds=["E-LOCAL"], description="", addressHistoric="Str. Veche 3"),
        photo("P09_STREET", streetIds=["S-MAIN"]),
        photo("P10_UNPLACED", entityIds=["E-NOPOS"], date=nodate),
        photo("P11_UNPLACED_STREET", streetIds=["S-NOPOS"], description=""),
        photo("P12_FOV", camera={**pt(100, 40), "bearing": 270}, entityIds=["E-POINT"]),
    ]
    cx, cy = ll(-10, 50)
    local_places = {"E-LOCAL": {"osm": "way/9006", "status": "proposed", "note": "synthetic"}, "E-UNKNOWN": {"lat": 1, "status": "proposed", "note": "synthetic"}}
    local_cameras = {"P02_CAM_DERIVED": {CAMERA_COLS[1]: str(cx), CAMERA_COLS[2]: str(cy)},
                     "P06_BOTH": {CAMERA_COLS[1]: "1", CAMERA_COLS[2]: "1", CAMERA_COLS[3]: "45"},
                     "P08_LOCAL_PLACE": {CAMERA_COLS[1]: str(ll(30, -60)[0]), CAMERA_COLS[2]: str(ll(30, -60)[1]), CAMERA_COLS[3]: "135"}}
    # demo positions: the road of the fixture (north -5) and an invented lane (x -80); the outlines are those of the fixture buildings
    from .photos import Demo
    demo = Demo([LineString([(-178, -5), (178, -5)]), LineString([(-80, -170), (-80, 170)])], [b.poly for b in _tiled_buildings()],
                [(int(f), r["centroid"][0], -r["centroid"][1]) for f, r in bj["buildings"].items() if r.get("name")], half)
    doc, _ = build_photos({"photos": {"approval": PHOTO_APPROVAL, "demo_positions": True}}, inventory, places, local_places, local_cameras, scene, demo)
    for p in doc["photos"]:
        if p["id"] == "P12_FOV":
            p["camera"]["fov"] = 40
    write_photos(out, doc, "synthetic catalogue", manifest)
    (out / "manifest.json").write_text(manifest_text(manifest), encoding="utf-8")
    return manifest


TOWN_AREA = {"id": "fixture-area", "name": "Fixture, area (synthetic)", "kind": "area", "size_m": 360, "buffer_m": 0,
             "home_camera": {"bearing": 180, "tilt": 40, "zoom": 1.0}}


def area_raw():
    """The raw OSM data of the area fixture, in the shape of `features.read_osm` (invented ids and places): two hiking routes (the red cross on
    two lines, the blue stripe on two lines; one line is shared), one piste with a band, one chair lift with two pylons, three places."""
    pts = {1: (-150, -150), 2: (-100, -90), 3: (-40, -60), 4: (20, -20), 5: (80, 30), 6: (120, 100), 7: (60, 150),
           10: (-100, 160), 11: (-60, 60), 12: (-70, -40), 13: (-110, -120),
           20: (100, -150), 21: (100, -70), 22: (100, 10), 23: (100, 90),
           30: (40, 155), 31: (-30, -100), 32: (-120, 30)}
    ways = {9201: ([1, 2, 3], {"highway": "path"}), 9202: ([3, 4, 5], {"highway": "path"}), 9203: ([5, 6, 7], {"highway": "path"}),
            9301: ([10, 11, 12, 13], {"piste:type": "downhill", "piste:difficulty": "easy", "name": "Fixture Slope"}),
            9401: ([20, 21, 22, 23], {"aerialway": "chair_lift", "name": "Fixture Chair"})}
    node_tags = {21: {"aerialway": "pylon"}, 22: {"aerialway": "pylon"}, 20: {"aerialway": "station"}, 23: {"aerialway": "station"},
                 30: {"natural": "peak", "name": "Fixture Peak", "ele": "642"}, 31: {"tourism": "alpine_hut", "name": "Fixture Hut", "ele": "572"},
                 32: {"natural": "spring", "name": "Fixture Spring"}}
    routes = [(9101, {"type": "route", "route": "hiking", "name": "Fixture red cross", "osmc:symbol": "red:white:red_cross", "network": "lwn"},
               [("way", 9201, ""), ("way", 9202, "")]),
              (9102, {"type": "route", "route": "hiking", "name": "Fixture blue stripe", "osmc:symbol": "blue:white:blue_bar", "network": "lwn"},
               [("way", 9202, ""), ("way", 9203, "")])]
    return {"ways": ways, "xy": pts, "node_tags": node_tags, "polys": [], "route_relations": routes}


def build_area_fixture(out_dir, seed=1):
    """A tiny synthetic release of an area scene (schema 2, `kind: area`): 3 x 3 tiles of 120 m on a slope that rises to the north, the content
    of `area_raw()`, a wood in the north-west tile that the piste band cuts, and a few buildings. The viewer tests of brief T04 read it."""
    from . import trails
    tiling = Tiling(360, 120)
    half, cell = 180.0, 4.0
    n = int(2 * half / cell)
    ax = -half + cell * np.arange(n + 1)
    X, Y = np.meshgrid(ax, ax)
    elev = 600 + 0.25 * Y + 4.0 * np.sin(X / 30.0)
    terrain = Terrain(half, cell, elev, 600.0)
    src = {"dataset": "Valoare implicită", "id": "8 m"}
    buildings = [
        Building(fid=1, osm="way/9001", poly=_rect(-30, 20, 14, 9, 8), name="Gabled house", height_m=11.5, levels=3,
                 height_method="osm_levels", height_source={"dataset": "OpenStreetMap", "id": "building:levels=3"}),
        Building(fid=2, osm="way/9002", poly=_rect(10, 28, 12, 12), name="Hipped house", tags={"roof:shape": "hipped"},
                 height_m=13.2, height_method="osm_height", height_source={"dataset": "OpenStreetMap", "id": "height tag"}),
        Building(fid=3, osm="way/9003", poly=_rect(-10, -15, 8, 6), height_m=8.0, height_method="default", height_source=src),      # south of the others and between them in x, so that it lies low on the phone screen of the e2e check, below the card (brief T05)
    ]
    coll = trails.collect(area_raw(), half)
    data = trails.build(coll, terrain, 600.0)
    wood_all = _rect(-120, 120, 90, 90)
    bands = coll["bands"]
    wood = wood_all.difference(bands)
    road = LineString([(-178, 70), (178, 70)]).buffer(3, cap_style="flat")      # the band leaves a gap where the road crosses it (as in build.py)
    surfaces = [("roads", "road", road, 0.10), ("green", "green", _rect(-60, -10, 24, 18), 0.05), ("forest", "forest", wood, 0.05),
                ("pistes", "piste", bands.difference(road), 0.10)]
    road_free = wood_all.difference(road).difference(unary_union([b.poly for b in buildings]).buffer(forest.MARGIN_BUILDING_M))      # the rule of v2.37: the viewer scatters the trees
    points, _sizes, removed = forest.scatter_lattice(road_free, tiling, 9.0, seed, 300, bands.buffer(trails.TREE_MARGIN_M))
    data["trees_removed"] = removed
    tiles, _ = build_tiles(buildings, terrain, surfaces, [], np.zeros((0, 2)), seed, tiling, lifts=data["supports"])
    overview, _ = build_overview(buildings, terrain, tiling, {"forest": wood, "green": bands}, seed, surfaces, area=True)
    e, nn = Transformer.from_crs(4326, 3844, always_xy=True).transform(LON, LAT)
    origin = {"lon": LON, "lat": LAT, "east": round(e, 2), "north": round(nn, 2), "elevation": 600.0}
    sources = [{"name": "OpenStreetMap", "release": "synthetic", "licence": "ODbL 1.0", "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/",
                "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/copyright", "changes": "Invented geometry, no real data"}]
    town = {**TOWN_AREA, "_forest_rule": {"mode": "viewer", "spacing_m": 9.0, "seed": seed, "cap_per_tile": 300}}
    return write_tiled_release(out_dir, town, tiling, origin, overview, tiles, buildings, sources, built="2026-01-01T00:00:00Z", trails=data)
