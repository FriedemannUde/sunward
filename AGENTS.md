# Project rules

The [engineering rules](https://github.com/FriedemannUde/engineering-rules/blob/main/ENGINEERING.md)
apply; this file adds what is specific to this project.

Read [the concept](docs/concept.md) and [the architecture](docs/architecture.md)
before changing this project. Product and scope live in the concept, technical design
in the architecture. Plans and open questions belong in their sections there; remove
them once settled.

## Technology

- Logic lives in typed Python, not in the client. The Python models are the single
  source of truth for the API contract; generate TypeScript types from the OpenAPI
  schema, never hand-write them.
- User-facing UI text is German, kept in one place so it can be translated later.
- Install Python packages with `uv` into `backend/.venv` (declared in
  `backend/pyproject.toml`), web packages with `npm install` into
  `web/node_modules` (declared in `web/package.json`).
- No MCP servers for local work; agents use the
  [project CLI](docs/architecture.md#cli).
- The [cloud](docs/architecture.md#cloud) is GitHub Actions and Pages. Add no
  service that can charge without a hard cap.

## Safety

- Secrets live in `.env` (local) and GitHub secrets (cloud), never in Git.
- Make every external request through `sunward.http.client`, so it lands in
  the [audit log](docs/architecture.md#audit-log). Fetch data through the CLI,
  not ad-hoc `curl` or scripts. Batch, cache and back off.
- Guarding remote writes has one exception: `sunward places import` and
  `sunward ingest` replace the only commit of the `data` branch without
  confirmation. That branch is a [data store](docs/architecture.md#data-ledger),
  not code. Code is never pushed automatically.

## Product

- Never invent weather, travel-time or safety facts. Show the source model and
  run time; mark estimates as estimates.
- The solution must stay independent of specific weather phenomena (fog,
  fronts, föhn): rate and cluster on daily values, not on phenomenon rules.
