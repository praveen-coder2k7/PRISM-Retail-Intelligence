import unittest
from unittest.mock import patch
import hashlib
import json
import pickle
import tempfile
from pathlib import Path

import pandas as pd

from src.historical_features import FEATURE_COLUMNS
from src.fixed_horizon import build_training_windows
from src.model_training import EXPECTED_FEATURE_COLUMNS, ModelConfig, prepare_partitions, train_and_evaluate, train_fixed_horizon, write_fixed_horizon_artifacts


class ModelTrainingTests(unittest.TestCase):
    EXPECTED_FEATURES = [
        "day_of_week", "day_of_month", "month", "is_weekend", "dow_sin", "dow_cos",
        "entity_lag_1_units", "entity_lag_7_units", "entity_lag_14_units",
        "entity_roll_mean_7", "entity_roll_mean_14", "entity_historical_mean_units",
        "entity_historical_count", "product_prior_mean_units", "product_prior_count",
        "category_prior_mean_units", "category_prior_count", "historical_sales_fallback",
    ]

    def _frame(self):
        rows = []
        for day in pd.date_range("2026-01-01", "2026-03-06"):
            for channel, value in (("web", 10.0), ("mobile", 12.0)):
                rows.append({"date": day, "product_id": "P1", "region": "AU", "channel": channel, "category": "Shoes", "units_sold": value})
        return pd.DataFrame(rows)

    def test_partitions_preserve_grain_and_numeric_contract(self):
        train, validation = prepare_partitions(self._frame())
        self.assertEqual(len(train), 63 * 2)
        self.assertEqual(len(validation), 2 * 2)
        self.assertEqual(train.attrs.get("prediction_grain"), ["date", "product_id", "region", "channel"])
        self.assertEqual(list(FEATURE_COLUMNS), self.EXPECTED_FEATURES)
        self.assertEqual(EXPECTED_FEATURE_COLUMNS, self.EXPECTED_FEATURES)
        self.assertEqual(list(train[FEATURE_COLUMNS].columns), self.EXPECTED_FEATURES)
        self.assertFalse(set(["units_sold", "revenue", "demand_index", "stockout_flag"]).intersection(FEATURE_COLUMNS))

    def test_training_evaluation_returns_metrics(self):
        train, validation = prepare_partitions(self._frame())
        _, result = train_and_evaluate(train, validation, ModelConfig(max_iter=5))
        self.assertEqual(result["target"], "units_sold")
        self.assertEqual(result["comparison_rows"], len(validation))
        self.assertIn("previous_day", result["comparators"])
        self.assertIn("previous_week", result["comparators"])
        self.assertIn("history_only_fallback", result["comparators"])

    def test_training_evaluation_passes_aligned_sample_weights(self):
        train, validation = prepare_partitions(self._frame())
        weights = pd.Series(1.0, index=train.index)
        model, result = train_and_evaluate(train, validation, ModelConfig(max_iter=5), sample_weight=weights)
        self.assertEqual(len(result["feature_names"]), 18)
        self.assertIsNotNone(model)

    def test_fixed_horizon_adapter_passes_builder_weights_without_fitting(self):
        source = self._frame()
        validation = source[source["date"].between("2026-03-05", "2026-03-06")].copy()
        validation = validation.iloc[:0].copy()
        with patch("src.model_training.train_and_evaluate", return_value=("model", {"ok": True})) as call:
            model, result, metadata = train_fixed_horizon(source, validation, ModelConfig(max_iter=5))
        self.assertEqual(model, "model")
        self.assertEqual(result, {"ok": True})
        train_argument = call.call_args.args[0]
        expected_windows, _ = build_training_windows(source)
        self.assertEqual(list(train_argument.loc[:, self.EXPECTED_FEATURES].columns), self.EXPECTED_FEATURES)
        self.assertEqual(train_argument["units_sold"].tolist(), expected_windows["units_sold"].tolist())
        self.assertEqual(len(call.call_args.args[0]), len(call.call_args.kwargs["sample_weight"]))
        self.assertEqual(metadata["forecast_mode"], "fixed_horizon")
        self.assertEqual(call.call_args.kwargs["sample_weight"].tolist(), expected_windows["sample_weight"].tolist())

    def test_fixed_horizon_evaluator_uses_target_free_validation_and_common_methods(self):
        class FakeEstimator:
            last = None
            def __init__(self, **kwargs):
                FakeEstimator.last = self
            def fit(self, X, y, sample_weight=None):
                self.fit_columns = list(X.columns)
                self.y = y.copy()
                self.weights = sample_weight.copy()
                return self
            def predict(self, X):
                self.predict_columns = list(X.columns)
                return [10.0] * len(X)

        from src.model_training import run_fixed_horizon_experiment
        source = self._frame()
        extra = [{"date": day, "product_id": "P1", "region": "AU", "channel": channel, "category": "Shoes", "units_sold": value}
                 for day in pd.date_range("2026-03-07", "2026-03-18")
                 for channel, value in (("web", 10.0), ("mobile", 12.0))]
        source = pd.concat([source, pd.DataFrame(extra)], ignore_index=True)
        result = run_fixed_horizon_experiment(source, estimator_factory=FakeEstimator)
        self.assertEqual(FakeEstimator.last.fit_columns, self.EXPECTED_FEATURES)
        self.assertNotIn("units_sold", FakeEstimator.last.predict_columns)
        self.assertEqual(result["validation_rows"], len(source.loc[source["date"].between("2026-03-05", "2026-03-18")]))
        self.assertEqual(set(result["metrics"]), {"overall", "days_1_7", "days_8_14", "per_day"})
        self.assertEqual(set(result["metrics"]["overall"]), {"hgb", "previous_day_exact", "previous_week_exact", "history_only_fallback", "origin_carry_forward", "same_weekday_seasonal_naive"})

    def test_fixed_horizon_artifact_writer_creates_files_hashes_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.csv"
            dataset.write_text("date,value\n2026-03-18,1\n", encoding="utf-8")
            report = {"scored": pd.DataFrame({"date": ["2026-03-05"], "prediction": [1.0]}), "metrics": {"overall": {}}}
            run_dir = write_fixed_horizon_artifacts({"mock_model": True}, report, root, config={"forecast_days": 14}, dataset_path=dataset)
            self.assertTrue((run_dir / "model.pkl").is_file())
            self.assertTrue((run_dir / "validation_predictions.csv").is_file())
            self.assertTrue((run_dir / "metrics.json").is_file())
            self.assertTrue((run_dir / "README.md").is_file())
            payload = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["dataset_sha256"], hashlib.sha256(dataset.read_bytes()).hexdigest())
            self.assertEqual(payload["model_sha256"], hashlib.sha256((run_dir / "model.pkl").read_bytes()).hexdigest())
            with self.assertRaises(FileExistsError):
                write_fixed_horizon_artifacts({"mock_model": True}, report, root, config={}, dataset_path=dataset)


if __name__ == "__main__":
    unittest.main()
