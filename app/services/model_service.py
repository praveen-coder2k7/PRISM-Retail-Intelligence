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
        self._forecast_summary: dict[str, Any] | None = None
        self._dataset_loaded_path: Path | None = None
        self._business_intelligence: dict[str, Any] | None = None
        self._products_df: pd.DataFrame | None = None
        self._product_categories: list[str] = []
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
            self._forecast_summary = self._compute_forecast_summary(self.predictions)
        except Exception as exc:
            self.error = str(exc)

    def _compute_forecast_summary(self, frame: pd.DataFrame) -> dict[str, Any]:
        if frame.empty:
            return {
                "label": LABEL,
                "forecast_origin": ORIGIN,
                "total_rows": 0,
                "unique_products": 0,
                "channel_counts": {},
                "days": [],
            }
        grouped = (
            frame.groupby("date", sort=True)
            .agg(
                horizon_day=("horizon_day", "first"),
                actual=("actual", "sum"),
                hgb=("hgb", "sum"),
            )
            .reset_index()
        )
        channel_counts = {
            str(k): int(v)
            for k, v in frame["channel"].value_counts(dropna=False).items()
        }
        days = [
            {
                "date": row["date"],
                "horizon_day": int(row["horizon_day"]),
                "actual": float(row["actual"]) if pd.notna(row["actual"]) else 0.0,
                "hgb": float(row["hgb"]),
            }
            for _, row in grouped.iterrows()
        ]
        return {
            "label": LABEL,
            "forecast_origin": ORIGIN,
            "total_rows": int(len(frame)),
            "unique_products": int(frame["product_id"].nunique()),
            "channel_counts": channel_counts,
            "days": days,
        }

    @property
    def loaded(self) -> bool:
        return self.error is None and self.model is not None and self.predictions is not None and self.metrics is not None

    def health(self) -> dict[str, Any]:
        return {"status": "ok" if self.loaded else "error", "model_loaded": self.loaded, "model_label": "HistGradientBoostingRegressor", "forecast_origin": ORIGIN, "message": LABEL if self.loaded else self.error}

    def get_metrics(self) -> dict[str, Any]:
        self._require_loaded()
        return {"label": LABEL, "forecast_origin": ORIGIN, "metrics": self.metrics["metrics"], "key_audit": self.metrics["key_audit"]}

    def _filter_predictions(
        self,
        date_filter: str | None = None,
        product_id: str | None = None,
        region: str | None = None,
        channel: str | None = None,
    ) -> pd.DataFrame:
        self._require_loaded()
        frame = self.predictions
        mask = pd.Series(True, index=frame.index)
        if date_filter:
            try:
                requested = pd.Timestamp(date_filter).date()
            except Exception as exc:
                raise ValueError("date must be YYYY-MM-DD") from exc
            mask &= frame["date"] == str(requested)
        for column, value in (("product_id", product_id), ("region", region), ("channel", channel)):
            if value is not None:
                mask &= frame[column] == value
        return frame.loc[mask]

    def get_forecast(
        self,
        date_filter: str | None = None,
        product_id: str | None = None,
        region: str | None = None,
        channel: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        filtered = self._filter_predictions(date_filter, product_id, region, channel)
        total_count = int(len(filtered))
        page = filtered.iloc[offset : offset + limit]
        return page.where(pd.notna(page), None).to_dict(orient="records"), total_count

    def get_forecast_summary(
        self,
        date_filter: str | None = None,
        product_id: str | None = None,
        region: str | None = None,
        channel: str | None = None,
    ) -> dict[str, Any]:
        self._require_loaded()
        if not any((date_filter, product_id, region, channel)) and self._forecast_summary is not None:
            return self._forecast_summary
        filtered = self._filter_predictions(date_filter, product_id, region, channel)
        return self._compute_forecast_summary(filtered)

    def _require_loaded(self) -> None:
        if not self.loaded:
            raise RuntimeError(self.error or "Saved model artifacts are unavailable")

    def _ensure_dataset_loaded(self) -> None:
        if not DATASET_PATH.is_file():
            self._dataset_loaded_path = None
            self._business_intelligence = None
            self._products_df = None
            self._product_categories = []
            raise RuntimeError(f"Dataset unavailable: {DATASET_PATH}")
        if self._dataset_loaded_path == DATASET_PATH and self._business_intelligence is not None and self._products_df is not None:
            return
        usecols = [
            "date", "product_id", "brand", "category", "region", "channel",
            "promotion_type", "base_price", "current_price", "price_change_pct",
            "discount_pct", "units_sold", "revenue",
        ]
        frame = pd.read_csv(DATASET_PATH, usecols=usecols)
        dates = pd.to_datetime(frame["date"], errors="coerce")
        bi_frame = frame[dates <= pd.Timestamp("2026-03-18")]

        def summary(column: str) -> list[dict[str, Any]]:
            grouped = bi_frame.groupby(column, dropna=False).agg(
                observations=("units_sold", "size"),
                units_sold=("units_sold", "sum"),
                revenue=("revenue", "sum"),
                avg_discount_pct=("discount_pct", "mean"),
                avg_current_price=("current_price", "mean"),
            ).reset_index()
            return grouped.fillna("Unavailable").to_dict(orient="records")

        self._business_intelligence = {
            "label": "Descriptive validation-period business intelligence",
            "period": ["2026-01-01", "2026-03-18"],
            "pricing": {
                "base_price_mean": float(bi_frame["base_price"].mean()),
                "current_price_mean": float(bi_frame["current_price"].mean()),
                "discount_pct_mean": float(bi_frame["discount_pct"].mean()),
                "price_change_pct_mean": float(bi_frame["price_change_pct"].mean()),
            },
            "promotion_type": summary("promotion_type"),
            "category": summary("category"),
            "channel": summary("channel"),
            "limitations": [
                "Descriptive associations only, not causal promotion uplift",
                "Revenue is not profit and no cost or margin field is available",
                "Dataset analytics are bounded through the validation period",
            ],
        }

        product_cols = ["product_id", "brand", "category", "region", "channel", "current_price", "discount_pct", "units_sold"]
        products_df = frame[product_cols].copy()
        del frame, bi_frame, dates
        for col in ("category", "brand", "region", "channel"):
            products_df[f"_{col}_cf"] = products_df[col].astype(str).str.casefold()
        products_df["_category_row"] = products_df.groupby("category", dropna=False).cumcount()
        self._product_categories = sorted(products_df["category"].dropna().unique().tolist())
        self._products_df = products_df.sort_values(["_category_row", "category"], kind="stable").reset_index(drop=True)
        self._dataset_loaded_path = DATASET_PATH

    def get_business_intelligence(self) -> dict[str, Any]:
        """Return descriptive pricing/promotion summaries through validation only."""
        self._ensure_dataset_loaded()
        return self._business_intelligence

    def get_products(self, category: str | None = None, brand: str | None = None, region: str | None = None, channel: str | None = None, limit: int = 100) -> dict[str, Any]:
        self._ensure_dataset_loaded()
        columns = ["product_id", "brand", "category", "region", "channel", "current_price", "discount_pct", "units_sold"]
        frame = self._products_df
        mask = pd.Series(True, index=frame.index)
        for column, value in (("category", category), ("brand", brand), ("region", region), ("channel", channel)):
            if value:
                mask &= frame[f"_{column}_cf"] == value.casefold()
        filtered = frame.loc[mask]
        categories = self._product_categories if mask.all() else sorted(filtered["category"].dropna().unique().tolist())
        rows = filtered.head(limit)[columns]
        return {"count": int(len(filtered)), "categories": categories, "rows": rows.where(pd.notna(rows), None).to_dict(orient="records")}
