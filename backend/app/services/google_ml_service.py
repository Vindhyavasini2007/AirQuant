"""Experimental Google NAQI (+1h) ML prediction service (separate from Open-Meteo)."""

from datetime import datetime, timedelta, timezone
import json
import logging
import math
from pathlib import Path
import sys
from typing import Any
import joblib
import pandas as pd
from pymongo import ASCENDING

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db import get_database  # noqa: E402
from app.services.google_history_ingestion import get_google_history_collection  # noqa: E402
from src.google_feature_engineering import (  # noqa: E402
    NAQI_LAGS,
    NAQI_ROLLS,
    POLLUTANT_LAGS,
    POLLUTANT_ROLLS,
    POLLUTANTS,
)

MODEL_PATH = PROJECT_ROOT / "models" / "google" / "1h" / "linear_regression_1h.joblib"
SCALER_PATH = PROJECT_ROOT / "models" / "google" / "scalers" / "scaler_1h.joblib"
META_PATH = PROJECT_ROOT / "models" / "google" / "1h" / "linear_regression_1h_metadata.json"

REQUIRED_GOOGLE_HISTORY_ROWS = 25
MAX_GOOGLE_ML_AGE_HOURS = 2
GOOGLE_FORECAST_LOGS_COLLECTION = "google_forecast_logs"
logger = logging.getLogger("airquant.google_ml_service")

_google_model = None
_google_scaler = None
_google_feature_cols: list[str] | None = None
_google_model_version: str = "1.0"


def _naqi_category(val: float) -> str:
    if val <= 50:
        return "Good"
    if val <= 100:
        return "Satisfactory"
    if val <= 200:
        return "Moderate"
    if val <= 300:
        return "Poor"
    if val <= 400:
        return "Very Poor"
    return "Severe"


def init_google_predictor() -> tuple[Any, Any, list[str]]:
    """Load the Google +1h Linear Regression model, scaler, and metadata once."""
    global _google_model, _google_scaler, _google_feature_cols, _google_model_version
    if _google_model is None or _google_scaler is None or _google_feature_cols is None:
        if not MODEL_PATH.exists() or not SCALER_PATH.exists() or not META_PATH.exists():
            raise FileNotFoundError("Google +1h model, scaler, or metadata file is missing.")
        _google_model = joblib.load(MODEL_PATH)
        _google_scaler = joblib.load(SCALER_PATH)
        meta = json.loads(META_PATH.read_text(encoding="utf-8"))
        _google_feature_cols = list(meta["feature_columns"])
        _google_model_version = str(meta.get("trained_at_utc") or "1.0")
    return _google_model, _google_scaler, _google_feature_cols


def get_google_forecast_logs_collection():
    """Return the google_forecast_logs MongoDB collection."""
    return get_database()[GOOGLE_FORECAST_LOGS_COLLECTION]


def ensure_google_forecast_log_indexes(log_col=None) -> str:
    """Create unique compound index on (location_id, target_timestamp, model_name)."""
    target = log_col if log_col is not None else get_google_forecast_logs_collection()
    return target.create_index(
        [("location_id", ASCENDING), ("target_timestamp", ASCENDING), ("model_name", ASCENDING)],
        unique=True,
        name="uniq_google_forecast_log",
    )


def log_google_forecast(
    input_utc: datetime,
    target_utc: datetime,
    raw_pred: float,
    bounded_pred: int,
    model_name: str,
    log_col=None,
) -> None:
    """Idempotently log a valid Google +1h forecast using $setOnInsert; never raise."""
    try:
        target = log_col if log_col is not None else get_google_forecast_logs_collection()
        ensure_google_forecast_log_indexes(target)
        doc = {
            "location_id": "ghaziabad",
            "created_at": datetime.now(timezone.utc),
            "input_timestamp": input_utc,
            "target_timestamp": target_utc,
            "predicted_naqi_raw": round(raw_pred, 4),
            "predicted_naqi": bounded_pred,
            "model_name": model_name,
            "model_version": _google_model_version,
            "source": "Google Air Quality API – NAQI (IN)",
            "experimental": True,
        }
        target.update_one(
            {
                "location_id": "ghaziabad",
                "target_timestamp": target_utc,
                "model_name": model_name,
            },
            {"$setOnInsert": doc},
            upsert=True,
        )
    except Exception as exc:
        logger.error("Failed to log Google forecast to MongoDB: %s", exc)


