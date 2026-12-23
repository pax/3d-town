"""Solve the photos of the Casino of Constanța together: fit.py [picture folder] -> fit.npz (cameras, 3D points).
Frame of the building: x along the front towards the north-east, y out of the front (north-west, the square), metres, origin (410, -386) of the town scene, turned by 31.5 deg; z up, zero = the square at the west pier of the arcade (the stone base there is 0.56 m high, v22).
The views are photos (authors not known, measuring only). Scale and position come from the OSM outline; the sea horizon keeps the solve level.
v10, v21 drone after the restoration; v04, v05 drone before it; v20, v06, v08 after; v07, v22 before."""
import sys, numpy as np
from scipy.optimize import least_squares
SIZE = dict(v10=(1200, 675), v21=(768, 432), v04=(2024, 2532), v20=(1600, 1046), v08=(1761, 1323), v07=(926, 1000), v22=(1000, 750), v05=(2024, 2532), v06=(1600, 1035))
CROP = dict(v04=.15, v05=.15, v08=.15, v07=.15)            # how far the principal point may move, parts of the width (others .01)
# name: (OSM prior x, y or None, {view: pixel})
P = {
 "TW_ball": (None, dict(v10=(572.2, 195.6), v21=(474.9, 101.1), v04=(472.7, 711.8), v20=(1225, 201.7), v08=(783, 168.3), v07=(713.5, 235), v22=(403.8, 68.1), v06=(876.7, 144))),
 "TN_ball": (None, dict(v10=(441.4, 132.5), v21=(397.8, 95.6), v20=(954, 45), v08=(522.5, 319), v07=(497.5, 154), v22=(229, 194.3), v06=(797.8, 170), v05=(1625, 1190))),
 "TE_ball": (None, dict(v10=(545, 105.3), v21=(314.9, 96.7), v04=(1209, 727), v20=(545.8, 100.8), v07=(324, 205), v05=(1490, 1211))),
 "TS_ball": (None, dict(v10=(680.3, 160.8), v04=(818, 663.6), v08=(1176.7, 291.7), v22=(599, 133.8), v06=(1060.7, 150.4), v05=(1122.5, 1190))),
 "cap_N": (None, dict(v10=(460.3, 158), v22=(253.8, 219), v06=(816.3, 196.7))),
 "cap_S": (None, dict(v10=(664.4, 183), v08=(1116.7, 331.7), v22=(569, 165.2), v06=(1040, 180))),
 "cap_E": (None, dict(v21=(328.9, 112.2), v04=(1161.8, 793.6), v20=(601.7, 170), v07=(355, 237.5), v05=(1470, 1250))),
 "cap_W": (None, dict(v21=(465.6, 114.4), v04=(536.4, 773.6), v20=(1185, 249), v07=(685, 265))),
 "ridge_NE": (None, dict(v10=(532.5, 135.3), v05=(1455, 1192))),
 "ridge_SW": (None, dict(v10=(583.3, 158.9), v06=(943.3, 154), v05=(1307, 1185))),
 "ver_W_top": (None, dict(v10=(582.5, 458), v22=(376, 388), v08=(591.7, 691.7), v06=(825.6, 421.5))),
 "ver_W_slate": (None, dict(v10=(581.7, 471.1), v22=(373.8, 428.6), v08=(577.5, 740), v06=(810.7, 438.5))),
 "ver_W_foot": ((-17.7, 11.4), dict(v22=(376, 588))),
 "ver_ret": (None, dict(v22=(516.7, 431), v10=(636.7, 440.6), v08=(879, 748.3), v06=(903.3, 437.4))),
 "horn_f": (None, dict(v10=(708.9, 358), v08=(1108.3, 343.3), v22=(669, 138.6), v06=(971.9, 270), v04=(90.9, 991))),
 "horn_s": (None, dict(v10=(796.4, 315.6), v08=(1426.7, 420.8), v22=(833.3, 199), v06=(1125.6, 270.7), v04=(368, 972.7))),
 "pav_c_f": (None, dict(v10=(722.8, 376), v08=(1158, 420.8), v22=(697.6, 197.6), v06=(988.5, 299.3), v04=(136, 1075))),
 "pav_c_s": (None, dict(v10=(792, 347), v08=(1408, 479), v22=(826, 232.4), v06=(1108.9, 299.6), v04=(329, 1068))),
 "pav_win": (None, dict(v10=(753.3, 381.7), v08=(1275, 555.8), v22=(748.6, 291.4), v06=(1046.7, 347.8), v04=(245, 1171))),
 "balc_f": (None, dict(v10=(731, 469), v08=(1220.8, 826.7), v22=(735.7, 485.7), v06=(1023.7, 476.3), v04=(168, 1475.5))),
 "balc_s": (None, dict(v10=(761, 453.9), v08=(1354, 826.7), v22=(813.3, 487), v06=(1079, 476), v04=(277, 1475.5))),
 "fin_f": ((-24.1, 4.2), dict(v10=(679.7, 531.7), v06=(936.7, 546.7))),
 "fin_s": ((-23.6, -10.3), dict(v10=(793.6, 456.7), v04=(454.5, 1643.6), v06=(1149.6, 541))),
 "ann_f": (None, dict(v10=(671.4, 420.6), v22=(583.3, 283.3), v08=(958.3, 543.3), v06=(919.3, 360.4))),
 "ann_l": (None, dict(v10=(630.6, 395.6), v22=(502.4, 314.3), v08=(860.8, 566.7), v06=(897.8, 361.5))),
 "ann_r": (None, dict(v10=(696.4, 406.7), v22=(642.9, 297.6), v08=(1079, 558.3), v06=(963.7, 360.4))),
 "pb_f": (None, dict(v10=(699, 372.8), v08=(1083, 418), v22=(642.9, 204.8), v06=(963.7, 300.4))),
 "cS_eave": (None, dict(v10=(806, 295.6), v04=(804.5, 1110), v06=(1227, 327.4), v05=(900, 1447))),
 "cS_floor": (None, dict(v04=(804.5, 1411.8), v06=(1225.6, 437.4))),
 "cS_foot": ((-19, -15.3), dict(v04=(798, 1636.4))),
 "cI_foot": ((-12, -15.25), dict(v04=(992.7, 1607))),
 "cA_eave": (None, dict(v04=(1168, 1125.5), v10=(771.4, 251), v06=(1247.8, 335.6), v05=(968.8, 1487.5))),
 "cA_floor": (None, dict(v04=(1168, 1402.7), v05=(959, 1618.8))),
 "cA_foot": ((-11.9, -20.8), dict(v04=(1161.8, 1616.4), v05=(971.9, 1734.4), v06=(1236.7, 524.4))),
 "cB_eave": (None, dict(v04=(1591, 1130), v05=(1384, 1540.6))),
 "cB_foot": (None, dict(v04=(1571, 1539), v05=(1381, 1812.5))),
 "box_top": (None, dict(v04=(1656.4, 1198), v05=(1548.8, 1593.8))),
 "box_foot": ((20.5, -20.3), dict(v04=(1647, 1507), v05=(1548.8, 1837.5))),
 "rN_foot": ((31, 4.6), dict(v21=(301, 351), v05=(1945, 1725))),
 "rN_corn": (None, dict(v21=(303.3, 294.4), v05=(1950, 1618.8))),
 "rE_foot": ((30.6, -9.4), dict(v21=(214.4, 321), v05=(1821.9, 1801.9))),
 "gab_top": (None, dict(v20=(560, 243.3), v21=(307.3, 156.7), v07=(277.5, 277.5))),
 "gab_r": (None, dict(v20=(812.5, 353), v21=(364.4, 191), v07=(385, 322.5))),
 "fin_ball": (None, dict(v20=(727.5, 507.5), v07=(298.5, 395), v21=(320.7, 245.5))),
 "fin_ball2": (None, dict(v20=(202.5, 546.7), v21=(227.8, 223.3))),
 "dome": (None, dict(v20=(541.7, 414), v21=(304.4, 194.4), v07=(272, 365))),
 "hall_win": (None, dict(v20=(1145.8, 510), v07=(634, 402.5), v21=(450, 187.8), v06=(817.4, 328.9))),
 "bayN_l": (None, dict(v20=(979, 425.8), v21=(397, 198))),
 "bayN_r": (None, dict(v20=(879, 396.7), v07=(415, 347.5), v21=(366.7, 200.4))),
 "bayS_l": (None, dict(v22=(399, 272.9), v08=(741.7, 497.5))),
 "bayS_r": (None, dict(v22=(489, 238), v08=(852.5, 448))),
}
VERT = [("cA_eave", "cA_foot"), ("cB_eave", "cB_foot"), ("cS_eave", "cS_foot"), ("box_top", "box_foot")]      # an eave stands about over its foot
LEVEL = [("TW_ball", "TN_ball", "TE_ball", "TS_ball"), ("cap_N", "cap_S", "cap_E", "cap_W"), ("horn_f", "horn_s"), ("cA_eave", "cB_eave", "cS_eave"), ("ridge_NE", "ridge_SW"), ("pav_c_f", "pav_c_s"), ("balc_f", "balc_s"), ("cA_foot", "cS_foot", "cB_foot", "cI_foot")]
SAMEY = [("TW_ball", "TN_ball"), ("TE_ball", "TS_ball"), ("cap_W", "cap_N"), ("cap_S", "cap_E"), ("ridge_NE", "ridge_SW"), ("cA_eave", "cB_eave"), ("bayN_l", "bayN_r"), ("bayS_l", "bayS_r"), ("bayN_l", "bayS_l"), ("ann_f", "ann_l")]      # the building is square to itself
SAMEX = [("horn_f", "horn_s"), ("pav_c_f", "pav_c_s"), ("balc_f", "balc_s"), ("TW_ball", "TS_ball"), ("TN_ball", "TE_ball"), ("cap_W", "cap_S"), ("cap_N", "cap_E"), ("ann_f", "ann_r"), ("gab_top", "gab_r"), ("rN_foot", "rE_foot"), ("fin_f", "fin_s")]
HOR = dict(v06=[(640, 458.9), (1249, 454.8)], v04=[(1682, 1196)], v22=[(24, 575)])       # sea horizon
V = list(SIZE); N = list(P); ob = [(V.index(v), N.index(n), uv) for n in N for v, uv in P[n][1].items()]
vi, pi = np.array([o[0] for o in ob]), np.array([o[1] for o in ob]); uv = np.array([o[2] for o in ob]); W = np.array([SIZE[v] for v in V], float); SC = W.max(1) / 1000


