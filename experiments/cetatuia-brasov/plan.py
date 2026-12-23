"""Everything that the solved cameras give beyond fit.py: `tri` meets rays of two or more photos, `at_z` puts a point of the near-vertical photo 5 on a level.
Run it to print the heights that build.py uses."""
import numpy as np, fit
from scipy.optimize import least_squares
F = np.load(__file__.replace("plan.py", "fit.npz")); Q = {int(p): q for p, q in zip(F["cams"], F["q"])}; C = {int(p): c for p, c in zip(F["cams"], F["ctr"])}


def ray(p, u):
    q = Q[p]; w = (np.asarray(u, float) - C[p]) / q[6]; v = w.copy()
    for _ in range(20): v = w / (1 + q[7] * (v ** 2).sum())
    d = np.r_[v, 1.] @ fit.rots(q[None])[0]; return q[:3], d / np.linalg.norm(d)


def px(crop, x, y): p, x0, y0, k = fit.CROP[crop]; return p, (x0 + x / k, y0 + y / k)
def at_z(u, z, p=5): o, d = ray(p, u); return (o + d * (z - o[2]) / d[2])[:2]
def proj(p, X): X = np.atleast_2d(np.asarray(X, float)); i = np.full(len(X), fit.CAMS.index(p)); return fit.project(F["q"], X, i)


def tri(*uv):
    """uv: (photo, (u, v)) pairs; returns the point and the largest miss in metres."""
    A = np.zeros((3, 3)); b = np.zeros(3); R = [ray(p, u) for p, u in uv]
    for o, d in R: M = np.eye(3) - np.outer(d, d); A += M; b += M @ o
    X = np.linalg.solve(A, b); return X, max(np.linalg.norm(np.cross(X - o, d)) for o, d in R)


def z_at(p, u, xy):
    """Height on the vertical through xy that the photo point shows, and the sideways miss in metres."""
    o, d = ray(p, u); h = np.linalg.norm(d[:2]); t = (np.asarray(xy) - o[:2]) @ d[:2] / h; m = (np.asarray(xy) - o[:2]) @ np.array([d[1], -d[0]]) / h; return o[2] + d[2] * t / h, m


