"""Main FastAPI application entry point for AirQuant API."""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, APP_VERSION, CORS_ORIGINS
from app.db import check_mongodb_connection
from app.routes.aqi import router as aqi_router
from app.routes.dashboard import router as dashboard_router
from app.routes.forecast import router as forecast_router
from app.routes.google_forecast import router as google_forecast_router
from app.services.auto_ingestion import auto_ingestion_loop, get_ingestion_status
from app.services.google_auto_ingestion import (
    get_google_ingestion_status,
    google_auto_ingestion_loop,
)
from app.services.google_ml_service import init_google_predictor
from app.services.ml_service import get_ml_status, init_predictor


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize ML predictors and start background hourly Open-Meteo ingestion."""
    init_predictor()
    init_google_predictor()
    ingestion_task = asyncio.create_task(auto_ingestion_loop())
    google_ingestion_task = asyncio.create_task(google_auto_ingestion_loop())
    try:
        yield
    finally:
        for task in (ingestion_task, google_ingestion_task):
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title=APP_NAME,
    description=(
        "Backend API for AirQuant — Ghaziabad air-quality monitoring, "
        "historical trends, and +1h/+24h AQI forecasting."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(aqi_router)
app.include_router(dashboard_router)
app.include_router(forecast_router)
app.include_router(google_forecast_router)


@app.get("/", tags=["General"])
def read_root() -> dict[str, str]:
    """Return a welcome message for the AirQuant API."""
    return {
        "message": "Welcome to the AirQuant API",
        "docs_url": "/docs",
    }


@app.get("/api/health", tags=["Health"])
def health_check() -> dict:
    """Return backend service status, MongoDB connectivity, and ML predictor status."""
    mongo_status = check_mongodb_connection()
    ml_status = get_ml_status()
    ingestion_status = get_ingestion_status()
    return {
        "status": "ok" if ml_status.get("loaded") else "degraded",
        "service": APP_NAME,
        "version": APP_VERSION,
        "mongodb": mongo_status,
        "ml": ml_status,
        "ingestion": ingestion_status,
        "google_ingestion": get_google_ingestion_status(),
    }
