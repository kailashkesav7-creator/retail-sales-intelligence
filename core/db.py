"""SQLite storage (standard library sqlite3 + pandas). One file, zero setup, free.
Each dataset is stored as three small aggregates, not raw rows, so the app stays fast."""
import sqlite3
from contextlib import closing

import pandas as pd

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS datasets(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, is_demo INTEGER DEFAULT 0,
  created TEXT DEFAULT CURRENT_TIMESTAMP, n_rows INTEGER, date_min TEXT, date_max TEXT);
CREATE TABLE IF NOT EXISTS daily_store(dataset_id INT, date TEXT, store TEXT, sales REAL, promo REAL);
CREATE TABLE IF NOT EXISTS daily_category(dataset_id INT, date TEXT, category TEXT, sales REAL, promo REAL);
CREATE TABLE IF NOT EXISTS monthly(dataset_id INT, month TEXT, store TEXT, category TEXT, sales REAL, promo REAL);
CREATE TABLE IF NOT EXISTS store_info(dataset_id INT, store TEXT, city TEXT, state TEXT, store_type TEXT, cluster INT);
CREATE TABLE IF NOT EXISTS transactions(dataset_id INT, date TEXT, store TEXT, transactions REAL);
CREATE INDEX IF NOT EXISTS ix_ds ON daily_store(dataset_id);
CREATE INDEX IF NOT EXISTS ix_dc ON daily_category(dataset_id);
CREATE INDEX IF NOT EXISTS ix_mo ON monthly(dataset_id);
"""
TABLES = {"daily_store": ["date"], "daily_category": ["date"], "monthly": ["month"], "store_info": [], "transactions": ["date"]}


def conn() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(config.DB_PATH)


def init() -> None:
    with closing(conn()) as c, c:
        c.executescript(SCHEMA)


def save_dataset(name: str, tables: dict, n_rows: int, is_demo: bool = False) -> int:
    with closing(conn()) as c, c:
        if c.execute("SELECT 1 FROM datasets WHERE name=?", (name,)).fetchone():
            raise ValueError(f"A dataset named '{name}' already exists. Choose another name.")
        ds = tables["daily_store"]
        cur = c.execute("INSERT INTO datasets(name,is_demo,n_rows,date_min,date_max) VALUES(?,?,?,?,?)",
                        (name, int(is_demo), n_rows, str(ds["date"].min())[:10], str(ds["date"].max())[:10]))
        did = cur.lastrowid
        for t, df in tables.items():
            df = df.copy()
            for col in ("date", "month"):
                if col in df:
                    df[col] = pd.to_datetime(df[col]).dt.strftime("%Y-%m-%d")
            df.assign(dataset_id=did).to_sql(t, c, if_exists="append", index=False, chunksize=50_000)
        return did


def list_datasets() -> list[dict]:
    with closing(conn()) as c:
        c.row_factory = sqlite3.Row
        return [dict(r) for r in c.execute("SELECT * FROM datasets ORDER BY is_demo DESC, id DESC")]


def load_dataset(did: int) -> dict:
    with closing(conn()) as c:
        D = {t: pd.read_sql(f"SELECT * FROM {t} WHERE dataset_id=?", c, params=(did,), parse_dates=p).drop(columns="dataset_id")
             for t, p in TABLES.items()}
        row = c.execute("SELECT is_demo FROM datasets WHERE id=?", (did,)).fetchone()
        if row and row[0]:  # holidays and oil only exist for the demo data
            D["oil"] = pd.read_sql("SELECT * FROM oil", c, parse_dates=["date"])
            D["holidays"] = pd.read_sql("SELECT * FROM holidays", c, parse_dates=["date"])
    return D


def delete_dataset(did: int) -> None:
    with closing(conn()) as c, c:
        if c.execute("SELECT is_demo FROM datasets WHERE id=?", (did,)).fetchone()[0]:
            raise ValueError("The demo dataset cannot be deleted.")
        for t in TABLES:
            c.execute(f"DELETE FROM {t} WHERE dataset_id=?", (did,))
        c.execute("DELETE FROM datasets WHERE id=?", (did,))


def ensure_demo() -> None:
    """Load the bundled Favorita aggregates into SQLite once."""
    init()
    with closing(conn()) as c:
        if c.execute("SELECT 1 FROM datasets WHERE is_demo=1").fetchone():
            return
    rd = lambda n, p=(): pd.read_csv(config.PROCESSED / f"{n}.csv.gz", parse_dates=list(p))
    ren = {"store_nbr": "store", "onpromotion": "promo", "family": "category"}
    t = {"daily_store": rd("daily_store", ["date"]).rename(columns=ren),
         "daily_category": rd("daily_family", ["date"]).rename(columns=ren),
         "monthly": rd("monthly_store_family", ["month"])[["month", "store_nbr", "family", "sales", "onpromotion"]].rename(columns=ren),
         "store_info": rd("stores").rename(columns=ren),
         "transactions": rd("transactions", ["date"]).rename(columns=ren)}
    for k in ("daily_store", "monthly", "store_info", "transactions"):
        t[k]["store"] = t[k]["store"].astype(str)
    with closing(conn()) as c, c:
        rd("oil", ["date"]).assign(date=lambda d: d.date.dt.strftime("%Y-%m-%d")).to_sql("oil", c, if_exists="replace", index=False)
        rd("holidays", ["date"]).assign(date=lambda d: d.date.dt.strftime("%Y-%m-%d"), transferred=lambda d: d.transferred.astype(str)).to_sql("holidays", c, if_exists="replace", index=False)
    save_dataset(config.DEMO_NAME, t, 3_000_888, is_demo=True)
