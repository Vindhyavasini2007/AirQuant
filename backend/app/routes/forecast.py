"""Forecast API routes for AirQuant (+1h and +24h)."""

from fastapi import APIRouter, HTTPException

from app.services.ml_service import generate_forecast


router = APIRouter(prefix="/api/forecast", tags=["Forecast"])


@router.get("/next-hour")
def get_next_hour_forecast() -> dict:
    """Return +1h AQI and pollutant forecast for Ghaziabad."""
    try:
        return generate_forecast(horizon_hours=1, city="Ghaziabad")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Forecast error: {exc}") from exc


@router.get("/next-24-hours")
def get_next_24h_forecast() -> dict:
    """Return +24h AQI and pollutant forecast for Ghaziabad."""
    try:
        return generate_forecast(horizon_hours=24, city="Ghaziabad")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Forecast error: {exc}") from exc
