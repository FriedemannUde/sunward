# Sunward

**Sunward: to the sun 🚀**

Find where the sun shines on a given day. Sunward shows daily
weather — sunshine hours, maximum temperature, precipitation, wind — as values
on a map, clustered by location, so you can scan a region and decide where to go.
Each place also shows the hours of the day: sky, temperature, precipitation, clouds.
Search finds a place or peak and zooms to it.

![Relief map with sunshine hours per place and the details of a selected place](docs/assets/map.png)

**Open it: <https://friedemannude.github.io/sunward/>**, updated three times a day.

Made for weekend trips by car, for example from Munich into the Alps. The
[concept](docs/concept.md) says what it does and what is planned, the
[architecture](docs/architecture.md) how it is built.

## Run it locally

```sh
cd backend
uv sync
uv run sunward data init                              # `data` branch → ../data
uv run sunward data pull                              # later: latest stored forecast
uv run sunward day sa                                 # add --json for agents
uv run pytest && uv run ruff check . && uv run mypy src tests
uv run sunward serve                                  # API, docs at http://127.0.0.1:8000/docs
```

The forecast comes from the [data ledger](docs/architecture.md#data-ledger), which a
scheduled workflow fills. `uv run sunward ingest` (Open-Meteo → day files, ~5 min) and
`uv run sunward places import` (GeoNames → `places.json`) do it by hand and push.
Without write access to this repository the push fails, but the data is stored
locally.

In a second terminal:

```sh
cd web
npm install
npm run dev                                           # http://localhost:5173
```

Without the API, from static files:

```sh
(cd backend && uv run sunward export)                 # stored forecast → out/
(cd web && npm run static)                            # http://localhost:4173
```

| Path | Content |
| --- | --- |
| `data/` | Worktree of the `data` branch: places and the current forecast |
| `out/` | Static files for the web app from `sunward export` (gitignored) |
| `cache/` | Downloads and raw API responses (gitignored) |
| `logs/audit.jsonl` | Every outgoing HTTP request (gitignored) |
| `logs/claude-commands.jsonl` | Every shell command Claude Code runs (gitignored) |

## Repository layout

| Path | Content |
| --- | --- |
| `backend/` | Python core: data ingestion, daily values, API, CLI |
| `web/` | TypeScript web app with MapLibre |
| `docs/` | Concept, architecture |

## Data and attribution

Weather data: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
Place data: [GeoNames](https://www.geonames.org/) (CC BY 4.0).
Map data: © OpenStreetMap contributors. Relief: [Mapterhorn](https://mapterhorn.com/attribution).

## License

[MIT](LICENSE)
