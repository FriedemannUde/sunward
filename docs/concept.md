# Sunward concept

Status: draft, 2026-12-07. This document carries everything decided so far; a
new contributor (human or agent) should not need any other context.

## 1. Why

- **Own problem.** On a Friday I want to know where in the Alps the sun shines
  on Saturday, within a few hours' drive from Munich. Today that means clicking
  through ten places one by one in a weather app.
- **Learning.** Python, cloud (AWS, Terraform), shipping a mobile app,
  production use of LLMs. The project is a public portfolio piece.
- **Product.** Possibly useful to others. Commercial potential is considered
  low; this is not a business plan.

## 2. Problem with existing tools

| Tool | Gap |
| --- | --- |
| wetter.com, bergfex, Apple Weather | One place at a time; slow; no comparison across a region |
| Apple Weather | Day icon = worst weather of the day (a short shower makes a sunny day "rain") |
| kachelmannwetter model maps | Data is there, but the UI is complex and unclear (for example sunshine accumulated over several days); small embedded map |
| meteoblue where2go | Shows only one "best area" polygon; too coarse (on 2026-12-07 it marked the whole region as best while Munich was in fog and Garmisch had 7 h of sun) |
| Sunify, Sunspot, SunOnly, Sunfinder | Ranking or yes/no output without values; Sunify found "no sunny places" within 100 miles of Munich on a day with 7 h of sun in Garmisch |
| Windy, Ventusky | Hourly layers; no daily summary per place |

Gap: **daily values per place on a fast, zoomable map**, clustered so that a
region can be scanned at a glance, plus ranking by sun per travel time.

## 3. Scope

### MVP: weather map (now)

- Pick a day (today + 6). See per place: sunshine hours, maximum temperature,
  precipitation, gusts.
- Map with base layers: map (dark), satellite, terrain.
- Display modes: values, area (colored sunshine field), both.
- Clustering by distance **and** weather similarity; splits on zoom.
- Start location (default Munich), estimated then real drive times.
- Ranking "sun per drive time".
- Short daily summary ("Kurz gesagt"), later LLM-written.
- Works in desktop and mobile browsers; installable as PWA.

### Later

- Flights: flexible destination, dates and departure airports; cost model
  including drive to airport and value of time; destination weather scored
  against preferences (see §10).
- Native app (Expo) in the App Store.
- i18n with AI-assisted translations.
- Accounts, saved preferences, alerts ("Saturday: 7 h sun 1 h from you").

### Non-goals

- Phenomenon-specific logic (fog, föhn, fronts). Rank and cluster on daily
  values only. Temperature inversion is a motivating example, nothing more.
- Hour-by-hour weather display beyond what a day decision needs.

## 4. UX

The prototype (screenshot in `docs/assets/prototype-map.png`) is the visual
baseline: dark UI, single amber accent, Inter + Space Grotesk.

- **Single place marker:** colored disc with sunshine hours ("8"), label with
  name and "max° · note".
- **Cluster marker:** disc with mean sunshine hours and a count badge only.
  Details (number of places, sunshine range, temperature range) appear **on
  hover** (tap on mobile). Prototype feedback: always-visible cluster labels
  are too cluttered.
- **Zoom:** trackpad pinch, mouse wheel, double click, +/− buttons; clicking a
  cluster zooms into it. Use the map library's native gestures.
- **Color scale:** five steps by *share of possible sunshine*
  (`sunshine_duration / daylight_duration`): <15 %, <40 %, <60 %, <80 %, ≥80 %.
  The legend shows the hours for the selected day (December ≈ 8.5 h possible
  at 47.5° N, June ≈ 15 h).
- **Note per place**, derived in this order: precipitation ≥ 1 mm → "Regen /
  Schnee x mm"; gusts ≥ 60 km/h → "Böen x km/h"; sun ≥ 70 % → "sonnig";
  sun < 1 h → "trüb"; else "wechselhaft". Never derived from the daily weather
  code (see §9).
- **Left panel:** day title, summary, place details on selection, ranking.
- **Bottom strip:** seven days, each with the best sunshine value within reach.
- UI language German. Strings in one module for later i18n.

