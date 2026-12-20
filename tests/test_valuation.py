import unittest

from app.valuation import (
    dcf_valuation,
    project_metrics,
    sensitivity_grid,
    monte_carlo_dcf,
)


class ValuationTests(unittest.TestCase):

    def test_dcf_basic(self):
        result = dcf_valuation(
            [100, 110, 120], 0.10, 0.03, debt=50, cash=10
        )
        self.assertGreater(result["enterprise_value"], 0)
        self.assertAlmostEqual(
            result["equity_value"],
            result["enterprise_value"] - 40,
        )

    def test_dcf_rejects_wacc_not_above_growth(self):
        with self.assertRaises(ValueError):
            dcf_valuation([100, 110], 0.03, 0.03)

    def test_dcf_rejects_invalid_discount_rate(self):
        with self.assertRaises(ValueError):
            dcf_valuation([100], -1.0, -1.1)

    def test_dcf_rejects_non_finite_cash_flow(self):
        with self.assertRaises(ValueError):
            dcf_valuation([100, float("nan")], 0.10, 0.03)

    def test_dcf_accepts_negative_forecast_cash_flow(self):
        result = dcf_valuation([-20, 50, 100], 0.10, 0.03)
        self.assertTrue(
            isinstance(result["enterprise_value"], float)
        )

    def test_project_npv_and_irr(self):
        result = project_metrics(100, [45, 45, 45], 0.10)
        self.assertGreater(result["npv"], 0)
        self.assertIsNotNone(result["irr"])
        self.assertEqual(result["decision"], "ACCEPT")

    def test_project_rejects_negative_npv(self):
        result = project_metrics(100, [10, 10, 10], 0.10)
        self.assertLess(result["npv"], 0)
        self.assertEqual(result["decision"], "REJECT")

    def test_project_rejects_zero_initial_investment(self):
        with self.assertRaises(ValueError):
            project_metrics(0, [50, 50], 0.10)

    def test_project_rejects_invalid_discount_rate(self):
        with self.assertRaises(ValueError):
            project_metrics(100, [50, 50], -1.0)

    def test_sensitivity_grid(self):
        result = sensitivity_grid([100, 110, 120], 0.10, 0.03)
        self.assertEqual(len(result["wacc_pct"]), 5)
        self.assertEqual(len(result["rows"]), 3)

    def test_monte_carlo_is_reproducible(self):
        first = monte_carlo_dcf(
            [100, 110, 120], 0.10, 0.03, simulations=100, seed=42
        )
        second = monte_carlo_dcf(
            [100, 110, 120], 0.10, 0.03, simulations=100, seed=42
        )
        self.assertEqual(first, second)
        self.assertEqual(first["simulations_used"], 100)

    def test_monte_carlo_rejects_zero_simulations(self):
        with self.assertRaises(ValueError):
            monte_carlo_dcf([100, 110], 0.10, 0.03, simulations=0)


    def test_monte_carlo_reports_rejected_simulations(self):
        result = monte_carlo_dcf(
            [100, 110, 120], 0.10, 0.03,
            simulations=100, seed=42,
        )
        self.assertEqual(result["requested_simulations"], 100)
        self.assertEqual(
            result["simulations_used"] + result["simulations_rejected"],
            100,
        )
        self.assertGreaterEqual(result["rejection_rate_pct"], 0)
        self.assertEqual(result["simulation_status"], "Completed")

    def test_sensitivity_values_decrease_as_wacc_increases(self):
        result = sensitivity_grid([100, 110, 120], 0.10, 0.03)
        for row in result["rows"]:
            values = [v for v in row["values"] if v is not None]
            self.assertTrue(
                all(a > b for a, b in zip(values, values[1:]))
            )

    def test_sensitivity_values_increase_as_growth_increases(self):
        result = sensitivity_grid([100, 110, 120], 0.10, 0.03)
        for col in range(len(result["wacc_pct"])):
            values = [
                row["values"][col]
                for row in result["rows"]
                if row["values"][col] is not None
            ]
            self.assertTrue(
                all(a < b for a, b in zip(values, values[1:]))
            )


    def test_monte_carlo_constructs_valid_rate_pairs(self):
        result = monte_carlo_dcf(
            [100, 110, 120],
            0.031,
            0.03,
            simulations=100,
            seed=42,
        )
        self.assertEqual(result["simulations_used"], 100)
        self.assertEqual(result["simulations_rejected"], 0)
        self.assertEqual(result["rejection_rate_pct"], 0)
        self.assertEqual(result["simulation_status"], "Completed")
        self.assertIn("positive lognormal spread", result["methodology"])
        self.assertGreater(
            result["assumptions"]["base_wacc_growth_spread_pct"],
            0,
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)
