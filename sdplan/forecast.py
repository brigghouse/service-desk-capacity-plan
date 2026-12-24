"""Weekly-shape forecasts for hourly demand, scored on weeks the model has not seen."""
import numpy as np
import pandas as pd

WEEK = 168


def load_hourly(path):
    s = pd.read_csv(path, parse_dates=["hour"]).set_index("hour")["incidents"]
    full = pd.date_range(s.index.min().normalize(), s.index.max().normalize() + pd.Timedelta(hours=23), freq="h")
    return s.reindex(full, fill_value=0)


def _weeks(hist):
    assert len(hist) % WEEK == 0, "history must be whole weeks"
    return np.asarray(hist, float).reshape(-1, WEEK)


def last_week(hist):
    return _weeks(hist)[-1]


def mean_all(hist):
    return _weeks(hist).mean(axis=0)


def median_4(hist):
    """Average hourly shape, scaled to the median weekly total of the last four weeks.
    The median stops one holiday week from dragging the forecast down."""
    w = _weeks(hist)
    shape = w.sum(axis=0) / w.sum()
    return shape * np.median(w[-4:].sum(axis=1))


MODELS = {"same as last week": last_week, "mean of all weeks": mean_all, "shape x median of last 4 weeks": median_4}


def wape(actual, forecast):
    return float(np.abs(np.asarray(actual) - np.asarray(forecast)).sum() / np.sum(actual))


def backtest(hourly, first=6):
    """Rolling origin: forecast week k from weeks 0..k-1 only, daily and hourly error."""
    w = _weeks(hourly)
    rows = []
    for k in range(first, len(w)):
        hist = w[:k].ravel()
        for name, f in MODELS.items():
            p = f(hist)
            rows.append({"week": k + 1, "model": name, "actual": w[k].sum(), "forecast": round(p.sum()),
                         "wape_daily": wape(w[k].reshape(7, 24).sum(1), p.reshape(7, 24).sum(1)),
                         "wape_hourly": wape(w[k], p)})
    return pd.DataFrame(rows)
