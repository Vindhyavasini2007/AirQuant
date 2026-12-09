"""Combined dashboard summary API route for AirQuant."""

from typing import Any
from fastapi import APIRouter, HTTPException, Query

from app.services.aqi_service import get_aqi_history, get_current_aqi
from app.services.ml_service import generate_forecast


router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


def _safe_forecast(horizon_hours: int) -> dict[str, Any]:
    """Fetch forecast without failing the entire dashboard if history is insufficient."""
    try:
        data = generate_forecast(horizon_hours=horizon_hours, city="Ghaziabad")
        return {"available": True, **data}
    except (ValueError, RuntimeError) as exc:
        return {
            "available": False,
            "horizon_hours": horizon_hours,
            "detail": str(exc),
        }


@router.get("/summary")
def read_dashboard_summary(
    history_hours: int = Query(default=24, ge=1, le=168, description="Recent history hours (1–168)"),
) -> dict:
    """Return combined current AQI, forecasts (+1h/+24h), and recent history."""
    try:
        current = get_current_aqi(city="Ghaziabad")
        history = get_aqi_history(hours=history_hours, city="Ghaziabad")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=f"Database error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Dashboard error: {exc}") from exc

    return {
        "city": "Ghaziabad",
        "source": current.get("source"),
        "data_quality": current.get("data_quality"),
        "units": current.get("units"),
        "current_aqi": current,
        "next_hour_forecast": _safe_forecast(1),
        "next_24h_forecast": _safe_forecast(24),
        "recent_history": history["records"],
    }
