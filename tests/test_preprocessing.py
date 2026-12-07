from pathlib import Path
import unittest

import pandas as pd

from src.preprocessing import (
    PreprocessingConfig,
    SplitConfig,
    fit_preprocessor,
    preprocess_validated,
    split_by_date,
    transform_with_preprocessor,
)


COLUMNS = [
    "date", "product_id", "category", "brand", "region", "channel", "season",
    "base_price", "current_price", "price_change_pct", "discount_pct",
    "promotion_type", "units_sold", "revenue", "inventory_level",
    "stockout_flag", "demand_index",
]


def fixture_frame() -> pd.DataFrame:
    rows = []
    for date in ["2026-01-01", "2026-03-04", "2026-03-05", "2026-03-18", "2026-03-19", "2026-03-31"]:
        rows.append({
            "date": date, "product_id": "P1001", "category": "Shoes", "brand": "Nike",
            "region": "AU", "channel": "mobile", "season": "Winter", "base_price": 100.0,
            "current_price": 90.0, "price_change_pct": -10.0, "discount_pct": 10.0,
            "promotion_type": "None", "units_sold": 10.0, "revenue": 900.0,
            "inventory_level": 100.0, "stockout_flag": int(date == "2026-03-31"), "demand_index": 100.0,
        })
    return pd.DataFrame(rows, columns=COLUMNS)


class PreprocessingTests(unittest.TestCase):
    def test_preprocessing_does_not_mutate_input(self):
        frame = fixture_frame()
        original = frame.copy(deep=True)
        preprocess_validated(frame)
        pd.testing.assert_frame_equal(frame, original)

    def test_preprocessing_has_consistent_types_and_stable_order(self):
        processed = preprocess_validated(fixture_frame()).frame
        self.assertEqual(list(processed.columns), COLUMNS)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(processed["date"]))
        self.assertTrue(pd.api.types.is_float_dtype(processed["units_sold"]))
        self.assertTrue(pd.api.types.is_integer_dtype(processed["stockout_flag"]))
        self.assertEqual(set(processed["stockout_flag"].tolist()), {0, 1})
        self.assertTrue(pd.api.types.is_string_dtype(processed["product_id"]))

    def test_split_boundaries_and_counts_are_exact(self):
        result = split_by_date(preprocess_validated(fixture_frame()).frame)
        self.assertEqual(len(result.train), 2)
        self.assertEqual(len(result.validation), 2)
        self.assertEqual(len(result.test), 2)
        self.assertEqual(result.report["train"]["start"], "2026-01-01")
        self.assertEqual(result.report["validation"]["end"], "2026-03-18")
        self.assertEqual(result.report["test"]["start"], "2026-03-19")

    def test_split_has_no_overlap_or_duplicate_records(self):
        result = split_by_date(preprocess_validated(fixture_frame()).frame)
        combined = pd.concat([result.train, result.validation, result.test])
        self.assertEqual(len(combined), len(fixture_frame()))
        self.assertEqual(combined.index.duplicated().sum(), 0)
        self.assertEqual(set(result.train["date"]) & set(result.validation["date"]), set())
        self.assertEqual(set(result.validation["date"]) & set(result.test["date"]), set())

    def test_unexpected_date_is_rejected(self):
        frame = fixture_frame()
        frame.loc[0, "date"] = "2027-01-01"
        with self.assertRaisesRegex(ValueError, "unexpected dates"):
            split_by_date(preprocess_validated(frame).frame)

    def test_transform_uses_training_category_levels(self):
        train = preprocess_validated(fixture_frame().iloc[:2]).frame
        later = preprocess_validated(fixture_frame().iloc[2:]).frame.copy()
        later.loc[later.index[0], "category"] = "NewCategory"
        fitted = fit_preprocessor(train)
        transformed = transform_with_preprocessor(fitted, later)
        self.assertIn("__UNKNOWN__", transformed["category"].tolist())
        self.assertNotIn("NewCategory", fitted.category_levels["category"])

    def test_leakage_prone_fields_are_not_prediction_features(self):
        processed = preprocess_validated(fixture_frame())
        self.assertNotIn("units_sold", processed.feature_columns)
        self.assertNotIn("revenue", processed.feature_columns)
        self.assertNotIn("demand_index", processed.feature_columns)
        self.assertNotIn("stockout_flag", processed.feature_columns)

    def test_custom_config_can_select_only_explicit_features(self):
        config = PreprocessingConfig(prediction_features=("product_id", "category"))
        processed = preprocess_validated(fixture_frame(), config)
        self.assertEqual(processed.feature_columns, ("product_id", "category"))


if __name__ == "__main__":
    unittest.main()
