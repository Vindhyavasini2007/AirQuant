"""Open-Meteo Air Quality API ingestion service for Ghaziabad."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any
import requests

from app.db import ensure_aqi_indexes
from app.services.aqi_storage import save_aqi_reading


OPEN_METEO_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
GHAZIABAD_LAT = 28.6692
GHAZIABAD_LON = 77.4538
CITY_NAME = "Ghaziabad"
SOURCE_NAME = "open_meteo_cams"
DATA_QUALITY_LABEL = "model_based_estimate (CAMS/ECMWF; not official CPCB station measurement)"

HOURLY_VARIABLES = (
    "pm2_5,pm10,nitrogen_dioxide,sulphur_dioxide,carbon_monoxide,ozone"
)


class IngestionUpstreamError(RuntimeError):
    """Raised when the upstream Open-Meteo API fails or returns invalid data."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


def _parse_utc_timestamp(ts_str: str) -> datetime:
    """Parse an ISO timestamp string from Open-Meteo into a UTC-aware datetime."""
    dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def fetch_open_meteo_hourly(past_days: int = 3, timeout_sec: int = 15) -> dict[str, Any]:
    """Fetch hourly air-quality data for Ghaziabad from Open-Meteo."""
    params = {
        "latitude": GHAZIABAD_LAT,
        "longitude": GHAZIABAD_LON,
        "hourly": HOURLY_VARIABLES,
        "past_days": past_days,
        "forecast_days": 1,
        "timezone": "UTC",
    }
    try:
        resp = requests.get(OPEN_METEO_AQ_URL, params=params, timeout=timeout_sec)
        resp.raise_for_status()
        payload = resp.json()
    except requests.Timeout as exc:
        raise IngestionUpstreamError("Open-Meteo API request timed out.", status_code=504) from exc
    except requests.RequestException as exc:
        raise IngestionUpstreamError(f"Open-Meteo API request failed: {exc}", status_code=502) from exc
    except ValueError as exc:
        raise IngestionUpstreamError("Open-Meteo API returned invalid JSON.", status_code=502) from exc

    if not isinstance(payload, dict) or "hourly" not in payload:
        raise IngestionUpstreamError("Open-Meteo response missing 'hourly' payload.", status_code=502)
    return payload


def ingest_ghaziabad_open_meteo(past_days: int = 3) -> dict[str, Any]:
    """Fetch, strictly validate, and store past/current Open-Meteo hourly observations."""
    payload = fetch_open_meteo_hourly(past_days=past_days)
    hourly = payload["hourly"]

    required_api_fields = [
        "time",
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
        "sulphur_dioxide",
        "carbon_monoxide",
        "ozone",
    ]
    missing_fields = [f for f in required_api_fields if f not in hourly]
    if missing_fields:
        raise IngestionUpstreamError(
            f"Open-Meteo response missing required hourly fields: {missing_fields}",
            status_code=502,
        )

    times = hourly["time"]
    n_fetched = len(times)
    now_utc = datetime.now(timezone.utc)

    valid_records: list[dict[str, Any]] = []
    skipped_invalid_or_future = 0

    for i in range(n_fetched):
        try:
            ts_utc = _parse_utc_timestamp(str(times[i]))
        except ValueError:
            skipped_invalid_or_future += 1
            continue

        # Never store future forecast values as observations
        if ts_utc > now_utc:
            skipped_invalid_or_future += 1
            continue

        raw_values = {
            "PM2.5": hourly["pm2_5"][i],
            "PM10": hourly["pm10"][i],
            "NO2": hourly["nitrogen_dioxide"][i],
            "SO2": hourly["sulphur_dioxide"][i],
            "CO_ugm3": hourly["carbon_monoxide"][i],
            "O3": hourly["ozone"][i],
        }

        if any(v is None for v in raw_values.values()):
            skipped_invalid_or_future += 1
            continue

        try:
            pollutants = {
                "PM2.5": float(raw_values["PM2.5"]),
                "PM10": float(raw_values["PM10"]),
                "NO2": float(raw_values["NO2"]),
                "SO2": float(raw_values["SO2"]),
                "CO": float(raw_values["CO_ugm3"]) / 1000.0,  # ug/m^3 -> mg/m^3
                "O3": float(raw_values["O3"]),
            }
        except (TypeError, ValueError):
            skipped_invalid_or_future += 1
            continue

        if any((not math.isfinite(v) or v < 0) for v in pollutants.values()):
            skipped_invalid_or_future += 1
            continue

        valid_records.append(
            {
                "city": CITY_NAME,
                "timestamp": ts_utc,
                "source": SOURCE_NAME,
                "data_quality": DATA_QUALITY_LABEL,
                "pollutants": pollutants,
                "aqi": None,
                "category": None,
            }
        )

    valid_records.sort(key=lambda r: r["timestamp"])

    ensure_aqi_indexes()
    inserted_count = 0
    duplicate_skipped_count = 0

    for rec in valid_records:
        try:
            save_aqi_reading(rec)
            inserted_count += 1
        except ValueError:
            # Duplicate (city, timestamp) — preserve existing record without overwriting
            duplicate_skipped_count += 1

    latest_ts = valid_records[-1]["timestamp"].isoformat() if valid_records else None

    return {
        "source": SOURCE_NAME,
        "city": CITY_NAME,
        "fetched_record_count": n_fetched,
        "valid_record_count": len(valid_records),
        "inserted_count": inserted_count,
        "skipped_count": skipped_invalid_or_future + duplicate_skipped_count,
        "latest_observation_timestamp": latest_ts,
        "data_quality": DATA_QUALITY_LABEL,
    }
