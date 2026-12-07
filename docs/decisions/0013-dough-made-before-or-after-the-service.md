# 0013 — Dough made before or after the service, chosen by the restaurant

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

Until M6 the simulated kitchen made tomorrow's dough **after** the service: the chef
counts the good dough really left and makes the rest. Many pizzerias make it **before**
the service (in the afternoon), when tonight's pizzas are not known yet. The owner asked
the dashboard to let each restaurant choose, and the numbers must stay honest for both.

## Decision

- A **timing** option, "after" (default) or "before" the service, in the simulation,
  the rule and the dashboard.
- **After:** unchanged. The fridge for tomorrow is counted.
- **Before:** the fridge for tomorrow is **estimated**: the dough now, minus tonight's
  pizzas, oldest dough first.
  - The rule counts tonight as a **busy night**: tonight's forecast × the same quantile
    of past errors as tomorrow's target, with the errors known before today.
  - The traditional method counts tonight with its own habit: the most sold on the same
    weekday in the last 3 weeks.
- Both methods make the dough at the same moment, so the comparison stays fair.
- The **coverage is chosen in the simulated kitchen** for each mode and timing, on the
  training period (ADR 0011). The dashboard repeats the choice for the costs on screen
  (work and disposal included), so the slider always starts at the rule's choice.

| Training period (Jan-Nov 2025), dough made before the service, "bread" mode | 90% | 95% | **97.8%** | 99% | 99.5% | 100% |
|---|---|---|---|---|---|---|
| Counting tonight's plain forecast (€) | 1159 | 757 | 581 | 346 | 280 | 232 |
| Counting tonight as busy as the quantile (€) | 435 | 165 | **112** | 147 | 162 | 285 |

## Alternatives considered

- **Tonight's plain forecast:** the natural first idea, but it leaves tomorrow short
  whenever tonight is busier than expected. Even at 100% coverage the kitchen runs out
  9 days in the training period.
- **Two separate quantiles (tonight and tomorrow):** one more number to choose, harder
  to explain to a chef, and no cheaper in the tries made (90% tonight and 99.5%
  tomorrow: 125 € on the training period).
- **"Before" only on screen, the year in euros always "after":** less work, but the
  euros shown would not be those of a restaurant that makes the dough before the service.

## Consequences

- Dough made after the service: every number is unchanged (90 € vs 136 € in "bread"
  mode, 3 days without dough instead of 6).
- Dough made before the service, test year: the rule runs out **4 days instead of 10**
  and costs **197 € instead of 399 €** ("bread"), 345 € instead of 487 € ("bin"). It
  makes more leftover dough (2,157 balls instead of 1,282): not knowing tonight costs
  stock.
- Making the dough after the service is cheaper for both methods; the dashboard shows by
  how much.
- Small look-ahead, accepted: the saved forecasts refit the model on the first day of
  each month with the sales until the day before. Deciding before the service on the
  last day of a month, that day's sales are not known yet: one day in about two years
  of training data.
