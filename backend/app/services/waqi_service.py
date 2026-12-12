"""WAQI current station AQI service for Ghaziabad (US EPA AQI scale)."""

from datetime import datetime, timezone
import math
import re
import requests

from app.config import WAQI_TOKEN
from app.services.aqi_service import get_current_aqi


WAQI_BASE_URL = "https://api.waqi.info/feed"
PRIMARY_STATION_ID = "@12435"  # Indirapuram, Ghaziabad, India
FALLBACK_STATION_ID = "@12452"  # Loni, Ghaziabad, India
FRESHNESS_LIMIT_HOURS = 4
FRESHNESS_LIMIT_SECONDS = FRESHNESS_LIMIT_HOURS * 3600
REQUEST_TIMEOUT_SECONDS = 10


def _safe_waqi_error(exc: Exception) -> str:
    """Return a useful WAQI error label without forwarding upstream request details."""
    if isinstance(exc, requests.exceptions.SSLError):
        return "WAQI TLS connection failed"
    if isinstance(exc, requests.Timeout):
        return "WAQI request timed out"
    if isinstance(exc, requests.ConnectionError):
        return "WAQI connection failed"
    if isinstance(exc, requests.HTTPError):
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        if isinstance(status_code, int):
            return f"WAQI request failed with HTTP status {status_code}"
        return "WAQI HTTP request failed"
    if isinstance(exc, requests.RequestException):
        return "WAQI request failed"

    # These are locally generated validation messages. Preserve them for the UI,
    # while replacing arbitrary text (which could contain an upstream URL/token).
    message = str(exc)
    safe_messages = {
        "WAQI_TOKEN is not configured",
        "Missing or invalid observation timestamp",
        "Missing or non-numeric AQI value",
        "Missing AQI value ('-')",
        "Unsupported AQI value type",
        "Non-finite or negative AQI value",
        "Observation timestamp is in the future",
    }
    if message in safe_messages:
        return message
    if re.fullmatch(r"Stale observation \([0-9]+\.[0-9]{2}h old, limit is [0-9]+h\)", message):
        return message
    if message.startswith("WAQI API returned status="):
        return "WAQI API returned a non-ok status"
    return "WAQI station response is invalid or unavailable"


def _parse_observation_time(time_obj: dict) -> datetime:
    """Parse WAQI observation timestamp into a UTC-aware datetime."""
    iso_str = time_obj.get("iso")
    if isinstance(iso_str, str) and iso_str.strip():
        dt = datetime.fromisoformat(iso_str.strip().replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    unix_ts = time_obj.get("v")
    if isinstance(unix_ts, (int, float)) and not isinstance(unix_ts, bool):
        return datetime.fromtimestamp(unix_ts, tz=timezone.utc)

    raise ValueError("Missing or invalid observation timestamp")


def _parse_numeric_aqi(raw_aqi: object) -> float:
    """Validate that WAQI AQI is numeric (reject '-', None, booleans, NaN/Inf)."""
    if isinstance(raw_aqi, bool) or raw_aqi is None:
        raise ValueError("Missing or non-numeric AQI value")
    if isinstance(raw_aqi, str):
        stripped = raw_aqi.strip()
        if not stripped or stripped == "-":
            raise ValueError("Missing AQI value ('-')")
        value = float(stripped)
    elif isinstance(raw_aqi, (int, float)):
        value = float(raw_aqi)
    else:
        raise ValueError("Unsupported AQI value type")

    if not math.isfinite(value) or value < 0:
        raise ValueError("Non-finite or negative AQI value")
    return value


def _fetch_station_reading(station_id: str, token: str, now_utc: datetime) -> dict:
    """Fetch and validate a single WAQI station feed."""
    if not token:
        raise ValueError("WAQI_TOKEN is not configured")

    url = f"{WAQI_BASE_URL}/{station_id}/"
    response = requests.get(url, params={"token": token}, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    payload = response.json()

    if payload.get("status") != "ok":
        raise ValueError(f"WAQI API returned status={payload.get('status')!r}")

    data = payload.get("data") or {}
    aqi_value = _parse_numeric_aqi(data.get("aqi"))
    obs_dt = _parse_observation_time(data.get("time") or {})

    age_seconds = (now_utc - obs_dt).total_seconds()
    if age_seconds > FRESHNESS_LIMIT_SECONDS:
        raise ValueError(
            f"Stale observation ({age_seconds / 3600:.2f}h old, limit is {FRESHNESS_LIMIT_HOURS}h)"
        )
    if age_seconds < -300:
        raise ValueError("Observation timestamp is in the future")

    attributions = [
        {"name": item.get("name"), "url": item.get("url")}
        for item in (data.get("attributions") or [])
        if isinstance(item, dict) and item.get("name")
    ]

    return {
        "status": "available",
        "city": "Ghaziabad",
        "station_id": station_id,
        "station_name": (data.get("city") or {}).get("name", station_id),
        "aqi": int(aqi_value) if aqi_value.is_integer() else round(aqi_value, 2),
        "aqi_scale": "US EPA AQI",
        "dominant_pollutant": data.get("dominentpol"),
        "observation_timestamp": obs_dt.isoformat(),
        "data_freshness": {
            "age_minutes": round(max(0.0, age_seconds) / 60.0, 1),
            "is_fresh": True,
            "freshness_limit_hours": FRESHNESS_LIMIT_HOURS,
        },
        "attributions": attributions,
        "source": "waqi",
        "source_type": "station_measurement_via_waqi",
    }


def get_waqi_current_aqi(
    token: str | None = None,
    now_utc: datetime | None = None,
) -> dict:
    """
    Fetch current Ghaziabad AQI from WAQI (Indirapuram @12435 primary, Loni @12452 fallback).

    If both WAQI stations fail, return missing/non-numeric AQI, or are stale (>3h),
    fall back to the existing Open-Meteo model-based estimate.
    """
    resolved_token = (token if token is not None else WAQI_TOKEN).strip()
    current_utc = now_utc or datetime.now(timezone.utc)
    errors: list[str] = []

    for idx, station_id in enumerate((PRIMARY_STATION_ID, FALLBACK_STATION_ID)):
        try:
            result = _fetch_station_reading(station_id, resolved_token, current_utc)
            result["fallback_used"] = idx > 0
            if errors:
                result["primary_error"] = errors[0]
            return result
        except Exception as exc:
            errors.append(f"{station_id}: {_safe_waqi_error(exc)}")

    # Both WAQI stations unavailable -> fall back to existing Open-Meteo model-based estimate
    try:
        model_fallback = get_current_aqi(city="Ghaziabad")
    except Exception as exc:
        model_fallback = {"status": "unavailable", "error": str(exc)}

    return {
        "status": "fallback_model_estimate",
        "city": "Ghaziabad",
        "source": "open_meteo_cams",
        "source_type": "model_based_estimate_fallback",
        "waqi_unavailable_reasons": errors,
        "model_estimate": model_fallback,
    }
