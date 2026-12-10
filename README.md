# Sunward

**Sunward: to the sun 🚀**

Find where the sun shines on a given day, within reach. Sunward shows daily
weather — sunshine hours, maximum temperature, precipitation, wind — as values
on a map, clustered by location *and* similarity, so you can scan a region and
decide where to go.

First use case: weekend trips by car (for example from Munich into the Alps).
Later: flexible flight search scored by price, travel time and destination
weather.

## Status

Phase 2 of the [concept](docs/concept.md#11-phases): Python core with
Open-Meteo client and CLI, and a local web app with the map. How it is built:
[architecture](docs/architecture.md).

```sh
cd backend
uv sync
uv run sunward data init                              # `data` branch → ../data
uv run sunward places import                          # GeoNames → places.json, commit, push
uv run sunward ingest                                 # Open-Meteo → day files, commit, push (~5 min)
uv run sunward day sa --from München --max-drive 2h   # add --json for agents
uv run pytest && uv run ruff check . && uv run mypy src tests
uv run sunward serve                                  # API, docs at http://127.0.0.1:8000/docs
```

In a second terminal:

```sh
cd web
npm install
npm run dev                                           # http://localhost:5173
```

| Path | Content |
| --- | --- |
| `data/` | Worktree of the `data` branch: the versioned data ([data ledger](docs/architecture.md#data-ledger)) |
| `cache/` | Downloads and raw API responses (gitignored) |
| `logs/audit.jsonl` | Every outgoing HTTP request (gitignored) |
| `logs/claude-commands.jsonl` | Every shell command Claude Code runs (gitignored) |

![Prototype map with clustered daily sunshine values](docs/assets/prototype-map.png)

## Repository layout

| Path | Content |
| --- | --- |
| `backend/` | Python core: data ingestion, daily summaries, clustering, API, CLI |
| `web/` | TypeScript web app with MapLibre |
| `mobile/` | Expo app (later) |
| `infra/` | Terraform for AWS (planned) |
| `docs/` | Concept, architecture, learning notes |
| `prototype/` | Standalone map prototype scripts; reference only |

## Data and attribution

Weather data: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
Place data: [GeoNames](https://www.geonames.org/) (CC BY 4.0).
Map data: © OpenStreetMap contributors.

## License

[MIT](LICENSE)
