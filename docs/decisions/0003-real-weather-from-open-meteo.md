# 0003 — Real historical weather for Rome from Open-Meteo

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

Rain is the most important demand driver according to the owner (fewer dine-in guests,
more takeaway). The sales are synthetic, but the weather can be real and public.

## Decision

- Daily historical weather for Rome (precipitation, temperature) comes from the free
  Open-Meteo historical API (no key needed), downloaded **once** by a script and saved
  as a CSV in `data/sample/`, with the source credited in the README.
- Italian public holidays come from the `holidays` library; bridge days are derived from
  them. Football matches and city events are **synthetic**.
- Generating the sample data again does not need the network: it reads the saved CSV.

## Alternatives considered

- **Synthetic weather** from monthly probabilities: fully offline, but less realistic
  (no real rainy weeks).

## Consequences

- More credible data: real rainy periods drive the synthetic demand.
- One external download, done once and committed, so tests and CI stay offline.
- The data licence must be respected (attribution in the README).
