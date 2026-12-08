import pandas as pd
import plotly.express as px
import streamlit as st

from views.common import fmt, header, national, show


def render(D, caps, s, e):
    header("Overview", "Headline performance for the selected period")
    daily = national(D, s, e)
    if daily.empty:
        st.info("No data in the selected date range."); return
    cur = daily[daily.index > e - pd.Timedelta(days=365)]
    prev = daily[(daily.index <= e - pd.Timedelta(days=365)) & (daily.index > e - pd.Timedelta(days=730))]
    yoy = f"{(cur.sum() / prev.sum() - 1) * 100:+.1f}%" if len(prev) >= 300 and len(cur) >= 300 and prev.sum() else "n/a"
    c = st.columns(5)
    c[0].metric("Total sales", fmt(daily.sum()))
    c[1].metric("Avg daily sales", fmt(daily.mean()))
    if caps["tx"]:
        t = D["transactions"]; t = t[(t.date >= s) & (t.date <= e)].groupby("date")["transactions"].sum()
        c[2].metric("Avg daily transactions", fmt(t.mean()))
    else:
        c[2].metric("Active days", f"{len(daily):,}")
    c[3].metric("YoY growth (last 12 mo)", yoy)
    c[4].metric("Stores / categories", f"{D['daily_store'].store.nunique()} / {D['daily_category'].category.nunique()}")

    m = daily.resample("MS").agg(["sum", "count"])
    m = m[m["count"] >= 25]   # drop partial months
    if len(m) >= 2:
        show(px.line(m.reset_index(), x="date", y="sum", title="Monthly sales (complete months only)", labels={"date": "", "sum": "Sales"}))
    a, b = st.columns(2)
    yr = daily.groupby(daily.index.year).mean().reset_index(); yr.columns = ["Year", "Avg daily sales"]
    with a: show(px.bar(yr, x="Year", y="Avg daily sales", title="Average daily sales by year"))
    with b:
        r = daily.rolling(30).mean().dropna().reset_index(); r.columns = ["date", "v"]
        if len(r): show(px.line(r, x="date", y="v", title="30-day rolling average", labels={"date": "", "v": "Sales"}))
