# 0002 — Generic "prepared item" model; dough balls are the first example

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

The project starts from a pizzeria problem (how many dough balls to make), but the same
problem exists for anything prepared in advance with a limited life: bread, fresh pasta,
sauces, desserts. The owner wants to generalize this project and restaurant-food-cost to
restaurants later.

## Decision

- The code talks about a **prepared item** with a `lead_time_hours` (how long before it
  can be used) and a `shelf_life_hours` (how long it can be used), consumed first-in,
  first-out, with a salvage use at the end of its life.
- Sample data, README and dashboard talk about a pizzeria and dough balls.

## Alternatives considered

- **Everything specific to dough balls**: simpler names, but generalizing later would
  mean rewriting most of the code.

## Consequences

- Generalizing to other prepared items is mostly new data, not new code.
- Some names in the code are more abstract than the domain words used in the UI.
