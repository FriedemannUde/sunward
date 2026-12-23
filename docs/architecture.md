# Sunward architecture

How Sunward is built and why. Product scope, UX and domain model are in the
[concept](concept.md).

## Overview

Weather is the same for all users; only the start location is personal. So the
expensive part, fetching forecasts, runs independent of users, and every query
reads stored day files.

```text
sunward ingest (Python) ──► Open-Meteo
        │
        ▼
git branch `data`: places.json, days/index.json, days/{date}/weather.json
        │
        ▼
API (FastAPI): ranking, drive times ◄──► web (React + MapLibre)
```

## Stack

- **backend/**: Python 3.13 package `sunward` with uv, FastAPI, Pydantic,
  httpx, typer, pytest, ruff and mypy (strict).
- **web/**: Vite, React, TypeScript and MapLibre GL JS.

All domain logic (ingestion, daily values, travel times, ranking) lives in the
Python core, so there is one implementation to test. Clients only render.
TypeScript gives the best interactive map on the web and can share code with a
mobile app through React Native. The Pydantic models are the API contract;
TypeScript types are generated from FastAPI's OpenAPI schema, which keeps the
two toolchains (uv, npm) in sync.

Alternatives that do not fit: Python UI frameworks (Streamlit, NiceGUI) have
weak map UX and no path to a native app; Swift has no web or Android; Flutter
covers web and mobile but adds Dart as a third language.

## Cloud

Planned:

```text
                 3 × a day
EventBridge ──► ingest (Lambda, Python) ──► Open-Meteo
                       │
                       ├──► git branch `data`: places.json, days/index.json,
                       │    days/{date}/weather.json
                       ▼  publish: day maps, drive times, rankings, texts
                  S3 (private)
                       │
                       ▼
                  CloudFront ──► web (React + MapLibre)
```

- **AWS**, region `eu-central-1` (Frankfurt).
- Serverless only: Lambda (ingest), EventBridge Scheduler, S3,
  CloudFront, SSM Parameter Store, CloudWatch. No VPC, EC2, ECS or EKS.
- All infrastructure in **Terraform** under `infra/`, state in S3.
- Deploys from GitHub Actions via **OIDC**; no long-lived access keys.
- Human access via one IAM user with MFA and short-lived credentials; the root
  user, also with MFA, only for account bootstrap.
- LLM access through the Claude API and Amazon Bedrock, behind one interface,
  called only by the ingest, never per visitor.

The app must be reachable from a phone, run a scheduled pipeline and cost
close to nothing for a single user. Serverless meets all three without
networking or servers to operate. Terraform rather than AWS CDK, because it
works the same across AWS, GCP and Azure.

Visitors only read static files; no request runs code, so traffic cannot cause
compute cost. The bucket is readable by CloudFront alone and the ingest Lambda
has no public URL. After the ingest, `sunward export` runs the same Python
functions as the local API and writes their results for one origin, Munich:

- **Day map**, one file per date: all places, rated, the same for every origin.
- **Drive times**, one file: minutes to every place.
- **Rankings**, one file for all dates and all drive times the UI offers. It
  serves the ranking list and the day strip, so a new day loads only its map
  and a new drive time loads nothing.
- **Index and texts.**

Files with a content hash in their name (scripts, styles, fonts) are cached
for a year, data files for five minutes, and `index.html` is revalidated on
every visit.

Free choice of the origin stays local: it needs either the API or a drive time
and a rankings file per origin.

### Cost control

The account must not be able to produce a large bill, whether from traffic,
mistakes or stolen credentials. It runs in two phases:

1. **AWS Free account plan.** AWS charges nothing; usage draws on credits. The
   account closes when they are used up or after six months, which makes it a
   hard cap. Nothing is lost: the data is in git and the infrastructure in
   Terraform. Joining or creating an AWS Organization upgrades the account to
   the paid plan, so IAM Identity Center, which needs one for account access,
   does not fit.
2. **Paid account plan with the CloudFront flat-rate Free plan** ($0 a month),
   before the first phase ends. It includes 1 million requests and 100 GB a
   month and has no overage charges; sustained excess may slow delivery. It is
   not available to accounts on the Free account plan. It covers delivery only,
   so everything else must stay unreachable from outside.

In both phases:

- No long-lived access keys: stolen credentials are the likeliest way to a
  large bill.
- Budget alarms at $1 and $5. They only warn: billing data lags by hours, so
  they cannot stop spending.
- No login and no custom rate limiting: the data is public, and neither would
  lower the cost of static files under a flat rate.

## Data

### Place catalogue

Markers need real places. `sunward places import` downloads GeoNames
`cities500` and the alternate-names files of the countries it contains, keeps
the downloads 30 days in `cache/`, and writes `places.json` to the
[data ledger](#data-ledger).

- Keep populated places (`PPL`, `PPLA`–`PPLA5`, `PPLC`, …); drop sections of
  places (`PPLX`) and historical or abandoned places.
- Minimum population **500**: about 2,450 places in the region, including the
  curated places. This is the density the [ingest budget](#ingest) allows.
- Names are German: the preferred `de` alternate name, else the main name if
  it is German, else the shortest `de` name. South Tyrol rarely marks a
  preferred German name, so the fallback matters there.
- Curated places, bundled with the package (`data/curated.json`): peaks with
  a lift or a well-known name, and high resorts below the population threshold
  (Kühtai, Obergurgl, Obertauern …). They come from the GeoNames country
  dumps by id.
  `sunward places candidates` lists peaks (`PK`, `MT`) or towns of any size
  above an elevation from the GeoNames country dumps, as CSV, to choose from.
- Equal names exist (for example several "Westendorf"). Name lookup picks the
  most populous; the UI needs a qualifier.

Every place is fetched individually, so each keeps its own elevation
adjustment, which matters in valleys and on slopes. A coarser grid with places
assigned to cells would save requests but lose exactly that.

### Ingest

`sunward ingest` is the only path that calls Open-Meteo. It fetches all places
at once and writes `days/index.json` and `days/{date}/weather.json`. Queries
and clients read only these files, so clustering works on the full set and
nothing is loaded per viewport.

The Open-Meteo free tier allows about 600 location-calls per minute, 5,000 per
hour and 10,000 per day. Cost depends on places and ingest frequency, not on
users. **Three ingests a day** fit, each after a model run is available: the 00 UTC run (early morning), the 06 UTC run (mid-morning) and
the 12 UTC run (afternoon). Nobody plans on the 18 UTC run late in the
evening, and nights are skipped. That is about 7,400 location-calls a day,
about 5 minutes per ingest at the client's throttle. Ingesting on every
ICON-D2 run (every 3 h) would exceed the daily budget; the whole Alps (about
13,600 places) would need a paid plan.

### Sunshine

Daily sunshine is the sum of hourly values, each Open-Meteo's
`sunshine_duration` capped by the cloud-free share of the sky:
`min(sunshine_duration / 1 h, 1 − cloud_cover)`. An overcast hour has no sun,
a clear hour as much as the radiation gives.

Open-Meteo derives `sunshine_duration` from direct normal irradiance above
120 W/m², computed from direct radiation on the horizontal divided by the sine
of the sun's elevation. With the sun low, as all day in winter, a few W/m²
under full overcast pass that threshold, so the raw value reports hours of sun
under a closed cloud deck ([pitfalls](concept.md#9-data-pitfalls)). Cloud
cover alone would ignore the radiation and count thin high cloud as shade; the
cap uses both. The two hourly variables keep a request at 8 variables, within
the 10 that Open-Meteo counts as one call per location.

### Forecast provenance

Every forecast shows its source model and run time. Open-Meteo's `best_match`
blends several models (in the region DWD ICON-D2, ICON-EU, ICON global and
others by lead time), so a forecast has no single run time, and the forecast
response does not report one.

- Request `best_match` by default; the model is configuration.
- Read the latest run of a **reference model** (`dwd_icon_d2`, updated every
  3 h) from Open-Meteo's metadata endpoint
  (`/data/{model}/static/meta.json`, `last_run_initialisation_time`).
- Every forecast and day file carries one `ForecastRun`: requested model,
  reference model, reference run and fetch time (earliest batch). The UI
  labels it "reference run", not as the run of the displayed values.
- Model comparison ([concept §7](concept.md#7-data-sources)) adds the model to
  `ForecastRun` per source.

A fixed model such as `icon_d2` would have one exact run time but only two
days of forecast. The reference run costs one small extra request per fetch.

### Cache

Raw responses and downloads live in the gitignored `cache/`; everything there
can be recreated. Forecasts are cached per place, keyed by coordinates and
query, in a folder per reference run (`cache/openmeteo/<run>/`). A repeated
ingest within a run costs nothing, and after the catalogue changes only the
new or moved places are fetched, still in batches. A new run starts an empty
folder and removes the older ones. A time-based TTL would either serve stale
data after a new run or refetch unchanged data.

### Data ledger

The **`data` branch** of this repository is the source of truth and audit
trail for served data, with its own history separate from `main`.

- Locally it is a git worktree at `data/` (`sunward data init`).
  `sunward places import` and `sunward ingest` write there, commit and push
  to `origin` without confirmation. The branch serves as a data store: code
  fetches and computes its content, no model writes any of it, and it holds
  nothing a person could usefully check before the push. A failed push exits
  non-zero and the next run pushes the commits it left behind.
- Files are JSON with one list element per line, sorted by id, so `git diff`
  shows exactly which places changed. `days/index.json` records each ingest:
  start and end time, place count and requests per source.
- In the cloud, S3 and CloudFront hold only files derived from the branch: the
  scheduled ingest commits and pushes to `data`, then publishes. It
  needs write access to this repository (a deploy key or fine-grained token in
  SSM).

The data is small (one catalogue, seven day files of a few hundred KB),
public, CC BY licensed and changes three times a day. Git gives it
history, diffs and an audit trail at no cost. A separate branch keeps data
commits out of the code history and can be squashed on its own or moved to a
separate repository unchanged. S3 alone would have no visible history.

### Audit log

Every outgoing request goes through `sunward.http.client` and is logged to the
gitignored `logs/audit.jsonl`: source, method, URL with credentials masked,
status, bytes and duration. Claude Code logs each shell command it runs to
`logs/claude-commands.jsonl` via a project hook.

## Interfaces

### CLI

The `sunward` CLI exposes every capability, with human-readable output and
`--json`. It is the interface for humans and local agents alike.

```text
sunward data init           # check out the `data` branch at data/
sunward places import       # GeoNames → places.json, commit, push
sunward places candidates --kind peak|town --min-elevation 1000   # CSV for review
sunward ingest              # fetch forecasts, write day files, commit, push
sunward day sa --from München --max-drive 2h [--json]
sunward export              # static files for the web app, from Munich → out/
sunward serve               # API on localhost:8000 for the web app
sunward openapi             # OpenAPI schema, source of the web app's types
```

Local agents already have a terminal, so there is no MCP server: it would be a
second interface to maintain and cost tool-definition tokens in every session
without adding capability. For cloud-hosted agents without a shell, a narrow
MCP server over the same core functions is the right boundary.

### API

```text
GET /v1/text                             German UI text from `sunward.strings`
GET /v1/origin?query=...                 start location from a name, id or lat,lon
GET /v1/travel?origin=...                drive times to all places, by place id
GET /v1/days                             dates, model run, ingest
GET /v1/days/{date}                      all places: values, sun share, note
GET /v1/days/{date}/ranking?origin=...   sunniest places within max_drive_minutes
GET /v1/days/{date}/tree                 cluster merge tree (planned)
GET /v1/days/{date}/overlay.png          sunshine field (planned)
GET /v1/days/{date}/summary?origin=...   summary text (planned)
```

Every derived value, including the sun share that colors a marker, comes from
the Python core, so the web app only renders. Responses are gzip-compressed;
a day with all places is about 120 KB. Each response depends only on the stored
data and its own parameters, which keeps it cacheable. Weather depends on the
day and drive times on the origin, so they are separate and the web app joins
them by place id: a new origin reloads no weather, a new day no drive times.

### Web app

`web/` is a Vite app. `npm run dev` serves it on `localhost:5173` and proxies
`/v1` to `sunward serve`. `npm run api` regenerates `src/api/schema.d.ts` from
`sunward openapi`; CI fails when the committed types are stale.

`npm run static` builds and serves the variant for the cloud: it reads the files
of `sunward export` instead of the API and has no field for the origin. Both
variants share all code except the source of the data in `src/api/client.ts`.

The base map is the OpenFreeMap `dark` style (no key), with borders, water,
motorways and place names drawn stronger for orientation. Markers are clustered
by distance in the client and colored by the mean sun share of their places;
the planned [similarity clustering](concept.md#6-clustering) also
compares their weather.

## Repository and language

- The repository is public, so no secrets in Git, ever
  ([AGENTS.md](../AGENTS.md)).
- Code, documentation and commit messages are in English. The UI is German;
  all UI strings live in `sunward.strings` so i18n can be added.
- Free data tiers (Open-Meteo, MapTiler, openrouteservice) are used under their
  non-commercial terms. Commercial use would need paid plans.
