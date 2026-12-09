"""Mocked unit tests for backend/app/services/ghaziabad_aqi_service.py."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ghaziabad_aqi_service import get_ghaziabad_aqi_overview  # noqa: E402


def _mock_gov_response(records: list[dict]) -> MagicMock:
    resp = MagicMock()
    resp.raise_for_status.return_value = None
    resp.json.return_value = {"records": records}
    return resp


def _mock_waqi_station(station_id: str, name: str, aqi, obs_dt: datetime) -> dict:
    return {
        "station_id": station_id,
        "station_name": name,
        "aqi": aqi,
        "dominant_pollutant": "pm25",
        "observation_timestamp": obs_dt.isoformat(),
        "data_freshness": {"age_minutes": 60.0, "is_fresh": True, "freshness_limit_hours": 4},
        "attributions": [{"name": "CPCB"}, {"name": "WAQI"}],
    }


class TestGhaziabadAqiService(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)
        self.fresh_dt = self.now - timedelta(hours=1)

    @patch("app.services.ghaziabad_aqi_service._fetch_station_reading")
    @patch("app.services.ghaziabad_aqi_service.get_current_aqi")
    @patch("app.services.ghaziabad_aqi_service.requests.get")
    def test_successful_official_cpcb_aqi_retrieval(self, mock_get, mock_model, mock_waqi):
        mock_get.return_value = _mock_gov_response(
            [{"city": "Ghaziabad", "city_aqi": 195, "last_update": "2026-12-09 15:00:00"}]
        )
        mock_model.return_value = {"aqi_status": "available", "aqi": 86, "aqi_category": "Satisfactory"}
        mock_waqi.side_effect = [
            _mock_waqi_station("@12435", "Indirapuram", 89, self.fresh_dt),
            _mock_waqi_station("@12452", "Loni", 104, self.fresh_dt),
            _mock_waqi_station("@11317", "Vasundhara", 108, self.fresh_dt),
            _mock_waqi_station("@11899", "Sanjay Nagar", 79, self.fresh_dt),
        ]

        res = get_ghaziabad_aqi_overview(
            data_gov_api_key="gov-key", waqi_token="waqi-tok", now_utc=self.now, bypass_cache=True
        )
        self.assertEqual(res["official_cpcb_aqi"]["status"], "available")
        self.assertEqual(res["official_cpcb_aqi"]["aqi"], 195)
        self.assertEqual(res["official_cpcb_aqi"]["aqi_scale"], "Official CPCB AQI")
        self.assertEqual(res["individual_area_stations"]["available_count"], 4)
        self.assertEqual(res["individual_area_stations"]["aqi_scale"], "US EPA AQI (WAQI)")

    @patch("app.services.ghaziabad_aqi_service._fetch_station_reading")
    @patch("app.services.ghaziabad_aqi_service.get_current_aqi")
    @patch("app.services.ghaziabad_aqi_service.requests.get")
    def test_official_cpcb_unavailable_and_model_estimate_available(self, mock_get, mock_model, mock_waqi):
        mock_get.return_value = _mock_gov_response([])
        mock_model.return_value = {
            "aqi_status": "available",
            "aqi": 86,
            "aqi_category": "Satisfactory",
            "dominant_pollutant": "O3",
            "latest_observation_timestamp": "2026-12-09T07:00:00",
        }
        mock_waqi.side_effect = [
            _mock_waqi_station("@12435", "Indirapuram", 89, self.fresh_dt),
            ValueError("Stale observation (5.00h old, limit is 4h)"),
            _mock_waqi_station("@11317", "Vasundhara", 108, self.fresh_dt),
            ValueError("Missing AQI value ('-')"),
        ]

        res = get_ghaziabad_aqi_overview(
            data_gov_api_key="gov-key", waqi_token="waqi-tok", now_utc=self.now, bypass_cache=True
        )
        self.assertEqual(res["official_cpcb_aqi"]["status"], "official_aqi_unavailable")
        self.assertIsNone(res["official_cpcb_aqi"]["aqi"])
        self.assertEqual(res["model_based_cpcb_estimate"]["status"], "available")
        self.assertEqual(res["model_based_cpcb_estimate"]["aqi"], 86)
        self.assertFalse(res["model_based_cpcb_estimate"]["is_official_cpcb"])
        self.assertEqual(res["model_based_cpcb_estimate"]["aqi_scale"], "Model-based CPCB-scale AQI estimate")
        self.assertEqual(res["individual_area_stations"]["available_count"], 2)
        self.assertEqual(len(res["individual_area_stations"]["excluded_stations"]), 2)

    @patch("app.services.ghaziabad_aqi_service._fetch_station_reading")
    @patch("app.services.ghaziabad_aqi_service.get_current_aqi")
    @patch("app.services.ghaziabad_aqi_service.requests.get")
    def test_official_api_timeout(self, mock_get, mock_model, mock_waqi):
        mock_get.side_effect = requests.Timeout("timed out")
        mock_model.return_value = {"aqi_status": "available", "aqi": 86}
        mock_waqi.side_effect = [
            _mock_waqi_station("@12435", "Indirapuram", 89, self.fresh_dt),
            _mock_waqi_station("@12452", "Loni", 104, self.fresh_dt),
            _mock_waqi_station("@11317", "Vasundhara", 108, self.fresh_dt),
            _mock_waqi_station("@11899", "Sanjay Nagar", 79, self.fresh_dt),
        ]

        res = get_ghaziabad_aqi_overview(
            data_gov_api_key="gov-key", waqi_token="waqi-tok", now_utc=self.now, bypass_cache=True
        )
        self.assertEqual(res["official_cpcb_aqi"]["status"], "official_aqi_unavailable")
        self.assertIn("timed out", res["official_cpcb_aqi"]["reason"])


if __name__ == "__main__":
    unittest.main()