## 5. Domain model

```text
Place        id, name, lat, lon, elevation_m, kind (town | peak | station),
             population, country_code, source_id
DailyWeather place_id, date, sunshine_h, daylight_h, tmax_c, tmin_c,
             precipitation_mm, precipitation_h, gust_max_kmh
ForecastRun  model, reference_model, reference_run, fetched_at (decision 0005)
DayWeather   date, run, weather[]: days/{date}/weather.json
DayIndex     run, dates, ingest (times, places, requests per source):
             days/index.json
Day          DayWeather joined with places.json, for ranking and clustering
TravelTime   origin_id, place_id, minutes, source (estimate | routing)
ClusterTree  date, nodes[] (id, children, centroid, count, sun_mean/min/max,
             tmax_min/max, wet, merge_distance)
```

Stored precision (rounded half away from zero in the models): whole numbers for
sunshine, temperatures, gusts, precipitation hours and elevation; 0.1 for
daylight (legend, share denominator) and precipitation (1 mm threshold);
4 decimals (~11 m) for coordinates.

## 6. Clustering

Goal: neighbouring places merge only if their weather is similar, so a region
with a sharp boundary (cloud edge, rain band, fog top) splits into separate
clusters as soon as there is room on screen.

1. Server builds one **merge tree per day** (agglomerative, greedy): repeatedly
   merge the closest pair of clusters (centroid distance in Web Mercator units
   at zoom 0) that satisfies all similarity constraints of the *merged* cluster:
   - sunshine span ≤ 2 h (candidate: ≤ 25 % of daylight),
   - tmax span ≤ 6 °C,
   - same wet class (precipitation ≥ 1 mm or not).
   Store each node's merge distance; enforce monotonic distances
   (`parent ≥ max(children)`).
2. Client cuts the tree for the current zoom: threshold = `R_px / scale(zoom)`
   with `R_px ≈ 90`. Show nodes whose merge distance ≤ threshold and whose
   parent's > threshold. Recompute only on zoom change, not on pan.
3. Light collision avoidance in screen space for overlapping markers.

Thresholds are configuration, covered by unit tests with synthetic data (for
example two groups of places 10 km apart with 7 h vs 1 h of sun must never
merge).

The prototype ran this client-side on 104 places (O(n³), fine). Real data
(thousands of GeoNames places) requires the server-side tree.

## 7. Data sources

| Need | Source | Notes |
| --- | --- | --- |
| Forecast | Open-Meteo `/v1/forecast`, daily | Free for non-commercial use; commercial needs a paid plan. Multi-location requests; limit ~600 location-calls/min |
| Models | Open-Meteo best match (DWD ICON-D2/ICON-EU in the region) | Later: compare models (ICON-D2, MeteoSwiss ICON-CH, ECMWF) |
| Places | GeoNames `cities500` + curated peaks, filtered by region ([decision 0006](decisions/0006-place-catalogue.md)) | CC BY 4.0 |
| Base map | OpenFreeMap vector tiles | No key |
| Satellite, terrain | MapTiler (free key) | Esri tiles were used in the prototype only |
| Travel time | openrouteservice matrix + isochrones (free key) | Until then: estimate `distance × 1.35 / 85 km/h + 12 min` |
| Observations (evaluation) | DWD open data, station sunshine duration | To measure forecast quality, see §11 |
| Summary text | Claude API and Amazon Bedrock (small, fast model) | Strict schema; only supplied values |

## 8. Architecture

Weather is the same for all users; only the start location is personal.

```text
                 every 6 h (decision 0006)
EventBridge ──► ingest (Lambda, Python) ──► Open-Meteo
                       │
                       ▼
       git branch `data` (decision 0007): places.json, days/index.json,
       days/{date}/weather.json, tree.json, overlay.png
                       │  publish (copy)
                       ▼
                  S3 + CloudFront
                       │
                       ▼
 web (React + MapLibre) ◄──► API (Lambda, FastAPI): travel times, summary
```

