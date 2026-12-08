import pandas as pd
import plotly.express as px
import streamlit as st
from scipy import stats

from views.common import DOW, header, national, show


def render(D, caps, s, e):
    header("Trends & Seasonality", "Weekly, monthly and event-driven patterns")
    daily = national(D, s, e)
    daily = daily[daily > 0]
    if len(daily) < 30:
        st.info("Not enough data in this range."); return
    df = daily.rename("sales").reset_index()
    df["dow"], df["year"], df["month"] = df.date.dt.dayofweek, df.date.dt.year, df.date.dt.month
    a, b = st.columns(2)
    with a:
        w = df.groupby("dow").sales.mean().reindex(range(7)).rename(dict(enumerate(DOW))).reset_index()
        show(px.bar(w, x="dow", y="sales", title="Average sales by weekday", labels={"dow": "", "sales": "Avg sales"}))
    with b:
        hm = df.groupby(["year", "month"]).sales.mean().unstack()
        show(px.imshow(hm, aspect="auto", color_continuous_scale="Blues", title="Avg daily sales: year × month", labels=dict(x="Month", y="Year", color="Sales")))

    st.subheader("Statistical analysis")
    rel = df.sales / df.groupby("year").sales.transform("mean")   # remove growth between years
    c = st.columns(3)
    groups = [g.values for _, g in rel.groupby(df.dow) if len(g) > 2]
    if len(groups) == 7:
        k = stats.kruskal(*groups)
        c[0].metric("Weekday effect (Kruskal-Wallis)", "significant" if k.pvalue < 0.05 else "not significant")
        c[0].caption(f"p-value: {k.pvalue:.3g}")
    if "holidays" in D:
        h = D["holidays"]
        hd = set(h[(h.locale == "National") & ~h.transferred.astype(str).isin(["True", "1"]) & h.type.isin(["Holiday", "Transfer", "Additional", "Bridge"])].date)
        is_h = df.date.isin(hd)
        if is_h.sum() > 5:
            u = stats.mannwhitneyu(rel[is_h], rel[~is_h])
            c[1].metric("National holidays vs normal days", f"{(rel[is_h].mean() / rel[~is_h].mean() - 1) * 100:+.1f}%")
            c[1].caption(f"Mann-Whitney p-value: {u.pvalue:.3g}")
        j = df.set_index("date").join(D["oil"].set_index("date")["dcoilwtico"].interpolate().bfill(), how="inner").dropna(subset=["dcoilwtico"])
        if len(j) > 30:
            r = stats.spearmanr(j.dcoilwtico, j.sales)
            c[2].metric("Oil price vs sales (Spearman ρ)", f"{r.statistic:.2f}")
            c[2].caption(f"p-value: {r.pvalue:.3g}. Correlation is not causation.")
