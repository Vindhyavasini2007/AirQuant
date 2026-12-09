"""Backend configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

APP_NAME: str = os.getenv("APP_NAME", "AirQuant API")
APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "airquant_db")

_raw_cors = os.getenv("CORS_ORIGINS", "http://localhost:5173")
CORS_ORIGINS: list[str] = [origin.strip() for origin in _raw_cors.split(",") if origin.strip()]
WAQI_TOKEN: str = os.getenv("WAQI_TOKEN", "").strip()
DATA_GOV_API_KEY: str = os.getenv("DATA_GOV_API_KEY", "").strip()
GOOGLE_AIR_QUALITY_API_KEY: str = os.getenv("GOOGLE_AIR_QUALITY_API_KEY", "").strip()
