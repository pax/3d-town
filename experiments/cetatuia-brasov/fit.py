"""Cameras of eight photos and the 3D points of the fortress, solved together (bundle adjustment). Writes fit.npz (cameras) and points.json.
Scale, position and north come from OSM corners; the plumb line comes from eaves that are level and from wall edges that are vertical. z = 0: the road at the gate.
A point is read in a zoomed crop: CROP gives photo, x0, y0 of the crop and its zoom. The photos are not in git (see README in the activity log)."""
import json, sys, numpy as np
from scipy.optimize import least_squares
SIZE = {5: (3115, 2118), 10: (4000, 2000), 9: (1000, 667), 1: (1080, 1440), 4: (960, 540), 6: (770, 540), 3: (800, 600), 8: (660, 400)}
SIG = {5: 5., 10: 5., 9: 2.5, 1: 2.2, 4: 1.8, 6: 1.8, 3: 1.6, 8: 1.4}                                     # pixels, about 0.2-0.4 m each
CROP = {"5": (5, 840, 380, 1.1), "5c": (5, 1190, 690, 2.3), "10a": (10, 300, 450, .85), "10b": (10, 1700, 450, .75), "10c": (10, 1480, 480, 1.3), "9": (9, 0, 110, 1.55), "9c": (9, 190, 110, 3), "1": (1, 100, 580, 1.7), "1c": (1, 400, 620, 3.8), "4": (4, 170, 0, 1.95), "6": (6, 150, 20, 2.4), "3": (3, 150, 90, 3), "8": (8, 0, 80, 2.35)}
CAMS = [5, 10, 9, 1, 4, 6, 3, 8]
OBS = """
RN 5c 410 270 9c 305 170 1c 267 198 4 808 45 6 742 250 3 925 293 10c 1097 38 8 750 3
RS 5c 940 318 9c 760 40 1c 628 85 4 930 103 6 855 372 3 835 430 10c 1215 145 8 825 50
ENE 5c 237 92 9c 48 382 1c 50 345 3 1037 322
EN2 5c 200 370 9c 200 490 1c 165 448
ESE 5c 1113 180 10c 1485 412 8 905 132 4 1022 183 6 945 427 3 890 562
ESW 5c 1115 537 10c 1068 437 8 798 159 4 948 218 6 868 497
EW3 5c 985 665 10c 880 415 8 737 157 4 860 215 6 782 492 3 700 487
T2 5c 297 680 9c 515 430 1c 410 425 4 670 100 6 607 322 3 785 260 10c 625 132 8 613 50
T3a 5c 300 985 9c 812 530 1c 602 520 10c 278 115 8 518 68 4 585 122 6 525 380 3 650 228
T3b 5c 452 893 9c 855 405 1c 650 428 10c 445 145 8 575 72 4 647 125 6 592 393
T3c0 5c 215 885 9c 632 705 1c 470 628
T3c1 5c 175 1100 9c 818 848 1c 580 738
T3c2 5c 360 1145 9c 1042 738 1c 738 690 10c 130 325
WC 5c 1080 812 10c 745 380 1c 990 298 4 840 222 8 703 155 3 625 488 6 772 527
B5a 5c 750 1283 9c 1465 635 1c 1100 625 10c 105 455 8 513 200 4 607 290 6 555 580
B5n 5c 640 1240 9c 1330 795 1c 1010 775
B5w 5c 725 1398 1c 1150 805 4 565 347 8 462 255 6 525 632
A6w 5c 1118 458 10c 1180 523 8 833 178 4 960 238 6 890 490
A6e 5c 1118 268 10c 1380 548
A6sw 5c 1375 432 4 1050 345 6 955 592 3 758 738
A6se 5c 1345 240 4 1090 318 6 995 545 3 855 735 8 958 245
GWo 5 1178 958 10b 75 520 4 878 500 6 808 835 8 645 362 3 355 725
GRw 5 1138 885 10b 155 408 8 687 297 3 412 648
GEo 5 1310 380 10b 965 522 4 1330 360 6 1200 635 8 1118 285 3 830 915
GRe 5 1255 410 10b 875 418 4 1270 310 6 1145 577 8 1065 235
TWo 5 1250 695 10b 453 402 4 1088 372 8 850 265 3 550 745
TEo 5 1268 620 10b 580 402 4 1152 348 8 915 260 3 640 745
NEt 5 67 68 1 66 315 4 785 22 6 717 37 3 1445 210
NWt 5 103 1350 10a 146 293 1 822 905 4 40 272 6 42 490 3 328 33 8 57 197
SWt 5 1240 1250 10a 838 630 1 1465 370 4 706 645 6 660 1030 3 68 710 8 460 445
SEt 5 1465 122 10b 1422 550 1 922 5 6 1415 597 8 1370 265
SWf 5 1255 1270 10a 795 920 8 468 580 4 703 810 6 658 1115
NWf 5 85 1372 1 822 1125
SEf 10b 1480 838 8 1410 418
N7 5 188 737 1 500 460 9 165 628 8 478 58 4 482 105 6 438 235 3 820 117
NLc 5 333 773 1 602 507 9 452 635
T3f 9c 825 1095
GEf 10b 920 717 4 1305 465 6 1175 685 3 815 992
GAT 10b 520 675 4 1115 500 8 892 402 6 1005 760 3 585 880
""".strip().splitlines()
OSM = dict(NEt=(14.4, 56), NWt=(-57, 7.6), SWt=(-14.6, -46.8), SEt=(54, -23.8), GWo=(-1.05, -34.15), GEo=(33.6, -23.23), RS=None)   # OSM corners, 1.5 m
LEVEL = [("RN", "RS"), ("ENE", "ESE"), ("ENE", "ESW"), ("ENE", "EW3"), ("ENE", "EN2"), ("GWo", "GEo"), ("GRw", "GRe"), ("TWo", "TEo"), ("T3a", "T3b"), ("A6sw", "A6se"), ("A6w", "A6e")]
PLUMB = [("T3c1", "T3f", 1.0), ("GEo", "GEf", .6), ("SWt", "SWf", 2.5), ("NWt", "NWf", 2.5), ("SEt", "SEf", 2.5)]            # same place in plan, within so many metres
names, obs = [], []
for l in OBS:
    w = l.split(); names.append(w[0])
    for i in range(1, len(w), 3): p, x0, y0, k = CROP[w[i]]; obs.append((CAMS.index(p), len(names) - 1, x0 + float(w[i + 1]) / k, y0 + float(w[i + 2]) / k))
