import json, time
from common import *
from fetch_lib import get
lats = [round(LAT_BOT - 0.05 + 0.2 * i, 2) for i in range(12)]
lons = [round(LON0 - 0.05 + 0.2 * i, 2) for i in range(27)]
pts = [(a, b) for a in lats for b in lons]
grid = []
for i in range(0, len(pts), 110):
    ch = pts[i:i + 110]
    for attempt in range(5):
        try:
            grid += [r['daily']['sunshine_duration'] for r in get([p[0] for p in ch], [p[1] for p in ch], 'sunshine_duration')]; break
        except Exception as e:
            print('retry', e); time.sleep(65)
    time.sleep(20)
json.dump({'lats': lats, 'lons': lons, 'sun': grid}, open('../data/grid.json', 'w'))
print('grid', len(grid), 'of', len(pts))
