# 0011 — Two modes by what happens to leftover dough, coverage chosen in the simulated kitchen for both

- **Status:** Accepted (supersedes the "low bread" / formula mode of ADR 0010)
- **Date:** 2026-12-07

## Context

ADR 0010 left the one-day newsvendor formula for restaurants that throw leftover dough
away: with the full cost of a dough ball (0.137 €) it gives a coverage of 95.7%. In the
simulated kitchen that is worse than "by eye" on the test year: 16 days without dough
instead of 6, 230 € instead of 190 €. Same reason as in M5: dough left tomorrow is used
the day after, so an extra ball costs far less than the formula thinks.

## Decision

- **Two modes, chosen by what the restaurant does with leftover dough:**
  - **"bread"**: it becomes staff bread or focaccia, half its cost is lost (0.07 €);
  - **"bin"**: it is thrown away, its full cost is lost (0.137 €) plus an optional cost
    for work and disposal (default 0).
- **The same rule for both:** the coverage is the cheapest one in the simulated kitchen
  on the training period (Jan-Nov 2025), each mode with its own leftover cost. Today it is
  **99.5% in both**:

  | Coverage | 95.7% (formula) | 97.8% | 99% | **99.5%** | 100% |
  |---|---|---|---|---|---|
  | "bin" mode, training period (€) | — | 209 | 145 | **123** | 205 |

- The **coverage curve** on the test year (90% … 100%) is computed for the M7 slider
  "days without dough accepted in a year". It is for display only: the rule's coverage
  is never chosen on the test year.

## Alternatives considered

- **Formula for the "bin" mode:** simple, but worse than "by eye" on the data.
- **One mode only, "bin" as another way of counting:** simplest, but the coverage would
  not adapt if a restaurant had very different costs.

## Consequences

- On the test year the rule beats "by eye" in both modes: 90 € vs 136 € ("bread"),
  163 € vs 190 € ("bin"), 3 days without dough instead of 6.
- With these costs the mode mostly changes **how the euros are counted**; with a much
  higher disposal cost the chosen coverage would go down.
- "Zero days without dough" (coverage 100%) is possible on the test year, at 149 € in
  "bread" mode and 299 € in "bin" mode: the slider shows that price.
