from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_label: str
    forecast_origin: date
    message: str


class ForecastRow(BaseModel):
    date: date
    product_id: str
    region: str
    channel: str
    horizon_day: int = Field(ge=1, le=14)
    hgb: float
    previous_day_exact: float
    previous_week_exact: float
    origin_carry_forward: float
    same_weekday_seasonal_naive: float
    history_only_fallback: float
    actual: float | None = None


class ForecastResponse(BaseModel):
    label: str
    forecast_origin: date
    rows: list[ForecastRow]
    count: int
    total_count: int
    limit: int
    offset: int


class ForecastSummaryDay(BaseModel):
    date: date
    horizon_day: int = Field(ge=1, le=14)
    actual: float
    hgb: float


class ForecastSummaryResponse(BaseModel):
    label: str
    forecast_origin: date
    total_rows: int
    unique_products: int
    channel_counts: dict[str, int]
    days: list[ForecastSummaryDay]


class MetricsResponse(BaseModel):
    label: str
    forecast_origin: date
    metrics: dict[str, Any]
    key_audit: dict[str, Any]
