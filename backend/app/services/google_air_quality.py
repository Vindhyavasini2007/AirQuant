"""Google Air Quality API service for Ghaziabad (separate from Official CPCB & WAQI)."""

from datetime import datetime, timezone
import threading
import time
import requests

from app.config import GOOGLE_AIR_QUALITY_API_KEY


GOOGLE_AQ_URL = "https://airquality.googleapis.com/v1/currentConditions:lookup"
GHAZIABAD_LAT = 28.6692
GHAZIABAD_LON = 77.4538
REQUEST_TIMEOUT_SECONDS = 10
CACHE_TTL_SECONDS = 1800
NEGATIVE_CACHE_TTL_SECONDS = 1800

_cache: dict[str, object] = {"expires_at": 0.0, "payload": None}
_negative_cache: dict[str, object] = {"expires_at": 0.0, "payload": None}
_request_condition = threading.Condition()
_request_in_flight = False
_request_generation = 0
_last_request_result: dict | None = None


def _unavailable(reason: str) -> dict:
    return {
        "status": "unavailable",
        "city": "Ghaziabad",
        "source": "google_air_quality_api",
        "label": "Google Air Quality API – NAQI (IN)",
        "is_official_cpcb": False,
        "reason": reason,
    }


def _request_google_air_quality(resolved_key: str) -> tuple[dict, int | None]:
    """Make one Google request and return its payload plus an optional cache TTL."""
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
            return _unavailable(
                f"Google Air Quality API authentication/key error (HTTP {resp.status_code})."
            ), None
        if resp.status_code == 429:
            unavailable = _unavailable(
                "Google Air Quality API quota/rate limit exceeded (HTTP 429)."
            )
            unavailable["cache_fetched_at"] = datetime.now(timezone.utc).isoformat()
            return unavailable, NEGATIVE_CACHE_TTL_SECONDS
        resp.raise_for_status()
        data = resp.json()
    except requests.Timeout:
        return _unavailable(
            f"Google Air Quality API timed out after {REQUEST_TIMEOUT_SECONDS}s."
        ), None
    except Exception as exc:
        return _unavailable(
            f"Google Air Quality API request failed: {type(exc).__name__}"
        ), None

    indexes = {idx.get("code"): idx for idx in (data.get("indexes") or []) if isinstance(idx, dict)}
    uaqi = indexes.get("uaqi")
    ind_cpcb = indexes.get("ind_cpcb")

    if not ind_cpcb:
        return _unavailable(
            "Google Air Quality API response did not include ind_cpcb (NAQI IN) index."
        ), None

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
        # Keep Google's observation time intact; this is when AirQuant fetched it.
        "cache_fetched_at": datetime.now(timezone.utc).isoformat(),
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

    return result, CACHE_TTL_SECONDS


def _cache_response(cache: dict[str, object]) -> dict:
    """Copy a cached response while preserving its original timestamps."""
    return dict(cache["payload"])  # type: ignore[arg-type]


def _store_response(cache: dict[str, object], payload: dict, ttl_seconds: int) -> dict:
    stored_at = time.monotonic()
    cached_payload = dict(payload)
    cache.update(
        payload=cached_payload,
        expires_at=stored_at + ttl_seconds,
    )
    return cached_payload


def get_google_air_quality(
    api_key: str | None = None,
    bypass_cache: bool = False,
) -> dict:
    """Fetch current Ghaziabad air quality with caching and single-flight requests."""
    global _request_in_flight, _request_generation, _last_request_result

    resolved_key = (api_key if api_key is not None else GOOGLE_AIR_QUALITY_API_KEY).strip()
    if not resolved_key:
        return _unavailable("GOOGLE_AIR_QUALITY_API_KEY is not configured.")

    with _request_condition:
        now_mono = time.monotonic()
        if not bypass_cache:
            if _cache["payload"] is not None and now_mono < float(_cache["expires_at"]):
                return _cache_response(_cache)
            if (
                _negative_cache["payload"] is not None
                and now_mono < float(_negative_cache["expires_at"])
            ):
                return _cache_response(_negative_cache)

        if _request_in_flight:
            joined_generation = _request_generation
            while _request_in_flight and _request_generation == joined_generation:
                _request_condition.wait()
            if _request_generation != joined_generation and _last_request_result is not None:
                return dict(_last_request_result)

        _request_in_flight = True

    result: dict
    cache_ttl: int | None
    try:
        result, cache_ttl = _request_google_air_quality(resolved_key)
    except Exception as exc:
        result, cache_ttl = (
            _unavailable(f"Google Air Quality API request failed: {type(exc).__name__}"),
            None,
        )

    with _request_condition:
        if result.get("status") == "available" and cache_ttl is not None:
            if not bypass_cache:
                result = _store_response(_cache, result, cache_ttl)
                _negative_cache.update(payload=None, expires_at=0.0)
        elif cache_ttl is not None:
            result = _store_response(_negative_cache, result, cache_ttl)

        _last_request_result = dict(result)
        _request_generation += 1
        _request_in_flight = False
        _request_condition.notify_all()

    return result
