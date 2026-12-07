"""Leakage-safe historical and calendar features at the approved row grain."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from typing import Iterable

import numpy as np
import pandas as pd

ENTITY_COLUMNS = ["product_id", "region", "channel"]
_REQUIRED = ["date", "product_id", "units_sold"]
FEATURE_COLUMNS = [
    "day_of_week", "day_of_month", "month", "is_weekend", "dow_sin", "dow_cos",
    "entity_lag_1_units", "entity_lag_7_units", "entity_lag_14_units",
    "entity_roll_mean_7", "entity_roll_mean_14", "entity_historical_mean_units",
    "entity_historical_count", "product_prior_mean_units", "product_prior_count",
    "category_prior_mean_units", "category_prior_count", "historical_sales_fallback",
]
FORBIDDEN_FEATURES = {"units_sold", "revenue", "demand_index", "stockout_flag"}
FEATURE_DTYPES = {
    "day_of_week": "int8",
    "day_of_month": "int8",
    "month": "int8",
    "is_weekend": "int8",
    "dow_sin": "float64",
    "dow_cos": "float64",
    "entity_lag_1_units": "float64",
    "entity_lag_7_units": "float64",
    "entity_lag_14_units": "float64",
    "entity_roll_mean_7": "float64",
    "entity_roll_mean_14": "float64",
    "entity_historical_mean_units": "float64",
    "entity_historical_count": "int64",
    "product_prior_mean_units": "float64",
    "product_prior_count": "int64",
    "category_prior_mean_units": "float64",
    "category_prior_count": "int64",
    "historical_sales_fallback": "float64",
}

@dataclass
class _State:
    values: dict
    entity_sum: defaultdict
    entity_count: defaultdict
    product_sum: defaultdict
    product_count: defaultdict
    category_sum: defaultdict
    category_count: defaultdict
    global_sum: float = 0.0
    global_count: int = 0

    @classmethod
    def empty(cls):
        return cls({}, defaultdict(float), defaultdict(int), defaultdict(float), defaultdict(int), defaultdict(float), defaultdict(int))


def _check_frame(frame: pd.DataFrame, *, require_target: bool = True) -> None:
    required = _REQUIRED if require_target else [column for column in _REQUIRED if column != "units_sold"]
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"Historical feature input is missing required columns: {missing}")
    if frame.empty:
        raise ValueError("Historical feature input cannot be empty")
    if not pd.api.types.is_datetime64_any_dtype(frame["date"]):
        raise TypeError("date must be datetime64 before historical feature generation")
    if require_target and frame["units_sold"].isna().any():
        raise ValueError("units_sold cannot be missing when building historical features")
    missing_entity = [c for c in ENTITY_COLUMNS if c not in frame.columns]
    if missing_entity:
        raise ValueError(f"Approved prediction grain requires columns: {missing_entity}")
    for group in (ENTITY_COLUMNS, ["product_id"], ["category"] if "category" in frame else []):
        if not group:
            continue
        for column in ("category", "brand"):
            if column in frame.columns:
                counts = frame.groupby(group, dropna=False)[column].nunique(dropna=False)
                if (counts > 1).any() and group == ENTITY_COLUMNS:
                    raise ValueError(f"{column} is inconsistent within product-region-channel entities")


def _key(row: pd.Series) -> tuple:
    return tuple(row[c] for c in ENTITY_COLUMNS)


def _entity_value(state: _State, entity: tuple, day: pd.Timestamp) -> float | None:
    return state.values.get((entity, day))


def _prior_window(state: _State, entity: tuple, day: pd.Timestamp, days: int) -> list[float]:
    return [v for offset in range(1, days + 1)
            if (v := _entity_value(state, entity, day - timedelta(days=offset))) is not None]


def _update(state: _State, rows: pd.DataFrame, day: pd.Timestamp) -> None:
    """Add one date's targets only after that date's features have been made."""
    daily = rows.groupby(ENTITY_COLUMNS, dropna=False, sort=False)["units_sold"].sum()
    for entity, value in daily.items():
        entity = entity if isinstance(entity, tuple) else (entity,)
        value = float(value)
        state.values[(entity, day)] = value
        state.entity_sum[entity] += value
        state.entity_count[entity] += 1
    product_daily = rows.groupby(["product_id"], dropna=False)["units_sold"].sum()
    for product, value in product_daily.items():
        state.product_sum[product] += float(value)
        state.product_count[product] += 1
    if "category" in rows.columns:
        category_daily = rows.groupby(["category"], dropna=False)["units_sold"].sum()
        for category, value in category_daily.items():
            state.category_sum[category] += float(value)
            state.category_count[category] += 1
    state.global_sum += float(rows["units_sold"].sum())
    state.global_count += int(len(rows))


def _seed_state(history: pd.DataFrame, state: _State) -> None:
    if history.empty:
        return
    for day, rows in history.groupby("date", sort=True):
        _update(state, rows, day)


def build_historical_features(
    frame: pd.DataFrame,
    history_frame: pd.DataFrame | None = None,
    *,
    mode: str = "daily_rolling",
    global_fallback: float | None = None,
) -> pd.DataFrame:
    """Build features without aggregating away original prediction observations.

    ``daily_rolling`` adds each completed current date to history. ``full_horizon``
    uses only ``history_frame`` and therefore does not consume intermediate targets.
    ``global_fallback`` must be a pre-period prior supplied by the caller; it is
    never calculated from ``frame``.
    """
    if mode not in {"daily_rolling", "full_horizon"}:
        raise ValueError("mode must be 'daily_rolling' or 'full_horizon'")
    _check_frame(frame, require_target=(mode == "daily_rolling"))
    current = frame.copy(deep=True)
    history = pd.DataFrame(columns=current.columns) if history_frame is None else history_frame.copy(deep=True)
    if not history.empty:
        _check_frame(history)
        first_day = current["date"].min()
        if (history["date"] >= first_day).any():
            raise ValueError("history_frame must contain only dates before the prediction frame")
    current = current.sort_values("date", kind="stable").reset_index(drop=True)
    state = _State.empty()
    _seed_state(history, state)
    results = []
    for day, day_rows in current.groupby("date", sort=True):
        feature_rows = []
        for _, row in day_rows.iterrows():
            entity = _key(row)
            entity_count = state.entity_count[entity]
            product = row["product_id"]
            category = row["category"] if "category" in row else None
            product_count = state.product_count[product]
            category_count = state.category_count[category] if category is not None else 0
            global_mean = state.global_sum / state.global_count if state.global_count else global_fallback
            entity_mean = state.entity_sum[entity] / entity_count if entity_count else np.nan
            product_mean = state.product_sum[product] / product_count if product_count else np.nan
            category_mean = state.category_sum[category] / category_count if category_count else np.nan
            fallback = entity_mean if not pd.isna(entity_mean) else product_mean
            fallback = fallback if not pd.isna(fallback) else category_mean
            fallback = fallback if not pd.isna(fallback) else global_mean
            prior7 = _prior_window(state, entity, day, 7)
            prior14 = _prior_window(state, entity, day, 14)
            feature_rows.append({
                "day_of_week": day.dayofweek,
                "day_of_month": day.day,
                "month": day.month,
                "is_weekend": int(day.dayofweek >= 5),
                "dow_sin": np.sin(2 * np.pi * day.dayofweek / 7),
                "dow_cos": np.cos(2 * np.pi * day.dayofweek / 7),
                "entity_lag_1_units": _entity_value(state, entity, day - timedelta(days=1)),
                "entity_lag_7_units": _entity_value(state, entity, day - timedelta(days=7)),
                "entity_lag_14_units": _entity_value(state, entity, day - timedelta(days=14)),
                "entity_roll_mean_7": np.mean(prior7) if prior7 else np.nan,
                "entity_roll_mean_14": np.mean(prior14) if prior14 else np.nan,
                "entity_historical_mean_units": entity_mean,
                "entity_historical_count": entity_count,
                "product_prior_mean_units": product_mean,
                "product_prior_count": product_count,
                "category_prior_mean_units": category_mean,
                "category_prior_count": category_count,
                "historical_sales_fallback": fallback,
            })
        enriched = day_rows.reset_index(drop=True).copy()
        enriched[FEATURE_COLUMNS] = pd.DataFrame(feature_rows)
        for column, dtype in FEATURE_DTYPES.items():
            enriched[column] = enriched[column].astype(dtype)
        results.append(enriched)
        if mode == "daily_rolling":
            _update(state, day_rows, day)
    output = pd.concat(results, ignore_index=True)
    # Explicit casts prevent pandas from inferring object dtype for all-NA early lags.
    for column, dtype in FEATURE_DTYPES.items():
        output[column] = output[column].astype(dtype)
    prediction_features = [c for c in FEATURE_COLUMNS if c not in FORBIDDEN_FEATURES]
    output.attrs["prediction_features"] = prediction_features
    output.attrs["prediction_grain"] = ["date", *ENTITY_COLUMNS]
    output.attrs["history_mode"] = mode
    return output
