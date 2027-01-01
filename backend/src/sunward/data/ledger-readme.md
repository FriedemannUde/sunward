# Sunward data ledger

This branch holds the data Sunward serves, written by the `sunward` CLI
(`places import`, `ingest`); see `docs/architecture.md` on `main`. Do not
edit by hand. It is a single commit that every change replaces.

| Path | Content |
| --- | --- |
| `places.json` | Place catalogue |
| `days/index.json` | Forecast dates, model run, ingest summary (requests per source) |
| `days/{date}/weather.json` | Daily values per place |
| `days/{date}/hours.json` | Hourly values per place |

## Attribution

- Weather data: [Open-Meteo](https://open-meteo.com/), CC BY 4.0.
- Place data: [GeoNames](https://www.geonames.org/), CC BY 4.0.
