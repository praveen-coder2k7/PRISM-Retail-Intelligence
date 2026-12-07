"""First approved ML candidate: leakage-safe HGB training and validation evaluation."""
from __future__ import annotations

import hashlib
import json
import pickle
import platform
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance

from .baseline_models import previous_day_baseline, previous_week_baseline
from .evaluation import mae, r2, rmse, wape
from .historical_features import FEATURE_COLUMNS, build_historical_features
from .fixed_horizon import build_training_windows
from .fixed_horizon import build_validation_features, fixed_baseline_predictions

EXPECTED_FEATURE_COLUMNS = [
    "day_of_week", "day_of_month", "month", "is_weekend", "dow_sin", "dow_cos",
    "entity_lag_1_units", "entity_lag_7_units", "entity_lag_14_units",
    "entity_roll_mean_7", "entity_roll_mean_14", "entity_historical_mean_units",
    "entity_historical_count", "product_prior_mean_units", "product_prior_count",
    "category_prior_mean_units", "category_prior_count", "historical_sales_fallback",
]

PREDICTION_KEY = ["date", "product_id", "region", "channel"]
TRAIN_START, TRAIN_END = "2026-01-01", "2026-03-04"
VALIDATION_START, VALIDATION_END = "2026-03-05", "2026-03-18"
TEST_START, TEST_END = "2026-03-19", "2026-03-31"

@dataclass(frozen=True)
class ModelConfig:
    loss: str = "squared_error"
    learning_rate: float = 0.08
    max_iter: int = 250
    max_leaf_nodes: int = 31
    min_samples_leaf: int = 20
    l2_regularization: float = 0.0
    max_bins: int = 255
    early_stopping: bool = False
    random_state: int = 20261202


def _metrics(actual: pd.Series, predicted: np.ndarray) -> dict[str, object]:
    finite = np.isfinite(predicted)
    if not finite.all():
        raise ValueError(f"predictions contain {int((~finite).sum())} non-finite values")
    return {
        "rows_scored": int(len(actual)),
        "mae": mae(actual.to_numpy(), predicted).value,
        "rmse": rmse(actual.to_numpy(), predicted).value,
        "wape": wape(actual.to_numpy(), predicted).value,
        "wape_status": wape(actual.to_numpy(), predicted).status,
        "r2": r2(actual.to_numpy(), predicted).value,
    }


def _validate_contract(frame: pd.DataFrame) -> None:
    if frame.duplicated(PREDICTION_KEY).any():
        raise ValueError("prediction grain is not unique")
    forbidden = {"units_sold", "revenue", "demand_index", "stockout_flag"}
    if forbidden.intersection(FEATURE_COLUMNS):
        raise AssertionError("forbidden predictor entered feature contract")
    if list(FEATURE_COLUMNS) != EXPECTED_FEATURE_COLUMNS:
        raise AssertionError("historical feature contract does not match the approved ordered 18-feature list")
    if len(frame) != len(frame[PREDICTION_KEY].drop_duplicates()):
        raise ValueError("original prediction observations were not preserved")


