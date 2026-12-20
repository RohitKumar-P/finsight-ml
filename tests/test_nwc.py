import unittest

from app.main import AnalysisRequest, HistoricalRow, run_analysis


class NegativeNwcTests(unittest.TestCase):
    def test_historical_row_accepts_negative_nwc(self):
        row = HistoricalRow(
            year=2024,
            revenue=120,
            ebitda=24,
            nwc=-12,
        )
        self.assertEqual(row.nwc, -12)

    def test_forecast_preserves_negative_nwc(self):
        request = AnalysisRequest(
            company_name="Negative NWC Test",
            history=[
                HistoricalRow(
                    year=2022, revenue=100, ebitda=20,
                    depreciation=4, capex=5, nwc=-10,
                ),
                HistoricalRow(
                    year=2023, revenue=110, ebitda=22,
                    depreciation=4.4, capex=5.5, nwc=-11,
                ),
                HistoricalRow(
                    year=2024, revenue=120, ebitda=24,
                    depreciation=4.8, capex=6, nwc=-12,
                ),
            ],
            assumptions={"forecast_years": 2},
        )

        result = run_analysis(request)

        self.assertEqual(len(result["forecast"]), 2)
        for year in result["forecast"]:
            self.assertLess(year["nwc"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
