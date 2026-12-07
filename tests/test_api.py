import unittest

from fastapi.testclient import TestClient

from app.main import app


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


if __name__ == "__main__":
    unittest.main()
