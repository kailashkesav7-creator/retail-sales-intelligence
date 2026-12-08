import plotly.graph_objects as go
import streamlit as st

from core.forecast import build_series, run_forecast
from views.common import fmt, header, natkey, show


@st.cache_data(show_spinner=False)
def cached_forecast(series, holidays, horizon):
    return run_forecast(series, holidays, horizon)


def render(D, caps, s, e):
    header("Sales Forecasting", "Compare models on a 28-day holdout, then forecast with the best one")
    ds, dc = D["daily_store"], D["daily_category"]
    tot = ds.groupby("date").sales.sum()
    closed = set(tot[tot == 0].index)
    scopes = ["All sales"] + (["A single store"] if caps["store"] else []) + (["A product category"] if caps["cat"] else [])
    c = st.columns(3)
    scope = c[0].selectbox("Forecast scope", scopes)
    horizon = c[2].slider("Horizon (days)", 7, 60, 30)
    if scope == "A single store":
        k = c[1].selectbox("Store", sorted(ds.store.unique(), key=natkey), format_func=lambda x: f"Store {x}")
        series, label = build_series(ds[ds.store == k], closed), f"Store {k}"
    elif scope == "A product category":
        k = c[1].selectbox("Category", sorted(dc.category.unique()))
        series, label = build_series(dc[dc.category == k], closed), str(k).title()
    else:
        series, label = build_series(ds, closed), "All sales"
    if len(series) < 120:
        st.warning("Need at least 120 days of history for this selection."); return
    try:
        with st.spinner("Training models..."):
            R = cached_forecast(series, D.get("holidays"), horizon)
    except ValueError as ex:
        st.error(f"Forecast failed: {ex}"); return
    if R["errors"]: st.warning("Some models were skipped: " + "; ".join(R["errors"]))
    best, fc = R["best"], R["forecast"]
    k = st.columns(3)
    k[0].metric("Best model", best); k[1].metric(f"Forecast total, next {horizon} days", fmt(fc.forecast.sum()))
    k[2].metric("Best-model holdout MAPE", f"{R['table'].iloc[0]['MAPE %']:.1f}%")
    st.subheader("Model comparison (last 28 days held out)")
    st.dataframe(R["table"].round(2), width="stretch", hide_index=True)
    fig = go.Figure(go.Scatter(x=R["test"].index, y=R["test"], name="Actual", line=dict(color="#1b2430", width=3)))
    for col in R["preds"]: fig.add_scatter(x=R["preds"].index, y=R["preds"][col], name=col, line=dict(dash="dot"))
    fig.update_layout(title=f"Holdout: actual vs predicted ({label})", legend=dict(orientation="h", y=-0.2)); show(fig, 400)
    st.subheader(f"{horizon}-day forecast: {label}")
    hist = series.iloc[-120:]
    fig = go.Figure(); fig.add_scatter(x=hist.index, y=hist, name="History", line=dict(color="#64748b"))
    fig.add_scatter(x=fc.index, y=fc.upper, line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fc.index, y=fc.lower, fill="tonexty", fillcolor="rgba(31,111,235,0.15)", line=dict(width=0), name="~95% interval")
    fig.add_scatter(x=fc.index, y=fc.forecast, name=f"Forecast ({best})", line=dict(color="#1f6feb", width=3))
    fig.update_layout(legend=dict(orientation="h", y=-0.2)); show(fig, 420)
    st.download_button("Download forecast (CSV)", fc.round(2).rename_axis("date").to_csv().encode(), f"forecast_{label.replace(' ', '_').lower()}.csv", "text/csv")
    with st.expander("Methodology"):
        st.markdown("- **Seasonal Naive:** average of the last four same weekdays (baseline).\n- **Holt-Winters:** damped-trend exponential smoothing with weekly seasonality.\n"
                    "- **Gradient Boosting:** lag features, rolling means, calendar flags (and national holidays when available); recursive forecasting.\n"
                    "- Days with zero total sales or missing dates are interpolated. The best model (lowest RMSE on the holdout) is refit on all data.\n"
                    "- The interval is approximate: ±1.96 × holdout residual standard deviation.")
