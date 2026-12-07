# 0003 Project CLI instead of MCP for local agents

Status: accepted, 2026-12-07

## Context

Coding agents (for example Claude Code) need to run and inspect the system:
ingest data, query rankings, check clusters.

## Decision

Expose every capability through the `sunward` CLI with human-readable output
and `--json`. Local agents use the CLI through the shell. No MCP server.

## Rationale

Locally, an agent already has a terminal. An MCP server would add a second
interface to maintain and extra tool-definition tokens per session without
adding capability.

## When to revisit

Cloud-hosted agents that should not get a shell or code execution. Then a
narrow MCP server over the same core functions is the right boundary.
