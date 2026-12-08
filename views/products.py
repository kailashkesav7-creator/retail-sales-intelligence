import plotly.express as px
import streamlit as st

from views.common import header, monthly_slice, show


def render(D, caps, s, e):
    header("Products & Categories", "Which categories drive sales")
    m = monthly_slice(D, s, e)
    fam = m.groupby("category").agg(sales=("sales", "sum"), promo=("promo", "sum")).reset_index()
    fam["share %"] = fam.sales / fam.sales.sum() * 100
    n = st.slider("Top N categories", 3, min(20, len(fam)), min(10, len(fam))) if len(fam) > 3 else len(fam)
    top = fam.nlargest(n, "sales")
    a, b = st.columns(2)
    with a: show(px.bar(top.sort_values("sales"), x="sales", y="category", orientation="h", title=f"Top {n} categories by sales", labels={"sales": "Sales", "category": ""}), 420)
    with b: show(px.treemap(fam[fam.sales > 0], path=["category"], values="sales", title="Share of total sales"), 420)
    if caps["promo"]:
        show(px.scatter(fam, x="promo", y="sales", hover_name="category", title="Promotion volume vs sales", labels={"promo": "Promotion value/count", "sales": "Sales"}))
    pick = st.multiselect("Compare monthly trends", sorted(fam.category), default=list(top.category[:3]))
    if pick:
        t = m[m.category.isin(pick)].groupby(["month", "category"]).sales.sum().reset_index()
        show(px.line(t, x="month", y="sales", color="category", title="Monthly sales by category", labels={"month": "", "sales": "Sales"}))
    st.dataframe(fam.sort_values("sales", ascending=False).round(1), width="stretch", hide_index=True)
