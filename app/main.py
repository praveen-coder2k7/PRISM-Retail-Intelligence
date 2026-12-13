import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import ForecastResponse, HealthResponse, MetricsResponse
from app.services.model_service import LABEL, ORIGIN, ModelService


def _allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "")
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
    return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]


app = FastAPI(title="Intelligent Pricing & Promotion Effectiveness API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)
service = ModelService()


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return service.health()


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    try:
        return service.get_metrics()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/forecast", response_model=ForecastResponse)
def forecast(
    date: str | None = Query(default=None, description="Optional validation date YYYY-MM-DD"),
    product_id: str | None = None,
    region: str | None = None,
    channel: str | None = None,
) -> ForecastResponse:
    try:
        rows = service.get_forecast(date, product_id, region, channel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ForecastResponse(label=LABEL, forecast_origin=ORIGIN, rows=rows, count=len(rows))


@app.get("/api/business-intelligence")
def business_intelligence() -> dict:
    try:
        return service.get_business_intelligence()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/products")
def products(
    category: str | None = None,
    brand: str | None = None,
    region: str | None = None,
    channel: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict:
    try:
        return service.get_products(category, brand, region, channel, limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
