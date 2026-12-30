import argparse
import logging
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main():
    p = argparse.ArgumentParser(prog="pipeline", description="Build a 3D town scene release.")
    p.add_argument("command", nargs="?", choices=["build", "preview", "aerial-fetch", "aerial-export", "tracks", "friends", "mtb", "layers-pin", "layers-extra", "photos-pin", "photos", "streets"], help="build a town, render previews of a release, or add own GPX tracks to a copy of a release")
    p.add_argument("town", nargs="?", type=Path, help="path to town.yaml; for `layers-extra`: the release folder")
    p.add_argument("--fixture", action="store_true", help="write the synthetic fixture release")
    p.add_argument("--debug", action="store_true", help="verbose logging")
    p.add_argument("--out", type=Path, help="release folder (default viewer/public/towns/<id>); for `photos` and `streets`: the existing release to update; for `friends`: a private folder; for `layers-extra`: the folder that gets extra/")
    p.add_argument("--gpx", type=Path, help="tracks: folder with the GPX files (.gpx, .gpx.gz)")
    p.add_argument("--segments", type=Path, nargs="+", help="friends: segments.geojson files of trackheat --friends")
    p.add_argument("--trails", type=Path, help="mtb: trails.geojson of scripts/mtb_trails.py")
    p.add_argument("--release", type=Path, help="tracks, mtb: the public release to copy (default viewer/public/towns/<id>)")
    p.add_argument("--trim-ends-m", type=float, default=200.0, help="tracks: erase this radius around the start and the end of each activity")
    p.add_argument("--from", dest="source", type=Path, help="layers-extra: folder with index.json and the layer files (GISint format)")
    p.add_argument("--layers", help="layers-extra: layer ids, for example lmi,schools")
    p.add_argument("--set", help="layers-extra: the name of the set, as in site.json")
    a = p.parse_args()
    logging.basicConfig(level=logging.DEBUG if a.debug else logging.INFO, format="%(asctime)s %(message)s",
                        datefmt="%H:%M:%S")
    for noisy in ("rasterio", "matplotlib", "PIL", "trimesh", "shapely"):
        logging.getLogger(noisy).setLevel(logging.WARNING)      # keep --debug readable
    if a.fixture:
        from .fixture import build_fixture
        out = a.out or REPO / "viewer/public/towns/fixture-py"
        m = build_fixture(out)
        print(f"fixture written to {out}: {m['files']['scene']['bytes']} bytes GLB, {m['stats']}")
        from .preview import render_release
        render_release(out, REPO / "pipeline/out/preview-fixture")
        from .fixture import build_tiled_fixture
        tiled = REPO / "viewer/public/towns/fixture-tiled" if a.out is None else a.out.with_name(a.out.name + "-tiled")
        m = build_tiled_fixture(tiled)
        print(f"tiled fixture written to {tiled}: {len(m['tiles']['list'])} tiles, {m['stats']}")
        from .fixture import build_area_fixture
        area = REPO / "viewer/public/towns/fixture-area" if a.out is None else a.out.with_name(a.out.name + "-area")
        m = build_area_fixture(area)
        print(f"area fixture written to {area}: {len(m['tiles']['list'])} tiles, {m['stats']['routes']}")
    elif a.command == "build":
        from .build import build_town
        build_town(a.town, a.out)
    elif a.command == "tracks":
        if not a.gpx:
            p.error("tracks needs --gpx <folder>")
        from .tracks import run
        run(a.town, a.gpx, a.release, a.out, a.trim_ends_m, REPO)
    elif a.command == "friends":
        if not (a.segments and a.out):
            p.error("friends needs --segments <segments.geojson ...> and --out <private folder>")
        from .friends import run
        run(a.town, a.segments, a.out)
    elif a.command == "mtb":
        if not (a.trails and a.release and a.out):
            p.error("mtb needs --trails <trails.geojson>, --release <folder> and --out <private copy>")
        from .mtb import run
        run(a.town, a.trails, a.release, a.out)
    elif a.command == "aerial-export":      # brief 95: the aerial layers for GISint (--out: the folder that gets <town>/)
        from . import build as build_mod
        from .aerial_export import DEFAULT_OUT, hook
        build_mod.AERIAL_EXPORT_HOOK = hook(a.out or DEFAULT_OUT)
        build_mod.build_town(a.town, None)
    elif a.command == "aerial-fetch":
        from .aerial import fetch_town
        fetch_town(a.town)
    elif a.command == "layers-pin":
        import yaml
        from .layers import pin_layers
        pin_layers(yaml.safe_load(a.town.read_text(encoding="utf-8")))
    elif a.command == "layers-extra":
        if not (a.town and a.source and a.layers and a.set and a.out):
            p.error("layers-extra needs <release folder>, --from <folder>, --layers a,b, --set <slug> and --out <folder>")
        from .layers_extra import run as run_extra
        run_extra(a.town, a.source, a.layers.split(","), a.set, a.out)
    elif a.command == "photos-pin":
        from .photos import pin_photos
        pin_photos()
    elif a.command == "photos":
        from .photos import run as run_photos
        run_photos(a.town, a.out, REPO)
    elif a.command == "streets":
        from .streets import run as run_streets
        run_streets(a.town, a.out, REPO)
    elif a.command == "preview":
        from .preview import render_area, render_release
        if (a.town / "routes.json").exists():      # an area release: the overview with the route lines
            render_area(a.town, a.out or REPO / "pipeline/out/preview")
        else:
            render_release(a.town, a.out or REPO / "pipeline/out/preview")
    else:
        p.print_help()


if __name__ == "__main__":
    main()
