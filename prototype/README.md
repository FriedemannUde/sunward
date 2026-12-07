# Prototype scripts

Throwaway scripts from the first map prototype (2026-12-07). Reference only;
not part of the product. They show the data flow end to end:

| Script | Purpose |
| --- | --- |
| `common.py` | Map extent and Web Mercator projection at zoom 9 |
| `places.py` | Hand-picked list of 104 places (to be replaced by GeoNames) |
| `fetch_places.py` | Open-Meteo daily forecast for all places, 7 days |
| `fetch_lib.py`, `fetch_grid.py` | 0.2° sunshine grid with batching and retry (rate limits) |
| `build_data.py` | Compact place data, drive-time estimate, daily sunshine overlays |
| `tiles.py`, `compose.py` | Stitch base-map tiles into static images |

Run from this folder with a venv that has `pillow` and `numpy`; outputs go to
`../out`, `../data` and `../tiles` relative to it.
