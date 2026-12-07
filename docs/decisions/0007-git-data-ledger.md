# 0007 Git data ledger, S3 for delivery

Status: accepted, 2026-12-07

## Context

Ingested data lived in hidden local directories: hard to inspect, no history,
no record of what was fetched when. The data is small (one catalogue, seven
day files of a few hundred KB), public and CC BY licensed, and changes at most
four times a day (decision 0006).

## Decision

- The **`data` branch** of this repository is the source of truth and audit
  trail for served data. It has its own history, separate from `main`.
- Locally it is a git worktree at `data/` (`sunward data init`).
  `sunward places import` and `sunward ingest` write there and commit directly;
  no pull requests for data.
- Files are JSON with one list element per line, sorted by id, so `git diff`
  shows exactly which places changed. `days/index.json` records each ingest:
  start and end time, place count and requests per source.
- **S3 + CloudFront deliver** a copy of the `data` branch (decision 0002); they
  hold nothing that is not in git. The scheduled ingest (week 3) commits and
  pushes to `data`, then publishes.
- Raw responses and downloads stay in the gitignored `cache/`; they are
  re-creatable.
- Every outgoing request goes through `sunward.http.client` and is logged to
  the gitignored `logs/audit.jsonl` (source, method, URL with credentials
  masked, status, bytes, duration). Claude Code logs each shell command it runs
  to `logs/claude-commands.jsonl` via a project hook.

## Alternatives

- Data on `main`: data commits would bury code history.
- Auto-merged pull requests via GitHub Actions: ~1,500 PRs a year nobody
  reviews; shared runner IPs also share Open-Meteo's per-IP limits.
- S3 only: no visible history or diff of the data.
- Separate data repository: cleaner, but one more repository to manage; the
  branch can move there later unchanged.

## Consequences

- The repository grows with every ingest; the `data` branch history can be
  squashed without touching `main`.
- The cloud ingest needs write access to this repository (a deploy key or
  fine-grained token in SSM).
