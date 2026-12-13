import json
import pickle
from pathlib import Path
from typing import Any

import pandas as pd

ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "experiments" / "hgb_fixed_horizon_20261203"
MODEL_PATH = ARTIFACT_DIR / "model.pkl"
PREDICTIONS_PATH = ARTIFACT_DIR / "validation_predictions.csv"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"
DATASET_PATH = Path(__file__).resolve().parents[2] / "data" / "retail_pricing_demand_100k.csv"

LABEL = "Historical validation forecast, not a live future prediction"
ORIGIN = "2026-03-04"


class ModelService:
    def __init__(self) -> None:
        self.model = None
        self.predictions: pd.DataFrame | None = None
        self.metrics: dict[str, Any] | None = None
        self.error: str | None = None
        self._load()

    def _load(self) -> None:
        try:
            missing = [str(p) for p in (MODEL_PATH, PREDICTIONS_PATH, METRICS_PATH) if not p.is_file()]
            if missing:
                raise FileNotFoundError(f"Missing saved artifact files: {missing}")
            with MODEL_PATH.open("rb") as handle:
                self.model = pickle.load(handle)
            self.predictions = pd.read_csv(PREDICTIONS_PATH)
            self.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
            required = {"date", "product_id", "region", "channel", "horizon_day", "hgb"}
            if not required.issubset(self.predictions.columns):
                raise ValueError(f"Saved predictions missing columns: {sorted(required - set(self.predictions.columns))}")
        except Exception as exc:
            self.error = str(exc)

    @property
    def loaded(self) -> bool:
        return self.error is None and self.model is not None and self.predictions is not None and self.metrics is not None

    def health(self) -> dict[str, Any]:
        return {"status": "ok" if self.loaded else "error", "model_loaded": self.loaded, "model_label": "HistGradientBoostingRegressor", "forecast_origin": ORIGIN, "message": LABEL if self.loaded else self.error}

    def get_metrics(self) -> dict[str, Any]:
        self._require_loaded()
        return {"label": LABEL, "forecast_origin": ORIGIN, "metrics": self.metrics["metrics"], "key_audit": self.metrics["key_audit"]}

    def get_forecast(self, date_filter: str | None = None, product_id: str | None = None, region: str | None = None, channel: str | None = None) -> list[dict[str, Any]]:
        self._require_loaded()
        frame = self.predictions.copy()
        if date_filter:
            try:
                requested = pd.Timestamp(date_filter).date()
            except Exception as exc:
                raise ValueError("date must be YYYY-MM-DD") from exc
            frame = frame[frame["date"] == str(requested)]
        for column, value in (("product_id", product_id), ("region", region), ("channel", channel)):
            if value is not None:
                frame = frame[frame[column] == value]
        return frame.where(pd.notna(frame), None).to_dict(orient="records")

    def _require_loaded(self) -> None:
        if not self.loaded:
            raise RuntimeError(self.error or "Saved model artifacts are unavailable")

    def get_business_intelligence(self) -> dict[str, Any]:
        """Return descriptive pricing/promotion summaries through validation only."""
        if not DATASET_PATH.is_file():
            raise RuntimeError(f"Dataset unavailable: {DATASET_PATH}")
        frame = pd.read_csv(DATASET_PATH, usecols=["date", "category", "channel", "promotion_type", "base_price", "current_price", "price_change_pct", "discount_pct", "units_sold", "revenue"])
        frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
        frame = frame[frame["date"] <= pd.Timestamp("2026-03-18")].copy()
        def summary(column: str) -> list[dict[str, Any]]:
            grouped = frame.groupby(column, dropna=False).agg(observations=("units_sold", "size"), units_sold=("units_sold", "sum"), revenue=("revenue", "sum"), avg_discount_pct=("discount_pct", "mean"), avg_current_price=("current_price", "mean")).reset_index()
            return grouped.fillna("Unavailable").to_dict(orient="records")
        return {"label": "Descriptive validation-period business intelligence", "period": ["2026-01-01", "2026-03-18"], "pricing": {"base_price_mean": float(frame["base_price"].mean()), "current_price_mean": float(frame["current_price"].mean()), "discount_pct_mean": float(frame["discount_pct"].mean()), "price_change_pct_mean": float(frame["price_change_pct"].mean())}, "promotion_type": summary("promotion_type"), "category": summary("category"), "channel": summary("channel"), "limitations": ["Descriptive associations only, not causal promotion uplift", "Revenue is not profit and no cost or margin field is available", "Dataset analytics are bounded through the validation period"]}

    def get_products(self, category: str | None = None, brand: str | None = None, region: str | None = None, channel: str | None = None, limit: int = 100) -> dict[str, Any]:
        if not DATASET_PATH.is_file():
            raise RuntimeError(f"Dataset unavailable: {DATASET_PATH}")
        columns = ["product_id", "brand", "category", "region", "channel", "current_price", "discount_pct", "units_sold"]
        frame = pd.read_csv(DATASET_PATH, usecols=columns)
        for column, value in (("category", category), ("brand", brand), ("region", region), ("channel", channel)):
            if value:
                frame = frame[frame[column].astype(str).str.casefold() == value.casefold()]
        categories = sorted(frame["category"].dropna().unique().tolist())
        display_frame = frame
        if not category and len(categories) > 1:
            display_frame = frame.assign(_category_row=frame.groupby("category", dropna=False).cumcount()).sort_values(["_category_row", "category"], kind="stable")
        rows = display_frame.head(limit)[columns]
        return {"count": int(len(frame)), "categories": categories, "rows": rows.where(pd.notna(rows), None).to_dict(orient="records")}
