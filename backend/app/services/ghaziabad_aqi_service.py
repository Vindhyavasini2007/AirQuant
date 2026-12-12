"""Unified Ghaziabad AQI service keeping Official CPCB, Model-based CPCB, and WAQI US EPA AQI separate."""

from datetime import datetime, timezone
import time
import requests

from app.config import DATA_GOV_API_KEY, WAQI_TOKEN
from app.services.aqi_service import get_current_aqi
from app.services.google_air_quality import get_google_air_quality
from app.services.waqi_service import _fetch_station_reading, _safe_waqi_error


DATA_GOV_CPCB_URL = "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"
OFFICIAL_TIMEOUT_SECONDS = 12
CACHE_TTL_SECONDS = 300

GHAZIABAD_WAQI_STATIONS = [
    ("@12435", "Indirapuram"),
    ("@12452", "Loni"),
    ("@11317", "Vasundhara"),
    ("@11899", "Sanjay Nagar"),
]

_cache: dict[str, object] = {"expires_at": 0.0, "payload": None}


def _fetch_official_cpcb_aqi(api_key: str, now_utc: datetime) -> dict:
    """
    Attempt to retrieve an official city-level CPCB AQI for Ghaziabad from data.gov.in.

    Returns status='official_aqi_unavailable' if no API key is configured, the request
    times out/fails, or no city-level CPCB AQI record is available.
    """
    fetched_iso = now_utc.isoformat()
    base_unavailable = {
        "status": "official_aqi_unavailable",
        "city": "Ghaziabad",
        "aqi": None,
        "aqi_scale": "Official CPCB AQI",
        "source": "data.gov.in / CPCB",
        "reporting_timestamp": None,
        "last_fetched_timestamp": fetched_iso,
    }

    if not api_key:
        return {
            **base_unavailable,
            "reason": "DATA_GOV_API_KEY is not configured; official CPCB feed not queried.",
        }

    try:
        resp = requests.get(
            DATA_GOV_CPCB_URL,
            params={
                "api-key": api_key,
                "format": "json",
                "limit": 20,
                "filters[city]": "Ghaziabad",
            },
            timeout=OFFICIAL_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        payload = resp.json()
    except requests.Timeout:
        return {
            **base_unavailable,
            "reason": f"Official CPCB API timed out after {OFFICIAL_TIMEOUT_SECONDS}s.",
        }
    except Exception as exc:
        return {
            **base_unavailable,
            "reason": f"Official CPCB API unavailable: {type(exc).__name__}",
        }

    records = payload.get("records") or []
    for rec in records:
        raw_aqi = rec.get("city_aqi") or rec.get("aqi")
        if raw_aqi is not None:
            try:
                aqi_val = float(raw_aqi)
            except (TypeError, ValueError):
                continue
            return {
                "status": "available",
                "city": "Ghaziabad",
                "aqi": int(aqi_val) if aqi_val.is_integer() else round(aqi_val, 2),
                "aqi_scale": "Official CPCB AQI",
                "source": "data.gov.in / CPCB",
                "reporting_timestamp": rec.get("last_update") or rec.get("reporting_timestamp"),
                "last_fetched_timestamp": fetched_iso,
                "freshness": "official_reported",
            }

    return {
        **base_unavailable,
        "reason": "Official data.gov.in CPCB resource did not return a city-level AQI value.",
    }


def _fetch_model_estimate() -> dict:
    """Fetch the existing Open-Meteo CAMS/ECMWF model-based CPCB-scale AQI estimate."""
    try:
        est = get_current_aqi(city="Ghaziabad")
        return {
            "status": est.get("aqi_status", "unavailable"),
            "city": "Ghaziabad",
            "aqi": est.get("aqi"),
            "aqi_category": est.get("aqi_category"),
            "dominant_pollutant": est.get("dominant_pollutant"),
            "aqi_scale": "Model-based CPCB-scale AQI estimate",
            "is_official_cpcb": False,
            "source": est.get("source", "open_meteo_cams"),
            "data_quality": est.get(
                "data_quality",
                "model_based_estimate (CAMS/ECMWF; not official CPCB station measurement)",
            ),
            "observation_timestamp": est.get("latest_observation_timestamp"),
        }
    except Exception as exc:
        return {
            "status": "unavailable",
            "city": "Ghaziabad",
            "aqi": None,
            "aqi_scale": "Model-based CPCB-scale AQI estimate",
            "is_official_cpcb": False,
            "error": str(exc),
        }


def _fetch_waqi_area_stations(waqi_token: str, now_utc: datetime) -> dict:
    """Fetch the 4 Ghaziabad WAQI stations separately, excluding stale/invalid readings."""
    stations: list[dict] = []
    excluded: list[dict] = []

    for station_id, area_name in GHAZIABAD_WAQI_STATIONS:
        try:
            reading = _fetch_station_reading(station_id, waqi_token, now_utc)
            stations.append(
                {
                    "station_id": station_id,
                    "area_name": area_name,
                    "station_name": reading["station_name"],
                    "aqi": reading["aqi"],
                    "aqi_scale": "US EPA AQI (WAQI)",
                    "dominant_pollutant": reading["dominant_pollutant"],
                    "observation_timestamp": reading["observation_timestamp"],
                    "data_freshness": reading["data_freshness"],
                    "source": "waqi",
                    "attributions": reading["attributions"],
                }
            )
        except Exception as exc:
            excluded.append(
                {
                    "station_id": station_id,
                    "area_name": area_name,
                    "reason": _safe_waqi_error(exc),
                }
            )

    return {
        "aqi_scale": "US EPA AQI (WAQI)",
        "note": "Individual station readings on US EPA AQI scale; not combined with CPCB-scale values.",
        "available_count": len(stations),
        "stations": stations,
        "excluded_stations": excluded,
    }


def get_ghaziabad_aqi_overview(
    data_gov_api_key: str | None = None,
    waqi_token: str | None = None,
    google_api_key: str | None = None,
    now_utc: datetime | None = None,
    bypass_cache: bool = False,
) -> dict:
    """Return Official CPCB, Google Air Quality, Model-based CPCB, and WAQI area stations separately."""
    now_mono = time.monotonic()
    if not bypass_cache and _cache["payload"] is not None and now_mono < float(_cache["expires_at"]):
        return _cache["payload"]  # type: ignore[return-value]

    current_utc = now_utc or datetime.now(timezone.utc)
    resolved_gov_key = (data_gov_api_key if data_gov_api_key is not None else DATA_GOV_API_KEY).strip()
    resolved_waqi_token = (waqi_token if waqi_token is not None else WAQI_TOKEN).strip()

    result = {
        "city": "Ghaziabad",
        "official_cpcb_aqi": _fetch_official_cpcb_aqi(resolved_gov_key, current_utc),
        "google_air_quality": get_google_air_quality(api_key=google_api_key, bypass_cache=bypass_cache),
        "model_based_cpcb_estimate": _fetch_model_estimate(),
        "individual_area_stations": _fetch_waqi_area_stations(resolved_waqi_token, current_utc),
    }

    if not bypass_cache:
        _cache["payload"] = result
        _cache["expires_at"] = now_mono + CACHE_TTL_SECONDS

    return result
