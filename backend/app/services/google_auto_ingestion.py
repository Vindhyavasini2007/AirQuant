"""Background scheduler for automatic hourly Google Air Quality history ingestion."""

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any

from app.services.google_history_ingestion import ingest_google_air_quality_history

logger = logging.getLogger("airquant.google_auto_ingestion")

GOOGLE_INGESTION_INTERVAL_SECONDS = 3600  # 60 minutes
_google_ingestion_lock = asyncio.Lock()

_status: dict[str, Any] = {
    "healthy": None,
    "is_running": False,
    "last_attempt": None,
    "last_success": None,
    "records_fetched": None,
    "records_inserted": None,
    "records_updated": None,
    "records_failed": 0,
    "latest_observation_timestamp": None,
    "last_error": None,
}


def get_google_ingestion_status() -> dict[str, Any]:
    """Return a copy of the latest Google automatic ingestion status."""
    return dict(_status)


async def run_google_ingestion_once(hours: int = 48) -> dict[str, Any] | None:
    """Run one Google history ingestion cycle safely without overlapping."""
    if _google_ingestion_lock.locked():
        logger.info("Automatic Google ingestion skipped: previous run still in progress.")
        return None

    async with _google_ingestion_lock:
        _status["is_running"] = True
        _status["last_attempt"] = datetime.now(timezone.utc).isoformat()
        logger.info("Automatic Google Air Quality history ingestion started.")
        try:
            summary = await asyncio.to_thread(ingest_google_air_quality_history, None, hours)
            failed_pages = summary.get("failed_pages") or []
            _status["healthy"] = len(failed_pages) == 0
            _status["last_success"] = datetime.now(timezone.utc).isoformat()
            _status["records_fetched"] = summary.get("records_fetched")
            _status["records_inserted"] = summary.get("records_inserted")
            _status["records_updated"] = summary.get("records_updated")
            _status["records_failed"] = len(failed_pages)
            _status["latest_observation_timestamp"] = (summary.get("date_range") or {}).get("end")
            _status["last_error"] = (
                f"Failed pages: {failed_pages}" if failed_pages else None
            )
            logger.info(
                "Automatic Google ingestion completed: fetched=%s inserted=%s updated=%s latest=%s",
                _status["records_fetched"],
                _status["records_inserted"],
                _status["records_updated"],
                _status["latest_observation_timestamp"],
            )
            return summary
        except Exception as exc:
            _status["healthy"] = False
            _status["records_failed"] = 1
            _status["last_error"] = f"{type(exc).__name__}: {exc}"
            logger.error("Automatic Google ingestion failed: %s", _status["last_error"])
            return None
        finally:
            _status["is_running"] = False


async def google_auto_ingestion_loop(
    interval_seconds: int = GOOGLE_INGESTION_INTERVAL_SECONDS,
) -> None:
    """Run initial Google ingestion at startup and repeat every interval_seconds."""
    while True:
        await run_google_ingestion_once(hours=48)
        await asyncio.sleep(interval_seconds)
