import json, math
import numpy as np
from PIL import Image
from common import *
P = json.load(open('../data/places.json')); G = json.load(open('../data/grid.json'))
dl = [round(s / 3600, 2) for s in P[0]['daylight_duration']]
def hav(a, b, c, d):
    r = math.radians; x = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))
places = []
for p in P:
    x, y = px(p['lon'], p['lat'])
    km = hav(48.137, 11.575, p['lat'], p['lon'])
    drive = 0 if p['name'] == 'München' else round(km * 1.35 / 85 * 60 + 12)
    places.append([p['name'], round(x, 1), round(y, 1), round(p['elev'] or 0), drive,
        [round((s or 0) / 3600, 1) for s in p['sunshine_duration']],
        [round(t) for t in p['temperature_2m_max']],
        [round(v or 0, 1) for v in p['precipitation_sum']],
        [round(v or 0) for v in p['wind_gusts_10m_max']],
        [v or 0 for v in p['weather_code']]])
json.dump({'W': W, 'H': H, 'dates': P[0]['time'], 'daylight': dl, 'places': places}, open('../data/D.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# overlays
lats, lons = np.array(G['lats']), np.array(G['lons'])
sun = np.array([[v if v is not None else 0 for v in r] for r in G['sun']], dtype=float).reshape(len(lats), len(lons), 7) / 3600
ow, oh = W // 4, H // 4
xs = (np.arange(ow) + 0.5) * 4 + X0; ys = (np.arange(oh) + 0.5) * 4 + Y0
lon = xs / (256 * 2 ** Z) * 360 - 180
lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * ys / (256 * 2 ** Z)))))
fi = np.clip((lat - lats[0]) / 0.2, 0, len(lats) - 1.001); fj = np.clip((lon - lons[0]) / 0.2, 0, len(lons) - 1.001)
i0 = fi.astype(int); j0 = fj.astype(int); di = (fi - i0)[:, None]; dj = (fj - j0)[None, :]
stops = np.array([0, 0.15, 0.4, 0.6, 0.8, 1.0])
cols = np.array([[0x2A,0x33,0x40],[0x3C,0x48,0x55],[0x6B,0x6F,0x66],[0xB9,0x8A,0x2E],[0xE9,0xA9,0x3A],[0xFF,0xD1,0x66]], float)
alph = np.array([0.60, 0.52, 0.36, 0.34, 0.37, 0.40])
for k in range(7):
    g = sun[:, :, k]
    v = (g[i0][:, j0] * (1 - di) * (1 - dj) + g[i0 + 1][:, j0] * di * (1 - dj) + g[i0][:, j0 + 1] * (1 - di) * dj + g[i0 + 1][:, j0 + 1] * di * dj)
    f = np.clip(v / dl[k], 0, 1)
    rgb = np.stack([np.interp(f, stops, cols[:, c]) for c in range(3)], -1)
    a = np.interp(f, stops, alph)
    img = np.dstack([rgb, a * 255]).astype('uint8')
    Image.fromarray(img, 'RGBA').save(f'../out/ov{k}.png', optimize=True)
print('ok', W, H, dl, ow, oh)
