"""Print an EPSG:3035 square bbox (xmin,ymin,xmax,ymax) of side S m around lon/lat. Usage: bbox.py lon lat side [epsg]"""
import sys
from pyproj import Transformer
lon, lat, s = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
epsg = int(sys.argv[4]) if len(sys.argv) > 4 else 3035
x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
h = s / 2
print(f"{x-h:.1f},{y-h:.1f},{x+h:.1f},{y+h:.1f}")
