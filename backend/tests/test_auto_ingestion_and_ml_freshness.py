"""Mocked unit tests for auto_ingestion.py and ML input freshness check."""

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.auto_ingestion import (  # noqa: E402
    auto_ingestion_loop,
    get_ingestion_status,
    run_ingestion_once,
)
from app.services.ml_service import generate_forecast  # noqa: E402


def _make_48h_records(latest_dt: datetime) -> list[dict]:
    records = []
    for i in range(48):
        ts = latest_dt - timedelta(hours=47 - i)
        records.append(
            {
                "city": "Ghaziabad",
                "timestamp": ts,
                "source": "open_meteo_cams",
                "data_quality": "model_based_estimate",
                "pollutants": {
                    "PM2.5": 40.0,
                    "PM10": 80.0,
                    "NO2": 20.0,
                    "SO2": 10.0,
                    "CO": 0.6,
                    "O3": 35.0,
                },
            }
        )
    return records


class TestAutoIngestionAndMlFreshness(unittest.TestCase):
    @patch("app.services.auto_ingestion.ingest_ghaziabad_open_meteo")
    def test_initial_ingestion_success(self, mock_ingest):
        mock_ingest.return_value = {
            "fetched_record_count": 72,
            "inserted_count": 5,
            "latest_observation_timestamp": "2026-12-10T15:00:00",
        }
        summary = asyncio.run(run_ingestion_once())
        self.assertIsNotNone(summary)
        st = get_ingestion_status()
        self.assertTrue(st["healthy"])
        self.assertEqual(st["last_fetched_count"], 72)
        self.assertEqual(st["last_inserted_count"], 5)
        self.assertIsNone(st["last_error"])

    @patch("app.services.auto_ingestion.ingest_ghaziabad_open_meteo")
    def test_ingestion_failure_handled_safely(self, mock_ingest):
        mock_ingest.side_effect = RuntimeError("Open-Meteo timeout")
        summary = asyncio.run(run_ingestion_once())
        self.assertIsNone(summary)
        st = get_ingestion_status()
        self.assertFalse(st["healthy"])
        self.assertIn("RuntimeError", st["last_error"])

    @patch("app.services.auto_ingestion.asyncio.sleep")
    @patch("app.services.auto_ingestion.ingest_ghaziabad_open_meteo")
    def test_hourly_loop_schedules_repeatedly(self, mock_ingest, mock_sleep):
        mock_ingest.return_value = {"fetched_record_count": 72, "inserted_count": 1}
        mock_sleep.side_effect = [None, asyncio.CancelledError()]

        async def _run():
            with self.assertRaises(asyncio.CancelledError):
                await auto_ingestion_loop(interval_seconds=3600)

        asyncio.run(_run())
        self.assertEqual(mock_ingest.call_count, 2)
        mock_sleep.assert_called_with(3600)

    @patch("app.services.ml_service.get_recent_aqi_readings")
    @patch("app.services.ml_service.get_predictor")
    def test_stale_ml_input_rejected(self, mock_get_pred, mock_get_recent):
        mock_get_pred.return_value = MagicMock()
        stale_latest = datetime.now(timezone.utc) - timedelta(hours=3)
        mock_get_recent.return_value = _make_48h_records(stale_latest)

        with self.assertRaises(ValueError) as ctx:
            generate_forecast(horizon_hours=1)
        self.assertIn("Stale ML input data", str(ctx.exception))

    @patch("app.services.ml_service.get_recent_aqi_readings")
    @patch("app.services.ml_service.get_predictor")
    def test_fresh_48h_ml_input_succeeds(self, mock_get_pred, mock_get_recent):
        mock_pred = MagicMock()
        mock_pred.predict_from_history.return_value = {
            "history_rows_used": 48,
            "next_1h": {
                "horizon_hours": 1,
                "forecast_origin": "2026-12-10 15:00:00",
                "target_timestamp": "2026-12-10 16:00:00",
                "display_predictions": {"AQI": 120, "PM2.5": 42.0, "PM10": 82.0, "NO2": 21.0, "SO2": 11.0, "CO": 0.61, "O3": 36.0},
                "raw_predictions": {"AQI": 120.2},
                "aqi_category": "Moderate",
                "raw_aqi_category": "Moderate",
                "warnings": [],
                "has_warnings": False,
            },
        }
        mock_get_pred.return_value = mock_pred
        fresh_latest = datetime.now(timezone.utc) - timedelta(minutes=30)
        mock_get_recent.return_value = _make_48h_records(fresh_latest)

        res = generate_forecast(horizon_hours=1)
        self.assertEqual(res["predicted_aqi"], 120)
        self.assertEqual(res["history_rows_used"], 48)


if __name__ == "__main__":
    unittest.main()
