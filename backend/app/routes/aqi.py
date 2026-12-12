"""AQI ingestion and monitoring API routes for AirQuant."""

from fastapi import APIRouter, HTTPException, Query

from app.services.aqi_service import get_aqi_history, get_current_aqi
from app.services.ghaziabad_aqi_service import get_ghaziabad_aqi_overview
from app.services.google_history_ingestion import ingest_google_air_quality_history
from app.services.ingestion import IngestionUpstreamError, ingest_ghaziabad_open_meteo
from app.services.waqi_service import get_waqi_current_aqi


router = APIRouter(prefix="/api/aqi", tags=["AQI"])


@router.get("/current")
def read_current_aqi() -> dict:
    """Return current CPCB AQI and pollutant concentrations for Ghaziabad."""
    try:
        return get_current_aqi(city="Ghaziabad")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to compute current AQI: {exc}") from exc


@router.get("/waqi-current")
def read_waqi_current_aqi() -> dict:
    """Return current Ghaziabad station AQI from WAQI (US EPA AQI) with Open-Meteo fallback."""
    try:
        return get_waqi_current_aqi()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to fetch WAQI current AQI: {exc}") from exc


@router.post("/google-history/ingest")
def trigger_google_history_ingestion(hours: int = Query(default=720, ge=1, le=720)) -> dict:
    """Fetch paginated Google Air Quality 30-day history and store in google_air_quality_history."""
    try:
        return ingest_google_air_quality_history(hours=hours)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Google history ingestion failed: {exc}") from exc


@router.get("/ghaziabad")
def read_ghaziabad_aqi_overview() -> dict:
    """Return Official CPCB AQI, Model-based CPCB estimate, and individual WAQI stations separately."""
    try:
        return get_ghaziabad_aqi_overview()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to fetch Ghaziabad AQI overview: {exc}") from exc


@router.get("/history")
def read_aqi_history(
    hours: int = Query(default=24, ge=1, le=168, description="Number of past hours (1–168)"),
) -> dict:
    """Return chronological historical AQI and pollutant readings for Ghaziabad."""
    try:
        return get_aqi_history(hours=hours, city="Ghaziabad")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to fetch AQI history: {exc}") from exc


@router.post("/ingest")
def trigger_aqi_ingestion() -> dict:
    """Trigger one Open-Meteo hourly AQI ingestion run for Ghaziabad."""
    try:
        return ingest_ghaziabad_open_meteo(past_days=3)
    except IngestionUpstreamError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected ingestion error: {exc}") from exc
