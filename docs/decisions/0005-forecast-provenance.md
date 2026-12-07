# 0005 Forecast provenance and cache key

Status: accepted, 2026-12-07

## Context

AGENTS.md requires showing the source model and run time. Open-Meteo's
`best_match` blends several models (in the region: DWD ICON-D2, ICON-EU,
ICON global and others by lead time), so a forecast has no single run time,
and the forecast response does not report one.

## Decision

- Request `best_match` by default; the model is configuration.
- Read the latest run of a **reference model** (`dwd_icon_d2`, updated every
  3 h) from Open-Meteo's metadata endpoint
  (`/data/{model}/static/meta.json`, `last_run_initialisation_time`).
- Every forecast and day file carries one `ForecastRun`: requested model,
  reference model, reference run and fetch time (earliest batch). The UI
  labels the run as "reference run", not as the run of the displayed values.
- Cache forecast batches keyed by request parameters and reference run, so a
  new regional run invalidates the cache and repeated queries cost nothing.

## Alternatives

- Fixed model (for example `icon_d2`): one exact run time, but only two days
  of forecast and no blend beyond.
- Time-based cache (TTL): simpler, but either stale after a new run or
  refetching unchanged data.

## Consequences

Each fetch costs one extra small metadata request. Model comparison (concept
§7) will add the model to `ForecastRun` per source.
