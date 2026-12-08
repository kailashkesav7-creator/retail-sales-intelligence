import plotly.express as px
import streamlit as st

from views.common import DOW, fmt, header, show


def render(D, caps, s, e):
    header("Customer Behaviour", "Traffic and basket value (transactions are the customer proxy)")
    j = D["daily_store"].merge(D["transactions"], on=["date", "store"])
    j = j[(j.date >= s) & (j.date <= e) & (j.transactions > 0)]
    if j.empty:
        st.info("No transaction data in this period."); return
    day = j.groupby("date").agg(sales=("sales", "sum"), tx=("transactions", "sum")).reset_index()
    day["ticket"], day["dow"] = day.sales / day.tx, day.date.dt.dayofweek
    pay = (day.date.dt.day == 15) | day.date.dt.is_month_end
    c = st.columns(3)
    c[0].metric("Avg daily transactions", fmt(day.tx.mean()))
    c[1].metric("Avg sales per transaction", f"{day.sales.sum() / day.tx.sum():.1f}")
    c[2].metric("Payday lift (15th & month-end)", f"{(day[pay].sales.mean() / day[~pay].sales.mean() - 1) * 100:+.1f}%")
    w = day.groupby("dow")[["tx", "ticket"]].mean().reindex(range(7)); w.index = DOW
    a, b = st.columns(2)
    with a: show(px.bar(w.reset_index(), x="index", y="tx", title="Transactions by weekday", labels={"index": "", "tx": "Avg transactions"}))
    with b: show(px.bar(w.reset_index(), x="index", y="ticket", title="Sales per transaction by weekday", labels={"index": "", "ticket": "Avg sales / transaction"}))
    sp = j.groupby("store").agg(tx=("transactions", "mean"), sales=("sales", "sum"), tsum=("transactions", "sum")).reset_index()
    sp["ticket"] = sp.sales / sp.tsum
    if caps["geo"]: sp = sp.merge(D["store_info"][["store", "store_type"]], on="store")
    show(px.scatter(sp, x="tx", y="ticket", size="sales", color="store_type" if caps["geo"] else None, hover_name="store",
                    title="Stores: traffic vs basket value (bubble = total sales)", labels={"tx": "Avg daily transactions", "ticket": "Sales per transaction"}), 450)
