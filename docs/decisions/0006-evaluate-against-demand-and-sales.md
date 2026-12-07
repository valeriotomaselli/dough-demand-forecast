# 0006 — Forecasts are evaluated against both true demand and sales

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

On sold-out days sales are lower than demand (censored demand, ADR 0005). A real
pizzeria only knows its sales; our synthetic data also contains the true demand.

## Decision

Every forecast is scored twice: against the **true demand** (the honest score, possible
only with synthetic data) and against the **sales** (what a real pizzeria could compute).
Metrics: mean absolute error (pizzas), bias (+ over, − under) and share of "short" days
(forecast below the actual value), overall and by weekday.

## Alternatives considered

- **Sales only**: realistic, but on sold-out days it rewards forecasts that are too low.

## Consequences

- The README can show how much censored data distorts an evaluation.
- Two numbers to explain instead of one.
- The mean absolute error alone is not the goal: being short costs about 20 times more
  than being over, so bias, short days and later the cost in euros (M5-M6) matter more.
