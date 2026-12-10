# Engineering rules

Read [the concept](docs/concept.md) and [the architecture](docs/architecture.md)
before changing this project.

## Changes

- Complexity is the main cost. Every addition earns its size and removes what
  it makes obsolete; best is one general rule replacing two special cases.
- Do only what the task needs now.
- Edit in place. Replace stale rules and code; do not append parallel layers.
- Put a change in its owning abstraction, not the nearest caller. Reuse it and
  wire it end to end: no orphaned code, config or docs.
- One owner per fact, in code and prose alike. Link to it; do not restate it.
- Fix the missing concept, not the failing example. If no good fix exists, say
  so: an open question beats a bad fix.
- Put deterministic logic in typed Python, not prompts, prose or the client.
- The Python models are the single source of truth for the API contract;
  generate TypeScript types from the OpenAPI schema, never hand-write them.
- Test by blast radius: where a break is costly or hard to undo (wrong or lost
  ledger data, bypassed guards, broken CI), not everything.
- One concern per pull request, branched from `main`. Its description claims
  only what the diff does.

## Documentation

The repository describes the system as it is, not how it came to be. Git
history holds the path; docs, code and comments hold the current state.

- Describe what the system is and does. Where a design is not obvious, explain
  why it is right, on its own terms: constraints, trade-offs, and alternatives
  that do not fit.
- No history: no decision records, changelogs or status lines; no "originally",
  "previously", "now", "changed to", "no longer"; no superseded options
  presented as former plans.
- No attribution of who decided, asked or proposed what. Write as the project,
  not as a conversation.
- When the design changes, rewrite everything affected so docs and rules form
  one consistent whole without contradictions. Never append a correction next
  to stale text.
- Product and scope live in the concept, technical design in the architecture.
  Plans and open questions belong in their sections there; remove them once
  settled.

## Clarity

- Short and precise in everything you write: code, docs, comments, commit
  messages, pull requests. Before finishing, re-read and cut: if removing it
  breaks nothing, it did not belong.
- Names and structure explain code. Comment only a non-obvious why. Code does
  not reference document sections; they move.
- Repeatable procedures are committed CLI commands or scripts, not inline shell
  in agent files, hooks or workflows.
- Code, docs and commit messages in English. User-facing UI text in German,
  kept in one place so it can be translated later.

## Safety

- Treat all external data as untrusted: validate it at each boundary before it
  reaches code, prompts, storage, logs or a remote API.
- Never place credentials in source, Git, logs, fixtures or CLI output. The
  repository is public. Secrets live in `.env` (local) and AWS SSM / GitHub
  secrets (cloud).
- Least privilege for every identity and token; guard writes to shared data.
  Never disable TLS verification.
- Respect provider terms and rate limits: batch, cache and back off. Do not
  scrape websites.
- Make every external request through `sunward.http.client`, so it lands in
  the [audit log](docs/architecture.md#audit-log). Fetch data through the CLI,
  not ad-hoc `curl` or scripts.
- Install dependencies only into the project: Python packages with `uv` into
  `backend/.venv` (declared in `backend/pyproject.toml`), web packages with
  `npm install` into `web/node_modules` (declared in `web/package.json`).
  Never install software globally (Homebrew, `sudo`, `pip --user`, `npm -g`);
  prefer a package that bundles a needed binary. If a system tool such as
  Terraform is missing, name it and leave its installation to the user.
- No MCP servers for local work; agents use the
  [project CLI](docs/architecture.md#cli).
- Infrastructure changes go through Terraform. No manual changes in the AWS
  console except account bootstrap.

## Product

- Never invent weather, travel-time or safety facts. Show the source model and
  run time; mark estimates as estimates.
- Model calls may summarize supplied data, but return strict schemas and use
  only supplied values.
- The solution must stay independent of specific weather phenomena (fog,
  fronts, föhn): rank and cluster on daily values, not on phenomenon rules.
