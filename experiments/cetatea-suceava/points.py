"""Pixel points for fit.py. The numbers are positions on enlarged crops of the reference pictures: (x, y) on a crop with origin and factor.
world: east, north, up and the sigma of each (None: free). Plan places are pixels of the ground plan (rectify.py), the bastions are OSM."""
from rectify import plan

# picture: file, crop origin, crop factor, start camera (azimuth, elevation, distance)
VIEWS = {
    "aer2019": ("Szucsáva,_Cetatea_de_Scaun_-_légi_fotó.jpg", (100, 100), 3, (135, 35, 220)),
    "drona": ("cetate-drona-1.jpg", (250, 130), 3, (140, 30, 200)),
    "stock": ("stock-photo-aerial-view-of-the-fortress-from-suceava-city-romania-1077922046.jpg", (420, 620), 3, (100, 20, 280)),
    "old": ("s index.webp", (0, 100), 2, (90, 30, 230)),
}


def w(xy, z, sxy, sz): return [float(xy[0]), float(xy[1]), z, sxy, sxy, sz]


H1, H2 = (20., -11.5), (28.5, -4.5)                 # the south-east tower of the inner fort: left and front corner (near OSM way of relation 5164223)
WORLD = {
    "ne": w((54.5, 24), 9, 1.5, 6), "e1": w(plan(1532, 930), 7, 2, 5), "e2": w(plan(1575, 812), 7, 2, 5), "se": w((48.8, -26.6), 8, 1.5, 6),
    "s": w((16, -42), 8, 1.5, 6), "ssw": w((-20, -45.5), 8, 1.5, 6), "west": w((-51.5, 0), 8, 2.5, 6),
    "apex": w(plan(1312, 500), 19, 5, 8), "eave_l": w(plan(1290, 545), 14, 5, 7), "eave_r": w(plan(1345, 460), 14, 5, 7), "eave_f": w(plan(1360, 535), 14, 5, 7),
    "h1": w(H1, 7, 1.5, 5), "h2": w(H2, 7, 1.5, 5), "h1f": w(H1, 0, 1.5, .8), "h2f": w(H2, 0, 1.5, .8),
    "stower": w(plan(985, 915), 7, 2, 5), "swtower": w(plan(697, 880), 7, 2.5, 5),
    "strip_w": w(plan(795, 1105), .5, 1, .6), "strip_e": w(plan(1228, 1068), .5, 6, .6),
    "bridge": w((54, 33), 2, 4, 2),
}
PTS = {
    "aer2019": dict(ne=(1480, 825), e1=(975, 955), e2=(1122, 897), se=(712, 1150), s=(340, 828), ssw=(185, 508), west=(645, 172), apex=(1140, 418), eave_l=(1006, 437), eave_f=(1137, 550), eave_r=(1240, 490),
                    h1=(765, 680), h2=(945, 708), h1f=(765, 728), h2f=(942, 772), stower=(658, 487), swtower=(540, 375), strip_w=(405, 590), strip_e=(570, 750), bridge=(1590, 815)),
    "drona": dict(ne=(1340, 527), e1=(868, 627), e2=(1003, 594), se=(632, 750), s=(312, 548), ssw=(132, 357), west=(550, 103), apex=(1018, 205), eave_l=(894, 249), eave_f=(1022, 305), eave_r=(1090, 270),
                  h1=(678, 432), h2=(841, 452), h1f=(681, 484), h2f=(838, 510), stower=(588, 283), swtower=(465, 228), strip_w=(348, 390), strip_e=(515, 497), bridge=(1432, 545)),
    "stock": dict(ne=(1385, 660), e1=(722, 710), e2=(915, 697), se=(325, 800), s=(140, 560), ssw=(120, 300), west=(852, 85), apex=(1140, 189), eave_l=(1033, 244), eave_f=(1105, 335), eave_r=(1236, 316),
                  h1=(648, 450), h2=(825, 487), h1f=(650, 522), h2f=(825, 578), stower=(628, 255), swtower=(590, 190), strip_w=(348, 378), strip_e=(448, 515), bridge=(1562, 735)),
    "old": dict(ne=(1285, 935), e1=(590, 800), e2=(800, 818), apex=(1215, 312), eave_l=(1122, 438), eave_r=(1312, 440),
                h1=(642, 492), h2=(768, 556), h1f=(645, 575), h2f=(768, 648), strip_w=(432, 340), strip_e=(428, 485)),
}


def pixel(view, p):
    _, o, k, _ = VIEWS[view]; return (o[0] + p[0] / k, o[1] + p[1] / k)
