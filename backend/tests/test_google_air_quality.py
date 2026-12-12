"""Mocked unit tests for backend/app/services/google_air_quality.py."""

from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import threading
import unittest
import time
from unittest.mock import MagicMock, patch
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ghaziabad_aqi_service import get_ghaziabad_aqi_overview  # noqa: E402
from app.services import google_air_quality as google_air_quality_service  # noqa: E402
from app.services.google_air_quality import get_google_air_quality  # noqa: E402


def _mock_google_resp(status_code=200, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.raise_for_status.return_value = None
    resp.json.return_value = json_data or {}
    return resp


def _valid_google_payload(aqi=112):
    return {
        "dateTime": "2026-12-09T11:00:00Z",
        "regionCode": "in",
        "indexes": [
            {"code": "uaqi", "displayName": "Universal AQI", "aqi": 43, "category": "Moderate"},
            {"code": "ind_cpcb", "displayName": "NAQI (IN)", "aqi": aqi, "category": "Moderate"},
        ],
        "pollutants": [
            {"code": "pm25", "displayName": "PM2.5", "concentration": {"value": 25.38, "units": "MICROGRAMS_PER_CUBIC_METER"}},
        ],
    }


def _reset_google_caches():
    with google_air_quality_service._request_condition:
        google_air_quality_service._cache.update(payload=None, expires_at=0.0)
        google_air_quality_service._negative_cache.update(payload=None, expires_at=0.0)
        google_air_quality_service._request_in_flight = False
        google_air_quality_service._request_generation = 0
        google_air_quality_service._last_request_result = None


class TestGoogleAirQuality(unittest.TestCase):
    def setUp(self):
        _reset_google_caches()

    @patch("app.services.google_air_quality.requests.post")
    def test_successful_google_response(self, mock_post):
        mock_post.return_value = _mock_google_resp(
            200,
            {
                "dateTime": "2026-12-09T11:00:00Z",
                "regionCode": "in",
                "indexes": [
                    {"code": "uaqi", "displayName": "Universal AQI", "aqi": 43, "category": "Moderate air quality", "dominantPollutant": "pm10"},
                    {"code": "ind_cpcb", "displayName": "NAQI (IN)", "aqi": 112, "category": "Moderate air quality", "dominantPollutant": "pm10"},
                ],
                "pollutants": [
                    {"code": "pm25", "displayName": "PM2.5", "concentration": {"value": 25.38, "units": "MICROGRAMS_PER_CUBIC_METER"}},
                    {"code": "co", "displayName": "CO", "concentration": {"value": 379.63, "units": "PARTS_PER_BILLION"}},
                ],
            },
        )
        res = get_google_air_quality(api_key="secret-test-key", bypass_cache=True)
        self.assertEqual(res["status"], "available")
        self.assertEqual(res["label"], "Google Air Quality API – NAQI (IN)")
        self.assertFalse(res["is_official_cpcb"])
        self.assertEqual(res["naqi_in"]["aqi"], 112)
        self.assertEqual(res["universal_aqi"]["aqi"], 43)
        self.assertEqual(res["pollutants"]["co"]["units"], "PARTS_PER_BILLION")
        self.assertNotIn("secret-test-key", str(res))

    @patch("app.services.google_air_quality.requests.post")
    def test_missing_ind_cpcb_index(self, mock_post):
        mock_post.return_value = _mock_google_resp(
            200,
            {"dateTime": "2026-12-09T11:00:00Z", "indexes": [{"code": "uaqi", "aqi": 43}]},
        )
        res = get_google_air_quality(api_key="secret-test-key", bypass_cache=True)
        self.assertEqual(res["status"], "unavailable")
        self.assertIn("ind_cpcb", res["reason"])

    @patch("app.services.google_air_quality.requests.post")
    def test_google_api_timeout(self, mock_post):
        mock_post.side_effect = requests.Timeout("timed out")
        res = get_google_air_quality(api_key="secret-test-key", bypass_cache=True)
        self.assertEqual(res["status"], "unavailable")
        self.assertIn("timed out", res["reason"])
        self.assertNotIn("secret-test-key", str(res))

    @patch("app.services.google_air_quality.requests.post")
    def test_invalid_api_key_auth_error(self, mock_post):
        mock_post.return_value = _mock_google_resp(403, {"error": {"message": "API key invalid"}})
        res = get_google_air_quality(api_key="secret-test-key", bypass_cache=True)
        self.assertEqual(res["status"], "unavailable")
        self.assertIn("403", res["reason"])
        self.assertNotIn("secret-test-key", str(res))

    @patch("app.services.ghaziabad_aqi_service._fetch_station_reading")
    @patch("app.services.ghaziabad_aqi_service.get_current_aqi")
    @patch("app.services.google_air_quality.requests.post")
    def test_google_unavailable_other_sources_still_work(self, mock_post, mock_model, mock_waqi):
        mock_post.side_effect = requests.Timeout("timed out")
        mock_model.return_value = {"aqi_status": "available", "aqi": 86, "aqi_category": "Satisfactory"}
        mock_waqi.side_effect = ValueError("stale")

        overview = get_ghaziabad_aqi_overview(
            data_gov_api_key="", waqi_token="tok", google_api_key="secret-test-key", bypass_cache=True
        )
        self.assertEqual(overview["official_cpcb_aqi"]["status"], "official_aqi_unavailable")
        self.assertEqual(overview["google_air_quality"]["status"], "unavailable")
        self.assertEqual(overview["model_based_cpcb_estimate"]["status"], "available")
        self.assertIn("individual_area_stations", overview)


class TestGoogleAirQualityCache(unittest.TestCase):
    def setUp(self):
        _reset_google_caches()

    @patch("app.services.google_air_quality.requests.post")
    def test_successful_response_is_cached_with_separate_timestamps(self, mock_post):
        mock_post.return_value = _mock_google_resp(200, _valid_google_payload())

        first = get_google_air_quality(api_key="test-key")
        second = get_google_air_quality(api_key="test-key")

        self.assertEqual(mock_post.call_count, 1)
        self.assertEqual(first["status"], "available")
        self.assertEqual(second["status"], "available")
        self.assertEqual(second["observation_timestamp"], "2026-12-09T11:00:00Z")
        self.assertNotEqual(second["observation_timestamp"], second["cache_fetched_at"])
        datetime.fromisoformat(second["cache_fetched_at"])
        for key in (
            "status", "city", "source", "label", "is_official_cpcb", "data_quality",
            "observation_timestamp", "region_code", "naqi_in", "universal_aqi", "pollutants",
        ):
            self.assertIn(key, second)

    @patch("app.services.google_air_quality.requests.post")
    def test_simultaneous_requests_share_one_google_request(self, mock_post):
        def slow_google_request(*_args, **_kwargs):
            time.sleep(0.1)
            return _mock_google_resp(200, _valid_google_payload())

        mock_post.side_effect = slow_google_request
        barrier = threading.Barrier(8)

        def fetch():
            barrier.wait()
            return get_google_air_quality(api_key="test-key")

        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(lambda _index: fetch(), range(8)))

        self.assertEqual(mock_post.call_count, 1)
        self.assertTrue(all(result["status"] == "available" for result in results))
        self.assertTrue(all(result["naqi_in"]["aqi"] == 112 for result in results))

    @patch("app.services.google_air_quality.requests.post")
    def test_http_429_is_negative_cached(self, mock_post):
        mock_post.return_value = _mock_google_resp(429, {"error": {"message": "quota exceeded"}})

        first = get_google_air_quality(api_key="test-key")
        second = get_google_air_quality(api_key="test-key")

        self.assertEqual(mock_post.call_count, 1)
        self.assertEqual(first["status"], "unavailable")
        self.assertEqual(first["reason"], "Google Air Quality API quota/rate limit exceeded (HTTP 429).")
        self.assertEqual(second["reason"], first["reason"])
        self.assertIn("cache_fetched_at", second)

    @patch("app.services.google_air_quality.requests.post")
    def test_success_cache_expires_after_30_minutes(self, mock_post):
        mock_post.side_effect = [
            _mock_google_resp(200, _valid_google_payload(112)),
            _mock_google_resp(200, _valid_google_payload(118)),
        ]
        clock = [100.0]

        with patch("app.services.google_air_quality.time.monotonic", side_effect=lambda: clock[0]):
            first = get_google_air_quality(api_key="test-key")
            clock[0] = 1899.9
            cached = get_google_air_quality(api_key="test-key")
            self.assertEqual(cached["naqi_in"]["aqi"], first["naqi_in"]["aqi"])
            self.assertEqual(mock_post.call_count, 1)

            clock[0] = 1900.0
            expired = get_google_air_quality(api_key="test-key")

        self.assertEqual(mock_post.call_count, 2)
        self.assertEqual(expired["naqi_in"]["aqi"], 118)

    @patch("app.services.google_air_quality.requests.post")
    def test_429_negative_cache_expires_after_30_minutes(self, mock_post):
        mock_post.side_effect = [
            _mock_google_resp(429, {"error": {"message": "quota exceeded"}}),
            _mock_google_resp(200, _valid_google_payload(109)),
        ]
        clock = [50.0]

        with patch("app.services.google_air_quality.time.monotonic", side_effect=lambda: clock[0]):
            first = get_google_air_quality(api_key="test-key")
            clock[0] = 1849.9
            cached = get_google_air_quality(api_key="test-key")
            self.assertEqual(cached["status"], "unavailable")
            self.assertEqual(mock_post.call_count, 1)

            clock[0] = 1850.0
            retried = get_google_air_quality(api_key="test-key")

        self.assertEqual(first["status"], "unavailable")
        self.assertEqual(mock_post.call_count, 2)
        self.assertEqual(retried["status"], "available")
        self.assertEqual(retried["naqi_in"]["aqi"], 109)


if __name__ == "__main__":
    unittest.main()
