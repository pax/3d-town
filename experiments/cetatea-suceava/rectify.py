"""The ground plan of the reference pictures (a board in the museum) laid on OpenStreetMap: a homography from 13 places.
plan(x, y): a pixel of the plan (2100 x 1680) -> metres east, north of O = EPSG:3844 (595559, 683629). rectify.py prints the misfit."""
import numpy as np
from scipy.optimize import least_squares

PAIRS = [("west bastion", (365, 565), (-51.5, 0.2)), ("south-south-west bastion", (638, 1232), (-20, -45.5)), ("south bastion", (1083, 1272), (16, -42)), ("south-east bastion", (1540, 1195), (48.8, -26.6)),
         ("east bastion", (1697, 882), (56.8, -2)), ("north-east bastion", (1737, 508), (54.5, 24)), ("west tower", (690, 548), (-27.7, 5.6)), ("south tower", (985, 892), (1.6, -15)), ("south-east tower", (1274, 850), (24, -8)),
         ("east room", (1412, 558), (27.4, 15.8)), ("south-west tower", (697, 880), (-19, -17.5)), ("north cells", (1408, 290), (22.8, 36)), ("south-west buttress", (410, 1030), (-39, -34))]


def _h(h, q):
    H = np.r_[h, 1].reshape(3, 3); w = np.c_[q, np.ones(len(q))] @ H.T; return w[:, :2] / w[:, 2:]


def _n(p): return np.atleast_2d(np.asarray(p, float)) * [1, -1] / 1000


A, B = np.array([p[1] for p in PAIRS], float), np.array([p[2] for p in PAIRS], float)
H = least_squares(lambda h: (_h(h, _n(A)) - B).ravel(), [76, 0, -70, 0, 76, 60, 0, 0], loss="soft_l1", f_scale=2).x


def plan(x, y): return _h(H, _n((x, y)))[0]


def plans(px): return _h(H, _n(px))


if __name__ == "__main__":
    e = plans(A) - B
    for (n, _, _), d in zip(PAIRS, e): print("%-26s %5.1f m" % (n, np.hypot(*d)))
    print("rms %.2f m, scale at the centre %.3f m/px" % (np.sqrt((e ** 2).sum(1).mean()), np.linalg.norm(plan(1100, 800) - plan(1000, 800)) / 100))
