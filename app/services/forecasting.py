"""Transparent demand forecast: same-weekday moving average (no machine learning)."""
import pandas as pd


def daily_series(s):
    return s.set_index("date").quantity.resample("D").sum()


def moving_average_forecast(daily, horizon=7, window=4):
    """Forecast = mean of the last `window` same-weekday values."""
    out = {}
    for i in range(1, horizon + 1):
        d = daily.index[-1] + pd.Timedelta(days=i)
        hist = daily[daily.index.dayofweek == d.dayofweek].tail(window)
        out[d] = float(hist.mean()) if len(hist) else 0.0
    return out


def backtest_error(daily, days=14, window=4):
    """Mean absolute % error over the last `days` days, using only data before each day."""
    errs = []
    for d in daily.index[-days:]:
        hist = daily[(daily.index < d) & (daily.index.dayofweek == d.dayofweek)].tail(window)
        if len(hist) and daily[d] > 0:
            errs.append(abs(daily[d] - hist.mean()) / daily[d])
    return round(100 * sum(errs) / len(errs), 1) if errs else None
