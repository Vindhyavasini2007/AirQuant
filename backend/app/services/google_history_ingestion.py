"""Separate ingestion pipeline for Google Air Quality API 30-day hourly history."""

from datetime import datetime, timezone
import logging
import math
import time
from typing import Any
from pymongo import ASCENDING
from pymongo.collection import Collection
import requests

from app.config import GOOGLE_AIR_QUALITY_API_KEY
from app.db import get_database

logger = logging.getLogger("airquant.google_history_ingestion")

GOOGLE_HISTORY_URL = "https://airquality.googleapis.com/v1/history:lookup"
GOOGLE_HISTORY_COLLECTION = "google_air_quality_history"
LOCATION_ID = "Ghaziabad"
GHAZIABAD_LAT = 28.6692
GHAZIABAD_LON = 77.4538
REQUEST_TIMEOUT_SECONDS = 15

POLLUTANT_CODE_MAP = {
    "pm25": "PM2.5",
    "pm10": "PM10",
    "no2": "NO2",
    "so2": "SO2",
    "co": "CO",
    "o3": "O3",
}


def _finite_number(value: Any) -> float | None:
    """Return a finite numeric value, or None for missing/invalid input."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _has_complete_values(record: dict[str, Any]) -> bool:
    """Check NAQI and all six required pollutant values, independent of metadata flags."""
    if _finite_number(record.get("naqi_in")) is None:
        return False
    pollutants = record.get("pollutants")
    if not isinstance(pollutants, dict):
        return False
    return all(
        isinstance(pollutants.get(name), dict)
        and _finite_number(pollutants[name].get("value")) is not None
        for name in POLLUTANT_CODE_MAP.values()
    )


def get_google_history_collection() -> Collection:
    """Return the dedicated google_air_quality_history MongoDB collection."""
    return get_database()[GOOGLE_HISTORY_COLLECTION]


def ensure_google_history_indexes(collection: Collection | None = None) -> list[str]:
    """Create unique (location_id, timestamp) index to prevent duplicate hourly records."""
    target = collection if collection is not None else get_google_history_collection()
    idx1 = target.create_index([("timestamp", ASCENDING)], name="idx_google_timestamp")
    idx2 = target.create_index(
        [("location_id", ASCENDING), ("timestamp", ASCENDING)],
        unique=True,
        name="uniq_google_location_timestamp",
    )
    return [idx1, idx2]


def _parse_hour_record(hour_info: dict[str, Any]) -> dict[str, Any]:
    """Parse one Google history:lookup hoursInfo item without inventing missing values."""
    dt_str = hour_info.get("dateTime")
    if not isinstance(dt_str, str) or not dt_str.strip():
        raise ValueError("Missing dateTime in hoursInfo item")
    obs_dt = datetime.fromisoformat(dt_str.strip().replace("Z", "+00:00")).astimezone(timezone.utc)

    indexes = {
        idx.get("code"): idx
        for idx in (hour_info.get("indexes") or [])
        if isinstance(idx, dict) and idx.get("code")
    }
    uaqi_obj = indexes.get("uaqi") or {}
    naqi_obj = indexes.get("ind_cpcb") or {}

    universal_aqi = uaqi_obj.get("aqi")
    naqi_in = _finite_number(naqi_obj.get("aqi"))
    dominant_pollutant = naqi_obj.get("dominantPollutant") or uaqi_obj.get("dominantPollutant")

    raw_pols = {
        p.get("code"): p.get("concentration") or {}
        for p in (hour_info.get("pollutants") or [])
        if isinstance(p, dict) and p.get("code")
    }

    pollutants: dict[str, dict[str, Any]] = {}
    missing_fields: list[str] = []
    if naqi_in is None:
        missing_fields.append("ind_cpcb")

    for g_code, std_name in POLLUTANT_CODE_MAP.items():
        conc = raw_pols.get(g_code)
        val = conc.get("value") if isinstance(conc, dict) else None
        units = conc.get("units") if isinstance(conc, dict) else None
        finite_val = _finite_number(val)
        if finite_val is not None:
            pollutants[std_name] = {"value": finite_val, "units": units}
        else:
            pollutants[std_name] = {"value": None, "units": units}
            missing_fields.append(std_name)

    is_complete = len(missing_fields) == 0
    return {
        "location_id": LOCATION_ID,
        "latitude": GHAZIABAD_LAT,
        "longitude": GHAZIABAD_LON,
        "timestamp": obs_dt,
        "universal_aqi": universal_aqi,
        "naqi_in": naqi_in,
        "dominant_pollutant": dominant_pollutant,
        "pollutants": pollutants,
        "is_complete": is_complete,
        "missing_fields": missing_fields,
        "data_quality": "complete" if is_complete else "incomplete",
        "source": "google_air_quality_history",
    }


def ingest_google_air_quality_history(
    api_key: str | None = None,
    hours: int = 720,
    collection: Collection | None = None,
    max_retries: int = 3,
    retry_base_delay: float = 1.0,
) -> dict[str, Any]:
    """Fetch paginated Google Air Quality history with retries and safely upsert into MongoDB."""
    resolved_key = (api_key if api_key is not None else GOOGLE_AIR_QUALITY_API_KEY).strip()
    if not resolved_key:
        raise ValueError("GOOGLE_AIR_QUALITY_API_KEY is not configured.")

    target_col = collection if collection is not None else get_google_history_collection()
    ensure_google_history_indexes(target_col)

    all_records: list[dict[str, Any]] = []
    failed_pages: list[dict[str, Any]] = []
    page_token: str | None = None
    pages_fetched = 0

    while pages_fetched < 20:
        payload: dict[str, Any] = {
            "location": {"latitude": GHAZIABAD_LAT, "longitude": GHAZIABAD_LON},
            "hours": hours,
            "pageSize": 100,
            "extraComputations": ["LOCAL_AQI", "POLLUTANT_CONCENTRATION"],
            "languageCode": "en",
        }
        if page_token:
            payload["pageToken"] = page_token

        body = None
        last_err: str | None = None
        for attempt in range(1, max_retries + 1):
            try:
                resp = requests.post(
                    GOOGLE_HISTORY_URL,
                    params={"key": resolved_key},
                    json=payload,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
                resp.raise_for_status()
                body = resp.json()
                last_err = None
                break
            except Exception as exc:
                last_err = type(exc).__name__
                logger.warning(
                    "Google history page %d attempt %d/%d failed: %s",
                    pages_fetched + 1,
                    attempt,
                    max_retries,
                    last_err,
                )
                if attempt < max_retries:
                    time.sleep(retry_base_delay * (2 ** (attempt - 1)))

        if body is None:
            failed_pages.append({"page": pages_fetched + 1, "error": last_err or "UnknownError"})
            break

        pages_fetched += 1
        for item in body.get("hoursInfo") or []:
            try:
                all_records.append(_parse_hour_record(item))
            except Exception as exc:
                logger.warning("Skipping invalid Google history item: %s", exc)

        page_token = body.get("nextPageToken")
        if not page_token:
            break
        time.sleep(0.25)

    inserted_count = 0
    updated_count = 0
    skipped_count = 0
    complete_count = 0
    incomplete_count = 0

    for doc in all_records:
        if doc["is_complete"]:
            complete_count += 1
        else:
            incomplete_count += 1

        existing = target_col.find_one(
            {"location_id": doc["location_id"], "timestamp": doc["timestamp"]}
        )
        if existing is None:
            target_col.insert_one(doc)
            inserted_count += 1
        elif not _has_complete_values(doc):
            skipped_count += 1
            continue
        else:
            target_col.update_one(
                {"_id": existing["_id"]},
                {"$set": doc},
            )
            updated_count += 1

    timestamps = sorted(d["timestamp"] for d in all_records)
    date_range = (
        {"start": timestamps[0].isoformat(), "end": timestamps[-1].isoformat()}
        if timestamps
        else None
    )

    return {
        "source": "google_air_quality_history",
        "collection": GOOGLE_HISTORY_COLLECTION,
        "location_id": LOCATION_ID,
        "pages_fetched": pages_fetched,
        "failed_pages": failed_pages,
        "backfill_complete": len(failed_pages) == 0 and len(all_records) > 0,
        "records_fetched": len(all_records),
        "records_inserted": inserted_count,
        "records_updated": updated_count,
        "records_skipped": skipped_count,
        "complete_records": complete_count,
        "incomplete_records": incomplete_count,
        "date_range": date_range,
    }
