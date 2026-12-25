"""Brief 134: the two halves of the wider Bucegi (towns/bucegi-sud, towns/bucegi-nord)."""
from pathlib import Path

import yaml

from pipeline import build

TOWNS = Path(__file__).resolve().parents[2] / "towns"


def _yaml(p):
    return yaml.safe_load((TOWNS / p).read_text(encoding="utf-8"))


def test_the_citadel_entry_is_the_one_of_rasnov():
    ours, theirs = (_yaml(f"{t}/overrides/meshes.yaml")["cetatea-rasnov"] for t in ("bucegi-nord", "rasnov"))
    assert (TOWNS / "bucegi-nord/overrides" / ours["mesh"]).resolve() == (TOWNS / "rasnov/overrides" / theirs["mesh"]).resolve()
    assert {**ours, "mesh": None} == {**theirs, "mesh": None}


def test_the_credit_names_each_eubucco_region():
    pins = [{"sha256": "a" * 64, "url": "u31"}, {"sha256": "b" * 64, "url": "u12"}]
    osm = {"date": "d", "sha256": "c" * 64}

    def credit(cfg, src):
        return next(c for c in build._credits(cfg, osm, src, [Path("dem.tif")], [{"sha256": "d" * 64, "url": "u"}], "gedtm30", {"sha256": "e" * 64, "etag": "f", "url": "u"}) if c["name"] == "EUBUCCO")

    both = credit({"eubucco_region": ["RO31", "RO12"]}, pins)
    assert both["release"] == f"v0.2 RO31, sha256 {'a' * 12}; RO12, sha256 {'b' * 12}" and both["url"] == "u31"
    assert credit({"eubucco_region": "RO31"}, pins[0])["release"] == f"v0.2 RO31, sha256 {'a' * 12}"     # one region: as before
