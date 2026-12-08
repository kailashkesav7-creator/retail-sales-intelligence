"""Central settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "retail.db"        # created automatically on first run
PROCESSED = ROOT / "data" / "processed"       # pre-aggregated demo data (committed)
MAX_UPLOAD_MB = 100
ALLOWED_EXT = {".csv", ".xlsx", ".xls"}
DEMO_NAME = "Demo: Ecuador grocery chain (Favorita)"