def _build_origin_features(records: list[dict[str, Any]], expected_cols: list[str]) -> pd.DataFrame:
    """Build the 62-feature row at origin t from 25 consecutive complete hourly records."""
    rows = []
    for rec in records:
        pols = rec.get("pollutants") or {}
        naqi_val = rec.get("naqi_in")
        if not rec.get("is_complete") or naqi_val is None or not math.isfinite(float(naqi_val)):
            raise ValueError("Incomplete or non-finite NAQI record in Google history window.")
        ts = rec["timestamp"]
        ts_utc = ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)
        row: dict[str, Any] = {"timestamp": ts_utc, "naqi_in": float(naqi_val)}
        for p in POLLUTANTS:
            val = (pols.get(p) or {}).get("value")
            if val is None or not math.isfinite(float(val)):
                raise ValueError(f"Missing or non-finite pollutant '{p}' in Google history window.")
            row[p] = float(val)
        rows.append(row)

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    for i in range(1, len(df)):
        if (df.loc[i, "timestamp"] - df.loc[i - 1, "timestamp"]).total_seconds() != 3600:
            raise ValueError("Timestamp gap detected in Google history window; consecutive 1h records required.")

    idx = pd.DatetimeIndex(df["timestamp"])
    origin_ts = idx[-1]
    feat: dict[str, float] = {
        "hour": float(origin_ts.hour),
        "day_of_week": float(origin_ts.dayofweek),
        "is_weekend": float(1 if origin_ts.dayofweek >= 5 else 0),
        "naqi_in": float(df["naqi_in"].iloc[-1]),
    }
    for p in POLLUTANTS:
        feat[p] = float(df[p].iloc[-1])

    for h in NAQI_LAGS:
        feat[f"naqi_in_lag_{h}h"] = float(df["naqi_in"].iloc[-1 - h])
    for p in POLLUTANTS:
        for h in POLLUTANT_LAGS:
            feat[f"{p}_lag_{h}h"] = float(df[p].iloc[-1 - h])

    for w in NAQI_ROLLS:
        feat[f"naqi_in_roll_mean_{w}h"] = float(df["naqi_in"].iloc[-w:].mean())
    for p in POLLUTANTS:
        for w in POLLUTANT_ROLLS:
            feat[f"{p}_roll_mean_{w}h"] = float(df[p].iloc[-w:].mean())

    if list(feat.keys()) != expected_cols:
        missing = set(expected_cols) - set(feat.keys())
        extra = set(feat.keys()) - set(expected_cols)
        if missing or extra:
            raise ValueError(f"Feature mismatch: missing={missing}, extra={extra}")

    return pd.DataFrame([[feat[c] for c in expected_cols]], columns=expected_cols)


def generate_google_next_hour_forecast(
    collection=None,
    now_utc: datetime | None = None,
    log_collection=None,
) -> dict[str, Any]:
    """Generate experimental +1h Google NAQI (IN) forecast from google_air_quality_history."""
    model, scaler, expected_cols = init_google_predictor()
    col = collection if collection is not None else get_google_history_collection()

    docs = list(
        col.find({"location_id": "Ghaziabad"}, sort=[("timestamp", -1)]).limit(
            REQUIRED_GOOGLE_HISTORY_ROWS
        )
    )
    if len(docs) < REQUIRED_GOOGLE_HISTORY_ROWS:
        raise ValueError(
            f"Insufficient Google history: found {len(docs)} records, "
            f"need {REQUIRED_GOOGLE_HISTORY_ROWS} consecutive hourly records."
        )

    docs.reverse()
    latest_ts = docs[-1]["timestamp"]
    latest_utc = (
        latest_ts.replace(tzinfo=timezone.utc)
        if latest_ts.tzinfo is None
        else latest_ts.astimezone(timezone.utc)
    )
    current_utc = now_utc or datetime.now(timezone.utc)
    age_hours = (current_utc - latest_utc).total_seconds() / 3600.0
    if age_hours > MAX_GOOGLE_ML_AGE_HOURS:
        raise ValueError(
            f"Stale Google ML input: latest observation is {age_hours:.2f}h old "
            f"(limit is {MAX_GOOGLE_ML_AGE_HOURS}h)."
        )

    X_raw = _build_origin_features(docs, expected_cols)
    X_scaled = pd.DataFrame(scaler.transform(X_raw), columns=expected_cols)
    raw_pred = float(model.predict(X_scaled)[0])
    if not math.isfinite(raw_pred):
        raise ValueError("Model produced non-finite prediction.")

    bounded_pred = int(round(max(0.0, min(500.0, raw_pred))))
    forecast_ts = latest_utc + timedelta(hours=1)
    model_name = "Google NAQI Linear Regression (+1h Experimental)"

    log_google_forecast(
        input_utc=latest_utc,
        target_utc=forecast_ts,
        raw_pred=raw_pred,
        bounded_pred=bounded_pred,
        model_name=model_name,
        log_col=log_collection,
    )

    return {
        "city": "Ghaziabad",
        "horizon_hours": 1,
        "input_timestamp": latest_utc.isoformat(),
        "forecast_timestamp": forecast_ts.isoformat(),
        "predicted_naqi_raw": round(raw_pred, 4),
        "predicted_naqi": bounded_pred,
        "raw_prediction": round(raw_pred, 4),
        "category": _naqi_category(bounded_pred),
        "model_name": model_name,
        "source": "Google Air Quality API – NAQI (IN)",
        "experimental": True,
        "data_quality": "Experimental 30-day winter model using google_air_quality_history.",
        "warning": "Experimental model forecast; not an official CPCB station reading.",
    }
