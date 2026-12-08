# Retail Sales Intelligence & Forecasting System

Interactive Streamlit app that analyses retail sales, explains what drives them and forecasts future demand. Ships with a 3M-row grocery dataset (Favorita, Ecuador) and lets you **upload your own sales file**: every page adapts to the columns you provide.

## Features
- **Data Manager:** upload CSV/Excel, map columns (date, sales, optional store/category/promotion), validate, save to SQLite, switch or delete datasets
- **Overview, Trends & Seasonality, Products, Stores, Customer Behaviour** (pages appear only when the data supports them)
- **Forecasting:** Seasonal Naive vs Holt-Winters vs Gradient Boosting on a 28-day holdout (MAE, RMSE, MAPE), 7-60 day forecast with approximate 95% interval, CSV download
- Statistical tests: Kruskal-Wallis (weekday effect), Mann-Whitney (holidays), Spearman (oil) on the demo data

## Run
```bash
python -m venv venv && venv\Scripts\activate      # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
pytest -v
streamlit run app.py
```
The SQLite database (`data/retail.db`) is created on first run. Try `sample_data/sample_retail_upload.csv` in the Data Manager.

## Structure
```
app.py            navigation, dataset and date filters
config.py         settings
core/db.py        SQLite storage      core/ingest.py   validation + column mapping
core/forecast.py  forecasting models  views/*.py       one file per page
prepare_data.py   rebuilds data/processed from the raw Kaggle files (optional)
tests/            pytest suite        sample_data/     example upload
```

## Notes
Uploads are stored as daily/monthly aggregates, not raw rows, which keeps the app fast. The demo dataset has no profit or customer IDs, so analysis covers sales, promotions and transactions.
