import numpy as np, pandas as pd, pytest
import config
from core import db, ingest
from core.forecast import build_series, holiday_set, run_forecast


def raw():
    return pd.read_csv("sample_data/sample_retail_upload.csv")


def test_mapping_guess():
    m = ingest.guess_mapping(list(raw().columns))
    assert m["date"] == "Order Date" and m["sales"] == "Revenue" and m["store"] == "Branch" and m["category"] == "Product Group"


def test_build_tables_totals_match():
    r = raw(); t, n, _ = ingest.build_tables(r, ingest.guess_mapping(list(r.columns)))
    assert n == len(r) and t["daily_store"].sales.sum() == pytest.approx(r.Revenue.sum())
    assert t["monthly"].sales.sum() == pytest.approx(r.Revenue.sum())


def test_rejects_bad_mapping():
    r = raw()
    with pytest.raises(ValueError): ingest.build_tables(r, {"date": "Branch", "sales": "Revenue"})
    with pytest.raises(ValueError): ingest.build_tables(r, {"date": None, "sales": "Revenue"})


def test_db_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "t.db"); db.init()
    r = raw(); t, n, _ = ingest.build_tables(r, ingest.guess_mapping(list(r.columns)))
    did = db.save_dataset("mine", t, n)
    with pytest.raises(ValueError): db.save_dataset("mine", t, n)   # duplicate name
    D = db.load_dataset(did)
    assert D["daily_store"].sales.sum() == pytest.approx(r.Revenue.sum()) and pd.api.types.is_datetime64_any_dtype(D["daily_store"].date)
    db.delete_dataset(did); assert db.list_datasets() == []


def test_forecast_without_holidays():
    r = raw(); t, _, _ = ingest.build_tables(r, ingest.guess_mapping(list(r.columns)))
    s = build_series(t["daily_store"]); R = run_forecast(s, None, 14)
    assert len(R["forecast"]) == 14 and not R["table"].empty and holiday_set(None) == set()
