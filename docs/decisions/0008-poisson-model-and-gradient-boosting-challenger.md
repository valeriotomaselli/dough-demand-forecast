# 0008 — A Poisson regression as main model, gradient boosting as challenger

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

M4 needs a model that uses what the "by eye" rule ignores: calendar, season, growth and
the weather forecast. It must be explainable to a restaurant owner and must give a
probability for each value (M5 decides how many dough balls with the newsvendor logic).

## Decision

- **Main model: Poisson regression** (`statsmodels` GLM, log link): demand = base ×
  weekday × month × growth × rain × evening match × … Each effect is a readable number
  ("rain: −30% dine-in"), and the Poisson distribution gives the probability of each value.
- **Challenger: gradient boosting** (`scikit-learn` `HistGradientBoostingRegressor`,
  Poisson loss) with the same calendar features plus recent sales: it can find
  combinations on its own and tells us whether more complexity pays off.
- Both are compared with the baselines in the same backtest (ADR 0007).

## Alternatives considered

- **SARIMAX** (classic time series): the historical standard, but more fragile with
  special days and censored data, slower, less suited to this problem.
- **Only one model**: simpler, but no evidence that the chosen one is good enough.

## Consequences

- Two new dependencies (statsmodels, scikit-learn) and their sub-dependencies.
- The Poisson model can be shown to the owner; gradient boosting is a black box used as
  a yardstick.
