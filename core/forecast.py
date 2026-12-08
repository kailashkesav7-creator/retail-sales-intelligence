"""Time-series forecasting: baseline, Holt-Winters and gradient boosting, with a holdout comparison."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor


def build_series(df, closed_days=()):
    """Daily series from rows with `date` and `sales`. Closed days (e.g. 1 Jan, 25 Dec) are interpolated."""
    s = df.groupby("date")["sales"].sum().asfreq("D")
    s[s.index.isin(closed_days)] = np.nan
    s = s.loc[s.gt(0).idxmax():]            # drop zero-sales days before the store/product started
    return s.interpolate().astype(float)


def holiday_set(h):
    if h is None or h.empty:
        return set()
    ok = h[(h["locale"] == "National") & h["type"].isin(["Holiday", "Transfer", "Additional", "Bridge"])
           & ~h["transferred"].astype(str).isin(["True", "1"])]
    return set(ok["date"].dt.normalize())


def metrics(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    nz = y > 0
    return {"MAE": np.mean(np.abs(y - p)), "RMSE": np.sqrt(np.mean((y - p) ** 2)),
            "MAPE %": np.mean(np.abs((y[nz] - p[nz]) / y[nz])) * 100}


def seasonal_naive(train, h, hol):
    week = train.iloc[-28:].values.reshape(4, 7).mean(axis=0)   # average of last 4 same weekdays
    return np.tile(week, h // 7 + 1)[:h]


def holt_winters(train, h, hol):
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    fit = ExponentialSmoothing(train.iloc[-730:], trend="add", damped_trend=True, seasonal="add",
                               seasonal_periods=7, initialization_method="estimated").fit()
    return fit.forecast(h).values


def _cal(d, hol):
    return [d.dayofweek, d.day, d.month, d.dayofyear, int(d.normalize() in hol), int(d.day == 15 or d.is_month_end)]


def gradient_boosting(train, h, hol):
    v, idx = train.values, train.index
    X = [[v[i - 1], v[i - 7], v[i - 14], v[i - 28], v[i - 7:i].mean(), v[i - 28:i].mean()] + _cal(idx[i], hol)
         for i in range(28, len(v))]
    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=6, random_state=0)
    model.fit(X, v[28:])
    hist, out = list(v), []
    for d in pd.date_range(idx[-1] + pd.Timedelta(days=1), periods=h):   # recursive multi-step
        x = [hist[-1], hist[-7], hist[-14], hist[-28], np.mean(hist[-7:]), np.mean(hist[-28:])] + _cal(d, hol)
        p = float(model.predict([x])[0])
        out.append(p)
        hist.append(p)
    return np.array(out)


MODELS = {"Seasonal Naive": seasonal_naive, "Holt-Winters": holt_winters, "Gradient Boosting": gradient_boosting}


def run_forecast(series, holidays, horizon, test_days=28):
    hol = holiday_set(holidays)
    train, test = series.iloc[:-test_days], series.iloc[-test_days:]
    preds, errors = {}, []
    for name, fn in MODELS.items():
        try:
            preds[name] = pd.Series(np.clip(fn(train, test_days, hol), 0, None), index=test.index)
        except Exception as ex:  # one failing model must not break the page
            errors.append(f"{name}: {ex}")
    table = pd.DataFrame([{"Model": n, **metrics(test, p)} for n, p in preds.items()])
    table = table.sort_values("RMSE").reset_index(drop=True)
    best = table["Model"].iloc[0]
    vals = np.clip(MODELS[best](series, horizon, hol), 0, None)
    idx = pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=horizon)
    sd = float((test - preds[best]).std())
    fc = pd.DataFrame({"forecast": vals, "lower": np.clip(vals - 1.96 * sd, 0, None), "upper": vals + 1.96 * sd}, index=idx)
    return {"table": table, "preds": pd.DataFrame(preds), "test": test, "best": best, "forecast": fc, "errors": errors}
