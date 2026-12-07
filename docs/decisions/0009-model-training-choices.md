# 0009 — Training choices: per channel, no sold-out days, forecast weather, monthly refit

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

The data has censored demand (ADR 0005), two channels moved in opposite directions by
rain and matches, and real weather that the chef would only know as a forecast.

## Decision

- **One model per channel** (dine-in, takeaway); the forecast is their sum.
- **Sold-out days are left out of training**: there sales are not the demand. A real
  pizzeria knows those days ("we ran out of dough at 21:30").
- **Weather forecast, not real weather**, when forecasting: rain and very cold evenings are
  given as a day-ahead forecast that is right about 85% of the time (reproducible noise).
  To **explain** the past (the effects table), the real weather is used: explaining is
  not forecasting, and a noisy input would shrink the measured effects towards zero.
- **Monthly refit**: in the backtest each model learns from everything known before the
  first day of the month, then forecasts that month day by day.

## Alternatives considered

- **One model on the total**: simpler, but rain's −30% dine-in and +25% takeaway would
  partly cancel out and be hard to learn.
- **Keep sold-out days**: more data, but the model would learn to forecast low exactly
  on the best days.
- **Real weather when forecasting**: looks better in the backtest, but it is look-ahead.

## Consequences

- The backtest is a fair picture of what the chef would get.
- Takeaway has small numbers (5-10% of pizzas): its effects are measured less precisely.
