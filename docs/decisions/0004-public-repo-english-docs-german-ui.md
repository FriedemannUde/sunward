# 0004 Public repository, English docs, German UI

Status: accepted, 2026-12-07

## Decision

- The repository is public: it is a portfolio project first and a personal
  tool second. Commercial use is not planned.
- Code, documentation and commit messages are in English.
- The UI is German. All UI strings live in one module so that i18n (possibly
  with AI-assisted translation) can be added later.

## Consequences

- No secrets in Git, ever; see AGENTS.md.
- Free data tiers (Open-Meteo, MapTiler, openrouteservice) are used under their
  non-commercial terms. Commercial use would require paid plans.
