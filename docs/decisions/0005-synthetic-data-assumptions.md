# 0005 — Synthetic data: three years, calibrated volumes, censored sales and the "by eye" rule

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

M2 needs data rich enough to train and evaluate a forecast and to compare decisions in
euros, but no real business data can go in a public repository. Some of the owner's rules
are qualitative and must be turned into numbers.

## Decision

- **Three years** (Dec 2023 - Nov 2026): two to learn, one to evaluate; yearly seasonality
  needs at least two years. The business grows **3% a year**.
- **Same pizzeria as restaurant-food-cost**: same weekday and month pattern, and demand
  calibrated so that the expected pizzas of the last year are **19,385**.
- **Two channels**: takeaway is 7.5% of a normal day (owner: 5-10%). Rain (≥ 2 mm in the
  day) and big matches: dine-in ×0.70, takeaway ×1.25. Bridge days and blocking city
  events: ×0.75 on both. New Year's Eve and Ferragosto ×0.5, Valentine's Day ×1.3.
- **About 25 big matches a year** (Sep-May, 70% at weekends) and **2-3 blocking city
  events a year**, both synthetic; real weather (ADR 0003) and real Italian holidays.
- **The kitchen is simulated day by day**: dough made the evening before, usable at 24 h
  and 48 h (shelf life 70 h), oldest first, then salvaged as staff bread. When dough runs
  out, sales are cut: the data contains **censored demand**, as real data would.
- **The "by eye" rule**: the stock of good dough the chef wants for the next service is
  the **average of the busiest day of each of the last 3 weeks**. On a sold-out day the
  chef remembers the day as **15% busier** than what was sold (assumption to confirm).

## Alternatives considered

- **Reuse the sales of restaurant-food-cost**: same numbers, but one year only, no
  channels, no drivers and no stockouts.
- **"By eye" per weekday** (average of the same weekday): it spirals down on censored
  data, because the chef could never make more than he had already sold.

## Consequences

- With the "by eye" rule the dough runs out on about **34 days a year** (mostly
  Saturdays) and about **2,500 dough balls a year** become staff bread: roughly
  **340 € of dough + 1,270 € of lost margin** a year to beat in M6.
- The true demand is saved in `daily_demand.csv` for evaluation only: models must learn
  from `daily_sales.csv` and the calendar.
