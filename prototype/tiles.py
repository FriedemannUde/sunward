import sys, os, time, urllib.request, io
from PIL import Image, ImageEnhance, ImageChops
from common import *
T = sys.argv[1]
SRC = {
 'dark': 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
 'relief':'https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}',
 'sat':   'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
 'topo':  'https://a.tile.opentopomap.org/{z}/{x}/{y}.png',
}
d = os.path.join('..', 'tiles', T); os.makedirs(d, exist_ok=True)
xs = range(int(X0 // 256), int(X1 // 256) + 1); ys = range(int(Y0 // 256), int(Y1 // 256) + 1)
canvas = Image.new('RGB', (len(xs) * 256, len(ys) * 256))
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        f = os.path.join(d, f'{x}_{y}')
        if not os.path.exists(f):
            req = urllib.request.Request(SRC[T].format(z=Z, x=x, y=y), headers={'User-Agent': 'map-mockup-script/1.0'})
            open(f, 'wb').write(urllib.request.urlopen(req, timeout=30).read()); time.sleep(0.15)
        canvas.paste(Image.open(f).convert('RGB'), (i * 256, j * 256))
ox, oy = X0 - xs[0] * 256, Y0 - ys[0] * 256
canvas.crop((round(ox), round(oy), round(ox) + W, round(oy) + H)).save(f'../out/{T}_raw.png')
print(T, 'ok', len(xs) * len(ys))
