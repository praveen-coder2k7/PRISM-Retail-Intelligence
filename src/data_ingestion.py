"""Read-only loading and validation for the retail pricing dataset."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

EXPECTED_COLUMNS = [
    "date", "product_id", "category", "brand", "region", "channel", "season",
    "base_price", "current_price", "price_change_pct", "discount_pct",
    "promotion_type", "units_sold", "revenue", "inventory_level",
    "stockout_flag", "demand_index",
]
NUMERIC_COLUMNS = [
    "base_price", "current_price", "price_change_pct", "discount_pct",
    "units_sold", "revenue", "inventory_level", "stockout_flag", "demand_index",
]
CATEGORICAL_COLUMNS = [
    "product_id", "category", "brand", "region", "channel", "season", "promotion_type",
]
EXPECTED_BRANDS = {
    "Adidas", "Apple", "Asics", "Bose", "Coach", "DailyFresh", "Decathlon", "Dove",
    "Fitbit", "Fossil", "FreshFarm", "GreatValue", "H&M", "HomeGoods", "Ikea",
    "Loreal", "Mainstays", "Maybelline", "NatureBest", "Neutrogena", "New Balance",
    "Nike", "Olay", "OrganicCo", "Puma", "Ray-Ban", "Samsung", "Sony", "Spalding",
    "Target", "Under Armour", "Wayfair", "Wilson",
}
EXPECTED_CATEGORIES = {
    "category": {"Accessories", "Apparel", "Beauty", "Electronics", "Groceries", "Home", "Shoes", "Sports"},
    "brand": EXPECTED_BRANDS,
    "region": {"AU", "CA", "DE", "IN", "UK", "US"},
    "channel": {"app", "mobile", "web"},
    "season": {"Spring", "Winter"},
    "promotion_type": {"Buy One Get One", "Clearance", "Flash Sale", "Member Offer", "None", "Percentage Discount"},
}
EXPECTED_START_DATE = pd.Timestamp("2026-01-01")
EXPECTED_END_DATE = pd.Timestamp("2026-03-31")
EXPECTED_PRODUCTS = 640
EXPECTED_DATES = 90
EXPECTED_OBSERVATIONS_PER_DATE = 1920


class DataValidationError(ValueError):
    """Raised when data cannot safely enter the modelling workflow."""


@dataclass(frozen=True)
class DataQualityReport:
    rows: int
    columns: int
    dates: int
    observations_per_date: tuple[int, ...]
    products: int
    missing_values: int
    duplicate_rows: int
    invalid_records: int
    outlier_counts: dict[str, int]
    stockout_distribution: dict[int, int]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly summary for logs or later reporting."""
        return self.__dict__.copy() | {"observations_per_date": list(self.observations_per_date)}


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a CSV without changing the source file."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    try:
        return pd.read_csv(csv_path, keep_default_na=False)
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise DataValidationError(f"Could not parse CSV file {csv_path}: {exc}") from exc


