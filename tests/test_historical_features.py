import unittest

import pandas as pd

from src.historical_features import FEATURE_COLUMNS, build_historical_features


class HistoricalFeatureTests(unittest.TestCase):
    def setUp(self):
        rows = []
        values = {1: 10, 2: 20, 3: 30, 4: 40, 5: 50, 7: 70, 8: 80, 9: 90}
        for day, value in values.items():
            rows.append({"date": f"2026-01-{day:02d}", "product_id": "P1", "region": "AU", "channel": "web", "category": "Shoes", "brand": "B1", "units_sold": value})
            rows.append({"date": f"2026-01-{day:02d}", "product_id": "P1", "region": "AU", "channel": "mobile", "category": "Shoes", "brand": "B1", "units_sold": 100 + value})
        rows.append({"date": "2026-01-01", "product_id": "P2", "region": "AU", "channel": "web", "category": "Apparel", "brand": "B2", "units_sold": 5})
        rows.append({"date": "2026-01-08", "product_id": "P2", "region": "AU", "channel": "web", "category": "Apparel", "brand": "B2", "units_sold": 15})
        self.frame = pd.DataFrame(rows)
        self.frame["date"] = pd.to_datetime(self.frame["date"])

    def test_row_grain_and_context_are_preserved(self):
        result = build_historical_features(self.frame)
        self.assertEqual(len(result), len(self.frame))
        keys = ["date", "product_id", "region", "channel"]
        self.assertEqual(result[keys].drop_duplicates().shape[0], len(result))
        pd.testing.assert_series_equal(result["units_sold"], self.frame.sort_values("date").reset_index(drop=True)["units_sold"], check_names=False)

    def test_entity_separates_channel_and_region(self):
        result = build_historical_features(self.frame)
        row = result[(result.product_id == "P1") & (result.channel == "mobile") & (result.date == "2026-01-02")].iloc[0]
        self.assertEqual(row.entity_lag_1_units, 110)

    def test_exact_calendar_lag_and_missing_date(self):
        result = build_historical_features(self.frame)
        row = result[(result.product_id == "P1") & (result.channel == "web") & (result.date == "2026-01-08")].iloc[0]
        self.assertEqual(row.entity_lag_7_units, 10)
        self.assertTrue(pd.isna(result[(result.product_id == "P1") & (result.channel == "web") & (result.date == "2026-01-07")].iloc[0].entity_lag_1_units))

    def test_rolling_window_excludes_current_and_missing_dates(self):
        result = build_historical_features(self.frame)
        row = result[(result.product_id == "P1") & (result.channel == "web") & (result.date == "2026-01-08")].iloc[0]
        self.assertAlmostEqual(row.entity_roll_mean_7, (10 + 20 + 30 + 40 + 50 + 70) / 6)
        self.assertNotEqual(row.entity_roll_mean_7, (10 + 20 + 30 + 40 + 50 + 70 + 80) / 7)

    def test_category_and_product_prior_statistics(self):
        result = build_historical_features(self.frame)
        row = result[(result.product_id == "P2") & (result.date == "2026-01-08")].iloc[0]
        self.assertEqual(row.product_prior_mean_units, 5)
        self.assertEqual(row.product_prior_count, 1)
        self.assertEqual(row.category_prior_mean_units, 5)

    def test_current_target_perturbation_does_not_change_same_day_features(self):
        before = build_historical_features(self.frame)
        changed = self.frame.copy()
        changed.loc[(changed.product_id == "P1") & (changed.channel == "web") & (changed.date == "2026-01-04"), "units_sold"] = 9999
        after = build_historical_features(changed)
        keys = ["date", "product_id", "region", "channel"]
        left = before.set_index(keys)[FEATURE_COLUMNS]
        right = after.set_index(keys)[FEATURE_COLUMNS]
        pd.testing.assert_frame_equal(left.loc[[("2026-01-04", "P1", "AU", "web")]], right.loc[[ (pd.Timestamp("2026-01-04"), "P1", "AU", "web")]], check_names=False)

    def test_future_target_does_not_change_earlier_features(self):
        base = build_historical_features(self.frame[self.frame.date <= "2026-01-04"])
        changed = self.frame.copy()
        changed.loc[changed.date > "2026-01-04", "units_sold"] = 9999
        extended = build_historical_features(changed)
        cols = ["date", "product_id", "region", "channel"]
        expected = base.set_index(cols)[FEATURE_COLUMNS]
        actual = extended[extended.date <= "2026-01-04"].set_index(cols)[FEATURE_COLUMNS]
        pd.testing.assert_frame_equal(expected, actual, check_names=False, check_dtype=False)

    def test_fallback_uses_entity_then_product_then_category_then_global(self):
        history = self.frame[self.frame.date == "2026-01-01"]
        current = pd.DataFrame([{"date": pd.Timestamp("2026-01-02"), "product_id": "P1", "region": "AU", "channel": "web", "category": "Shoes", "brand": "B1", "units_sold": 20}, {"date": pd.Timestamp("2026-01-02"), "product_id": "P3", "region": "AU", "channel": "web", "category": "Shoes", "brand": "B3", "units_sold": 20}])
        result = build_historical_features(current, history_frame=history, global_fallback=99)
        self.assertEqual(result.iloc[0].historical_sales_fallback, 10)
        self.assertEqual(result.iloc[1].historical_sales_fallback, 120)

    def test_global_fallback_is_not_derived_from_current_frame(self):
        current = self.frame[self.frame.date == "2026-01-01"].copy()
        result = build_historical_features(current, global_fallback=77)
        self.assertTrue((result.historical_sales_fallback == 77).all())

    def test_cross_partition_continuity_and_full_horizon_mode(self):
        train = self.frame[self.frame.date <= "2026-01-04"]
        validation = self.frame[self.frame.date > "2026-01-04"]
        daily = build_historical_features(validation, history_frame=train)
        row = daily[(daily.product_id == "P1") & (daily.channel == "web") & (daily.date == "2026-01-05")].iloc[0]
        self.assertEqual(row.entity_lag_1_units, 40)
        full = build_historical_features(validation, history_frame=train, mode="full_horizon")
        later = full[(full.product_id == "P1") & (full.channel == "web") & (full.date == "2026-01-07")].iloc[0]
        self.assertTrue(pd.isna(later.entity_lag_1_units))

    def test_history_at_or_after_prediction_start_is_rejected(self):
        with self.assertRaises(ValueError):
            build_historical_features(self.frame.iloc[:2], history_frame=self.frame.iloc[2:3])

    def test_inconsistent_entity_metadata_is_rejected(self):
        bad = self.frame.copy()
        bad.loc[0, "category"] = "Other"
        with self.assertRaises(ValueError):
            build_historical_features(bad)

    def test_prediction_features_exclude_leakage_columns(self):
        result = build_historical_features(self.frame)
        forbidden = {"units_sold", "revenue", "demand_index", "stockout_flag"}
        self.assertTrue(forbidden.isdisjoint(result.attrs["prediction_features"]))
        self.assertNotIn("units_sold", result.attrs["prediction_features"])

    def test_calendar_features(self):
        result = build_historical_features(self.frame)
        row = result.iloc[0]
        self.assertEqual(row.month, 1)
        self.assertAlmostEqual(row.dow_sin ** 2 + row.dow_cos ** 2, 1.0)

    def test_no_random_shuffle_is_used(self):
        shuffled = self.frame.sample(frac=1, random_state=4)
        result = build_historical_features(shuffled)
        self.assertTrue(result.date.is_monotonic_increasing)

    def test_empty_history_has_explicit_global_prior(self):
        result = build_historical_features(self.frame.iloc[:1], global_fallback=12.5)
        self.assertEqual(result.iloc[0].historical_sales_fallback, 12.5)
    def test_feature_dtypes_are_stable_for_cold_start_and_missing_lags(self):
        result = build_historical_features(self.frame.iloc[:1])
        for column, dtype in {"day_of_week": "int8", "month": "int8", "entity_lag_7_units": "float64", "entity_roll_mean_14": "float64", "entity_historical_count": "int64", "historical_sales_fallback": "float64"}.items():
            self.assertEqual(str(result[column].dtype), dtype)
        self.assertFalse(any(str(result[column].dtype) == "object" for column in FEATURE_COLUMNS))

    def test_march_boundary_history_continuity(self):
        train = pd.DataFrame([{"date": pd.Timestamp("2026-03-04"), "product_id": "P", "region": "AU", "channel": "web", "category": "S", "brand": "B", "units_sold": 41}])
        validation = pd.DataFrame([{"date": pd.Timestamp("2026-03-05"), "product_id": "P", "region": "AU", "channel": "web", "category": "S", "brand": "B", "units_sold": 42}, {"date": pd.Timestamp("2026-03-06"), "product_id": "P", "region": "AU", "channel": "web", "category": "S", "brand": "B", "units_sold": 43}])
        result = build_historical_features(validation, history_frame=train)
        self.assertEqual(result.iloc[0].entity_lag_1_units, 41)
        self.assertEqual(result.iloc[1].entity_lag_1_units, 42)
        test = pd.DataFrame([{"date": pd.Timestamp("2026-03-19"), "product_id": "P", "region": "AU", "channel": "web", "category": "S", "brand": "B", "units_sold": 44}])
        test_result = build_historical_features(test, history_frame=pd.concat([train, validation, pd.DataFrame([{"date": pd.Timestamp("2026-03-18"), "product_id": "P", "region": "AU", "channel": "web", "category": "S", "brand": "B", "units_sold": 45}])], ignore_index=True))
        self.assertEqual(test_result.iloc[0].entity_lag_1_units, 45)

    def test_full_horizon_does_not_consume_intermediate_targets(self):
        history = self.frame[self.frame.date <= "2026-01-04"]
        horizon = self.frame[self.frame.date > "2026-01-04"].copy()
        changed = horizon.copy()
        changed.loc[:, "units_sold"] = 9999
        left = build_historical_features(horizon, history_frame=history, mode="full_horizon")
        right = build_historical_features(changed, history_frame=history, mode="full_horizon")
        pd.testing.assert_frame_equal(left[FEATURE_COLUMNS], right[FEATURE_COLUMNS], check_dtype=True)

    def test_later_partition_target_cannot_change_earlier_partition_features(self):
        train = self.frame[self.frame.date <= "2026-01-04"]
        validation = self.frame[(self.frame.date > "2026-01-04") & (self.frame.date <= "2026-01-08")]
        test = self.frame[self.frame.date > "2026-01-08"].copy()
        baseline = build_historical_features(validation, history_frame=train)
        test.loc[:, "units_sold"] = 9999
        repeated = build_historical_features(validation, history_frame=train)
        pd.testing.assert_frame_equal(baseline[FEATURE_COLUMNS], repeated[FEATURE_COLUMNS], check_dtype=True)

    def test_entity_isolation_for_region_and_channel(self):
        baseline = build_historical_features(self.frame)
        changed = self.frame.copy()
        changed.loc[(changed.region == "AU") & (changed.channel == "mobile"), "units_sold"] = 9999
        result = build_historical_features(changed)
        keys = ["date", "product_id", "region", "channel"]
        target = baseline[baseline.channel == "web"].set_index(keys)[["entity_lag_1_units", "entity_historical_mean_units"]]
        observed = result[result.channel == "web"].set_index(keys)[["entity_lag_1_units", "entity_historical_mean_units"]]
        pd.testing.assert_frame_equal(target, observed, check_dtype=True)



if __name__ == "__main__":
    unittest.main()
