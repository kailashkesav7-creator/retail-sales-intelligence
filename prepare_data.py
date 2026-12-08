"""Aggregate the raw Kaggle files into small files the app loads quickly.

Usage: put the Kaggle CSVs in data/raw/ and run `python prepare_data.py`.
"""
from pathlib import Path
import pandas as pd

RAW, OUT = Path("data/raw"), Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)

def save(df, name):
    df.to_csv(OUT / f"{name}.csv.gz", index=False)
    print(f"{name:18s} {len(df):>8,} rows")

train = pd.read_csv(RAW / "train.csv", parse_dates=["date"])
stores = pd.read_csv(RAW / "stores.csv")

save(train.groupby(["date", "store_nbr"], as_index=False)[["sales", "onpromotion"]].sum(), "daily_store")
save(train.groupby(["date", "family"], as_index=False)[["sales", "onpromotion"]].sum(), "daily_family")

train["month"] = train["date"].dt.to_period("M").dt.to_timestamp()
monthly = train.groupby(["month", "store_nbr", "family"], as_index=False)[["sales", "onpromotion"]].sum()
monthly = monthly.merge(stores.rename(columns={"type": "store_type"}), on="store_nbr", how="left")
save(monthly, "monthly_store_family")

save(stores.rename(columns={"type": "store_type"}), "stores")
save(pd.read_csv(RAW / "transactions.csv", parse_dates=["date"]), "transactions")
oil = pd.read_csv(RAW / "oil.csv", parse_dates=["date"])
save(oil, "oil")
save(pd.read_csv(RAW / "holidays_events.csv", parse_dates=["date"]), "holidays")
