# 0012 — Honest forecasts saved in a CSV; the kitchen is simulated on the fly

- **Status:** Accepted
- **Date:** 2026-12-07

## Context

The dashboard (M7) needs the forecasts for two years and a kitchen simulation for any
coverage chosen with a slider. The honest walk-forward forecasts take ~20 s (a model
refit each month); one kitchen simulation takes ~0.05 s. Streamlit Community Cloud puts
the app to sleep when nobody uses it, so every wake-up starts from scratch.

## Decision

- `uv run python -m dough_forecast.decision --write-forecasts` saves the honest forecasts
  (Dec 2024 - Nov 2026, ~730 rows) to `data/sample/forecasts.csv`.
- The dashboard and the evaluation read that file; the kitchen is simulated on the fly.
- A test recomputes the forecasts and checks that the file matches them.

## Alternatives considered

- **Everything on the fly with Streamlit's cache:** no extra file, but after each
  wake-up the first visitor waits 20-40 s more on a blank page.
- **All results saved for a fixed list of coverages:** fastest, but the slider would
  jump between a few values and there would be many more files.

## Consequences

- The demo answers at once; models are not fitted online.
- The file must be regenerated when the data or the model change: the test fails if not.
