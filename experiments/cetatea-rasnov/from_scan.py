"""from_scan.py <plan.png.npy of plan.py>: roofs traced on the scan plan (pixels of plan.py) with eave and ridge heights, and the open ground inside the walls -> from-scan.npz, houses.json"""
import json, sys, numpy as np, shapely, build
from scipy.ndimage import grey_opening, gaussian_filter, distance_transform_edt
H = np.load(sys.argv[1]); H[H < -900] = np.nan; H = H[tuple(distance_transform_edt(np.isnan(H), return_distances=False, return_indices=True))]
R = {"house_a": [(500, 460), (553, 407), (597, 450), (537, 500)], "house_g": [(562, 405), (598, 347), (626, 366), (592, 425)], "house_b": [(630, 403), (640, 366), (672, 368), (668, 410)], "house_c": [(618, 415), (692, 420), (702, 532), (610, 512)], "house_d": [(700, 417), (756, 420), (754, 456), (700, 455)], "house_e": [(704, 458), (754, 458), (750, 527), (707, 528)],
     "house_h": [(893, 365), (928, 378), (906, 422), (873, 408)], "house_i": [(870, 410), (905, 426), (893, 456), (851, 438)], "house_j": [(855, 444), (893, 460), (888, 492), (848, 485)], "house_f": [(853, 488), (884, 472), (900, 500), (876, 522)], "bell_house": [(897, 543), (926, 507), (961, 530), (930, 572)], "barn_s": [(994, 445), (998, 390), (1055, 392), (1052, 468)], "barn_n": [(996, 388), (1001, 315), (1042, 318), (1044, 388)]}
out = {}; Y, X = np.mgrid[0:H.shape[0], 0:H.shape[1]]
for n, p in R.items():
    g = shapely.Polygon(p); a = H[shapely.contains_xy(g.buffer(-3), X, Y)]; e = H[shapely.contains_xy(g.buffer(-1), X, Y) & ~shapely.contains_xy(g.buffer(-6), X, Y)]; out[n] = dict(p=[[x / 10 - 85, 50 - y / 10] for x, y in p], eave=round(float(np.percentile(e, 22)), 1), ridge=round(float(np.percentile(a, 96)), 1)); print(n, out[n]["eave"], out[n]["ridge"])
json.dump(out, open("houses.json", "w"), indent=0)
h = H[::5, ::5]; o = gaussian_filter(grey_opening(gaussian_filter(h, 1), size=(17, 17)), 2); np.savez_compressed("from-scan.npz", x0=-85., y0=50., s=.5, z=np.round(o, 2).astype("f4")); print("ground", [round(float(o[int((50 - y) * 2), int((x + 85) * 2)]), 1) for x, y in ((-46, 0), (-30, -5), (27, 8), (5, -6), (40, 10))])
