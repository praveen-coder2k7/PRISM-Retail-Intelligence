from pathlib import Path
import unittest

import pandas as pd

from src.data_ingestion import (
    EXPECTED_COLUMNS,
    DataValidationError,
    load_csv,
    load_csv_through_date,
    validate_dataframe,
)


class DataIngestionTests(unittest.TestCase):
    def valid_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            [{
                "date": "2026-01-01", "product_id": "P1001", "category": "Shoes",
                "brand": "Nike", "region": "AU", "channel": "mobile", "season": "Winter",
                "base_price": 173.55, "current_price": 112.81, "price_change_pct": -35.0,
                "discount_pct": 35.0, "promotion_type": "Buy One Get One", "units_sold": 15.0,
                "revenue": 1692.15, "inventory_level": 153.0, "stockout_flag": 0,
                "demand_index": 133.93,
            }], columns=EXPECTED_COLUMNS
        )

    def write_frame(self, directory: Path, frame: pd.DataFrame) -> Path:
        path = directory / "fixture.csv"
        frame.to_csv(path, index=False)
        return path

    def assert_validation_error(self, frame: pd.DataFrame, message: str) -> None:
        with self.assertRaisesRegex(DataValidationError, message):
            validate_dataframe(frame, expected_rows=None)

    def test_successful_csv_loading_and_validation(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            loaded = load_csv(self.write_frame(Path(directory), self.valid_frame()))
        report = validate_dataframe(loaded, expected_rows=None)
        self.assertEqual(loaded.shape, (1, 17))
        self.assertEqual(report.missing_values, 0)
        self.assertEqual(report.duplicate_rows, 0)
        self.assertEqual(report.invalid_records, 0)

    def test_missing_required_column_is_rejected(self):
        self.assert_validation_error(self.valid_frame().drop(columns="brand"), "Missing required columns")

    def test_unexpected_column_is_rejected(self):
        self.assert_validation_error(self.valid_frame().assign(unexpected_value=1), "Unexpected columns")

    def test_invalid_date_is_rejected(self):
        frame = self.valid_frame(); frame.loc[0, "date"] = "not-a-date"
        self.assert_validation_error(frame, "date")

    def test_invalid_numeric_value_is_rejected(self):
        frame = self.valid_frame().astype(object)
        frame.loc[0, "units_sold"] = "not-a-number"
        self.assert_validation_error(frame, "units_sold")

    def test_missing_value_is_rejected(self):
        frame = self.valid_frame(); frame.loc[0, "brand"] = None
        self.assert_validation_error(frame, "Missing values")

    def test_duplicate_record_is_rejected(self):
        self.assert_validation_error(pd.concat([self.valid_frame(), self.valid_frame()]), "duplicate")

    def test_empty_dataset_is_rejected(self):
        self.assert_validation_error(self.valid_frame().iloc[0:0], "empty")

    def test_incorrect_dataset_dimensions_are_reported(self):
        frame = pd.concat([self.valid_frame(), self.valid_frame().assign(product_id="P1002")])
        with self.assertRaisesRegex(DataValidationError, "Expected 172800 rows"):
            validate_dataframe(frame, expected_rows=172800)

    def test_loading_missing_file_is_clear(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(FileNotFoundError, "CSV file not found"):
                load_csv(Path(directory) / "missing.csv")

    def test_bounded_loader_excludes_rows_after_cutoff_and_preserves_source(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_frame(Path(directory), pd.concat([
                self.valid_frame().assign(date="2026-03-17"),
                self.valid_frame().assign(date="2026-03-18", product_id="P1002"),
                self.valid_frame().assign(date="2026-03-19", product_id="P1003"),
            ], ignore_index=True))
            before = path.read_bytes()
            loaded = load_csv_through_date(path, "2026-03-18", chunksize=1)
            self.assertEqual(len(loaded), 2)
            self.assertTrue((loaded["date"] <= pd.Timestamp("2026-03-18")).all())
            self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