def cam(X, C):
    d = X - C[..., :3]; a, p, r = C[..., 3], C[..., 4], C[..., 5]; sa, ca, sp, cp = np.sin(a), np.cos(a), np.sin(p), np.cos(p); x = d[..., 0] * ca - d[..., 1] * sa; h = d[..., 0] * sa + d[..., 1] * ca
    z = h * cp - d[..., 2] * sp; y = -h * sp - d[..., 2] * cp; return x * np.cos(r) - y * np.sin(r), x * np.sin(r) + y * np.cos(r), z


def project(C, X, w):
    """C: x, y, z, yaw (0 = +y, towards +x), pitch down, roll, f / width, principal point / width (2), k."""
    x, y, z = cam(X, C); s = w[..., 0]; u, v = x / z, y / z; q = 1 + C[..., 9] * (u * u + v * v); return np.stack([(u * q * C[..., 6] + C[..., 7]) * s + w[..., 0] / 2, (v * q * C[..., 6] + C[..., 8]) * s + w[..., 1] / 2], -1), z


def unpack(s): n = len(V); return s[:10 * n].reshape(n, 10), s[10 * n:].reshape(-1, 3)


def res(s, full=False):
    C, X = unpack(s); q, z = project(C[vi], X[pi], W[vi]); r = (q - uv)
    if full: return r, X, C
    ix = N.index; pr = [(X[ix(n), :2] - P[n][0]) / .7 for n in N if P[n][0]]; ve = [(X[ix(a), :2] - X[ix(b), :2]) / 1. for a, b in VERT]; lv = [(X[ix(a), 2] - X[ix(l[0]), 2]) / .25 for l in LEVEL for a in l[1:]]; sq = [(X[ix(a), k] - X[ix(b), k]) / .15 for k, L in ((1, SAMEY), (0, SAMEX)) for a, b in L]; ho = []
    for v, L in HOR.items():
        i = V.index(v)
        for a, b in L: f = C[i, 3] + np.arctan((a - W[i][0] / 2) / W[i][0] / C[i, 6]); g, _ = project(C[i], C[i, :3] + 1e5 * np.array([np.sin(f), np.cos(f), -.0015]), W[i]); ho.append((g[1] - b) / 2 / SC[i])
    pp = np.array([CROP.get(v, .01) for v in V])
    return np.concatenate([(r / 2.5 / SC[vi][:, None]).ravel(), np.minimum(z, 0) * 10, np.ravel(pr), np.ravel(ve), lv, sq, ho, C[:, 5] / np.radians(1.), C[:, 7] / pp, C[:, 8] / pp, C[:, 9] / .05, [(X[ix("ver_W_foot"), 2] - .56) / .1]])


