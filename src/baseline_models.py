"""History-only forecasting baselines at the product-region-channel grain."""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

import numpy as np
import pandas as pd

ENTITY_COLUMNS = ["product_id", "region", "channel"]
REQUIRED_COLUMNS = ["date", *ENTITY_COLUMNS, "units_sold"]


def _validate(frame: pd.DataFrame, *, require_target: bool = True) -> None:
    required = REQUIRED_COLUMNS if require_target else [c for c in REQUIRED_COLUMNS if c != "units_sold"]
    missing = [c for c in required if c not in frame.columns]
    if missing:
        raise ValueError(f"Baseline input is missing columns: {missing}")
    if frame.empty:
        raise ValueError("Baseline input cannot be empty")
    if not pd.api.types.is_datetime64_any_dtype(frame["date"]):
        raise TypeError("date must be datetime64")
    if require_target and frame["units_sold"].isna().any():
        raise ValueError("units_sold cannot contain missing values")
    keys = ["date", *ENTITY_COLUMNS]
    if frame.duplicated(keys).any():
        raise ValueError("Baseline input contains duplicate prediction keys")


def _entity(row: pd.Series) -> tuple:
    return tuple(row[c] for c in ENTITY_COLUMNS)


def _update(state: dict, rows: pd.DataFrame, day: pd.Timestamp) -> None:
    for _, row in rows.iterrows():
        entity = _entity(row)
        value = float(row["units_sold"])
        state["values"][(entity, day)] = value
        state["entity_sum"][entity] += value
        state["entity_count"][entity] += 1
        state["product_sum"][row["product_id"]] += value
        state["product_count"][row["product_id"]] += 1
        if "category" in row.index:
            state["category_sum"][row["category"]] += value
            state["category_count"][row["category"]] += 1
        state["global_sum"] += value
        state["global_count"] += 1


def _empty_state() -> dict:
    return {
        "values": {}, "entity_sum": defaultdict(float), "entity_count": defaultdict(int),
        "product_sum": defaultdict(float), "product_count": defaultdict(int),
        "category_sum": defaultdict(float), "category_count": defaultdict(int),
        "global_sum": 0.0, "global_count": 0,
    }


def _fallback(state: dict, row: pd.Series, global_prior: float | None) -> float:
    entity = _entity(row)
    product = row["product_id"]
    category = row["category"] if "category" in row.index else None
    if state["entity_count"][entity]:
        return state["entity_sum"][entity] / state["entity_count"][entity]
    if state["product_count"][product]:
        return state["product_sum"][product] / state["product_count"][product]
    if category is not None and state["category_count"][category]:
        return state["category_sum"][category] / state["category_count"][category]
    if state["global_count"]:
        return state["global_sum"] / state["global_count"]
    return np.nan if global_prior is None else float(global_prior)


def _build(frame: pd.DataFrame, history_frame: pd.DataFrame | None, lag_days: int,
           *, mode: str, global_prior: float | None) -> pd.DataFrame:
    if mode not in {"daily_rolling", "full_horizon"}:
        raise ValueError("mode must be 'daily_rolling' or 'full_horizon'")
    _validate(frame, require_target=(mode == "daily_rolling"))
    current = frame.copy(deep=True).sort_values("date", kind="stable").reset_index(drop=True)
    history = pd.DataFrame(columns=current.columns) if history_frame is None else history_frame.copy(deep=True)
    if not history.empty:
        _validate(history)
        if (history["date"] >= current["date"].min()).any():
            raise ValueError("history_frame must contain only dates before the prediction frame")
    state = _empty_state()
    for day, rows in history.groupby("date", sort=True):
        _update(state, rows, day)
    predictions = []
    for day, rows in current.groupby("date", sort=True):
        for _, row in rows.iterrows():
            value = state["values"].get((_entity(row), day - timedelta(days=lag_days)))
            predictions.append(_fallback(state, row, global_prior) if value is None else value)
        if mode == "daily_rolling":
            _update(state, rows, day)
    result = current.copy(deep=True)
    result["prediction"] = pd.Series(predictions, dtype="float64")
    result.attrs["prediction_grain"] = ["date", *ENTITY_COLUMNS]
    result.attrs["history_mode"] = mode
    result.attrs["baseline_lag_days"] = lag_days
    return result


def previous_day_baseline(frame: pd.DataFrame, history_frame: pd.DataFrame | None = None, *, mode: str = "daily_rolling", global_prior: float | None = None) -> pd.DataFrame:
    """Predict with the exact entity value from calendar date D-1."""
    return _build(frame, history_frame, 1, mode=mode, global_prior=global_prior)


def previous_week_baseline(frame: pd.DataFrame, history_frame: pd.DataFrame | None = None, *, mode: str = "daily_rolling", global_prior: float | None = None) -> pd.DataFrame:
    """Predict with the exact entity value from calendar date D-7."""
    return _build(frame, history_frame, 7, mode=mode, global_prior=global_prior)
