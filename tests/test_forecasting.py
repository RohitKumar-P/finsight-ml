import unittest

from app.forecasting import forecast_series


class ForecastingTests(unittest.TestCase):

    def test_forecast_returns_expected_horizon(self):
        result = forecast_series(
            [2021, 2022, 2023, 2024, 2025],
            [100, 110, 120, 130, 140],
            3,
            "Revenue",
        )
        self.assertEqual(len(result["forecast"]), 3)
        self.assertEqual(result["forecast_years"], [2026, 2027, 2028])

    def test_forecast_contains_baseline(self):
        result = forecast_series(
            [2021, 2022, 2023, 2024, 2025],
            [100, 110, 120, 130, 140],
            2,
            "Revenue",
        )
        self.assertEqual(result["baseline"]["model"], "Naive last-value")
        self.assertIsNotNone(result["baseline"]["mae"])

    def test_forecast_contains_prediction_range(self):
        result = forecast_series(
            [2021, 2022, 2023, 2024, 2025],
            [100, 110, 120, 130, 140],
            2,
            "Revenue",
        )
        interval = result["prediction_range"]
        self.assertEqual(len(interval["lower"]), 2)
        self.assertEqual(len(interval["upper"]), 2)

    def test_forecast_rejects_unsorted_years(self):
        with self.assertRaises(ValueError):
            forecast_series([2022, 2021], [100, 110], 2, "Revenue")

    def test_forecast_rejects_non_finite_values(self):
        with self.assertRaises(ValueError):
            forecast_series(
                [2021, 2022],
                [100, float("nan")],
                2,
                "Revenue",
            )

    def test_forecast_rejects_invalid_horizon(self):
        with self.assertRaises(ValueError):
            forecast_series([2021, 2022], [100, 110], 0, "Revenue")


if __name__ == "__main__":
    unittest.main(verbosity=2)
