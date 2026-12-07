import unittest

import numpy as np
import pandas as pd

from src.baseline_models import previous_day_baseline, previous_week_baseline
from src.evaluation import mae, r2, rmse, wape


def rows(values, channel="web", region="AU", product="P1", category="Shoes"):
    return pd.DataFrame([
        {"date": pd.Timestamp(day), "product_id": product, "region": region, "channel": channel, "category": category, "units_sold": value}
        for day, value in values
    ])


class BaselineTests(unittest.TestCase):
    def test_previous_day_uses_exact_calendar_date(self):
        frame = rows([("2026-01-01", 10), ("2026-01-03", 30)])
        result = previous_day_baseline(frame)
        self.assertTrue(np.isnan(result.loc[result.date == "2026-01-01", "prediction"].iloc[0]))
        self.assertEqual(result.loc[result.date == "2026-01-03", "prediction"].iloc[0], 10)

    def test_previous_week_uses_exact_d7(self):
        frame = rows([("2026-01-01", 10), ("2026-01-08", 80), ("2026-01-09", 90)])
        result = previous_week_baseline(frame, global_prior=99)
        self.assertEqual(result.loc[result.date == "2026-01-08", "prediction"].iloc[0], 10)
        self.assertEqual(result.loc[result.date == "2026-01-09", "prediction"].iloc[0], 45)

    def test_region_and_channel_are_isolated(self):
        frame = pd.concat([rows([("2026-01-01", 10)], channel="web"), rows([("2026-01-01", 20)], channel="mobile")], ignore_index=True)
        current = pd.concat([rows([("2026-01-02", 1)], channel="web"), rows([("2026-01-02", 2)], channel="mobile")], ignore_index=True)
        result = previous_day_baseline(current, history_frame=frame, global_prior=99)
        self.assertEqual(result.loc[result.channel == "web", "prediction"].iloc[0], 10)
        self.assertEqual(result.loc[result.channel == "mobile", "prediction"].iloc[0], 20)

    def test_daily_rolling_uses_completed_current_dates(self):
        frame = rows([("2026-01-01", 10), ("2026-01-02", 20)])
        result = previous_day_baseline(frame, global_prior=99)
        self.assertEqual(result.loc[result.date == "2026-01-02", "prediction"].iloc[0], 10)

    def test_full_horizon_does_not_use_intermediate_current_targets(self):
        frame = rows([("2026-01-01", 10), ("2026-01-02", 20)])
        result = previous_day_baseline(frame, mode="full_horizon", global_prior=99)
        self.assertEqual(result.loc[result.date == "2026-01-02", "prediction"].iloc[0], 99)

    def test_history_only_fallback_hierarchy(self):
        history = rows([("2026-01-01", 10)])
        current = rows([("2026-01-02", 20)], product="P2", category="Shoes")
        result = previous_day_baseline(current, history_frame=history, global_prior=99)
        self.assertEqual(result.prediction.iloc[0], 10)

    def test_rows_and_prediction_keys_are_preserved(self):
        frame = rows([("2026-01-01", 10), ("2026-01-02", 20)])
        result = previous_day_baseline(frame)
        keys = ["date", "product_id", "region", "channel"]
        self.assertEqual(len(result), len(frame))
        self.assertEqual(result[keys].drop_duplicates().shape[0], len(result))

    def test_future_target_perturbation_does_not_change_earlier_prediction(self):
        frame = rows([("2026-01-01", 10), ("2026-01-02", 20), ("2026-01-03", 30)])
        changed = frame.copy()
        changed.loc[changed.date == "2026-01-03", "units_sold"] = 9999
        left = previous_day_baseline(frame)
        right = previous_day_baseline(changed)
        self.assertEqual(left.loc[left.date == "2026-01-02", "prediction"].iloc[0], right.loc[right.date == "2026-01-02", "prediction"].iloc[0])

    def test_duplicate_prediction_key_is_rejected(self):
        frame = pd.concat([rows([("2026-01-01", 10)]), rows([("2026-01-01", 11)])], ignore_index=True)
        with self.assertRaises(ValueError):
            previous_day_baseline(frame)

    def test_approved_march_4_training_history_is_available_on_march_5(self):
        frame = rows([("2026-03-04", 40), ("2026-03-05", 50)])
        result = previous_day_baseline(frame)
        self.assertEqual(result.loc[result.date == "2026-03-05", "prediction"].iloc[0], 40)

    def test_approved_march_4_training_history_is_available_on_march_11_d7(self):
        frame = rows([("2026-03-04", 41), ("2026-03-11", 51)])
        result = previous_week_baseline(frame)
        self.assertEqual(result.loc[result.date == "2026-03-11", "prediction"].iloc[0], 41)

    def test_approved_march_18_validation_history_is_available_on_march_19_daily(self):
        frame = rows([("2026-03-18", 42), ("2026-03-19", 52)])
        result = previous_day_baseline(frame, mode="daily_rolling")
        self.assertEqual(result.loc[result.date == "2026-03-19", "prediction"].iloc[0], 42)

    def test_approved_march_12_validation_history_is_available_on_march_19_d7_daily(self):
        frame = rows([("2026-03-12", 43), ("2026-03-19", 53)])
        result = previous_week_baseline(frame, mode="daily_rolling")
        self.assertEqual(result.loc[result.date == "2026-03-19", "prediction"].iloc[0], 43)

    def test_full_horizon_does_not_consume_intermediate_validation_or_test_targets(self):
        frame = rows([
            ("2026-03-05", 60),
            ("2026-03-06", 70),
            ("2026-03-19", 80),
            ("2026-03-20", 90),
        ])
        result = previous_day_baseline(frame, mode="full_horizon", global_prior=99)
        self.assertEqual(result.loc[result.date == "2026-03-05", "prediction"].iloc[0], 99)
        self.assertEqual(result.loc[result.date == "2026-03-06", "prediction"].iloc[0], 99)
        self.assertEqual(result.loc[result.date == "2026-03-19", "prediction"].iloc[0], 99)
        self.assertEqual(result.loc[result.date == "2026-03-20", "prediction"].iloc[0], 99)


    def test_hand_calculated_metrics(self):
        actual = [2, 4, 6]
        predicted = [1, 5, 8]
        self.assertAlmostEqual(mae(actual, predicted).value, 4 / 3)
        self.assertAlmostEqual(rmse(actual, predicted).value, np.sqrt(2))
        self.assertAlmostEqual(wape(actual, predicted).value, 4 / 12 * 100)
        self.assertAlmostEqual(r2(actual, predicted).value, 1 - 6 / 8)

    def test_zero_wape_denominator_is_undefined(self):
        result = wape([0, 0], [0, 1])
        self.assertTrue(np.isnan(result.value))
        self.assertEqual(result.status, "undefined_zero_actual_denominator")

    def test_zero_r2_variance_is_undefined(self):
        result = r2([3, 3], [3, 4])
        self.assertTrue(np.isnan(result.value))
        self.assertEqual(result.status, "undefined_zero_actual_variance")

    def test_metric_input_validation(self):
        with self.assertRaises(ValueError):
            mae([1], [1, 2])
        with self.assertRaises(ValueError):
            rmse([], [])
        with self.assertRaises(ValueError):
            wape([1, np.nan], [1, 2])
        with self.assertRaises(ValueError):
            r2([[1, 2]], [[1, 2]])


if __name__ == "__main__":
    unittest.main()
