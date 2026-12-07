# 0001 Python core, TypeScript clients

Status: accepted, 2026-12-07

## Context

The domain logic (ingestion, daily summaries, clustering, overlays, LLM calls)
should live in one place. The UI needs a high-quality interactive map on web
and, later, mobile. Learning Python is an explicit project goal; TypeScript is
already known.

## Decision

- Backend, pipeline and CLI in **Python 3.13** with uv, FastAPI, Pydantic,
  httpx, typer, pytest, ruff, mypy (strict).
- Web client in **TypeScript** with Vite, React and MapLibre GL JS.
- Mobile client later with **Expo / React Native** and `maplibre-react-native`.
- TypeScript API types are generated from FastAPI's OpenAPI schema.

## Alternatives

- All Python UI (Streamlit, NiceGUI): weak map UX, no path to a native app.
- Native Swift app: best iOS quality, but no code sharing with web and no
  Android.
- Flutter: one codebase for web and mobile, but a new language (Dart) with no
  career benefit for the target roles.

## Consequences

Two toolchains (uv, npm). The OpenAPI contract keeps them in sync.
