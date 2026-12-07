# 0010 — Dough decision: forecast × quantile of real errors, coverage chosen in the simulated kitchen

- **Status:** Accepted; the modes are superseded by [ADR 0011](0011-two-modes-coverage-by-simulation.md)
- **Date:** 2026-12-07

## Context

The Poisson model (ADR 0008) forecasts the **average** demand: it is short about half
the days, however precise. Each evening the chef needs a number of dough balls. Being
short costs ~3.08 € per missing pizza (40% of the customers leave, 7.70 € margin); an
extra dough ball costs almost nothing: at 48 h it is as good as at 24 h, and only the
balls that would reach 72 h become staff bread, worth half their cost (~0.07 €).

## Decision

- **Rule (same shape as the "by eye" one):** dough to make tonight =
  max(target − good dough left for tomorrow, 0), with
  target = Poisson forecast × the **99.5% quantile** of the model's real past errors.
- **Uncertainty from real errors:** ratio sales / forecast on the last 365 days known the
  evening before, from walk-forward forecasts (ADR 0007), sold-out days left out
  (there sales are not the demand, ADR 0009). It includes the weather-forecast errors and
  assumes no shape of the distribution.
- **Coverage chosen in the simulated kitchen** (M2 FIFO simulation with the rule plugged
  in) on the **training period** Jan-Nov 2025, as the cheapest of 90% … 100%:

  | Coverage | 90% | 95% | 97.8% | 99% | **99.5%** | 99.8% | 100% |
  |---|---|---|---|---|---|---|---|
  | Total cost (€) | 685 | 356 | 206 | 132 | **103** | 119 | 135 |

## Alternatives considered

- **Pure Poisson quantile:** one line, but it ignores model and weather-forecast errors,
  so the real coverage would be lower than promised.
- **Negative binomial:** a wider Poisson with one more parameter; the same spread for
  every day and one more assumption.
- **One-day newsvendor formula** 3.08 / (3.08 + 0.07) ≈ 97.8%: it counts every extra
  ball as lost, while dough left tomorrow is used the day after. In the simulated kitchen
  it costs twice as much as 99.5%. On the test year it would still beat "by eye"
  (6 sold-out days, 360 salvaged balls, 117 € vs 136 €).
- **A coverage set by the owner** ("at most N days without dough"): kept for the M6
  dashboard as a slider.

## Results on the test year (Dec 2025 - Nov 2026, same true demand)

| | "By eye" | Rule (99.5%) |
|---|---|---|
| Days without dough | 6 | **3** |
| Pizzas missing | 27 | 6 |
| Dough balls to staff bread | 779 | 1,052 |
| Lost margin + half cost of salvaged dough | 136 € | **90 €** |

## Consequences

- Fewer days without dough and lower cost, but **more staff bread** than "by eye":
  with salvage this cheap, the euros say it is worth it. The owner accepted this.
- **The mode depends on what the restaurant does with leftover dough:**

  | Leftover dough… | Mode | Cost of an extra ball | Coverage |
  |---|---|---|---|
  | becomes staff bread or focaccia | **B**, chosen in the simulated kitchen | 0.07 € (half cost) | 99.5% |
  | is thrown away | **A**, newsvendor formula | 0.137 € (full cost) | ≈ 95.7% |

  The full-cost mode is implemented in M6, together with the selector in the dashboard.
- **Unstable quantile:** with ~330 known errors a year, the 99.5% quantile is about the
  second-worst day of the year; one or two odd days set a whole year's target (291
  salvaged balls on the training period, 1,052 on the test year).
- **Not fully blind:** the test-year result of 99.5% was looked at before choosing it
  (together with 97.8%); the choice itself rests on the training period only.
- **Known limit:** in the simulation the model keeps learning from the sales recorded with
  the "by eye" rule. With the new rule fewer days would run out, so the recorded sales
  would be slightly different. The effect is small (a handful of sold-out days a year).
