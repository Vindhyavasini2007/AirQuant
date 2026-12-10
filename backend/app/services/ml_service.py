"""ML prediction service integrating AirQuantPredictor with MongoDB and FastAPI."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from typing import Any
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.predict import AirQuantPredictor, REQUIRED_INPUT_COLUMNS  # noqa: E402
from app.services.aqi_storage import get_recent_aqi_readings  # noqa: E402


REQUIRED_HISTORY_ROWS = 48
MAX_ML_INPUT_AGE_HOURS = 2
logger = logging.getLogger("airquant.ml_service")
_predictor: AirQuantPredictor | None = None


def init_predictor() -> AirQuantPredictor:
    """Load AirQuantPredictor once at application startup."""
    global _predictor
    _predictor = AirQuantPredictor()
    return _predictor


def get_predictor() -> AirQuantPredictor:
    """Return the startup-loaded AirQuantPredictor instance."""
    if _predictor is None:
        raise RuntimeError("ML predictor is not initialized.")
    return _predictor


def get_ml_status() -> dict[str, Any]:
    """Return ML predictor readiness metadata."""
    if _predictor is None:
        return {"loaded": False, "detail": "ML predictor not initialized."}
    return {
        "loaded": True,
        "models": ["linear_regression_1h.joblib", "linear_regression_24h.joblib"],
        "scalers": ["scaler_1h.joblib", "scaler_24h.joblib"],
        "feature_count": len(_predictor.feature_order_1h),
    }


def build_history_dataframe(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert chronological MongoDB AQI records into the exact DataFrame expected by src/predict.py."""
    rows: list[dict[str, Any]] = []
    for doc in records:
        ts = doc["timestamp"]
        pollutants = doc["pollutants"]
        rows.append(
            {
                "hour_ending": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "PM2.5": pollutants["PM2.5"],
                "PM10": pollutants["PM10"],
                "NO2": pollutants["NO2"],
                "SO2": pollutants["SO2"],
                "CO": pollutants["CO"],
                "O3": pollutants["O3"],
            }
        )
    return pd.DataFrame(rows, columns=REQUIRED_INPUT_COLUMNS)


def generate_forecast(horizon_hours: int, city: str = "Ghaziabad") -> dict[str, Any]:
    """Fetch >=48 recent hourly readings from MongoDB and run AirQuantPredictor."""
    if horizon_hours not in (1, 24):
        raise ValueError(f"Unsupported forecast horizon: {horizon_hours}. Expected 1 or 24.")

    predictor = get_predictor()
    records = get_recent_aqi_readings(limit=REQUIRED_HISTORY_ROWS, city=city)
    if len(records) < REQUIRED_HISTORY_ROWS:
        raise ValueError(
            f"Insufficient valid history for '{city}': found {len(records)} hourly records, "
            f"but at least {REQUIRED_HISTORY_ROWS} consecutive hourly records are required."
        )

    latest_ts = records[-1].get("timestamp")
    if isinstance(latest_ts, datetime):
        latest_utc = latest_ts.replace(tzinfo=timezone.utc) if latest_ts.tzinfo is None else latest_ts.astimezone(timezone.utc)
        age_hours = (datetime.now(timezone.utc) - latest_utc).total_seconds() / 3600.0
        if age_hours > MAX_ML_INPUT_AGE_HOURS:
            logger.warning(
                "ML input stale for '%s': latest=%s (%.2fh old, limit=%dh)",
                city,
                latest_utc.isoformat(),
                age_hours,
                MAX_ML_INPUT_AGE_HOURS,
            )
            raise ValueError(
                f"Stale ML input data for '{city}': latest observation is {age_hours:.2f}h old "
                f"(maximum allowed is {MAX_ML_INPUT_AGE_HOURS}h)."
            )
        logger.info("ML input freshness OK for '%s': %.2fh old.", city, age_hours)

    history_df = build_history_dataframe(records)
    prediction_result = predictor.predict_from_history(history_df)

    horizon_key = "next_1h" if horizon_hours == 1 else "next_24h"
    horizon_data = prediction_result[horizon_key]
    latest_doc = records[-1]

    return {
        "city": city,
        "horizon_hours": horizon_data["horizon_hours"],
        "forecast_origin": horizon_data["forecast_origin"],
        "target_timestamp": horizon_data["target_timestamp"],
        "model_name": f"Linear Regression (+{horizon_hours}h)",
        "source": latest_doc.get("source"),
        "data_quality": latest_doc.get("data_quality"),
        "history_rows_used": prediction_result["history_rows_used"],
        "predicted_aqi": horizon_data["display_predictions"]["AQI"],
        "aqi_category": horizon_data["aqi_category"],
        "predicted_pollutants": {
            k: v for k, v in horizon_data["display_predictions"].items() if k != "AQI"
        },
        "raw_predictions": horizon_data["raw_predictions"],
        "raw_aqi_category": horizon_data["raw_aqi_category"],
        "warnings": horizon_data["warnings"],
        "has_warnings": horizon_data["has_warnings"],
    }
