import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.reporting import (
    build_executive_summary,
    build_monthly_trends,
    export_executive_summary,
)


class ReportingTests(unittest.TestCase):
    def test_build_monthly_trends_calculates_usage_and_change(self):
        focus = pd.DataFrame(
            {
                "ChargePeriodStart": pd.to_datetime(
                    [
                        "2026-01-10T00:00:00Z",
                        "2026-01-20T00:00:00Z",
                        "2026-02-10T00:00:00Z",
                    ],
                    utc=True,
                ),
                "ChargeCategory": ["Usage", "Tax", "Usage"],
                "EffectiveCost": [80.0, 20.0, 150.0],
            }
        )

        trends = build_monthly_trends(focus).set_index("Month")

        self.assertEqual(trends.loc["2026-01", "EffectiveCost"], 100.0)
        self.assertEqual(trends.loc["2026-01", "UsageEffectiveCost"], 80.0)
        self.assertTrue(pd.isna(trends.loc["2026-01", "MonthOverMonthChangePercent"]))
        self.assertEqual(trends.loc["2026-02", "MonthOverMonthChangePercent"], 50.0)

    def test_build_executive_summary_aggregates_core_kpis(self):
        focus = pd.DataFrame(
            {
                "ChargePeriodStart": pd.to_datetime(
                    ["2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"],
                    utc=True,
                ),
                "ChargeCategory": ["Usage", "Usage"],
                "EffectiveCost": [80.0, 20.0],
                "ServiceProviderName": ["AWS", "Azure"],
                "SubAccountId": ["aws-account", "azure-account"],
                "CommitmentDiscountId": ["sp-1", None],
                "CommitmentDiscountStatus": ["Used", None],
            }
        )
        orders = pd.DataFrame(
            {"Date": ["2026-01-01"], "Orders": [100]}
        )

        summary = build_executive_summary(
            focus,
            orders,
            {"MAPE": 2.5, "ForecastAccuracyRate": 0.975},
        )

        self.assertEqual(summary["total_effective_cost"], 100.0)
        self.assertEqual(summary["cost_per_1000_orders"], 1000.0)
        self.assertEqual(summary["provider_effective_cost"]["AWS"], 80.0)
        self.assertEqual(summary["commitment_utilization_percent"], 100.0)
        self.assertEqual(summary["forecast_metrics"]["MAPE"], 2.5)
        self.assertGreaterEqual(len(summary["recommendations"]), 1)

    def test_export_executive_summary_writes_json(self):
        focus = pd.DataFrame(
            {
                "ChargePeriodStart": pd.to_datetime(
                    ["2026-01-01T00:00:00Z"], utc=True
                ),
                "ChargeCategory": ["Usage"],
                "EffectiveCost": [42.0],
                "ServiceProviderName": ["GCP"],
                "SubAccountId": ["gcp-account"],
                "CommitmentDiscountId": [None],
                "CommitmentDiscountStatus": [None],
            }
        )
        orders = pd.DataFrame({"Date": ["2026-01-01"], "Orders": [84]})

        with tempfile.TemporaryDirectory() as output_dir:
            output_path = export_executive_summary(
                focus,
                orders,
                Path(output_dir) / "executive_summary.json",
            )
            with output_path.open(encoding="utf-8") as summary_file:
                summary = json.load(summary_file)

        self.assertEqual(summary["total_effective_cost"], 42.0)
        self.assertEqual(summary["usage_cost_per_1000_orders"], 500.0)
        self.assertEqual(summary["anomaly_count"], 0)


if __name__ == "__main__":
    unittest.main()
