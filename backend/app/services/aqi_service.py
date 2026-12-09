"""Current and historical AQI service reusing src/aqi_calculation.py."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.aqi_calculation import calculate_cpcb_aqi  # noqa: E402
from app.services.aqi_storage import get_recent_aqi_readings  # noqa: E402
from app.services.ml_service import build_history_dataframe  # noqa: E402


POLLUTANT_UNITS: dict[str, str] = {
    "PM2.5": "µg/m³",
    "PM10": "µg/m³",
    "NO2": "µg/m³",
    "SO2": "µg/m³",
    "CO": "mg/m³",
    "O3": "µg/m³",
}
POLLUTANT_KEYS = ("PM2.5", "PM10", "NO2", "SO2", "CO", "O3")


def get_current_aqi(city: str = "Ghaziabad") -> dict[str, Any]:
    """Compute current CPCB AQI from the latest 24h MongoDB readings without inventing data."""
    records = get_recent_aqi_readings(limit=24, city=city)
    if not records:
        return {
            "city": city,
            "aqi_status": "unavailable",
            "detail": f"No observations found in MongoDB for '{city}'.",
            "latest_observation_timestamp": None,
            "aqi": None,
            "aqi_category": "Insufficient Data",
            "dominant_pollutant": None,
            "pollutants": None,
            "units": POLLUTANT_UNITS,
            "source": None,
            "data_quality": None,
            "last_updated": None,
        }

    df = build_history_dataframe(records)
    aqi_df = calculate_cpcb_aqi(df)
    latest_row = aqi_df.iloc[-1]
    latest_doc = records[-1]

    aqi_valid = bool(latest_row["AQI_valid"])
    aqi_val = int(round(float(latest_row["AQI"]))) if aqi_valid and pd.notna(latest_row["AQI"]) else None
    dom_pol = str(latest_row["Dominant_Pollutant"]) if aqi_valid and latest_row["Dominant_Pollutant"] != "None" else None

    return {
        "city": city,
        "aqi_status": "available" if aqi_valid else "unavailable",
        "latest_observation_timestamp": latest_doc["timestamp"].isoformat(),
        "aqi": aqi_val,
        "aqi_category": str(latest_row["AQI_Category"]),
        "dominant_pollutant": dom_pol,
        "pollutants": {k: round(float(latest_doc["pollutants"][k]), 4) for k in POLLUTANT_KEYS},
        "units": POLLUTANT_UNITS,
        "source": latest_doc.get("source"),
        "data_quality": latest_doc.get("data_quality"),
        "last_updated": latest_doc["timestamp"].isoformat(),
    }


def get_aqi_history(hours: int = 24, city: str = "Ghaziabad") -> dict[str, Any]:
    """Return chronological historical AQI and pollutant records for the past `hours`."""
    # Fetch 24 extra hours so CPCB 24h rolling averages have full lookback for early rows
    records = get_recent_aqi_readings(limit=hours + 24, city=city)
    if not records:
        return {
            "city": city,
            "hours_requested": hours,
            "count": 0,
            "units": POLLUTANT_UNITS,
            "source": None,
            "data_quality": None,
            "records": [],
        }

    df = build_history_dataframe(records)
    aqi_df = calculate_cpcb_aqi(df)

    tail_len = min(hours, len(aqi_df))
    aqi_tail = aqi_df.tail(tail_len).reset_index(drop=True)
    docs_tail = records[-tail_len:]

    history_items: list[dict[str, Any]] = []
    for idx, doc in enumerate(docs_tail):
        row = aqi_tail.iloc[idx]
        aqi_valid = bool(row["AQI_valid"])
        aqi_val = int(round(float(row["AQI"]))) if aqi_valid and pd.notna(row["AQI"]) else None
        history_items.append(
            {
                "timestamp": doc["timestamp"].isoformat(),
                "aqi": aqi_val,
                "aqi_category": str(row["AQI_Category"]),
                "pollutants": {k: round(float(doc["pollutants"][k]), 4) for k in POLLUTANT_KEYS},
            }
        )

    latest_doc = docs_tail[-1]
    return {
        "city": city,
        "hours_requested": hours,
        "count": len(history_items),
        "units": POLLUTANT_UNITS,
        "source": latest_doc.get("source"),
        "data_quality": latest_doc.get("data_quality"),
        "records": history_items,
    }
