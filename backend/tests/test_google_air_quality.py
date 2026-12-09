"""Mocked unit tests for backend/app/services/google_air_quality.py."""

from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ghaziabad_aqi_service import get_ghaziabad_aqi_overview  # noqa: E402
from app.services.google_air_quality import get_google_air_quality  # noqa: E402


def _mock_google_resp(status_code=200, json_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.raise_for_status.return_value = None
    resp.json.return_value = json_data or {}
    return resp


class TestGoogleAirQuality(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
