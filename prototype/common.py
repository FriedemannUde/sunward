import math
Z = 9
LON0, LON1 = 8.9, 13.9
LAT_TOP, LAT_BOT = 48.83, 46.75
def wx(lon, z=Z): return (lon + 180) / 360 * 256 * 2**z
def wy(lat, z=Z):
    r = math.radians(lat)
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 256 * 2**z
X0, X1 = wx(LON0), wx(LON1)
Y0, Y1 = wy(LAT_TOP), wy(LAT_BOT)
W, H = round(X1 - X0), round(Y1 - Y0)
def px(lon, lat): return wx(lon) - X0, wy(lat) - Y0
