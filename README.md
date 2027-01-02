# Sunward data ledger

This branch holds the data Sunward serves, written by the `sunward` CLI
(`places import`, `ingest`); see `docs/decisions/0007-git-data-ledger.md` on
`main`. Do not edit by hand.

| Path | Content |
| --- | --- |
| `places.json` | Place catalogue |
| `days/index.json` | Forecast dates, model run, ingest summary (requests per source) |
| `days/{date}/weather.json` | Daily values per place |

## Attribution

- Weather data: [Open-Meteo](https://open-meteo.com/), CC BY 4.0.
- Place data: [GeoNames](https://www.geonames.org/), CC BY 4.0.
