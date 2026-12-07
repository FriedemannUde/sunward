# 0006 Place catalogue and ingest budget

Status: accepted, 2026-12-07

## Context

Markers need real places (concept §9). GeoNames `cities500` has ~2,400
populated places in the MVP region. Every place costs one Open-Meteo
location-call per fetch; the free tier allows ~600 per minute, 5,000 per hour
and 10,000 per day. Weather is the same for every user and changes only with
a new model run, so the number of users does not change the cost.

## Decision

- `sunward places import` downloads `cities500` and the alternate-names files
  of the countries found, keeps the downloads 30 days, and writes the
  catalogue to the local data directory.
- Keep populated places (`PPL`, `PPLA`–`PPLA5`, `PPLC`, …); drop sections of
  places (`PPLX`) and historical or abandoned places.
- Default minimum population **500** (≈2,400 places with the curated peaks).
- `sunward ingest` is the only path that calls Open-Meteo. It fetches all
  places at once and writes `days/index.json` and `days/{date}/weather.json`
  to the data ledger (decision 0007), the files later served from S3. Queries and clients read only these files,
  so clustering can work on the full set and nothing loads per viewport.
- Ingest **four times a day** (every 6 h): ~9,600 location-calls, ~5 min each
  at the client's throttle. Every 3 h (each ICON-D2 run) would exceed the
  daily budget.
- Names are German: the preferred `de` alternate name, else the main name if
  it is German, else the shortest `de` name (South Tyrol rarely marks a
  preferred German name).
- Peaks are a short curated list bundled with the package until a peak import
  exists.

## Alternatives

- Load places per viewport on zoom: saves nothing, since cost is per ingest,
  not per user, and prevents clustering across the region.
- Fetch a grid and assign places to cells: fewer calls, but loses the
  per-place elevation adjustment that matters in valleys and on slopes.
- Whole Alps (~13,600 places ≥ 500): needs a paid Open-Meteo plan or fewer
  places.

## Consequences

- The scheduled ingest (week 3) runs every 6 h, not on every model run.
- Equal names exist (for example several "Westendorf"); name lookup picks the
  most populous, and the UI will need a qualifier.