def load_csv_through_date(path: str | Path, end_date: str | pd.Timestamp, *, chunksize: int = 10000) -> pd.DataFrame:
    """Load only rows through ``end_date`` while filtering each CSV chunk."""
    csv_path = Path(path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    cutoff = pd.Timestamp(end_date)
    kept = []
    try:
        for chunk in pd.read_csv(csv_path, keep_default_na=False, chunksize=chunksize):
            dates = pd.to_datetime(chunk["date"], errors="raise")
            mask = dates <= cutoff
            if mask.any():
                selected = chunk.loc[mask].copy()
                selected["date"] = dates.loc[mask]
                kept.append(selected)
    except (pd.errors.ParserError, UnicodeDecodeError, KeyError) as exc:
        raise DataValidationError(f"Could not safely parse bounded CSV file {csv_path}: {exc}") from exc
    result = pd.concat(kept, ignore_index=True) if kept else pd.DataFrame()
    if result.empty:
        raise DataValidationError("No rows were found at or before the requested cutoff")
    if result["date"].max() > cutoff:
        raise DataValidationError("bounded loader returned a row after the requested cutoff")
    return result


def _check_columns(frame: pd.DataFrame) -> None:
    missing = [column for column in EXPECTED_COLUMNS if column not in frame.columns]
    unexpected = [column for column in frame.columns if column not in EXPECTED_COLUMNS]
    errors = []
    if missing:
        errors.append(f"Missing required columns: {missing}")
    if unexpected:
        errors.append(f"Unexpected columns: {unexpected}")
    if errors:
        raise DataValidationError("; ".join(errors))


def _numeric_copy(frame: pd.DataFrame) -> pd.DataFrame:
    converted = frame.copy()
    errors = []
    for column in NUMERIC_COLUMNS:
        values = pd.to_numeric(converted[column], errors="coerce")
        bad = values.isna() & converted[column].notna()
        if bad.any():
            errors.append(f"Invalid numeric value in {column} at rows {list(converted.index[bad][:5])}")
        converted[column] = values
    if errors:
        raise DataValidationError("; ".join(errors))
    return converted


def _check_domains(frame: pd.DataFrame) -> None:
    errors = []
    for column, allowed in EXPECTED_CATEGORIES.items():
        unexpected = sorted(set(frame[column].dropna()) - allowed)
        if unexpected:
            errors.append(f"Unexpected values in {column}: {unexpected[:5]}")
    if frame["product_id"].astype(str).map(lambda value: re.fullmatch(r"P\d{4}", value) is None).any():
        errors.append("Invalid product_id format; expected values such as P1001")
    ranges = {
        "base_price": (0, None), "current_price": (0, None), "price_change_pct": (-100, 100),
        "discount_pct": (0, 100), "units_sold": (0, None), "revenue": (0, None),
        "inventory_level": (0, None), "stockout_flag": (0, 1), "demand_index": (0, None),
    }
    for column, (minimum, maximum) in ranges.items():
        values = frame[column]
        invalid = (values < minimum) | (values > maximum if maximum is not None else False)
        if invalid.any():
            errors.append(f"Out-of-range values in {column}: {int(invalid.sum())} rows")
    if errors:
        raise DataValidationError("; ".join(errors))


def _tukey_outliers(series: pd.Series) -> int:
    if series.empty:
        return 0
    first, third = series.quantile([0.25, 0.75])
    iqr = third - first
    return int(((series < first - 1.5 * iqr) | (series > third + 1.5 * iqr)).sum())


def validate_dataframe(frame: pd.DataFrame, expected_rows: int | None = 172800) -> DataQualityReport:
    """Validate schema and values, returning a report without deleting rows."""
    _check_columns(frame)
    if frame.empty:
        raise DataValidationError("Dataset is empty")
    if expected_rows is not None and len(frame) != expected_rows:
        raise DataValidationError(f"Expected {expected_rows} rows but found {len(frame)}")
    missing = int(frame.isna().sum().sum())
    empty_text = 0
    for column in frame.select_dtypes(include=["object"]).columns:
        empty_text += int(frame[column].astype(str).str.strip().eq("").sum())
    missing += empty_text
    if missing:
        raise DataValidationError(f"Missing values found: {missing}")
    duplicates = int(frame.duplicated(keep=False).sum())
    if duplicates:
        raise DataValidationError(f"duplicate rows found: {duplicates}")

    converted = _numeric_copy(frame)
    dates = pd.to_datetime(frame["date"], errors="coerce")
    if dates.isna().any():
        raise DataValidationError(f"Invalid date values in rows {list(frame.index[dates.isna()][:5])}")
    if dates.min() < EXPECTED_START_DATE or dates.max() > EXPECTED_END_DATE:
        raise DataValidationError(f"date range {dates.min().date()} to {dates.max().date()} is outside the expected range")
    converted["date"] = dates
    _check_domains(converted)
    revenue_difference = (converted["revenue"] - converted["current_price"] * converted["units_sold"]).abs()
    if (revenue_difference > 0.011).any():
        raise DataValidationError("Revenue is inconsistent with current_price * units_sold")

    counts = converted.groupby("date").size().sort_index()
    if expected_rows == 172800:
        if converted["date"].nunique() != EXPECTED_DATES:
            raise DataValidationError(f"Expected {EXPECTED_DATES} dates but found {converted['date'].nunique()}")
        if converted["product_id"].nunique() != EXPECTED_PRODUCTS:
            raise DataValidationError(f"Expected {EXPECTED_PRODUCTS} products but found {converted['product_id'].nunique()}")
        if len(counts) != EXPECTED_DATES or set(counts.tolist()) != {EXPECTED_OBSERVATIONS_PER_DATE}:
            raise DataValidationError(f"Expected {EXPECTED_OBSERVATIONS_PER_DATE} observations per date")
    continuous_columns = [column for column in NUMERIC_COLUMNS if column != "stockout_flag"]
    return DataQualityReport(
        rows=len(converted), columns=len(converted.columns), dates=converted["date"].nunique(),
        observations_per_date=tuple(int(value) for value in counts.tolist()),
        products=int(converted["product_id"].nunique()), missing_values=missing,
        duplicate_rows=duplicates, invalid_records=0,
        outlier_counts={column: _tukey_outliers(converted[column]) for column in continuous_columns},
        stockout_distribution={int(value): int(count) for value, count in converted["stockout_flag"].value_counts().sort_index().items()},
    )
