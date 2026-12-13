import os
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import _allowed_origins, app
from app.services import model_service


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_reports_saved_model(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["model_loaded"])

    def test_metrics_and_forecast_are_labeled_validation(self):
        metrics = self.client.get("/api/metrics")
        self.assertEqual(metrics.status_code, 200)
        self.assertEqual(metrics.json()["forecast_origin"], "2026-03-04")
        forecast = self.client.get("/api/forecast", params={"date": "2026-03-05", "product_id": "P1001"})
        self.assertEqual(forecast.status_code, 200)
        self.assertEqual(forecast.json()["forecast_origin"], "2026-03-04")
        self.assertTrue("Historical validation" in forecast.json()["label"])

    def test_invalid_date_is_rejected(self):
        response = self.client.get("/api/forecast", params={"date": "not-a-date"})
        self.assertEqual(response.status_code, 400)

    def test_missing_dataset_returns_503_while_artifacts_still_work(self):
        missing_path = Path("data/__missing_dataset__.csv")
        with patch.object(model_service, "DATASET_PATH", missing_path):
            service = model_service.ModelService()
            self.assertTrue(service.loaded)
            self.assertEqual(self.client.get("/api/health").status_code, 200)
            self.assertEqual(self.client.get("/api/metrics").status_code, 200)
            self.assertEqual(self.client.get("/api/forecast", params={"date": "2026-03-05", "product_id": "P1001"}).status_code, 200)
            bi = self.client.get("/api/business-intelligence")
            self.assertEqual(bi.status_code, 503)
            products = self.client.get("/api/products")
            self.assertEqual(products.status_code, 503)

    def test_allowed_origins_parses_env_and_defaults_to_localhost(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_allowed_origins(), ["http://localhost:5173", "http://127.0.0.1:5173"])
        with patch.dict(os.environ, {"ALLOWED_ORIGINS": "https://prism.vercel.app/, http://localhost:5173"}):
            self.assertEqual(_allowed_origins(), ["https://prism.vercel.app", "http://localhost:5173"])

    def test_cors_header_allows_configured_origin_only(self):
        res = self.client.get("/api/health", headers={"Origin": "http://localhost:5173"})
        self.assertEqual(res.headers.get("access-control-allow-origin"), "http://localhost:5173")
        blocked = self.client.get("/api/health", headers={"Origin": "https://untrusted.example"})
        self.assertIsNone(blocked.headers.get("access-control-allow-origin"))

    def test_forecast_summary_returns_14_days_and_supports_filters(self):
        summary = self.client.get("/api/forecast/summary")
        self.assertEqual(summary.status_code, 200)
        payload = summary.json()
        self.assertEqual(payload["forecast_origin"], "2026-03-04")
        self.assertEqual(payload["total_rows"], 26880)
        self.assertEqual(payload["unique_products"], 640)
        self.assertEqual(len(payload["days"]), 14)
        self.assertEqual(payload["days"][0]["date"], "2026-03-05")
        self.assertEqual(payload["days"][-1]["date"], "2026-03-18")
        self.assertEqual(set(payload["channel_counts"].keys()), {"app", "mobile", "web"})

        filtered = self.client.get("/api/forecast/summary", params={"product_id": "P1001", "region": "US"})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.json()["days"]), 14)
        self.assertEqual(filtered.json()["unique_products"], 1)

    def test_forecast_pagination_and_gzip_compression(self):
        page = self.client.get("/api/forecast", params={"limit": 25, "offset": 10})
        self.assertEqual(page.status_code, 200)
        data = page.json()
        self.assertEqual(data["count"], 25)
        self.assertEqual(data["total_count"], 26880)
        self.assertEqual(data["limit"], 25)
        self.assertEqual(data["offset"], 10)

        gzipped = self.client.get("/api/metrics", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(gzipped.status_code, 200)
        self.assertEqual(gzipped.headers.get("content-encoding"), "gzip")

    def test_dataset_and_bi_caching_reads_csv_once(self):
        service = model_service.ModelService()
        real_read_csv = model_service.pd.read_csv
        with patch.object(model_service.pd, "read_csv", wraps=real_read_csv) as mock_read:
            bi1 = service.get_business_intelligence()
            bi2 = service.get_business_intelligence()
            prod1 = service.get_products(category="Shoes", limit=10)
            prod2 = service.get_products(brand="Nike", region="US", limit=10)
            self.assertEqual(mock_read.call_count, 1)
            self.assertEqual(bi1, bi2)
            self.assertEqual(len(bi1["category"]), 8)
            self.assertEqual(prod1["categories"], ["Shoes"])
            self.assertLessEqual(len(prod2["rows"]), 10)


if __name__ == "__main__":
    unittest.main()
