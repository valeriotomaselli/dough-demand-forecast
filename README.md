# Dough Demand Forecast

[![CI](https://github.com/valeriotomaselli/dough-demand-forecast/actions/workflows/ci.yml/badge.svg)](https://github.com/valeriotomaselli/dough-demand-forecast/actions/workflows/ci.yml)

> 🚧 **Work in progress**

**The problem.** Pizza dough must be made at least a day in advance. Every day the pizza
chef guesses how many dough balls to make: too many and they end up as staff bread, too
few and the dough runs out during service and some customers leave.

**The solution (in progress).** Forecast daily demand (dine-in and takeaway) from the
calendar, the weather, football matches, bridge days and city events, then turn the
forecast into a decision — how many dough balls to make today — and measure the result
in euros against the current "by eye" method.

The model is generic: it works for any item prepared in advance with a limited life
(bread, fresh pasta, sauces); dough balls are the first example.

## Tech stack

Python 3.12 (uv) · pandas · DuckDB · Streamlit · pytest · ruff

## Run locally

```bash
uv sync          # install Python 3.12 and the dependencies
uv run pytest    # run the tests
```

## License

[MIT](LICENSE)
