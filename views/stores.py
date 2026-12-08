import plotly.express as px
import streamlit as st

from views.common import header, monthly_slice, natkey, show


def render(D, caps, s, e):
    header("Store Performance", "Compare stores and, where available, regions and formats")
    m = monthly_slice(D, s, e)
    tot = m.groupby("store", as_index=False).sales.sum()
    if caps["geo"]:
        tot = tot.merge(D["store_info"], on="store", how="left")
    n = st.slider("Top N stores", 3, min(25, len(tot)), min(10, len(tot))) if len(tot) > 3 else len(tot)
    t = tot.nlargest(n, "sales").assign(label=lambda x: "Store " + x.store.astype(str))
    a, b = st.columns(2)
    with a:
        show(px.bar(t.sort_values("sales"), x="sales", y="label", orientation="h", color="store_type" if caps["geo"] else None, title=f"Top {n} stores", labels={"sales": "Sales", "label": ""}), 420)
    with b:
        if caps["geo"]:
            show(px.bar(tot.groupby("store_type").sales.mean().reset_index(), x="store_type", y="sales", title="Average sales per store, by type", labels={"store_type": "Store type", "sales": "Avg sales"}), 420)
        else:
            show(px.histogram(tot, x="sales", title="Distribution of store sales", labels={"sales": "Sales"}), 420)
    if caps["geo"]:
        a, b = st.columns(2)
        with a: show(px.bar(tot.groupby("state").sales.sum().sort_values().reset_index(), x="sales", y="state", orientation="h", title="Sales by state"), 480)
        with b: show(px.box(tot, x="cluster", y="sales", title="Store sales by cluster"), 480)
    pick = st.selectbox("Store trend", sorted(tot.store, key=natkey), format_func=lambda x: f"Store {x}")
    show(px.line(m[m.store == pick].groupby("month").sales.sum().reset_index(), x="month", y="sales", title=f"Monthly sales, Store {pick}", labels={"month": "", "sales": "Sales"}), 320)