def prepare_partitions(source: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build only training and validation features. The test partition is not read."""
    source = source.copy(deep=True)
    source["date"] = pd.to_datetime(source["date"], errors="raise")
    train = source[source["date"].between(TRAIN_START, TRAIN_END)].copy()
    validation = source[source["date"].between(VALIDATION_START, VALIDATION_END)].copy()
    if train.empty or validation.empty:
        raise ValueError("training and validation partitions must both be non-empty")
    train_features = build_historical_features(train, mode="daily_rolling")
    validation_features = build_historical_features(validation, history_frame=train, mode="daily_rolling")
    _validate_contract(train_features)
    _validate_contract(validation_features)
    return train_features, validation_features


def train_fixed_horizon(source: pd.DataFrame, validation_features: pd.DataFrame, config: ModelConfig | None = None):
    """Train through the fixed-horizon builder using its row-aligned weights.

    This adapter is intentionally separate from ``prepare_partitions`` so the
    existing daily-rolling experiment remains unchanged.
    """
    windows, metadata = build_training_windows(source)
    feature_names = list(FEATURE_COLUMNS)
    X = windows.loc[:, feature_names]
    y = windows.loc[:, "units_sold"]
    weights = windows.loc[:, "sample_weight"]
    if len(X) != len(y) or len(X) != len(weights):
        raise ValueError("fixed-horizon X, y, and sample_weight rows are misaligned")
    if list(X.columns) != feature_names:
        raise AssertionError("fixed-horizon feature order changed")
    if not X.index.equals(y.index) or not X.index.equals(weights.index):
        raise ValueError("fixed-horizon X, y, and sample_weight indexes are misaligned")
    model, results = train_and_evaluate(X.assign(units_sold=y), validation_features, config, sample_weight=weights)
    return model, results, metadata


def prepare_fixed_horizon_training(source: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.Series, dict[str, object]]:
    """Prepare fixed-horizon X, y, and builder-owned weights without fitting."""
    windows, metadata = build_training_windows(source)
    X = windows.loc[:, FEATURE_COLUMNS].copy()
    y = windows.loc[:, "units_sold"].copy()
    weights = windows.loc[:, "sample_weight"].copy()
    if not X.index.equals(y.index) or not X.index.equals(weights.index):
        raise ValueError("fixed-horizon training matrices are not index-aligned")
    return X, y, weights, metadata


def prepare_fixed_horizon_validation(source: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Return target-free validation predictors and separate scoring targets."""
    source = source.copy(deep=True)
    source["date"] = pd.to_datetime(source["date"], errors="raise")
    validation = source[source["date"].between("2026-03-05", "2026-03-18")].copy()
    from .fixed_horizon import build_validation_features
    predictors = build_validation_features(source)
    targets = validation.set_index(["date", "product_id", "region", "channel"])["units_sold"]
    keys = ["date", "product_id", "region", "channel"]
    if predictors["units_sold"].any() if "units_sold" in predictors else False:
        raise AssertionError("fixed-horizon predictors unexpectedly contain units_sold")
    if predictors.duplicated(keys).any() or len(predictors) != len(targets):
        raise ValueError("fixed-horizon validation predictors and targets are misaligned")
    return predictors, targets


def run_fixed_horizon_experiment(source: pd.DataFrame, config: ModelConfig | None = None, estimator_factory=None) -> dict[str, object]:
    """Run one origin-anchored evaluation; callers must explicitly invoke it."""
    source = source.copy(deep=True)
    source["date"] = pd.to_datetime(source["date"], errors="raise")
    X_train, y_train, weights, training_metadata = prepare_fixed_horizon_training(source)
    validation_predictors, validation_targets = prepare_fixed_horizon_validation(source)
    history = source[source["date"] <= pd.Timestamp("2026-03-04")].copy()
    if estimator_factory is None:
        estimator_factory = HistGradientBoostingRegressor
    estimator = estimator_factory(**asdict(config or ModelConfig()))
    estimator.fit(X_train, y_train, sample_weight=weights)
    prediction = np.asarray(estimator.predict(validation_predictors.loc[:, FEATURE_COLUMNS]), dtype="float64")
    validation = validation_predictors[["date", "product_id", "region", "channel"]].copy()
    validation["horizon_day"] = (validation["date"] - pd.Timestamp("2026-03-04")).dt.days
    validation["actual"] = validation_targets.to_numpy()
    key_columns = ["date", "product_id", "region", "channel"]
    predictions = {"hgb": validation_predictors[key_columns].copy()}
    predictions["hgb"]["prediction"] = prediction
    for name, frame in fixed_baseline_predictions(validation_predictors, history, pd.Timestamp("2026-03-04")).items():
        predictions[name] = frame[key_columns + ["prediction"]].reset_index(drop=True)
    scored = validation.reset_index(drop=True)
    methods = ["hgb", "previous_day_exact", "previous_week_exact", "history_only_fallback", "origin_carry_forward", "same_weekday_seasonal_naive"]
    expected_keys = set(map(tuple, validation[key_columns].itertuples(index=False, name=None)))
    key_audit = {"actual_validation_key_count": len(expected_keys), "methods": {}, "all_methods_identical": True}
    for name, frame in predictions.items():
        candidate = set(map(tuple, frame[key_columns].itertuples(index=False, name=None)))
        rows = list(map(tuple, frame[key_columns].itertuples(index=False, name=None)))
        duplicate_count = len(rows) - len(set(rows))
        missing = expected_keys - candidate
        unexpected = candidate - expected_keys
        key_audit["methods"][name] = {"key_count": len(candidate), "duplicate_key_count": duplicate_count, "missing_keys": len(missing), "unexpected_keys": len(unexpected), "excluded_rows": duplicate_count + len(missing) + len(unexpected), "reason": "duplicate, missing, or unexpected keys" if duplicate_count or missing or unexpected else None}
        if duplicate_count or missing or unexpected:
            key_audit["all_methods_identical"] = False
    if not key_audit["all_methods_identical"]:
        raise ValueError(f"fixed-horizon key audit failed: {key_audit}")
    for name, frame in predictions.items():
        scored = scored.merge(frame.rename(columns={"prediction": name}), on=key_columns, how="left", validate="one_to_one")
    def metric_group(frame):
        return {name: _metrics(frame["actual"], frame[name]) for name in methods}
    groups = {"overall": metric_group(scored), "days_1_7": metric_group(scored[scored.horizon_day.between(1, 7)]), "days_8_14": metric_group(scored[scored.horizon_day.between(8, 14)])}
    groups["per_day"] = {str(day): metric_group(scored[scored.horizon_day == day]) for day in range(1, 15)}
    return {"model": estimator, "training": training_metadata, "validation_rows": len(scored), "scored": scored, "metrics": groups, "key_audit": key_audit, "excluded_rows": 0}


def write_fixed_horizon_artifacts(model, report: dict[str, object], output_root: Path, *, config: dict[str, object], dataset_path: Path) -> Path:
    """Write a new fixed-horizon report directory without overwriting anything."""
    run_dir = output_root / "hgb_fixed_horizon_20261203"
    if run_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing experiment: {run_dir}")
    run_dir.mkdir(parents=True)
    model_path = run_dir / "model.pkl"
    with model_path.open("wb") as handle:
        pickle.dump(model, handle, protocol=pickle.HIGHEST_PROTOCOL)
    scored = report["scored"]
    scored.to_csv(run_dir / "validation_predictions.csv", index=False)
    payload = {key: value for key, value in report.items() if key not in {"scored", "model"}}
    payload.update({"config": config, "dataset_path": str(dataset_path.resolve()), "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(), "model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(), "packages": {"python": sys.version, "pandas": pd.__version__, "numpy": np.__version__, "scikit_learn": sklearn.__version__}})
    (run_dir / "metrics.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    (run_dir / "README.md").write_text("Fixed-horizon validation-only experiment. Validation uses one March 4 origin and full_horizon predictors. Test dates and targets are intentionally excluded. Reproduce by loading data only through 2026-03-18, running the fixed-horizon evaluator, and comparing the recorded key audit and checksums.", encoding="utf-8")
    return run_dir


def train_and_evaluate(train_features: pd.DataFrame, validation_features: pd.DataFrame, config: ModelConfig | None = None, sample_weight: pd.Series | np.ndarray | None = None) -> tuple[HistGradientBoostingRegressor, dict[str, object]]:
    config = config or ModelConfig()
    X_train = train_features.loc[:, FEATURE_COLUMNS]
    y_train = train_features["units_sold"].to_numpy(dtype="float64")
    X_validation = validation_features.loc[:, FEATURE_COLUMNS]
    y_validation = validation_features["units_sold"]
    model = HistGradientBoostingRegressor(**asdict(config))
    start = perf_counter()
    if sample_weight is not None:
        sample_weight = np.asarray(sample_weight, dtype="float64")
        if sample_weight.ndim != 1 or len(sample_weight) != len(X_train):
            raise ValueError("sample_weight must be one-dimensional and aligned with training rows")
        if not np.isfinite(sample_weight).all() or (sample_weight < 0).any():
            raise ValueError("sample_weight must contain finite non-negative values")
    model.fit(X_train, y_train, sample_weight=sample_weight)
    fit_seconds = perf_counter() - start
    prediction_start = perf_counter()
    prediction = model.predict(X_validation)
    prediction_seconds = perf_counter() - prediction_start
    results: dict[str, object] = {
        "model": "HistGradientBoostingRegressor",
        "config": asdict(config),
        "feature_names": list(FEATURE_COLUMNS),
        "prediction_grain": PREDICTION_KEY,
        "target": "units_sold",
        "history_mode": "daily_rolling",
        "fit_seconds": fit_seconds,
        "prediction_seconds": prediction_seconds,
        "train_rows": len(train_features),
        "validation_rows": len(validation_features),
        "validation": _metrics(y_validation, prediction),
    }
    importance_start = perf_counter()
    importance = permutation_importance(model, X_validation, y_validation, n_repeats=3, random_state=config.random_state, scoring="neg_mean_absolute_error", n_jobs=1)
    importance_seconds = perf_counter() - importance_start
    results["permutation_importance_seconds"] = importance_seconds
    results["permutation_importance"] = [
        {"feature": feature, "mean": float(mean), "std": float(std)}
        for feature, mean, std in sorted(zip(FEATURE_COLUMNS, importance.importances_mean, importance.importances_std), key=lambda item: item[1], reverse=True)
    ]
    # All three comparators are scored on the same validation rows. The history
    # frame is training only, and no test rows or test targets enter this call.
    day = previous_day_baseline(validation_features, history_frame=train_features, mode="daily_rolling")
    week = previous_week_baseline(validation_features, history_frame=train_features, mode="daily_rolling")
    fallback = validation_features["historical_sales_fallback"].to_numpy(dtype="float64")
    actual = validation_features["units_sold"].to_numpy(dtype="float64")
    predictions = {"hgb": prediction, "previous_day": day["prediction"].to_numpy(), "previous_week": week["prediction"].to_numpy(), "history_only_fallback": fallback}
    eligible = np.ones(len(actual), dtype=bool)
    for values in predictions.values():
        eligible &= np.isfinite(values)
    if not eligible.all():
        raise ValueError("baseline comparison has ineligible validation rows; no silent imputation is allowed")
    results["comparison_rows"] = int(eligible.sum())
    results["comparators"] = {name: _metrics(pd.Series(actual[eligible]), values[eligible]) for name, values in predictions.items()}
    return model, results


def write_experiment_artifacts(model: HistGradientBoostingRegressor, results: dict[str, object], source_path: Path, output_root: Path) -> Path:
    write_start = perf_counter()
    run_id = "hgb_first_candidate_20261202"
    run_dir = output_root / run_id
    if run_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing experiment: {run_dir}")
    run_dir.mkdir(parents=True)
    source_path = source_path.resolve()
    source_bytes = source_path.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    results = dict(results)
    results["experiment_id"] = run_id
    results["source_path"] = str(source_path)
    results["dataset_path"] = str(source_path)
    results["dataset_size_bytes"] = len(source_bytes)
    results["dataset_sha256"] = source_hash
    results["source_sha256"] = source_hash
    results["python"] = sys.version
    results["platform"] = platform.platform()
    packages = dict(results.get("packages", {}))
    packages.update({"python": sys.version, "pandas": pd.__version__, "numpy": np.__version__, "scikit_learn": sklearn.__version__})
    results["packages"] = packages
    results["runtime_fields_note"] = "Only recorded phase timings are reported; unavailable historical timings are not estimated. Peak memory was not measured."
    with (run_dir / "model.pkl").open("wb") as handle:
        pickle.dump(model, handle, protocol=pickle.HIGHEST_PROTOCOL)
    model_path = (run_dir / "model.pkl").resolve()
    results["model_artifact_path"] = str(model_path)
    results["model_artifact_sha256"] = hashlib.sha256(model_path.read_bytes()).hexdigest()
    results["artifact_writing_seconds"] = perf_counter() - write_start
    results["total_experiment_runtime_seconds"] = results.get("total_experiment_runtime_seconds", None)
    (run_dir / "results.json").write_text(json.dumps(results, indent=2, allow_nan=False), encoding="utf-8")
    (run_dir / "README.md").write_text("First HGB candidate. Validation-only evaluation; test partition deliberately untouched.\n", encoding="utf-8")
    return run_dir
