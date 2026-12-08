import io

import pandas as pd
import streamlit as st

from core import db, ingest
from views.common import header

NONE = "(none)"


def render(D, caps, s, e):
    header("Data Manager", "Upload your own sales data. The app builds the same analysis pages for it.")
    st.markdown("**Required:** a date column and a sales column. **Optional:** store, product category, promotion.")
    f = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])
    if f:
        try:
            raw = ingest.read_file(io.BytesIO(f.getvalue()), f.name, f.size)
        except ValueError as ex:
            st.error(str(ex)); st.stop()
        st.dataframe(raw.head(8), width="stretch")
        guess, cols = ingest.guess_mapping(list(raw.columns)), [NONE] + list(raw.columns)
        c = st.columns(5)
        m = {}
        for col, (k, label) in zip(c, [("date", "Date"), ("sales", "Sales"), ("store", "Store (optional)"),
                                       ("category", "Category (optional)"), ("promo", "Promotion (optional)")]):
            with col:
                v = st.selectbox(label, cols, index=cols.index(guess[k]) if guess[k] else 0, key=f"map_{k}")
            m[k] = None if v == NONE else v
        name = st.text_input("Dataset name", f.name.rsplit(".", 1)[0])
        if st.button("Analyse this dataset", type="primary"):
            try:
                tables, n, warns = ingest.build_tables(raw, m)
                did = db.save_dataset(name.strip() or f.name, tables, n)
                for w in warns: st.warning(w)
                st.session_state["_select_ds"] = name.strip() or f.name
                st.success("Saved. Switching to your dataset...")
                st.rerun()
            except ValueError as ex:
                st.error(str(ex))
    st.subheader("Your datasets")
    ds = pd.DataFrame(db.list_datasets())
    st.dataframe(ds[["name", "n_rows", "date_min", "date_max", "created"]], width="stretch", hide_index=True)
    mine = [d for d in db.list_datasets() if not d["is_demo"]]
    if mine:
        d = st.selectbox("Delete a dataset", mine, format_func=lambda x: x["name"])
        if st.button("Delete"):
            db.delete_dataset(d["id"]); st.session_state["_select_ds"] = "demo"; st.rerun()
    st.download_button("Download a sample file", open("sample_data/sample_retail_upload.csv", "rb").read(), "sample_retail_upload.csv", "text/csv")
