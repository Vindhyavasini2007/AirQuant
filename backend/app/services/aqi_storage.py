"""Reusable MongoDB storage and query service for AirQuant AQI readings."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any
from pymongo import ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.db import get_aqi_readings_collection


REQUIRED_POLLUTANTS = ("PM2.5", "PM10", "NO2", "SO2", "CO", "O3")


def _normalize_utc_datetime(value: datetime | str) -> datetime:
    """Convert a datetime or ISO string into a timezone-aware UTC datetime."""
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    elif isinstance(value, datetime):
        parsed = value
    else:
        raise TypeError(f"timestamp must be datetime or ISO string, got {type(value).__name__}")

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def validate_reading_document(reading: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize an AQI reading document before MongoDB insertion."""
    if not isinstance(reading, dict):
        raise TypeError(f"reading must be a dict, got {type(reading).__name__}")

    city = str(reading.get("city", "")).strip()
    source = str(reading.get("source", "")).strip()
    if not city:
        raise ValueError("reading['city'] must be a non-empty string.")
    if not source:
        raise ValueError("reading['source'] must be a non-empty string.")

    if "timestamp" not in reading or reading["timestamp"] is None:
        raise ValueError("reading['timestamp'] is required.")
    ts_utc = _normalize_utc_datetime(reading["timestamp"])

    pollutants_raw = reading.get("pollutants")
    if not isinstance(pollutants_raw, dict):
        raise ValueError("reading['pollutants'] must be a dict containing all 6 pollutants.")

    pollutants_clean: dict[str, float] = {}
    for key in REQUIRED_POLLUTANTS:
        if key not in pollutants_raw or pollutants_raw[key] is None:
            raise ValueError(f"Missing required pollutant '{key}' in reading['pollutants'].")
        raw_val = pollutants_raw[key]
        if isinstance(raw_val, bool):
            raise ValueError(f"Pollutant '{key}' cannot be boolean.")
        val = float(raw_val)
        if not math.isfinite(val) or val < 0:
            raise ValueError(f"Pollutant '{key}' must be a finite non-negative number (got {raw_val}).")
        pollutants_clean[key] = val

    aqi_val = reading.get("aqi")
    if aqi_val is not None:
        if isinstance(aqi_val, bool):
            raise ValueError("reading['aqi'] cannot be boolean.")
        aqi_val = float(aqi_val)
        if not math.isfinite(aqi_val) or aqi_val < 0 or aqi_val > 500:
            raise ValueError(f"reading['aqi'] must be between 0 and 500 (got {aqi_val}).")

    category = reading.get("category")
    if category is not None:
        category = str(category).strip() or None

    doc = {
        "city": city,
        "timestamp": ts_utc,
        "source": source,
        "pollutants": pollutants_clean,
        "aqi": aqi_val,
        "category": category,
    }
    if reading.get("data_quality") is not None:
        doc["data_quality"] = str(reading["data_quality"]).strip()
    return doc


def save_aqi_reading(reading: dict[str, Any], collection: Collection | None = None) -> str:
    """Validate and insert one AQI reading into MongoDB, returning its inserted ID."""
    doc = validate_reading_document(reading)
    target = collection if collection is not None else get_aqi_readings_collection()
    try:
        result = target.insert_one(doc)
        return str(result.inserted_id)
    except DuplicateKeyError as exc:
        raise ValueError(
            f"Duplicate reading for city='{doc['city']}' at timestamp='{doc['timestamp'].isoformat()}'."
        ) from exc
    except PyMongoError as exc:
        raise RuntimeError(f"Failed to save AQI reading: {exc}") from exc


def get_latest_aqi_reading(
    city: str = "Ghaziabad", collection: Collection | None = None
) -> dict[str, Any] | None:
    """Fetch the most recent AQI reading for a city."""
    target = collection if collection is not None else get_aqi_readings_collection()
    try:
        doc = target.find_one({"city": city}, sort=[("timestamp", DESCENDING)])
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        return doc
    except PyMongoError as exc:
        raise RuntimeError(f"Failed to fetch latest AQI reading: {exc}") from exc


def get_recent_aqi_readings(
    limit: int = 48, city: str = "Ghaziabad", collection: Collection | None = None
) -> list[dict[str, Any]]:
    """Fetch the most recent `limit` readings for a city in chronological order."""
    if limit <= 0:
        raise ValueError("limit must be a positive integer.")
    target = collection if collection is not None else get_aqi_readings_collection()
    try:
        cursor = target.find({"city": city}).sort("timestamp", DESCENDING).limit(limit)
        docs = list(cursor)
        docs.reverse()  # Convert newest-first query to chronological (oldest-first)
        for doc in docs:
            if "_id" in doc:
                doc["_id"] = str(doc["_id"])
        return docs
    except PyMongoError as exc:
        raise RuntimeError(f"Failed to fetch recent AQI readings: {exc}") from exc


def get_aqi_readings_by_range(
    start_time: datetime | str,
    end_time: datetime | str,
    city: str = "Ghaziabad",
    collection: Collection | None = None,
) -> list[dict[str, Any]]:
    """Fetch readings for a city within [start_time, end_time] in chronological order."""
    start_utc = _normalize_utc_datetime(start_time)
    end_utc = _normalize_utc_datetime(end_time)
    if start_utc > end_utc:
        raise ValueError("start_time must be <= end_time.")

    target = collection if collection is not None else get_aqi_readings_collection()
    try:
        cursor = target.find(
            {"city": city, "timestamp": {"$gte": start_utc, "$lte": end_utc}}
        ).sort("timestamp", ASCENDING)
        docs = list(cursor)
        for doc in docs:
            if "_id" in doc:
                doc["_id"] = str(doc["_id"])
        return docs
    except PyMongoError as exc:
        raise RuntimeError(f"Failed to fetch AQI readings by range: {exc}") from exc
