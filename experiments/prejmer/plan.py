"""Outlines of the Prejmer citadel, read by eye from sections of the scan by the Institutul Național al Patrimoniului (CC BY 4.0).
Scan coordinates in metres: x east, y north (before the fit to the map), z above the ground."""
import numpy as np, shapely
from shapely.geometry import Polygon

OUTER = [(-22, 57), (-12, 64), (-3, 68), (6, 70.3), (12, 70), (22, 68), (30, 66), (37, 62), (41, 57), (43, 50), (43.5, 35), (42, 24), (40.5, 15), (37, 6), (31, 0), (22, -4), (11, -6.5),
         (0, -5.5), (-10, -4), (-20, -1.5), (-26, 2), (-30, 8), (-32, 15), (-32.5, 30), (-31, 40), (-28.5, 49), (-25, 54.5)]
INNER = [(-19, 20), (-19.5, 32), (-17, 44), (-12, 52), (-3, 57), (8, 58.5), (18, 57), (27, 53), (31, 46), (32, 33), (30, 18), (26, 11), (18, 7.5), (8, 6), (-3, 5.5), (-10, 8), (-16, 12)]
TOWERS = [((-25.5, 57), 3.2), ((40.8, 11), 3.6), ((-28.5, 1.5), 3.6)]          # half-round towers of the ring
GATE = [(0.5, -4), (10.8, -4.5), (11.3, -28), (0, -28)]                       # the gate passage, a gabled house
WEST = [(-31.5, -4), (-23.5, -3), (-15, -38), (-21.5, -40)]                   # the long roofed corridor in the west
BARBICAN = [(1, -28), (12, -27), (16, -36), (17.5, -45), (15, -49), (2, -52.5), (-7, -52), (-16, -43), (-3, -31)]
COURT = [(1, -33), (9, -40), (0, -43.5), (-7, -40)]
LINK = [(-22, -39), (-15, -37), (-7, -45), (-15, -47)]
ENTRY = [(-9.5, -50), (-4.5, -53), (-14, -68), (-19.5, -65.5)]
ARMS = dict(nave=(-13.5, 27.8, 3.5, 36.3), choir=(11, 26.6, 19.5, 36), north=(3.8, 35.5, 11.2, 43), south=(3.2, 20, 11.2, 27.8))
CROSS = (7.4, 31.7)                                                            # the centre of the crossing tower


def roofs():
    P = [Polygon(OUTER).difference(Polygon(INNER)), Polygon(GATE), Polygon(WEST), Polygon(BARBICAN).difference(Polygon(COURT)), Polygon(LINK), Polygon(ENTRY)]
    P += [shapely.box(*b) for b in ARMS.values()]
    return shapely.union_all(P)
