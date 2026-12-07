"""Demand models (M4, ADR 0008-0009): Poisson regression and gradient boosting.

Both predict each channel (dine-in, takeaway) separately; the forecast is the sum.
They are wrapped as forecasters (ADR 0007), refitted on the first day of each month
with everything known until then, sold-out days excluded.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor

from dough_forecast import data
from dough_forecast.features import CALENDAR_FEATURES, calendar_features, same_weekday_lags

CHANNELS = ("dine_in", "takeaway")

# Weekday and month as categories; every other feature multiplies the demand
# Last day of the training years: effects are learned before the test year
TRAIN_END = data.TEST_START - pd.Timedelta(days=1)

POISSON_FORMULA = "sales ~ C(weekday) + C(month) + " + " + ".join(
    f for f in CALENDAR_FEATURES if f not in ("weekday", "month")
)


def training_frame(
    features: pd.DataFrame, sales: pd.Series, sold_out: pd.Series, until: pd.Timestamp
) -> pd.DataFrame:
    """Rows up to `until`, without sold-out days (there sales are not the demand)."""
    frame = features.loc[features.index <= until].copy()
    frame["sales"] = sales.reindex(frame.index)
    known_sold_out = sold_out.reindex(frame.index).fillna(False).astype(bool)
    return frame[~known_sold_out].dropna(subset=["sales"])


def fit_poisson(frame: pd.DataFrame):
    return smf.glm(POISSON_FORMULA, data=frame, family=sm.families.Poisson()).fit()


def fit_boosting(frame: pd.DataFrame) -> HistGradientBoostingRegressor:
    model = HistGradientBoostingRegressor(
        loss="poisson", learning_rate=0.05, max_iter=300, min_samples_leaf=20, random_state=0
    )
    columns = [c for c in frame.columns if c != "sales"]
    return model.fit(frame[columns], frame["sales"])


def effects(
    calendar: pd.DataFrame | None = None,
    channel_sales: pd.DataFrame | None = None,
    sold_out: pd.Series | None = None,
    until: pd.Timestamp = TRAIN_END,
) -> pd.DataFrame:
    """Multiplicative effect of each driver, per channel, learned by the Poisson model
    on the training years with the REAL weather (explaining, not forecasting).
    0.70 means "-30%"."""
    calendar = data.load_calendar() if calendar is None else calendar
    channel_sales = data.daily_sales_by_channel() if channel_sales is None else channel_sales
    sold_out = data.sold_out_days() if sold_out is None else sold_out
    features = calendar_features(calendar, weather="actual")
    table = {}
    for channel in CHANNELS:
        model = fit_poisson(training_frame(features, channel_sales[channel], sold_out, until))
        table[channel] = np.exp(model.params)
    return pd.DataFrame(table)


class MonthlyRefitForecaster:
    """A forecaster (ADR 0007) that refits its model on the first day of each month.

    It reads the per-channel sales and the sold-out days itself, but only up to the
    last day contained in the sales history it is given: it cannot see further.
    """

    def __init__(self, kind: str, calendar: pd.DataFrame | None = None):
        if kind not in ("poisson", "boosting"):
            raise ValueError(f"unknown model {kind!r}")
        self.kind = kind
        calendar = data.load_calendar() if calendar is None else calendar
        self.features = calendar_features(calendar, weather="forecast")
        self.channel_sales = data.daily_sales_by_channel()
        self.sold_out = data.sold_out_days()
        self.models: dict = {}
        self.fitted_month: tuple | None = None
        # every forecast made, per channel and day (the dashboard shows the takeaway part)
        self.channel_forecasts: dict[str, dict[pd.Timestamp, float]] = {c: {} for c in CHANNELS}

    def _features_with_lags(self, channel: str, known_until: pd.Timestamp) -> pd.DataFrame:
        features = self.features
        if self.kind == "boosting":
            past = self.channel_sales[channel][self.channel_sales.index <= known_until]
            features = features.join(same_weekday_lags(past, features.index))
        return features

    def _fit(self, known_until: pd.Timestamp) -> None:
        sold_out = self.sold_out[self.sold_out.index <= known_until]
        for channel in CHANNELS:
            sales = self.channel_sales[channel][self.channel_sales.index <= known_until]
            features = self._features_with_lags(channel, known_until)
            frame = training_frame(features, sales, sold_out, known_until)
            fit = fit_poisson if self.kind == "poisson" else fit_boosting
            self.models[channel] = fit(frame)

    def __call__(self, sales_history: pd.Series, calendar, day: pd.Timestamp) -> float:
        known_until = sales_history.index.max()
        month = (day.year, day.month)
        if month != self.fitted_month:
            self._fit(known_until)
            self.fitted_month = month
        total = 0.0
        for channel in CHANNELS:
            row = self._features_with_lags(channel, known_until).loc[[day]]
            forecast = float(np.asarray(self.models[channel].predict(row))[0])
            self.channel_forecasts[channel][day] = forecast
            total += forecast
        return total


def poisson_forecaster(calendar: pd.DataFrame | None = None) -> MonthlyRefitForecaster:
    return MonthlyRefitForecaster("poisson", calendar)


def boosting_forecaster(calendar: pd.DataFrame | None = None) -> MonthlyRefitForecaster:
    return MonthlyRefitForecaster("boosting", calendar)


# --- The model behind "tomorrow for real" (M7, ADR 0015) ----------------------------------

COEFFICIENTS_CSV = data.SAMPLE_DIR / "poisson_coefficients.csv"


def final_models(until: pd.Timestamp = data.TEST_END) -> dict:
    """The Poisson model of each channel fitted on every day until `until` (sold-out
    days excluded), with the features known the evening before, like the forecasts."""
    features = calendar_features(data.load_calendar(), weather="forecast")
    channel_sales = data.daily_sales_by_channel()
    sold_out = data.sold_out_days()
    return {
        channel: fit_poisson(training_frame(features, channel_sales[channel], sold_out, until))
        for channel in CHANNELS
    }


def coefficient_table(fitted: dict) -> pd.DataFrame:
    """One row per model term, one column per channel (log scale, as fitted)."""
    return pd.DataFrame({channel: model.params for channel, model in fitted.items()}).rename_axis(
        "term"
    )


def write_coefficients(path=COEFFICIENTS_CSV) -> pd.DataFrame:
    """Save the coefficients: the dashboard forecasts any real day with them, without
    statsmodels (ADR 0015)."""
    table = coefficient_table(final_models())
    table.to_csv(path, float_format="%.12g", lineterminator="\n")
    return table


def main() -> None:
    table = write_coefficients()
    print(f"wrote {len(table)} terms to {COEFFICIENTS_CSV}")


if __name__ == "__main__":
    main()