ci, pi = np.array([o[0] for o in obs]), np.array([o[1] for o in obs]); uv = np.array([o[2:] for o in obs]); I = {n: i for i, n in enumerate(names)}; ctr = np.array([np.array(SIZE[p]) / 2 for p in CAMS]); sg = np.array([SIG[p] for p in CAMS])


def rots(q):
    a, e, r = np.radians(q[:, 3:6]).T; z = 0 * a; fw = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)], 1); rt = np.stack([np.cos(a), -np.sin(a), z], 1); dn = np.cross(fw, rt); c, s = np.cos(r)[:, None], np.sin(r)[:, None]; return np.stack([rt * c + dn * s, dn * c - rt * s, fw], 1)


def project(q, X, i):                                                      # q rows: x, y, z, heading, down, roll, focal length in px, radial distortion
    p = np.einsum("nij,nj->ni", rots(q)[i], X - q[i, :3]); u = p[:, :2] / p[:, 2:]; return ctr[i] + q[i, 6:7] * u * (1 + q[i, 7:8] * (u ** 2).sum(1, keepdims=True))


START = {5: (-5, 0, 170, 90, 88, 0, 2350, 0), 10: (560, -1690, 300, 341, 10, 0, 57000, 0), 9: (-70, 55, 60, 130, 38, 0, 800, 0), 1: (-140, 80, 110, 120, 32, 0, 1300, 0), 4: (-95, -130, 85, 35, 33, 0, 850, 0), 6: (-85, -115, 130, 38, 45, 0, 750, 0), 3: (130, -260, 230, 340, 40, 0, 1300, 0), 8: (-160, -400, 200, 22, 24, 0, 1500, 0)}
if __name__ == "__main__":
    nc = len(CAMS); q0 = np.array([START[p] for p in CAMS], float); X0 = np.zeros((len(names), 3)); X0[:, 2] = 10
    # start: the plan of photo 5 as a similarity of the OSM corners
    a5 = {names[p]: u for c, p, u in zip(ci, pi, uv) if c == 0}; ks = [k for k in OSM if OSM[k]]; A = np.array([[1, 0, a5[k][0], a5[k][1]] for k in ks] + [[0, 1, -a5[k][1], a5[k][0]] for k in ks]); b = np.array([OSM[k][0] for k in ks] + [OSM[k][1] for k in ks])
    A = np.vstack([[[1, 0, a5[k][0], a5[k][1]] for k in ks], [[0, 1, -a5[k][1], a5[k][0]] for k in ks]]); s, *_ = np.linalg.lstsq(A, b, rcond=None); print("photo 5 plan: %.4f m/px, OSM residual" % np.hypot(s[2], s[3]), (A @ s - b).round(1).tolist())
    for k, u in a5.items(): X0[I[k], :2] = s[0] + s[2] * u[0] + s[3] * u[1], s[1] - s[2] * u[1] + s[3] * u[0]
    X0[[I[k] for k in ("T3f", "GEf", "GAT")], :2] = X0[[I["T3c1"], I["GEo"], I["TWo"]], :2]; X0[[I[k] for k in ("SWf", "NWf", "SEf", "T3f", "GEf", "GAT")], 2] = 0
    up = np.array([-s[2] * 0 + s[3] * -1, s[2]]); head = np.degrees(np.arctan2(*up)); q0[0, 3] = head; q0[0, :2] = s[0] + s[2] * ctr[0][0] + s[3] * ctr[0][1], s[1] - s[2] * ctr[0][1] + s[3] * ctr[0][0]; q0[0, 2] = q0[0, 6] * np.hypot(s[2], s[3]) + 8; print("heading of photo 5", head)
    sc = np.array([20, 20, 20, 5, 5, 3, 200, .05]); pri = np.array([60 if p != 10 else 40 for p in CAMS])
    fs = np.log(q0[:, 6])
    def unpack(v): q = v[:nc * 8].reshape(nc, 8) * sc; q = q.copy(); q[:, 6] = np.exp(v[6:nc * 8:8]); return q, v[nc * 8:].reshape(-1, 3)
    def res(v, full=False, cams=None):
        q, X = unpack(v); r = (project(q, X[pi], ci) - uv) / sg[ci][:, None]
        if full: return r * sg[ci][:, None]
        r = np.sign(r) * np.sqrt(2 * (np.sqrt(1 + np.minimum(r ** 2, 1e8) / 1) - 1) + 1e-12)               # soft L1
        e = [(X[I[k], :2] - OSM[k]) / 1.5 for k in ks] + [[(X[I[a], 2] - X[I[b], 2]) / .3] for a, b in LEVEL] + [(X[I[a], :2] - X[I[b], :2]) / d for a, b, d in PLUMB] + [[X[I["GAT"], 2] / .01]]
        e += [q[:, 5] / 4, q[:, 7] / .03, (np.log(q[:, 6]) - fs) / np.where(np.array(CAMS) == 5, .06, np.where(np.array(CAMS) == 10, .15, .35)), (q[1, :3] - [560, -1690, 305]) / [40, 40, 30], (X[:, 2] - 8) / 60, (q[0, 3:5] - q0[0, 3:5]) / 10]; return np.concatenate([r.ravel(), *map(np.ravel, e)])
    v = np.concatenate([(q0 / sc).ravel(), X0.ravel()]); v[6:nc * 8:8] = fs
    # first the cameras one by one on the flat start, then all together
    for c in range(nc):
        m = ci == c; f = lambda w: ((project(np.where(np.arange(nc)[:, None] == c, np.r_[w[:6] * sc[:6], np.exp(w[6]), 0], q0), X0[pi[m]], ci[m]) - uv[m]) / sg[c]).ravel(); best = min((least_squares(lambda w: np.r_[f(w), (w[6] - fs[c]) / .3], np.r_[(np.r_[q0[c, :3], q0[c, 3] + d, q0[c, 4:6]] / sc[:6]), fs[c]], loss="soft_l1", f_scale=5, max_nfev=400) for d in (-15, 0, 15)), key=lambda s: s.cost); v[c * 8:c * 8 + 7] = best.x; v[c * 8 + 7] = 0
    s = least_squares(res, v, method="trf", max_nfev=400, x_scale="jac"); q, X = unpack(s.x); R = res(s.x, True); J = np.linalg.pinv(s.jac.T @ s.jac); sd = np.sqrt(np.diag(J))[nc * 8:].reshape(-1, 3)
    for c, p in enumerate(CAMS): e = R[ci == c]; print("photo %2d rms %.1f px  " % (p, np.sqrt((e ** 2).sum(1).mean())), q[c].round(3).tolist())
    for n, x, d in zip(names, X, sd): bad = ["%d:%s" % (CAMS[c], np.round(r).astype(int).tolist()) for c, p, r in zip(ci, pi, R) if names[p] == n and np.abs(r).max() > 2.2 * sg[c]]; print("%-5s %7.2f %7.2f %6.2f  +- %.2f %.2f" % (n, *x, np.hypot(*d[:2]), d[2]), *bad)
    np.savez("fit.npz", q=q, cams=CAMS, ctr=ctr); json.dump({n: x.round(2).tolist() for n, x in zip(names, X)}, open("points.json", "w"), indent=0)
