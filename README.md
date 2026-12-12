# 🍕 Dough Demand Forecast

[![CI](https://github.com/valeriotomaselli/dough-demand-forecast/actions/workflows/ci.yml/badge.svg)](https://github.com/valeriotomaselli/dough-demand-forecast/actions/workflows/ci.yml)
[![Live demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://dough-demand-forecast.streamlit.app/)

**How many dough balls should the pizzeria make tonight for tomorrow? A forecast of
tomorrow's pizzas, turned into one number for the chef — and the cost of the choice in euros.**

👉 **Try the live demo: [dough-demand-forecast.streamlit.app](https://dough-demand-forecast.streamlit.app/)**
(Italian and English, synthetic sales, today's real weather forecast for Rome, nothing to install)

![Tomorrow for real: forecast, weather, fridge and the dough to make](docs/images/tonight.png)

---

## The problem

Pizza dough has to rest: it is made at least a day before it is used. Every evening the
pizza chef guesses how many dough balls to make for tomorrow.

- **Too few** and the dough runs out during service: customers are turned away, and the
  margin of every pizza not sold is lost.
- **Too many** and the leftover dough becomes bread/staff food, or goes in the bin.

Most pizzerias decide "by eye": the busiest same weekday of the last few weeks plus a
handful of balls "for emergencies". It works on ordinary days and fails on the days that
are not ordinary — a holiday, a bridge day, a rainy evening, a big match.

## What the tool does

1. **Forecasts tomorrow's pizzas**, dine-in and takeaway separately, from the calendar
   (weekday, month, Italian holidays, bridge days, New Year's Eve, Ferragosto,
   Valentine's Day), the **weather forecast** (rain, very cold evenings) and the events
   only the owner knows (a big evening match, an event that blocks the city).
2. **Turns the forecast into a decision**: tomorrow's target is the forecast plus a
   **safety margin** learned from the model's past errors; the dough to make is the
   target minus the good dough already in the fridge.
3. **Works the way the restaurant works**: dough made **after** the service (the chef
   counts what is left) or **before** it (tonight's pizzas are estimated); leftover dough
   that **becomes bread** or **is thrown away**; and how many **days without dough** the
   owner accepts in a year.
4. **Shows the price of each choice**: one year of a simulated kitchen, the rule against
   the traditional method, in days without dough, missed pizzas, leftover dough and euros.

| One year in euros | How much risk? |
|---|---|
| ![One year in euros: rule vs traditional method](docs/images/year.png) | ![Days without dough vs cost in a year](docs/images/risk.png) |

Accept fewer days without dough and the target goes up; accept more and it goes down:

![The safety margin slider changes the dough to make](docs/images/risk_slider.gif)

It is readable on a phone too, where the settings sit behind » at the top left:

<img src="docs/images/phone.png" alt="The dashboard on a phone" width="300">

## Results on the sample pizzeria

The demo uses a **synthetic** pizzeria in Rome: three years of daily sales (about 19,400
pizzas in the test year, ~53 a day), with real Rome weather and real Italian holidays.
The model never sees the test year (December 2025 – November 2026) while it is trained,
and the safety margin is chosen on the months before it. No real business data is included.

- **Forecast error: 6.8 pizzas a day** on average, against 12.9 for the chef's
  "busiest same weekday" habit and 10.0 for the average of the last 3 same weekdays.
- **Dough made after the service** (leftovers become bread/staff food):

  | Test year | Rule | Traditional method |
  |---|---|---|
  | Days without dough | **3** | 6 |
  | Pizzas missed | **6** | 27 |
  | Leftover dough balls | 1,052 | 779 |
  | Total cost (missed margin + leftover dough) | **91 €** | 137 € |

- **Dough made before the service**: **4 days without dough instead of 10**, 16 pizzas
  missed instead of 101, **197 € instead of 399 €**. Not knowing tonight's pizzas costs
  stock: 2,157 leftover balls instead of 1,282.
- **Leftover dough thrown away** (after the service): 163 € instead of 190 €, with the
  same days without dough.

The euros are small because a dough ball is cheap (≈ 0.14 €) and the sample pizzeria is
small. The real gain is the evenings: **half the sold-out days, and about a fifth of the
pizzas missed**. A missing ball costs about 3.08 € (40% of those customers are lost, the
others order something else, × 7.70 € average margin per pizza, from
[restaurant-food-cost](https://github.com/valeriotomaselli/restaurant-food-cost)); a
leftover ball about 0.07 € as bread/staff food.

## How it works

```mermaid
flowchart LR
    S[Sales history<br/>+ calendar + weather] --> M[Poisson model<br/>dine-in and takeaway]
    W[Open-Meteo forecast<br/>+ owner's answers] --> F
    M --> F[Tomorrow's forecast]
    E[Past forecast errors] --> Q[Safety margin<br/>chosen in a simulated kitchen]
    F --> T[Target = forecast + margin]
    Q --> T
    T --> D[Dough to make =<br/>target − good dough in the fridge]
```

- **The model** is a Poisson regression per channel: each effect is a multiplier the chef
  can read (rain: dine-in ×0.70, takeaway ×1.36; a big evening match: dine-in ×0.70,
  takeaway ×1.50). A gradient-boosting challenger was tested and left out: it was less
  accurate on the test year (8.2 pizzas a day).
- **Honest evaluation**: forecasts are compared with **demand**, not only sales — on a
  sold-out evening, sales hide the customers who were turned away. Every forecast of the
  test year uses only the data known before it (the model is refitted every month).
- **The safety margin is not a textbook formula.** Leftover dough is still good the next
  day, so an extra ball costs much less than the formula thinks: the margin is the one
  that costs least in a **day-by-day simulation of the kitchen** (oldest dough first,
  shelf life of about 70 hours), chosen on the training period.
- **The dashboard fits no model**: it reads the saved forecasts and the saved model
  coefficients (a small CSV, readable in a pull request), so it starts fast and the
  heavy libraries stay off the server.

Each design decision is recorded in [`docs/decisions/`](docs/decisions/) (15 short ADRs).

## Limits

- **Synthetic sales**: the numbers show the method, not a real restaurant. A real
  pizzeria needs its own sales history.
- **Trend**: the model has a growth trend; far beyond the data it keeps extrapolating
  that growth, so "tomorrow for real" needs refitting as new sales arrive.
- **Weather**: the free Open-Meteo API is for **non-commercial use**. A paid version of
  this tool needs Open-Meteo's commercial plan or another provider.
- **Events** (matches, city events) are the owner's answers: the tool does not know
  football fixtures.

## Quality

- **143 automated tests**, many of them from cases worked out by a pizza chef (e.g. 131
  good balls wanted, 29 in the fridge → make 102), run on every change by GitHub Actions.
- The dashboard is tested too, in both languages, with the weather forecast replaced by
  fixed values: the tests never use the network.
- `main` is protected: every change goes through a pull request with green CI.

## Run it locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                    # install Python 3.12 and the dependencies
uv run streamlit run app/streamlit_app.py  # the dashboard, at http://localhost:8501
uv run pytest                              # run the tests
uv run python -m dough_forecast.backtest   # forecasts vs baselines on the test year
uv run python -m dough_forecast.decision   # choose the coverage on the training period
uv run python -m dough_forecast.decision --write-forecasts   # recompute the saved forecasts
uv run python -m dough_forecast.evaluation # one year in euros vs "by eye", modes and timings
uv run python -m dough_forecast.models     # refit the coefficients for "tomorrow for real"
```

Set `DOUGH_FORECAST_OFFLINE=1` to run the dashboard without the weather forecast: the
owner then answers rain and cold by hand.

## Data and credits

- Sales and kitchen data are **synthetic**, generated by `dough_forecast.generate_sample`.
- Weather: historical data and forecasts for Rome by [Open-Meteo.com](https://open-meteo.com/),
  licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Italian public holidays: the [`holidays`](https://pypi.org/project/holidays/) library.

## Tech stack

Python 3.12 (uv) · pandas · DuckDB · statsmodels · scikit-learn · Streamlit · Plotly ·
pytest · ruff · GitHub Actions

## What I learned

I have made dough in pizzerias for over ten years; this is my second data project.

- **Sales are not demand.** On the evenings the dough ran out, sales were lower than
  demand: a model trained and tested on sales alone would learn to run out again.
- **A formula is a starting point, the kitchen decides.** The textbook newsvendor formula
  forgets that dough lasts two days; a simple simulation of the fridge found a cheaper
  margin.
- **Timing changes the numbers.** Making the dough before the service costs about twice
  as much as making it after: worth knowing before choosing a work routine.
- **Some bugs only show in the real app.** Switching language reset the owner's choices:
  every test passed, and it only showed up when the deployed app was used like a
  customer would.

## License

[MIT](LICENSE)
