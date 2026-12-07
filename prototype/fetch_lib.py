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