- **backend/** Python package `sunward` (uv, FastAPI, Pydantic, httpx, typer,
  pytest, ruff, mypy strict). Modules: `places`, `store` (data ledger),
  `http` (audited client), `sources/openmeteo`, `sources/geonames`, `daily`
  (summaries, notes), `clustering`, `overlay`, `travel`, `summary`, `api`,
  `cli`.
- Locally, `data/` is the worktree of the `data` branch; `cache/` (downloads,
  raw responses) and `logs/` (`audit.jsonl`: every outgoing request) are
  gitignored.
- **web/** Vite + React + TypeScript + MapLibre GL JS. Types generated from the
  OpenAPI schema.
- **mobile/** later: Expo + `maplibre-react-native`, sharing types.
- **infra/** Terraform.

### CLI (agent and human interface)

```text
sunward data init           # check out the `data` branch at data/
sunward places import       # GeoNames → places.json, commit
sunward ingest              # fetch forecasts, build days, trees, overlays, commit
sunward day sa --from München --max-drive 2h [--json]
sunward serve               # local API
```

### API sketch

```text
GET /v1/days                           dates, model run
GET /v1/days/{date}/places?bbox=...    daily values
GET /v1/days/{date}/tree               cluster merge tree
GET /v1/days/{date}/overlay.png        sunshine field
GET /v1/travel-times?origin=lat,lon    minutes per place
GET /v1/days/{date}/summary?origin=... summary text
```

Day data is static per ingest: serve the `data` branch files from S3 +
CloudFront; keep the API for origin-dependent data.

## 9. Learnings from the prototype

- Open-Meteo returned HTTP 429 for ~1,100 locations in a burst. Batch ≤ 110
  locations, pause, retry with back-off, cache per model run.
- The daily `weather_code` is the most severe code of the day. On 2026-12-07
  Munich got code 77 (snow grains) on a mostly dry, overcast day. Do not use it
  for icons or notes.
- Normalize sunshine by daylight; absolute hours mislead across seasons.
- Forecast vs reality: on 2026-12-07 the model gave Munich 3.0 h of sun while
  it stayed foggy all day; Garmisch 7.5 h matched. Forecast quality must be
  measured, not assumed.
- A 0.2° grid is enough for the colored field; markers need real places.
- CARTO basemaps now require an API key.

## 10. Flights (later)

Flexible flight search scored by total cost and destination weather. Problem,
preferences, cost model, market, data sources and search strategy (official
APIs and deep links only, no scraping) are in
[flight-search.md](flight-search.md).

## 11. Milestones (4 weeks from 2026-12-08)

1. **Week 1 – Python core.** Repo setup, CI (ruff, mypy, pytest), GeoNames
   import, Open-Meteo client with batching and cache, daily model and notes,
   clustering tree with tests, CLI `day` ranking. Docker locally.
2. **Week 2 – Map + first cloud step.** Web app with MapLibre (layers, markers,
   hover details, gestures, day strip). AWS account bootstrap, Terraform base,
   web app on S3 + CloudFront.
3. **Week 3 – Backend in the cloud.** Scheduled ingest Lambda → S3, API Lambda,
   GitHub Actions deploy via OIDC, logs and alarm. Use on the phone via the
   real URL.
4. **Week 4 – Value + optional app.** Real travel times and isochrones, sunshine
   field, LLM summary (Claude API and Bedrock) with an evaluation set; forecast
   vs DWD observation check. Optional: Expo app to TestFlight.

Each cloud step adds a note in `docs/learning/`.

## 12. Open questions

- Region: the MVP covers the northern Alps and foreland (lon 8.9–13.9, lat
  46.75–48.85, towns ≥ 500, decision 0006). The whole Alps (~13,600 places)
  needs a paid Open-Meteo plan or fewer places.
- Peaks and lift stations: from GeoNames or a curated list?
- Cluster similarity thresholds: absolute (2 h) or relative to daylight?
- Ranking: currently most sunshine (whole hours) within the drive limit, shorter
  drive first on ties. Weigh drive time ("sun per drive time") instead?
