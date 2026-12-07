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
- **Only evening matches count** (kick-off from 20:00; owner: an 18:00 match moves
  almost nothing). Weekend kick-offs 15:00 / 18:00 / 20:45, midweek 21:00.
- **Very cold evenings** (minimum ≤ 2 °C, about 10 days a year in Rome; the threshold is
  our choice): −20% on working days, −10% at weekends, both channels.
- **The kitchen is simulated day by day**: dough made the evening before, usable at 24 h
  and 48 h (shelf life 70 h), oldest first, then salvaged as staff bread. When dough runs
  out, sales are cut: the data contains **censored demand**, as real data would.
- **The "by eye" rule** (owner): the good dough the chef wants for the next service is
  the **best result of the same weekday in the last 3 weeks, plus about 20 dough balls
  "for emergencies"** (e.g. last three Mondays 28, 35, 31 → 55), net of the good dough
  left over.

## Alternatives considered

- **Reuse the sales of restaurant-food-cost**: same numbers, but one year only, no
  channels, no drivers and no stockouts.
- **"By eye" per weekday** (average of the same weekday): it spirals down on censored
  data, because the chef could never make more than he had already sold.
- **No buffer, +15% after a sold-out day** (first draft, an assumption): replaced by the
  owner's real rule, the fixed buffer of about 20 dough balls.
- **Busiest day of each week (usually Saturday) + 20 for every day** (literal reading of
  "average of the peaks"): Saturday-level stock on a Monday, ~4,300 dough balls a year to
  staff bread. Not what the owner does.
- **Average (not best) of the same weekday + 20**: ~26 sold-out days a year.

## Consequences

- With the "by eye" rule the dough runs out on about **9 days a year** (mostly Friday to
  Sunday) and about **720 dough balls a year** become staff bread: roughly **100 € of
  dough + 230 € of lost margin** a year to beat in M6. The
  owner's rule is already good; the model must beat it on both sides.
- The true demand is saved in `daily_demand.csv` for evaluation only: models must learn
  from `daily_sales.csv` and the calendar.
