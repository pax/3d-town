"""Brief 63, item 4: for each wall tower of towns/sighisoara/overrides/landmarks.yaml: centroid (lat, lon) and the compass bearing and length of each
outline edge (outward normal). Usage: python scripts/small63_towers.py. Standard library only (flat-earth metres, fine for 20 m)."""
import glob, math, re, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOWERS = {}
txt = (ROOT / "towns/sighisoara/overrides/landmarks.yaml").read_text()
for m in re.finditer(r"^(turnul_\w+):\n(?:.*\n)*?\s+outline: way/(\d+)", txt, flags=re.M):
    TOWERS[m.group(1)] = int(m.group(2))


def main():
    crop = max(glob.glob("/Volumes/geana/NAS-devbox/3d-cities/work/sighisoara/crop-*.osm"), key=lambda p: Path(p).stat().st_size)
    root = ET.parse(crop).getroot()
    nodes = {int(n.get("id")): (float(n.get("lat")), float(n.get("lon"))) for n in root.iterfind("node")}
    ways = {int(w.get("id")): [int(r.get("ref")) for r in w.iterfind("nd")] for w in root.iterfind("way")}
    for name, wid in TOWERS.items():
        pts = [nodes[r] for r in ways[wid]]
        if pts[0] == pts[-1]:
            pts = pts[:-1]
        lat0 = sum(p[0] for p in pts) / len(pts); lon0 = sum(p[1] for p in pts) / len(pts)
        k = math.cos(math.radians(lat0))
        xy = [((p[1] - lon0) * 111320 * k, (p[0] - lat0) * 110574) for p in pts]       # east, north
        area = sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))) / 2
        sgn = 1 if area > 0 else -1                                                      # counter-clockwise: outward normal is to the right of the edge
        edges = []
        for i in range(len(xy)):
            a, b = xy[i], xy[(i + 1) % len(xy)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy)
            if L < 1.0:
                continue
            nx, ny = sgn * dy / L, -sgn * dx / L
            edges.append((round(L, 1), round(math.degrees(math.atan2(nx, ny)) % 360)))
        print("%-22s way/%d lat %.6f lon %.6f area %.0f m2 edges (length m, outward bearing deg): %s" % (name, wid, lat0, lon0, abs(area), sorted(edges, reverse=True)[:6]))


if __name__ == "__main__":
    main()


def views(api_dir):
    """For each tower, the Commons files with a camera position: distance, bearing camera to tower, heading (when given), and the outline faces
    (edges over 2.5 m) whose outward normal points at the camera (within 45 degrees). Usage: python -c "import small63_towers as t; t.views(DIR)"."""
    import json
    crop = max(glob.glob("/Volumes/geana/NAS-devbox/3d-cities/work/sighisoara/crop-*.osm"), key=lambda p: Path(p).stat().st_size)
    root = ET.parse(crop).getroot()
    nodes = {int(n.get("id")): (float(n.get("lat")), float(n.get("lon"))) for n in root.iterfind("node")}
    ways = {int(w.get("id")): [int(r.get("ref")) for r in w.iterfind("nd")] for w in root.iterfind("way")}
    key = {"turnul_croitorilor": "croitorilor", "turnul_cositorarilor": "cositorarilor", "turnul_cizmarilor": "cizmarilor", "turnul_fierarilor": "fierarilor",
           "turnul_macelarilor": "macelarilor", "turnul_cojocarilor": "cojocarilor", "turnul_tabacarilor": "tabacarilor", "turnul_franghierilor": "franghierilor"}
    for name, short in key.items():
        pts = [nodes[r] for r in ways[TOWERS[name]]]
        if pts[0] == pts[-1]:
            pts = pts[:-1]
        lat0 = sum(p[0] for p in pts) / len(pts); lon0 = sum(p[1] for p in pts) / len(pts)
        k = math.cos(math.radians(lat0))
        xy = [((p[1] - lon0) * 111320 * k, (p[0] - lat0) * 110574) for p in pts]
        area = sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))) / 2
        sgn = 1 if area > 0 else -1
        faces = []
        for i in range(len(xy)):
            a, b = xy[i], xy[(i + 1) % len(xy)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy)
            if L >= 2.5:
                faces.append((round(math.degrees(math.atan2(sgn * dy, -sgn * dx)) % 360), round(L, 1)))
        print("==", name, "faces (outward bearing, length):", faces)
        for t, v in json.load(open(Path(api_dir) / f"{short}.json"))["files"].items():
            c = (v.get("coordinates") or [None])[0]
            if not c:
                continue
            ex = (c["lon"] - lon0) * 111320 * k, (c["lat"] - lat0) * 110574           # camera relative to the tower, east, north
            dist = math.hypot(*ex)
            b_to_cam = math.degrees(math.atan2(ex[0], ex[1])) % 360                   # bearing tower to camera
            head = float(v["heading"][0]) if v["heading"] else None
            seen = [f for f in faces if abs((f[0] - b_to_cam + 180) % 360 - 180) <= 45]
            print("  %-62s dist %5.0f m  tower->camera %3.0f  heading %s  faces facing camera %s" % (t[5:67], dist, b_to_cam, ("%.0f (camera->tower %.0f)" % (head, (b_to_cam + 180) % 360)) if head is not None else "-", seen))
