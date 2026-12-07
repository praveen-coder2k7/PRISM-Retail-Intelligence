"""Fixed 14-day forecasting preparation and origin-anchored comparators."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from collections import defaultdict

import numpy as np
import pandas as pd

from .baseline_models import previous_day_baseline, previous_week_baseline
from .historical_features import FEATURE_COLUMNS, ENTITY_COLUMNS, build_historical_features

PREDICTION_KEY = ["date", "product_id", "region", "channel"]
FORBIDDEN_FEATURES = {"units_sold", "revenue", "demand_index", "stockout_flag"}
TRAINING_ORIGINS = tuple(pd.Timestamp(x) for x in ("2026-01-15", "2026-01-22", "2026-01-29", "2026-02-05", "2026-02-12", "2026-02-18"))
VALIDATION_ORIGIN = pd.Timestamp("2026-03-04")
TRAINING_END = pd.Timestamp("2026-03-04")
VALIDATION_START = pd.Timestamp("2026-03-05")
VALIDATION_END = pd.Timestamp("2026-03-18")

@dataclass(frozen=True)
class FixedHorizonConfig:
    forecast_days: int = 14
    training_origins: tuple[pd.Timestamp, ...] = TRAINING_ORIGINS
    validation_origin: pd.Timestamp = VALIDATION_ORIGIN
    training_end: pd.Timestamp = TRAINING_END


def _dates_after(origin: pd.Timestamp, days: int) -> pd.DatetimeIndex:
    return pd.date_range(origin + timedelta(days=1), periods=days, freq="D")


def _check_keys(frame: pd.DataFrame) -> None:
    missing = [c for c in PREDICTION_KEY if c not in frame.columns]
    if missing:
        raise ValueError(f"fixed-horizon frame is missing columns: {missing}")
    if frame.duplicated(PREDICTION_KEY).any():
        raise ValueError("fixed-horizon prediction keys must be unique")


def _check_window(frame: pd.DataFrame, origin: pd.Timestamp, forecast_days: int) -> None:
    if forecast_days != 14:
        raise ValueError("fixed-horizon experiments require exactly 14 forecast days")
    dates = pd.to_datetime(frame["date"], errors="raise")
    expected = _dates_after(origin, forecast_days)
    actual = pd.DatetimeIndex(sorted(dates.unique()))
    if (dates <= origin).any():
        raise ValueError("forecast dates must be strictly after the forecast origin")
    if not actual.equals(expected):
        raise ValueError("forecast window must contain exactly 14 consecutive dates")


def _feature_frame(frame: pd.DataFrame, history: pd.DataFrame, origin: pd.Timestamp, forecast_days: int) -> pd.DataFrame:
    if "units_sold" in frame.columns:
        raise ValueError("fixed-horizon predictor frame must not contain units_sold")
    _check_keys(frame)
    _check_window(frame, origin, forecast_days)
    if not history.empty and (pd.to_datetime(history["date"]) > origin).any():
        raise ValueError("history must end on or before the forecast origin")
    result = build_historical_features(frame.copy(), history_frame=history.copy(), mode="full_horizon")
    if result.attrs.get("history_mode") != "full_horizon":
        raise AssertionError("fixed-horizon features must use full_horizon mode")
    if list(result.loc[:, FEATURE_COLUMNS].columns) != list(FEATURE_COLUMNS):
        raise AssertionError("feature-column order changed")
    if FORBIDDEN_FEATURES.intersection(FEATURE_COLUMNS):
        raise AssertionError("forbidden feature entered fixed-horizon matrix")
    return result


def build_training_windows(source: pd.DataFrame, config: FixedHorizonConfig | None = None) -> tuple[pd.DataFrame, dict[str, object]]:
    config = config or FixedHorizonConfig()
    source = source.copy(deep=True)
    source["date"] = pd.to_datetime(source["date"], errors="raise")
    _check_keys(source)
    windows = []
    for origin in config.training_origins:
        dates = _dates_after(origin, config.forecast_days)
        if dates.max() > config.training_end:
            raise ValueError(f"training window crosses training boundary: {origin.date()}")
        history = source[source["date"] <= origin].copy()
        forecast = source[source["date"].isin(dates)].copy()
        features = _feature_frame(forecast.drop(columns=["units_sold"]), history, origin, config.forecast_days)
        features["units_sold"] = forecast.set_index(PREDICTION_KEY).loc[features[PREDICTION_KEY].set_index(PREDICTION_KEY).index, "units_sold"].to_numpy()
        features["forecast_origin"] = origin
        windows.append(features)
    combined = pd.concat(windows, ignore_index=True)
    multiplicity = combined.groupby("date")["forecast_origin"].nunique().astype(int)
    combined["date_multiplicity"] = combined["date"].map(multiplicity).astype("int64")
    combined["sample_weight"] = 1.0 / combined["date_multiplicity"].astype("float64")
    weight_check = combined.assign(weighted=combined["sample_weight"]).groupby("date")["weighted"].sum()
    metadata = {
        "forecast_mode": "fixed_horizon", "forecast_days": config.forecast_days,
        "training_origins": [str(x.date()) for x in config.training_origins],
        "training_end": str(config.training_end.date()),
        "rows": len(combined), "unique_target_rows": len(combined[PREDICTION_KEY].drop_duplicates()),
        "unique_target_dates": int(combined["date"].nunique()),
        "date_multiplicity": {str(k.date()): int(v) for k, v in multiplicity.items()},
        "date_weight_totals": {str(k.date()): float(v) for k, v in weight_check.items()},
        "overlap_note": "Overlapping windows are not independent observations; inverse date multiplicity weights equalize target-date aggregate weight.",
    }
    return combined, metadata


def build_validation_features(source: pd.DataFrame, config: FixedHorizonConfig | None = None) -> pd.DataFrame:
    config = config or FixedHorizonConfig()
    source = source.copy(deep=True)
    source["date"] = pd.to_datetime(source["date"], errors="raise")
    history = source[source["date"] <= config.validation_origin].copy()
    forecast = source[source["date"].between(VALIDATION_START, VALIDATION_END)].copy()
    return _feature_frame(forecast.drop(columns=["units_sold"]), history, config.validation_origin, config.forecast_days)


def _history_stats(history: pd.DataFrame):
    values, entity_sum, entity_count = {}, defaultdict(float), defaultdict(int)
    product_sum, product_count = defaultdict(float), defaultdict(int)
    category_sum, category_count = defaultdict(float), defaultdict(int)
    for _, row in history.iterrows():
        entity = tuple(row[c] for c in ENTITY_COLUMNS)
        day = pd.Timestamp(row["date"])
        value = float(row["units_sold"])
        values[(entity, day)] = value
        entity_sum[entity] += value; entity_count[entity] += 1
        product_sum[row["product_id"]] += value; product_count[row["product_id"]] += 1
        if "category" in row.index:
            category_sum[row["category"]] += value; category_count[row["category"]] += 1
    global_mean = float(history["units_sold"].mean()) if len(history) else np.nan
    return values, entity_sum, entity_count, product_sum, product_count, category_sum, category_count, global_mean


def _fallback(row, stats):
    _, es, ec, ps, pc, cs, cc, gm = stats
    entity = tuple(row[c] for c in ENTITY_COLUMNS); product = row["product_id"]; category = row.get("category")
    if ec[entity]: return es[entity] / ec[entity]
    if pc[product]: return ps[product] / pc[product]
    if category is not None and cc[category]: return cs[category] / cc[category]
    return gm


def origin_carry_forward(frame: pd.DataFrame, history: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    _check_keys(frame); _check_window(frame, origin, 14)
    if (pd.to_datetime(history["date"]) > origin).any():
        raise ValueError("history must end on or before the forecast origin")
    stats = _history_stats(history); values = stats[0]
    predictions = []
    for _, row in frame.sort_values("date").iterrows():
        entity = tuple(row[c] for c in ENTITY_COLUMNS)
        candidates = [(day, value) for (key, day), value in values.items() if key == entity and day <= origin]
        predictions.append(max(candidates, key=lambda item: item[0])[1] if candidates else _fallback(row, stats))
    result = frame.sort_values("date", kind="stable").reset_index(drop=True)[PREDICTION_KEY].copy()
    result["prediction"] = np.asarray(predictions, dtype="float64"); result["baseline_id"] = "origin_carry_forward"; return result


def same_weekday_seasonal_naive(frame: pd.DataFrame, history: pd.DataFrame, origin: pd.Timestamp) -> pd.DataFrame:
    _check_keys(frame); _check_window(frame, origin, 14)
    stats = _history_stats(history); values = stats[0]; predictions = []
    for _, row in frame.sort_values("date").iterrows():
        entity = tuple(row[c] for c in ENTITY_COLUMNS); day = pd.Timestamp(row["date"])
        candidate = None
        for offset in range(7, 400, 7):
            candidate = values.get((entity, day - timedelta(days=offset)))
            if candidate is not None and day - timedelta(days=offset) <= origin: break
        predictions.append(candidate if candidate is not None else _fallback(row, stats))
    result = frame.sort_values("date", kind="stable").reset_index(drop=True)[PREDICTION_KEY].copy()
    result["prediction"] = np.asarray(predictions, dtype="float64"); result["baseline_id"] = "same_weekday_seasonal_naive"; return result


def fixed_baseline_predictions(validation_features: pd.DataFrame, history: pd.DataFrame, origin: pd.Timestamp) -> dict[str, pd.DataFrame]:
    return {
        "previous_day_exact": previous_day_baseline(validation_features, history_frame=history, mode="full_horizon").assign(baseline_id="previous_day_exact"),
        "previous_week_exact": previous_week_baseline(validation_features, history_frame=history, mode="full_horizon").assign(baseline_id="previous_week_exact"),
        "origin_carry_forward": origin_carry_forward(validation_features, history, origin),
        "same_weekday_seasonal_naive": same_weekday_seasonal_naive(validation_features, history, origin),
        "history_only_fallback": validation_features[PREDICTION_KEY + ["historical_sales_fallback"]].rename(columns={"historical_sales_fallback": "prediction"}).assign(baseline_id="history_only_fallback"),
    }