if __name__ == "__main__":
    T = """
E1 eave near  | 5 1200 640 | 1 405 308 | 6 767 228
E1 eave S     | 5 1343 627 | 1 495 262 | 6 848 278
E1 ridge N    | 5 1217 579 | 6 800 178
E2 eave near  | 5 1388 655 | 6 860 310
E2 ridge N    | 5 1448 578 | 6 912 243
E3 eave near  | 5 1722 635 | 6 1060 455 | 4 1160 262 | 8 1065 215
E3 eave S     | 5 1895 648 | 6 1145 543
E3 ridge      | 5 1770 580 | 6 1100 425 | 4 1205 225
Tw eave W     | 5 953 1105 | 1 470 562 | 9 140 835
Tw eave N     | 5 953 991 | 1 402 502
Tw eave S     | 5 1071 1107 | 1 562 512 | 9 365 680
Tw foot W     | 1 478 715 | 5 960 1100
N eave out    | 5 1037 690 | 1 305 378
N ridge       | 5 1088 727 | 1 375 338
W1 eave out N | 5 1040 1225 | 1 622 625
W1 ridge N    | 5 1090 1257 | 1 690 578
W2 eave N     | 5 1137 1450 | 10a 510 430 | 4 265 345
W2 eave S     | 5 1290 1445 | 10a 598 457 | 4 335 370 | 1 990 655
W2 ridge N    | 5 1167 1412 | 10a 605 325 | 4 298 278
W3 eave N     | 5 1552 1432 | 4 500 460 | 10a 767 552
W3 eave S     | 5 1695 1418 | 4 598 520 | 10a 915 590
W3 ridge N    | 5 1575 1375 | 4 555 397 | 10a 885 450
W3 ridge S    | 5 1678 1364 | 4 640 435 | 10a 955 480
SWb top N     | 5 1742 1472 | 4 583 565
SWb top E     | 5 1962 1290 | 4 888 575 | 6 803 900 | 10a 1300 640
SWb floor     | 5 1810 1455 | 4 672 625
SEb top W     | 10b 935 600 | 8 1120 300 | 5 2085 705
SEb top tip   | 10b 1460 590 | 8 1395 308 | 5 2178 500
NEb top W     | 5 940 700 | 1 212 420
NEb top E     | 5 1155 460 | 3 1290 250
NWb top N     | 5 945 1383 | 1 650 770
NWb top S     | 5 1152 1566 | 1 975 795
Nw wall top   | 5 1048 1110 | 1 540 570
""".strip().splitlines()
    for l in T:
        n, *w = [s.strip() for s in l.split("|")]; o = []
        for s in w: c, x, y = s.split(); o.append((5, (float(x), float(y))) if c == "5" else px(c, float(x), float(y)))
        X, m = tri(*o); print("%-14s %7.1f %7.1f %6.1f  miss %.1f" % (n, *X, m))
    print("feet"); P5 = lambda u, v, z: at_z((u, v), z)
    for n, xy, c, x, y in [("SWb N", P5(1742, 1472, 3), "4", 588, 655), ("SWb E", P5(1962, 1290, 3), "4", 888, 663), ("SWb E", P5(1962, 1290, 3), "10a", 1300, 800), ("SWb tip", P5(1975, 1530, 0), "4", 703, 810), ("SWb tip", P5(1975, 1530, 0), "10a", 795, 920), ("SEb W", P5(2085, 705, 3), "10b", 920, 720), ("SEb tip", P5(2185, 490, 0), "10b", 1480, 838), ("SEb tip", P5(2185, 490, 0), "8", 1410, 418), ("NEb W", P5(940, 715, 0), "1", 218, 525), ("NEb tip", P5(885, 435, 0), "1", 42, 410), ("NWb N", P5(945, 1383, 0), "1", 650, 890), ("NWb tip", P5(912, 1628, 0), "1", 822, 1127), ("NWb tip", P5(912, 1628, 0), "10a", 75, 575), ("NWb S", P5(1152, 1566, 0), "1", 975, 885), ("NWb S", P5(1152, 1566, 0), "4", 182, 437), ("NWb S", P5(1152, 1566, 0), "10a", 305, 615), ("W2 N out", P5(1137, 1450, 5), "10a", 510, 575), ("W3 S out", P5(1695, 1418, 5), "10a", 780, 715), ("GWo", P5(1910, 1250, 3), "10b", 95, 700), ("GEo", (33.6, -23.3), "10b", 920, 717), ("N wing out N", P5(1037, 700, 5), "1", 318, 488), ("Twr W", P5(960, 1100, 0), "1", 478, 715), ("Twr S", P5(1062, 1100, 0), "1", 540, 680), ("WC foot", (1.8, -12.4), "4", 848, 328), ("T3c1 foot", (-18.5, 5.2), "9c", 825, 1095), ("T3c1 foot", (-18.5, 5.2), "1c", 580, 992), ("EN2 foot", (-.7, 15.9), "9c", 272, 780), ("EN2 foot", (-.7, 15.9), "1c", 180, 688), ("ENE foot", (6.8, 19.3), "9c", 130, 600), ("B5n foot", (-15.2, -8.6), "1c", 1020, 902), ("B5w foot", (-17.8, -12.8), "1c", 1140, 968), ("B5w foot", (-17.8, -12.8), "9", 1070, 525), ("A6sw foot", (17.2, -14.2), "4", 1008, 372), ("A6se foot", (21.7, -10.1), "4", 1080, 355), ("ESE foot", (18, -3.7), "3", 890, 690), ("ENE foot", (6.8, 19.3), "3", 1032, 450)]:
        p, u = px(c, x, y); z, m = z_at(p, u, xy); print("%-13s (%6.1f %6.1f) photo %-2d z %6.1f  side %.1f" % (n, *xy, p, z, m))
