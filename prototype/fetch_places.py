import json, urllib.request, urllib.parse, time
from places import PLACES
from common import *
DAILY = 'sunshine_duration,daylight_duration,temperature_2m_max,precipitation_sum,precipitation_hours,wind_gusts_10m_max,weather_code'
def get(lats, lons, daily):
    q = urllib.parse.urlencode({'latitude': ','.join(f'{a:.3f}' for a in lats), 'longitude': ','.join(f'{a:.3f}' for a in lons),
        'daily': daily, 'timezone': 'Europe/Berlin', 'forecast_days': 7})
    req = urllib.request.Request('https://api.open-meteo.com/v1/forecast?' + q, headers={'User-Agent': 'map-mockup-script/1.0'})
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    return r if isinstance(r, list) else [r]
res = get([p[1] for p in PLACES], [p[2] for p in PLACES], DAILY)
out = []
for (n, la, lo), r in zip(PLACES, res):
    d = r['daily']; out.append({'name': n, 'lat': la, 'lon': lo, 'elev': r.get('elevation'), **{k: d[k] for k in d}})
json.dump(out, open('../data/places.json', 'w'), ensure_ascii=False)
# grid
lats = [round(LAT_BOT + 0.1 * i, 2) for i in range(int((LAT_TOP - LAT_BOT) / 0.1) + 2)]
lons = [round(LON0 + 0.1 * i, 2) for i in range(int((LON1 - LON0) / 0.1) + 2)]
pts = [(a, b) for a in lats for b in lons]
grid = []
for i in range(0, len(pts), 150):
    ch = pts[i:i + 150]
    grid += [r['daily']['sunshine_duration'] for r in get([p[0] for p in ch], [p[1] for p in ch], 'sunshine_duration')]
    time.sleep(1)
json.dump({'lats': lats, 'lons': lons, 'sun': grid, 'dates': res[0]['daily']['time']}, open('../data/grid.json', 'w'))
print(len(out), len(grid), res[0]['daily']['time'])
