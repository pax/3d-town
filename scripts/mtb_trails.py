#!/usr/bin/env python3
"""Personal MTB trail set: merge saved Trailforks files into one GeoJSON and one check map.

    python3 scripts/mtb_trails.py tmp/trailforks towns/poiana-brasov/private/mtb [--bbox W,S,E,N] [--no-smooth]

Input folder: map responses saved by the owner from the browser (.json, a FeatureCollection with
`geometry.encodedpath`) and GPX files of the tf-gpx bookmarklet.
An optional `links.json`, [[trail name, page address], ...], gives the page of each trail. The script makes no network request.
The output is derived from Trailforks, also after smoothing (docs/specs/trails.md section 10):
keep it in a private folder and out of a public release.
"""
import argparse, html, json, math, sys
import xml.etree.ElementTree as ET
from pathlib import Path

M_LAT = 111_200.0


def decode(path):
    """Google encoded polyline, precision 5 -> [(lon, lat)]."""
    out, lat, lon, i = [], 0, 0, 0
    while i < len(path):
        step = []
        for _ in range(2):
            shift = value = 0
            while True:
                b = ord(path[i]) - 63
                i += 1
                value |= (b & 31) << shift
                shift += 5
                if b < 32:
                    break
            step.append(~(value >> 1) if value & 1 else value >> 1)
        lat, lon = lat + step[0], lon + step[1]
        out.append((lon / 1e5, lat / 1e5))
    return out


def smooth(pts):
    """One Chaikin pass: cuts each corner, keeps both ends (and the closure of a loop's end point)."""
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        out += [tuple(p + (q - p) * t for p, q in zip(a, b)) for t in (0.25, 0.75)]
    return out + [pts[-1]]


def length_m(pts):
    return sum(math.hypot((b[0] - a[0]) * M_LAT * math.cos(math.radians(a[1])), (b[1] - a[1]) * M_LAT)
               for a, b in zip(pts, pts[1:]))


def read_json(path):
    for f in json.loads(path.read_text("utf-8"))["features"]:
        p, g = f.get("properties") or {}, f.get("geometry") or {}
        if p.get("type") == "trail" and g.get("encodedpath"):
            keep = {k: p[k] for k in ("difficulty", "direction", "color", "activitytypes") if k in p}
            yield {"tf_id": p.get("id"), "name": p.get("name") or "?", **keep}, decode(g["encodedpath"])


def read_gpx(path):
    root = ET.parse(path).getroot()
    tag = lambda t: [e for e in root.iter() if e.tag.split("}")[-1] == t]
    name = (tag("name")[0].text or path.stem) if tag("name") else path.stem
    for suffix in (" Multi-Use Trail", " Mountain Biking Trail"):   # page title -> trail name
        name = name.split(suffix)[0]
    link = next((e.get("href") for e in tag("link")), None)
    yield {"name": name, "link": link}, [(float(e.get("lon")), float(e.get("lat"))) for e in tag("trkpt")]


def add_links(trails, links):
    """Set `url` where the address is certain: the address ends in the trail id, or the name occurs once in both lists."""
    by_name = {}
    for name, url in links:
        by_name.setdefault(" ".join(name.split()).casefold(), set()).add(url)
    urls = {u for us in by_name.values() for u in us}
    count = {}
    for p, _ in trails:
        key = " ".join(p["name"].split()).casefold()
        count[key] = count.get(key, 0) + 1
    for p, _ in trails:
        key = " ".join(p["name"].split()).casefold()
        own = [u for u in urls if p.get("tf_id") and u.endswith(f"-{p['tf_id']}/")]
        same = by_name.get(key, set())
        if own or (count[key] == 1 and len(same) == 1):
            p["url"] = (own or list(same))[0]


def check_map(trails):
    w = 1100
    xs, ys = zip(*[p for _, pts in trails for p in pts])
    k = math.cos(math.radians(sum(ys) / len(ys)))
    s = (w - 80) / ((max(xs) - min(xs)) * k or 1)
    xy = lambda p: (40 + (p[0] - min(xs)) * k * s, 40 + (max(ys) - p[1]) * s)
    h = 80 + (max(ys) - min(ys)) * s
    body = []
    for n, (p, pts) in enumerate(trails):
        col = p.get("color") or f"hsl({n * 137 % 360} 70% 38%)"
        d = " ".join("%.1f,%.1f" % xy(q) for q in pts)
        x, y = xy(pts[len(pts) // 2])
        name = html.escape(p["name"])
        body.append(f'<polyline points="{d}" fill="none" stroke="{html.escape(col)}" stroke-width="2.5"><title>{name}</title></polyline>'
                    f'<text x="{x + 5:.1f}" y="{y:.1f}">{name}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h:.0f}" font-family="sans-serif" font-size="12">'
            f'<rect width="100%" height="100%" fill="#f6f5f0"/>{"".join(body)}</svg>')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--bbox", help="W,S,E,N in degrees: keep only trails that have a point inside")
    ap.add_argument("--no-smooth", action="store_true")
    a = ap.parse_args()
    box = [float(v) for v in a.bbox.split(",")] if a.bbox else None

    links_file = a.src / "links.json"
    links = json.loads(links_file.read_text("utf-8")) if links_file.exists() else []
    found = {}   # JSON first: it has the id and the grade, so it wins over a GPX of the same trail name
    files = sorted(f for f in a.src.glob("*.json") if f != links_file) + sorted(a.src.glob("*.gpx"))
    for f in files:
        try:
            items = list(read_json(f) if f.suffix == ".json" else read_gpx(f))
        except (ValueError, KeyError, IndexError, TypeError, ET.ParseError) as e:
            print(f"skipped {f.name}: {e!r}", file=sys.stderr)
            continue
        names = {p["name"].casefold() for p, _ in found.values()}
        for p, pts in items:
            if link := p.pop("link", None):
                links.append([p["name"], link])
            if len(pts) < 2 or (f.suffix == ".gpx" and p["name"].casefold() in names):
                continue
            if box and not any(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in pts):
                continue
            found.setdefault(p.get("tf_id") or p["name"], ({**p, "source": "trailforks", "file": f.name}, pts))
    if not found:
        sys.exit("no trails found")

    trails = [(p | {"len_m": round(length_m(pts))}, pts if a.no_smooth else smooth(pts))
              for p, pts in sorted(found.values(), key=lambda t: t[0]["name"].casefold())]
    add_links(trails, links)
    a.out.mkdir(parents=True, exist_ok=True)
    fc = {"type": "FeatureCollection", "private": True, "source": "Trailforks (saved by the owner)", "smoothed": not a.no_smooth,
          "features": [{"type": "Feature", "properties": p,
                        "geometry": {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in pts]}}
                       for p, pts in trails]}
    (a.out / "trails.geojson").write_text(json.dumps(fc, ensure_ascii=False), "utf-8")
    (a.out / "check.svg").write_text(check_map(trails), "utf-8")
    for p, _ in trails:
        print(f'{p["len_m"] / 1000:6.2f} km  {p["name"]}')
    print(f'{len(trails)} trails, {sum("url" in p for p, _ in trails)} with a link -> {a.out}/trails.geojson, check.svg')


if __name__ == "__main__":
    main()
