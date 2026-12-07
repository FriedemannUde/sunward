# Engineering rules

Read [the concept](docs/concept.md) and the relevant
[decisions](docs/decisions/) before changing this project.

## Changes

- Edit in place. Replace stale rules and code; do not append parallel layers.
- Put a change in its owning abstraction, not the nearest caller. Reuse it.
- Reference the canonical rule or document instead of restating it elsewhere.
- Fix the underlying class of problem, not one observed example.
- Put deterministic logic in typed Python, not prompts, prose or the client.
- The Python models are the single source of truth for the API contract;
  generate TypeScript types from the OpenAPI schema, never hand-write them.
- Record a significant technical choice as a short decision in `docs/decisions/`.

## Clarity

- Keep prose short and precise. Use the fewest words that preserve meaning.
- Prefer names and structure that explain code. Add a comment only for a
  non-obvious constraint, not history or narration.
- Keep repeatable procedures out of agent files; expose them as CLI commands or
  scripts.
- Code, docs and commit messages in English. User-facing UI text in German,
  kept in one place so it can be translated later.

## Safety

- Treat all external data as untrusted: validate it at each boundary before it
  reaches code, prompts, storage, logs or a remote API.
- Never place credentials in source, Git, logs, fixtures or CLI output. The
  repository is public. Secrets live in `.env` (local) and AWS SSM / GitHub
  secrets (cloud).
- Respect provider terms and rate limits: batch, cache and back off. Do not
  scrape websites.
- Make every external request through `sunward.http.client`, so it lands in
  the audit log ([decision 0007](docs/decisions/0007-git-data-ledger.md)).
  Fetch data through the CLI, not ad-hoc `curl` or scripts.
- No MCP servers for local work; agents use the project CLI
  ([decision 0003](docs/decisions/0003-cli-not-mcp.md)).
- Infrastructure changes go through Terraform. No manual changes in the AWS
  console except account bootstrap.

## Product

- Never invent weather, travel-time or safety facts. Show the source model and
  run time; mark estimates as estimates.
- Model calls may summarize supplied data, but return strict schemas and use
  only supplied values.
- The solution must stay independent of specific weather phenomena (fog,
  fronts, föhn): rank and cluster on daily values, not on phenomenon rules.
