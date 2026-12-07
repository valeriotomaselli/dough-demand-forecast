# 0007 — Forecasters are plain functions, tested day by day by a backtest

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

Each evening the chef decides the dough for the next day. A forecast is only fair if it
uses what was known that evening: sales up to that day and the calendar (holidays,
bridge days, matches and events are known in advance). Using later data (data leakage)
makes a method look better than it is.

## Decision

- A forecaster is a plain function `forecast(sales_history, calendar, day) -> pizzas`.
- `backtest.run()` calls it once per day, passing **only the sales before that day**,
  so a forecaster cannot see the future even by mistake; a test checks it.
- Weather: the owner does not use the forecast for tomorrow; models that use weather
  (M4) will get a forecast with an error, not the real weather.
- The kitchen simulator of M2 will take a pluggable decision rule in M5, so every method
  can be compared in euros with the same simulation.

## Alternatives considered

- **A forecasting library** (sktime, darts): many models and metrics ready, but heavy
  dependencies and less control over what each method sees.
- **scikit-learn style classes** (`fit` / `predict`): the standard for M4, but more
  structure than three baselines need. Models in M4 can be wrapped as functions.

## Consequences

- Simple, readable code with no new dependencies.
- The backtest loop is ours to maintain and test.
