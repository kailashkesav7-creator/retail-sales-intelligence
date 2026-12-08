"""Entry point: dataset selector, date filter, navigation. Pages live in views/."""
import pandas as pd
import streamlit as st

import config
from core import db
from views import customers, data_manager, forecasting, overview, products, stores, trends

st.set_page_config(page_title="Retail Sales Intelligence", page_icon="📈", layout="wide")
st.markdown("<style>[data-testid='stMetric']{background:#f3f6fb;border:1px solid #e1e8f3;border-radius:10px;padding:12px 16px}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Preparing the database (first run only)...")
def setup() -> bool:
    db.ensure_demo()
    return True


@st.cache_data(show_spinner="Loading data...")
def load(did: int):
    return db.load_dataset(did)


def main():
    try:
        setup()
    except Exception as ex:
        st.error(f"Could not prepare the database: {ex}. Make sure data/processed/ exists."); st.stop()
    sb = st.sidebar
    sb.title("📈 Retail Sales Intelligence")
    datasets = db.list_datasets()
    names = [d["name"] for d in datasets]
    want = st.session_state.pop("_select_ds", None)
    if want:   # set before the widget is created (Streamlit forbids changing it afterwards)
        st.session_state["ds_pick"] = config.DEMO_NAME if want == "demo" else want
    if st.session_state.get("ds_pick") not in names:
        st.session_state["ds_pick"] = config.DEMO_NAME
    pick = sb.selectbox("Dataset", names, key="ds_pick")
    meta = next(d for d in datasets if d["name"] == pick)
    load.clear() if want else None
    D = load(meta["id"])
    caps = {"store": D["daily_store"].store.nunique() > 1, "cat": D["daily_category"].category.nunique() > 1,
            "tx": not D["transactions"].empty, "geo": not D["store_info"].empty, "promo": D["monthly"].promo.abs().sum() > 0}
    pages = {"Overview": overview, "Trends & Seasonality": trends, "Forecasting": forecasting}
    if caps["cat"]: pages["Products & Categories"] = products
    if caps["store"]: pages["Store Performance"] = stores
    if caps["tx"]: pages["Customer Behaviour"] = customers
    pages["Data Manager"] = data_manager
    page = sb.radio("Navigate", list(pages), label_visibility="collapsed")
    lo, hi = pd.Timestamp(meta["date_min"]).date(), pd.Timestamp(meta["date_max"]).date()
    rng = sb.date_input("Date range", (lo, hi), min_value=lo, max_value=hi, key=f"dr_{meta['id']}")
    sb.caption("Applies to all pages except forecasting. Product and store breakdowns use whole months.")
    if len(rng) != 2:
        st.info("Select an end date to continue."); st.stop()
    pages[page].render(D, caps, pd.Timestamp(rng[0]), pd.Timestamp(rng[1]))


main()
