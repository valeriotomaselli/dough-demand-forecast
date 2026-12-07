# Architecture Decision Records

Short records of the important decisions taken in this project: context, decision,
alternatives considered and consequences. One file per decision, never rewritten:
if a decision changes, a new ADR supersedes the old one.

| ADR | Decision | Status |
|-----|----------|--------|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-generic-prepared-items.md) | Generic "prepared item" model; dough balls are the first example | Accepted |
| [0003](0003-real-weather-from-open-meteo.md) | Real historical weather for Rome from Open-Meteo | Accepted |
| [0004](0004-engineering-baseline.md) | Same engineering baseline as restaurant-food-cost from day one | Accepted |
| [0005](0005-synthetic-data-assumptions.md) | Synthetic data: three years, calibrated volumes, censored sales, "by eye" rule | Accepted |
| [0006](0006-evaluate-against-demand-and-sales.md) | Forecasts evaluated against both true demand and sales | Accepted |
| [0007](0007-forecasters-as-plain-functions-and-backtest.md) | Forecasters are plain functions, tested day by day by a backtest | Accepted |
| [0008](0008-poisson-model-and-gradient-boosting-challenger.md) | Poisson regression as main model, gradient boosting as challenger | Accepted |
| [0009](0009-model-training-choices.md) | Per channel, no sold-out days, forecast weather, monthly refit | Accepted |
| [0010](0010-dough-decision-rule.md) | Dough to make = forecast × quantile of real errors − good dough left; coverage chosen in the simulated kitchen | Accepted (modes: see 0011) |
| [0011](0011-two-modes-coverage-by-simulation.md) | Two modes (staff bread / bin), coverage chosen in the simulated kitchen for both | Accepted |
| [0012](0012-saved-forecasts-for-the-dashboard.md) | Honest forecasts saved in a CSV; the kitchen is simulated on the fly | Accepted |
| [0013](0013-dough-made-before-or-after-the-service.md) | Dough made before or after the service, chosen by the restaurant; coverage chosen for each | Accepted |
| [0014](0014-weather-forecast-from-open-meteo.md) | Tomorrow's weather from Open-Meteo, the owner's answers as fallback | Accepted |
| [0015](0015-saved-coefficients-for-tomorrow.md) | "Tomorrow for real" forecast with saved Poisson coefficients, no statsmodels online | Accepted |
