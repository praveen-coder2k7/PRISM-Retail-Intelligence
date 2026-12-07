import unittest

import pandas as pd

from src.fixed_horizon import (
    PREDICTION_KEY,
    TRAINING_ORIGINS,
    VALIDATION_ORIGIN,
    build_training_windows,
    build_validation_features,
    fixed_baseline_predictions,
    _feature_frame,
    origin_carry_forward,
    same_weekday_seasonal_naive,
)


class FixedHorizonTests(unittest.TestCase):
    def frame(self):
        rows = []
        for day in pd.date_range("2026-01-01", "2026-03-18"):
            for channel, value in (("web", 10.0), ("mobile", 12.0)):
                rows.append({"date": day, "product_id": "P1", "region": "AU", "channel": channel, "category": "Shoes", "brand": "B1", "units_sold": value + day.day / 100})
        return pd.DataFrame(rows)

    def test_training_windows_and_equal_weights(self):
        windows, metadata = build_training_windows(self.frame())
        self.assertEqual(len(TRAINING_ORIGINS), 6)
        self.assertEqual(windows["forecast_origin"].nunique(), 6)
        self.assertEqual(windows["date"].nunique(), 48)
        self.assertTrue((windows["date"] <= pd.Timestamp("2026-03-04")).all())
        totals = windows.groupby("date")["sample_weight"].sum()
        self.assertTrue((totals.round(10) == totals.iloc[0].round(10)).all())
        self.assertEqual(metadata["forecast_mode"], "fixed_horizon")

    def test_validation_features_are_full_horizon_and_target_invariant(self):
        source = self.frame()
        result = build_validation_features(source)
        self.assertEqual(result.attrs["history_mode"], "full_horizon")
        self.assertEqual(result["date"].nunique(), 14)
        changed = source.copy()
        changed.loc[changed["date"] > VALIDATION_ORIGIN, "units_sold"] = 9999
        changed_result = build_validation_features(changed)
        pd.testing.assert_frame_equal(result[["date"] + [c for c in result.columns if c in result.attrs["prediction_features"]]], changed_result[["date"] + [c for c in changed_result.columns if c in changed_result.attrs["prediction_features"]]], check_dtype=True)

    def test_invalid_windows_and_history_are_rejected(self):
        source = self.frame()
        validation = source[source.date.between("2026-03-05", "2026-03-18")]
        with self.assertRaises(ValueError):
            _feature_frame(validation.iloc[:-2], source[source.date <= VALIDATION_ORIGIN], VALIDATION_ORIGIN, 14)
        with self.assertRaises(ValueError):
            _feature_frame(validation, source[source.date <= VALIDATION_ORIGIN].copy().assign(date=pd.Timestamp("2026-03-05")), VALIDATION_ORIGIN, 14)

    def test_target_free_predictor_interface_rejects_current_targets(self):
        source = self.frame()
        validation = source[source.date.between("2026-03-05", "2026-03-18")]
        from src.fixed_horizon import _feature_frame
        target_free = validation.drop(columns=["units_sold"])
        predictors = _feature_frame(target_free, source[source.date <= VALIDATION_ORIGIN], VALIDATION_ORIGIN, 14)
        self.assertNotIn("units_sold", predictors.columns)
        with self.assertRaises(ValueError):
            _feature_frame(validation, source[source.date <= VALIDATION_ORIGIN], VALIDATION_ORIGIN, 14)

    def test_baselines_identify_methods_and_preserve_keys(self):
        source = self.frame(); validation = build_validation_features(source)
        history = source[source.date <= VALIDATION_ORIGIN]
        predictions = fixed_baseline_predictions(validation, history, VALIDATION_ORIGIN)
        self.assertEqual(set(predictions), {"previous_day_exact", "previous_week_exact", "origin_carry_forward", "same_weekday_seasonal_naive", "history_only_fallback"})
        for name, result in predictions.items():
            self.assertEqual(len(result), len(validation))
            self.assertEqual(result[PREDICTION_KEY].to_dict("records"), validation[PREDICTION_KEY].to_dict("records"))
            self.assertTrue((result["baseline_id"] == name).all())
        carried = origin_carry_forward(validation, history, VALIDATION_ORIGIN)
        self.assertEqual(carried["prediction"].nunique(), 2)
        seasonal = same_weekday_seasonal_naive(validation, history, VALIDATION_ORIGIN)
        self.assertTrue(seasonal["prediction"].notna().all())


if __name__ == "__main__":
    unittest.main()