S0 = dict(v10=(-40, 62, 50, 145, 30, 1.0), v21=(62, 45, 32, 233, 15, 1.), v04=(-45, -75, 14, 30, 0, 1.4), v20=(65, 35, 2, 243, -10, 1.), v08=(-60, 30, 1, 115, -10, 1.), v07=(50, 60, 2, 220, -8, 1.), v22=(-40, 45, 2, 135, -10, 1.), v05=(50, -110, 60, 335, 15, 1.), v06=(-140, 45, 8, 108, 0, 2.))
if __name__ == "__main__":
    c0 = [[a, b, c, np.radians(d), np.radians(e), 0, f, 0, 0, 0] for a, b, c, d, e, f in (S0[v] for v in V)]; best = None; rng = np.random.default_rng(1); G = dict(T=20, c=14, r=16, v=6, h=14, p=13, b=8, f=5, a=11, g=17, d=13)
    for t in range(6):
        c = np.array(c0); c[:, :5] += rng.normal(0, 1, (len(V), 5)) * [8, 8, 3, .06, .04] * (t > 0); s = least_squares(res, np.r_[c.ravel(), np.ravel([[*(P[n][0] or (0, 0)), G.get(n[0], 8)] for n in N])], loss="soft_l1", x_scale="jac", max_nfev=200)
        print(t, round(s.cost, 1), flush=True); best = s if best is None or s.cost < best.cost else best
    r, X, C = res(best.x, True)
    for i, v in enumerate(V): e = np.hypot(*r[vi == i].T); D = np.linalg.norm(X[pi[vi == i]] - C[i, :3], axis=1).mean(); print(v, C[i, :3].round(1), "yaw/pitch/roll", np.degrees(C[i, 3:6]).round(1), "f", C[i, 6].round(2), "pp", C[i, 7:9].round(3), "k", C[i, 9].round(3), "median %.1f rms %.1f px = %.2f m" % (np.median(e), np.sqrt((e ** 2).mean()), np.sqrt((e ** 2).mean()) * D / C[i, 6] / W[i][0]), {N[p]: tuple(int(q) for q in d) for p, d in zip(pi[vi == i], r[vi == i]) if np.hypot(*d) > 5 * SC[i]})
    for n, x in zip(N, X): print(f"{n:12s}", x.round(2), len(P[n][1]), P[n][0] or "")
    np.savez_compressed("fit.npz", C=C, X=X, views=V, names=N, size=W)
