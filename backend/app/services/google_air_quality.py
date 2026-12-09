"""Google Air Quality API service for Ghaziabad (separate from Official CPCB & WAQI)."""

import time
import requests

from app.config import GOOGLE_AIR_QUALITY_API_KEY


GOOGLE_AQ_URL = "https://airquality.googleapis.com/v1/currentConditions:lookup"
GHAZIABAD_LAT = 28.6692
GHAZIABAD_LON = 77.4538
REQUEST_TIMEOUT_SECONDS = 10
CACHE_TTL_SECONDS = 300

_cache: dict[str, object] = {"expires_at": 0.0, "payload": None}


def _unavailable(reason: str) -> dict:
    return {
        "status": "unavailable",
        "city": "Ghaziabad",
        "source": "google_air_quality_api",
        "label": "Google Air Quality API – NAQI (IN)",
        "is_official_cpcb": False,
        "reason": reason,
    }


def get_google_air_quality(
    api_key: str | None = None,
    bypass_cache: bool = False,
) -> dict:
    """Fetch current Ghaziabad air quality from Google Air Quality API."""
    now_mono = time.monotonic()
    if not bypass_cache and _cache["payload"] is not None and now_mono < float(_cache["expires_at"]):
        return _cache["payload"]  # type: ignore[return-value]

    resolved_key = (api_key if api_key is not None else GOOGLE_AIR_QUALITY_API_KEY).strip()
    if not resolved_key:
        return _unavailable("GOOGLE_AIR_QUALITY_API_KEY is not configured.")

    body = {
        "location": {"latitude": GHAZIABAD_LAT, "longitude": GHAZIABAD_LON},
        "universalAqi": True,
        "extraComputations": [
            "LOCAL_AQI",
            "POLLUTANT_CONCENTRATION",
            "DOMINANT_POLLUTANT_CONCENTRATION",
            "POLLUTANT_ADDITIONAL_INFO",
        ],
        "languageCode": "en",
    }

    try:
        resp = requests.post(
            GOOGLE_AQ_URL,
            params={"key": resolved_key},
            json=body,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        if resp.status_code in (400, 401, 403):
            return _unavailable(f"Google Air Quality API authentication/key error (HTTP {resp.status_code}).")
        if resp.status_code == 429:
            return _unavailable("Google Air Quality API quota/rate limit exceeded (HTTP 429).")
        resp.raise_for_status()
        data = resp.json()
    except requests.Timeout:
        return _unavailable(f"Google Air Quality API timed out after {REQUEST_TIMEOUT_SECONDS}s.")
    except Exception as exc:
        return _unavailable(f"Google Air Quality API request failed: {type(exc).__name__}")

    indexes = {idx.get("code"): idx for idx in (data.get("indexes") or []) if isinstance(idx, dict)}
    uaqi = indexes.get("uaqi")
    ind_cpcb = indexes.get("ind_cpcb")

    if not ind_cpcb:
        return _unavailable("Google Air Quality API response did not include ind_cpcb (NAQI IN) index.")

    pollutants = {}
    for p in data.get("pollutants") or []:
        if not isinstance(p, dict) or not p.get("code"):
            continue
        conc = p.get("concentration") or {}
        pollutants[p["code"]] = {
            "display_name": p.get("displayName", p["code"].upper()),
            "value": conc.get("value"),
            "units": conc.get("units"),
        }

    result = {
        "status": "available",
        "city": "Ghaziabad",
        "source": "google_air_quality_api",
        "label": "Google Air Quality API – NAQI (IN)",
        "is_official_cpcb": False,
        "data_quality": "Google modeled/interpolated air quality data; not an official CPCB station reading.",
        "observation_timestamp": data.get("dateTime"),
        "region_code": data.get("regionCode"),
        "naqi_in": {
            "code": "ind_cpcb",
            "display_name": ind_cpcb.get("displayName", "NAQI (IN)"),
            "aqi": ind_cpcb.get("aqi"),
            "category": ind_cpcb.get("category"),
            "dominant_pollutant": ind_cpcb.get("dominantPollutant"),
        },
        "universal_aqi": (
            {
                "code": "uaqi",
                "display_name": uaqi.get("displayName", "Universal AQI"),
                "aqi": uaqi.get("aqi"),
                "category": uaqi.get("category"),
                "dominant_pollutant": uaqi.get("dominantPollutant"),
            }
            if uaqi
            else None
        ),
        "pollutants": pollutants,
    }

    if not bypass_cache:
        _cache["payload"] = result
        _cache["expires_at"] = now_mono + CACHE_TTL_SECONDS

    return result
