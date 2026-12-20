import unittest

from app.forecasting import forecast_series


class BaselineSelectionTests(unittest.TestCase):

    def test_naive_baseline_wins_when_trend_models_do_not_improve(self):
        result = forecast_series(
            [2021, 2022, 2023, 2024, 2025],
            [100, 100, 100, 100, 100],
            3,
            "Revenue",
        )
        self.assertEqual(result["selected_model"], "Naive last-value")
        self.assertEqual(result["forecast"], [100.0, 100.0, 100.0])

    def test_naive_baseline_is_in_validation_results(self):
        result = forecast_series(
            [2021, 2022, 2023, 2024, 2025],
            [100, 100, 100, 100, 100],
            2,
            "Revenue",
        )
        names = [row["model"] for row in result["validation"]]
        self.assertIn("Naive last-value", names)
        self.assertIn("Naive last-value", result["model_forecasts"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
