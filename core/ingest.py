"""Validate an uploaded sales file, map its columns to a standard schema and aggregate it."""
from pathlib import Path

import pandas as pd

import config

GUESS = {"date": ["date", "day", "time", "period", "order"], "sales": ["sales", "revenue", "amount", "turnover", "total"],
         "store": ["store", "branch", "shop", "outlet", "location"],
         "category": ["category", "family", "product", "item", "department", "segment", "group"],
         "promo": ["promo", "discount", "offer"]}


def read_file(file, name: str, size: int) -> pd.DataFrame:
    if Path(name).suffix.lower() not in config.ALLOWED_EXT:
        raise ValueError("Unsupported file type. Upload .csv, .xlsx or .xls.")
    if size == 0 or size > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise ValueError(f"The file must be non-empty and under {config.MAX_UPLOAD_MB} MB.")
    try:
        df = pd.read_csv(file) if name.lower().endswith(".csv") else pd.read_excel(file)
    except Exception as exc:
        raise ValueError(f"Could not read the file: {exc}") from exc
    df.columns = [str(c).strip() for c in df.columns]
    if len(df) < 30 or df.shape[1] < 2:
        raise ValueError("The file needs at least 30 rows and 2 columns (a date and a sales value).")
    return df


def guess_mapping(cols: list[str]) -> dict:
    out = {}
    for field, keys in GUESS.items():
        out[field] = next((c for c in cols if any(k in c.lower() for k in keys) and c not in out.values()), None)
    return out


def build_tables(df: pd.DataFrame, m: dict):
    """Return (tables, n_rows, warnings). Raises ValueError with a clear message on bad input."""
    if not m.get("date") or not m.get("sales"):
        raise ValueError("Choose a date column and a sales column.")
    if m["date"] == m["sales"]:
        raise ValueError("The date and sales columns must be different.")
    d = pd.DataFrame({"date": pd.to_datetime(df[m["date"]], errors="coerce", format="mixed").dt.normalize(),
                      "sales": pd.to_numeric(df[m["sales"]], errors="coerce")})
    d["store"] = df[m["store"]].astype(str).str.strip() if m.get("store") else "All stores"
    d["category"] = df[m["category"]].astype(str).str.strip() if m.get("category") else "All products"
    d["promo"] = pd.to_numeric(df[m["promo"]], errors="coerce").fillna(0) if m.get("promo") else 0.0
    bad = d[["date", "sales"]].isna().any(axis=1)
    if bad.mean() > 0.1:
        raise ValueError(f"{bad.mean():.0%} of rows have an unreadable date or sales value. Check your column choices.")
    d = d[~bad]
    if d["date"].nunique() < 30:
        raise ValueError("At least 30 different dates are needed for trend analysis.")
    warns = []
    if bad.sum(): warns.append(f"{int(bad.sum())} rows with an unreadable date or sales value were skipped.")
    if (d.sales < 0).any(): warns.append(f"{int((d.sales < 0).sum())} rows have negative sales (returns?). They were kept.")
    g = lambda keys: d.groupby(keys, as_index=False)[["sales", "promo"]].sum()
    d["month"] = d["date"].dt.to_period("M").dt.to_timestamp()
    tables = {"daily_store": g(["date", "store"]), "daily_category": g(["date", "category"]), "monthly": g(["month", "store", "category"]),
              "store_info": pd.DataFrame(columns=["store", "city", "state", "store_type", "cluster"]),
              "transactions": pd.DataFrame(columns=["date", "store", "transactions"])}
    return tables, len(d), warns
