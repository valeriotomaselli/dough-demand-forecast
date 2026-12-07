# 0004 — Same engineering baseline as restaurant-food-cost from day one

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

In restaurant-food-cost, the protected `main` branch, CI, SHA-pinned actions and
Dependabot were added step by step (ADR 0008-0009 there). Here they can exist from the
first commit.

## Decision

- `main` protected: changes only through pull requests with green CI (`lint-and-test`).
- CI runs `ruff check`, `ruff format --check` and `pytest` with `uv sync --locked`.
- Third-party GitHub Actions pinned to a full commit SHA; Dependabot updates them and
  the Python dependencies monthly, with a 7-day cooldown; Dependabot alerts and security
  updates on; "require SHA pinning" on.

## Alternatives considered

- **Add them later**, as in the first project: faster at the start, but the first
  changes would skip review and CI.

## Consequences

- Every change is reviewed and tested from the start.
- The first commit (the setup itself) is the only one pushed directly to `main`.
