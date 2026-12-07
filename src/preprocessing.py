"""Leakage-safe preparation and chronological splitting utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .data_ingestion import CATEGORICAL_COLUMNS, EXPECTED_COLUMNS, NUMERIC_COLUMNS

DEFAULT_FEATURES = ("product_id", "category", "brand", "region", "channel", "season", "date")
LEAKAGE_PRONE_COLUMNS = {"units_sold", "revenue", "demand_index", "stockout_flag"}


@dataclass(frozen=True)
class PreprocessingConfig:
    """Explicit preprocessing choices. Features are opt-in and stable in order."""

    prediction_features: tuple[str, ...] = DEFAULT_FEATURES


@dataclass(frozen=True)
class SplitConfig:
    train_start: str = "2026-01-01"
    train_end: str = "2026-03-04"
    validation_start: str = "2026-03-05"
    validation_end: str = "2026-03-18"
    test_start: str = "2026-03-19"
    test_end: str = "2026-03-31"


@dataclass(frozen=True)
class PreparedData:
    frame: pd.DataFrame
    feature_columns: tuple[str, ...]
    quality_before: dict[str, int]
    quality_after: dict[str, int]


@dataclass(frozen=True)
class SplitResult:
    train: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame
    report: dict[str, dict[str, object]]


@dataclass(frozen=True)
class FittedPreprocessor:
    categorical_columns: tuple[str, ...]
    category_levels: dict[str, tuple[str, ...]]
    feature_columns: tuple[str, ...]


def _quality_summary(frame: pd.DataFrame) -> dict[str, int]:
    return {
        "rows": len(frame),
        "columns": len(frame.columns),
        "missing_values": int(frame.isna().sum().sum()),
        "duplicate_rows": int(frame.duplicated().sum()),
    }


def _validate_feature_selection(config: PreprocessingConfig) -> None:
    unknown = [column for column in config.prediction_features if column not in EXPECTED_COLUMNS]
    forbidden = [column for column in config.prediction_features if column in LEAKAGE_PRONE_COLUMNS]
    if unknown:
        raise ValueError(f"Unknown prediction features: {unknown}")
    if forbidden:
        raise ValueError(f"Leakage-prone prediction features are not allowed: {forbidden}")
    if len(set(config.prediction_features)) != len(config.prediction_features):
        raise ValueError("Prediction feature list contains duplicates")


def preprocess_validated(frame: pd.DataFrame, config: PreprocessingConfig | None = None) -> PreparedData:
    """Copy validated data and normalize representation without fitting statistics."""
    config = config or PreprocessingConfig()
    _validate_feature_selection(config)
    missing = [column for column in EXPECTED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Preprocessing requires validated columns: {missing}")
    result = frame.loc[:, EXPECTED_COLUMNS].copy(deep=True)
    before = _quality_summary(result)

    result["date"] = pd.to_datetime(result["date"], errors="raise")
    for column in NUMERIC_COLUMNS:
        values = pd.to_numeric(result[column], errors="raise")
        result[column] = values.astype("int8") if column == "stockout_flag" else values.astype("float64")
    for column in CATEGORICAL_COLUMNS:
        result[column] = result[column].astype("string")

    after = _quality_summary(result)
    return PreparedData(result, config.prediction_features, before, after)


def _parse_date(value: str) -> pd.Timestamp:
    return pd.Timestamp(value)


def split_by_date(frame: pd.DataFrame, config: SplitConfig | None = None) -> SplitResult:
    """Partition rows into fixed non-overlapping dates without shuffling."""
    config = config or SplitConfig()
    if "date" not in frame.columns:
        raise ValueError("Chronological split requires a date column")
    dates = pd.to_datetime(frame["date"], errors="raise")
    boundaries = {
        "train": (_parse_date(config.train_start), _parse_date(config.train_end)),
        "validation": (_parse_date(config.validation_start), _parse_date(config.validation_end)),
        "test": (_parse_date(config.test_start), _parse_date(config.test_end)),
    }
    expected = pd.Series(False, index=frame.index)
    partitions: dict[str, pd.DataFrame] = {}
    for name, (start, end) in boundaries.items():
        mask = dates.between(start, end, inclusive="both")
        if (expected & mask).any():
            raise ValueError("Configured split dates overlap")
        expected |= mask
        partitions[name] = frame.loc[mask].copy(deep=True)
    if (~expected).any():
        unexpected = sorted(dates.loc[~expected].dt.strftime("%Y-%m-%d").unique())
        raise ValueError(f"unexpected dates outside configured split: {unexpected}")
    combined_indices = pd.concat([part.index.to_series() for part in partitions.values()])
    if len(combined_indices) != len(frame) or combined_indices.duplicated().any():
        raise ValueError("Split records are missing or duplicated")

    report = {}
    for name, part in partitions.items():
        report[name] = {
            "rows": len(part),
            "start": part["date"].min().strftime("%Y-%m-%d") if len(part) else None,
            "end": part["date"].max().strftime("%Y-%m-%d") if len(part) else None,
        }
    return SplitResult(partitions["train"], partitions["validation"], partitions["test"], report)


def fit_preprocessor(train_frame: pd.DataFrame, config: PreprocessingConfig | None = None) -> FittedPreprocessor:
    """Learn only training category levels; no target or validation data is read."""
    config = config or PreprocessingConfig()
    _validate_feature_selection(config)
    levels = {}
    for column in CATEGORICAL_COLUMNS:
        if column in config.prediction_features:
            levels[column] = tuple(sorted(train_frame[column].astype("string").dropna().unique().tolist()))
    return FittedPreprocessor(
        categorical_columns=tuple(levels), category_levels=levels,
        feature_columns=config.prediction_features,
    )


def transform_with_preprocessor(fitted: FittedPreprocessor, frame: pd.DataFrame) -> pd.DataFrame:
    """Apply training-learned category levels without refitting on later data."""
    missing = [column for column in fitted.feature_columns if column not in frame.columns]
    if missing:
        raise ValueError(f"Transformation input is missing features: {missing}")
    result = frame.loc[:, fitted.feature_columns].copy(deep=True)
    for column in fitted.categorical_columns:
        known = set(fitted.category_levels[column])
        values = result[column].astype("string")
        result[column] = values.where(values.isin(known), "__UNKNOWN__").astype("string")
    if "date" in result.columns:
        result["date"] = pd.to_datetime(result["date"], errors="raise")
    return result
