"""Experimental Google NAQI (+1h) forecast API route (separate from Open-Meteo)."""

from fastapi import APIRouter, HTTPException, Query

from app.services.google_forecast_evaluation import evaluate_google_forecasts
from app.services.google_ml_service import generate_google_next_hour_forecast


router = APIRouter(
    prefix="/api/forecast/google",
    tags=["Google Forecast (Experimental)"],
)


@router.get("/next-hour")
def read_google_next_hour_forecast() -> dict:
    """Return the experimental +1h Google NAQI (IN) forecast."""
    try:
        res = generate_google_next_hour_forecast()
        return {
            "city": res["city"],
            "horizon_hours": res["horizon_hours"],
            "input_timestamp": res["input_timestamp"],
            "forecast_timestamp": res["forecast_timestamp"],
            "predicted_naqi_raw": res["raw_prediction"],
            "predicted_naqi": res["predicted_naqi"],
            "category": res["category"],
            "model_name": res["model_name"],
            "source": res["source"],
            "experimental": res["experimental"],
            "data_quality": res["data_quality"],
            "warning": res["warning"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=f"Google ML model unavailable: {exc}") from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Google +1h forecast failed: {exc}"
        ) from exc


@router.get("/accuracy")
def read_google_forecast_accuracy(
    days: int = Query(default=7, ge=1, le=30, description="Evaluation window in days (1–30)"),
) -> dict:
    """Return prospective accuracy metrics for logged Google +1h NAQI forecasts."""
    try:
        return evaluate_google_forecasts(days=days)
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Failed to evaluate Google forecast accuracy: {exc}"
        ) from exc
