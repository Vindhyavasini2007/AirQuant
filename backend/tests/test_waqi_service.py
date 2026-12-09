"""Mocked unit tests for backend/app/services/waqi_service.py."""

from datetime import datetime, timedelta, timezone
import sys
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.waqi_service import get_waqi_current_aqi  # noqa: E402


def _make_waqi_response(station_name: str, aqi, obs_dt: datetime, dom: str = "pm25") -> MagicMock:
    resp = MagicMock()
    resp.raise_for_status.return_value = None
    resp.json.return_value = {
        "status": "ok",
        "data": {
            "aqi": aqi,
            "dominentpol": dom,
            "city": {"name": station_name},
            "time": {"iso": obs_dt.isoformat()},
            "attributions": [
                {"name": "CPCB - India Central Pollution Control Board", "url": "https://cpcb.nic.in/"},
                {"name": "World Air Quality Index Project", "url": "https://waqi.info/"},
            ],
        },
    }
    return resp


class TestWaqiService(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)
        self.fresh_dt = self.now - timedelta(hours=3, minutes=30)
        self.stale_dt = self.now - timedelta(hours=5)

    @patch("app.services.waqi_service.requests.get")
    def test_primary_success(self, mock_get):
        mock_get.return_value = _make_waqi_response("Indirapuram, Ghaziabad, India", 110, self.fresh_dt)
        result = get_waqi_current_aqi(token="test-token", now_utc=self.now)

        self.assertEqual(result["status"], "available")
        self.assertEqual(result["station_id"], "@12435")
        self.assertEqual(result["station_name"], "Indirapuram, Ghaziabad, India")
        self.assertEqual(result["aqi"], 110)
        self.assertEqual(result["aqi_scale"], "US EPA AQI")
        self.assertEqual(result["dominant_pollutant"], "pm25")
        self.assertFalse(result["fallback_used"])
        self.assertTrue(result["data_freshness"]["is_fresh"])
        self.assertEqual(mock_get.call_count, 1)

    @patch("app.services.waqi_service.requests.get")
    def test_fallback_to_loni_on_primary_network_error(self, mock_get):
        mock_get.side_effect = [
            ConnectionError("Network unreachable"),
            _make_waqi_response("Loni, Ghaziabad, India", 128, self.fresh_dt),
        ]
        result = get_waqi_current_aqi(token="test-token", now_utc=self.now)

        self.assertEqual(result["status"], "available")
        self.assertEqual(result["station_id"], "@12452")
        self.assertEqual(result["aqi"], 128)
        self.assertTrue(result["fallback_used"])
        self.assertIn("@12435", result["primary_error"])

    @patch("app.services.waqi_service.requests.get")
    def test_stale_primary_falls_back_to_loni(self, mock_get):
        mock_get.side_effect = [
            _make_waqi_response("Indirapuram, Ghaziabad, India", 110, self.stale_dt),
            _make_waqi_response("Loni, Ghaziabad, India", 128, self.fresh_dt),
        ]
        result = get_waqi_current_aqi(token="test-token", now_utc=self.now)

        self.assertEqual(result["status"], "available")
        self.assertEqual(result["station_id"], "@12452")
        self.assertTrue(result["fallback_used"])
        self.assertIn("Stale observation", result["primary_error"])

    @patch("app.services.waqi_service.requests.get")
    def test_missing_aqi_falls_back_to_loni(self, mock_get):
        mock_get.side_effect = [
            _make_waqi_response("Indirapuram, Ghaziabad, India", "-", self.fresh_dt),
            _make_waqi_response("Loni, Ghaziabad, India", 128, self.fresh_dt),
        ]
        result = get_waqi_current_aqi(token="test-token", now_utc=self.now)

        self.assertEqual(result["status"], "available")
        self.assertEqual(result["station_id"], "@12452")
        self.assertTrue(result["fallback_used"])
        self.assertIn("Missing AQI", result["primary_error"])

    @patch("app.services.waqi_service.get_current_aqi")
    @patch("app.services.waqi_service.requests.get")
    def test_both_stations_unavailable_uses_model_fallback(self, mock_get, mock_model_current):
        mock_get.side_effect = [
            _make_waqi_response("Indirapuram, Ghaziabad, India", "-", self.fresh_dt),
            _make_waqi_response("Loni, Ghaziabad, India", 128, self.stale_dt),
        ]
        mock_model_current.return_value = {
            "status": "available",
            "aqi": 215,
            "source": "open_meteo_cams",
        }
        result = get_waqi_current_aqi(token="test-token", now_utc=self.now)

        self.assertEqual(result["status"], "fallback_model_estimate")
        self.assertEqual(result["source"], "open_meteo_cams")
        self.assertEqual(result["source_type"], "model_based_estimate_fallback")
        self.assertEqual(len(result["waqi_unavailable_reasons"]), 2)
        self.assertEqual(result["model_estimate"]["aqi"], 215)


if __name__ == "__main__":
    unittest.main()
