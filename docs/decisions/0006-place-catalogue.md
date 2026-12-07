# 0006 Place catalogue from GeoNames

Status: accepted, 2026-12-07

## Context

Markers need real places (concept §9). GeoNames `cities500` has ~2,400
populated places in the MVP region. Every place costs one Open-Meteo
location-call per fetch; the free tier allows ~600 per minute, 5,000 per hour
and 10,000 per day.

## Decision

- `sunward places import` downloads `cities500` and the alternate-names files
  of the countries found, keeps the downloads 30 days, and writes the
  catalogue to the local data directory.
- Keep populated places (`PPL`, `PPLA`–`PPLA5`, `PPLC`, …); drop sections of
  places (`PPLX`) and historical or abandoned places.
- Default minimum population **1,000** (≈1,900 places): one full fetch takes
  ~4 min at the client's throttle and fits five times into the daily budget.
- Names are German: the preferred `de` alternate name, else the main name if
  it is German, else the shortest `de` name (South Tyrol rarely marks a
  preferred German name).
- Peaks are a short curated list bundled with the package until a peak import
  exists.

## Consequences

- A scheduled ingest cannot refetch on every 3-hourly model run; it must cap
  fetches per day (week 3).
- Equal names exist (for example several "Westendorf"); name lookup picks the
  most populous, and the UI will need a qualifier.
