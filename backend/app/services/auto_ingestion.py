"""Background scheduler for automatic hourly Open-Meteo ingestion."""

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any

from app.services.ingestion import ingest_ghaziabad_open_meteo

logger = logging.getLogger("airquant.auto_ingestion")

INGESTION_INTERVAL_SECONDS = 3600  # 60 minutes
_ingestion_lock = asyncio.Lock()

_status: dict[str, Any] = {
    "healthy": None,
    "is_running": False,
    "last_run_at": None,
    "last_success_at": None,
    "last_error": None,
    "last_fetched_count": None,
    "last_inserted_count": None,
    "latest_observation_timestamp": None,
}


def get_ingestion_status() -> dict[str, Any]:
    """Return a copy of the latest automatic ingestion status."""
    return dict(_status)


async def run_ingestion_once() -> dict[str, Any] | None:
    """Run one Open-Meteo ingestion cycle safely without overlapping."""
    if _ingestion_lock.locked():
        logger.info("Automatic ingestion skipped: previous run still in progress.")
        return None

    async with _ingestion_lock:
        _status["is_running"] = True
        _status["last_run_at"] = datetime.now(timezone.utc).isoformat()
        logger.info("Automatic Open-Meteo ingestion started.")
        try:
            summary = await asyncio.to_thread(ingest_ghaziabad_open_meteo)
            _status["healthy"] = True
            _status["last_success_at"] = datetime.now(timezone.utc).isoformat()
            _status["last_error"] = None
            _status["last_fetched_count"] = summary.get("fetched_record_count")
            _status["last_inserted_count"] = summary.get("inserted_count")
            _status["latest_observation_timestamp"] = summary.get("latest_observation_timestamp")
            logger.info(
                "Automatic Open-Meteo ingestion completed: fetched=%s inserted=%s latest=%s",
                _status["last_fetched_count"],
                _status["last_inserted_count"],
                _status["latest_observation_timestamp"],
            )
            return summary
        except Exception as exc:
            _status["healthy"] = False
            _status["last_error"] = f"{type(exc).__name__}: {exc}"
            logger.error("Automatic Open-Meteo ingestion failed: %s", _status["last_error"])
            return None
        finally:
            _status["is_running"] = False


async def auto_ingestion_loop(interval_seconds: int = INGESTION_INTERVAL_SECONDS) -> None:
    """Run initial ingestion at startup and repeat every interval_seconds."""
    while True:
        await run_ingestion_once()
        await asyncio.sleep(interval_seconds)
