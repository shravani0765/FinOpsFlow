import unittest
import json
import tempfile

import pandas as pd

from src.models import detect_cost_anomalies, forecast_daily_spend, run_models


def _daily_focus(costs, sub_account="account-1", category="Usage"):
    dates = pd.date_range("2026-01-01", periods=len(costs), freq="D", tz="UTC")
    return pd.DataFrame(
        {
            "SubAccountId": sub_account,
            "ChargePeriodStart": dates,
            "ChargeCategory": category,
            "EffectiveCost": costs,
        }
    )


class ModelsTests(unittest.TestCase):
    def test_detects_spike_using_only_preceding_days_and_groups_by_account(self):
        focus = pd.concat(
            [
                _daily_focus([10.0] * 8 + [100.0], "account-1"),
                _daily_focus([20.0] * 9, "account-2"),
            ],
            ignore_index=True,
        )

        anomalies = detect_cost_anomalies(focus)

        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies.iloc[0]["SubAccountId"], "account-1")
        self.assertEqual(anomalies.iloc[0]["Date"], pd.Timestamp("2026-01-09", tz="UTC"))
        self.assertGreaterEqual(anomalies.iloc[0]["ZScore"], 3.0)
        self.assertEqual(anomalies.iloc[0]["BaselineMean"], 10.0)

    def test_forecast_uses_trailing_mean_and_reports_holdout_metrics(self):
        focus = _daily_focus([10.0] * 20)
        forecast, metrics = forecast_daily_spend(
            focus, horizon=3, holdout_days=5, window=3
        )

        self.assertEqual(len(forecast), 3)
        self.assertEqual(forecast["ForecastedSpend"].tolist(), [10.0] * 3)
        self.assertEqual(forecast["LowerBound"].tolist(), [10.0] * 3)
        self.assertEqual(forecast["UpperBound"].tolist(), [10.0] * 3)
        self.assertEqual(
            forecast["Date"].tolist(),
            list(pd.date_range("2026-01-21", periods=3, freq="D", tz="UTC")),
        )
        self.assertEqual(metrics["MAE"], 0.0)
        self.assertEqual(metrics["RMSE"], 0.0)
        self.assertEqual(metrics["MAPE"], 0.0)
        self.assertEqual(metrics["ForecastAccuracyRate"], 1.0)
        self.assertEqual(metrics["ForecastVariance"], 0.0)
        self.assertEqual(metrics["HoldoutCalibrationCoverage"], 1.0)
        self.assertEqual(metrics["HoldoutMeanIntervalWidth"], 0.0)

    def test_forecast_metrics_capture_error_and_input_guards(self):
        focus = _daily_focus([10.0] * 14 + [20.0] * 6)
        forecast, metrics = forecast_daily_spend(
            focus, horizon=1, holdout_days=6, window=2
        )
        self.assertGreater(metrics["MAE"], 0.0)
        self.assertGreater(metrics["RMSE"], 0.0)
        self.assertGreater(metrics["HoldoutMeanIntervalWidth"], 0.0)
        self.assertGreaterEqual(forecast.iloc[0]["LowerBound"], 0.0)
        self.assertLessEqual(
            forecast.iloc[0]["LowerBound"],
            forecast.iloc[0]["ForecastedSpend"],
        )
        self.assertGreaterEqual(
            forecast.iloc[0]["UpperBound"],
            forecast.iloc[0]["ForecastedSpend"],
        )

        with self.assertRaises(ValueError):
            forecast_daily_spend(focus, horizon=0)
        with self.assertRaises(ValueError):
            detect_cost_anomalies(focus, window=1)

    def test_run_models_writes_anomalies_forecast_and_metrics(self):
        focus = _daily_focus([10.0] * 19 + [100.0])
        with tempfile.TemporaryDirectory() as output_dir:
            parquet_path = f"{output_dir}/focus.parquet"
            focus.to_parquet(parquet_path, index=False)

            anomalies_path, forecast_path, metrics_path = run_models(
                parquet_path,
                output_dir,
                horizon=4,
                holdout_days=5,
                window=3,
            )

            anomalies = pd.read_csv(anomalies_path)
            forecast = pd.read_csv(forecast_path)
            with open(metrics_path, encoding="utf-8") as metrics_file:
                metrics = json.load(metrics_file)

        self.assertEqual(len(anomalies), 1)
        self.assertEqual(len(forecast), 4)
        self.assertTrue((forecast["LowerBound"] <= forecast["ForecastedSpend"]).all())
        self.assertTrue((forecast["UpperBound"] >= forecast["ForecastedSpend"]).all())
        self.assertEqual(forecast["Date"].iloc[0], "2026-01-21 00:00:00+00:00")
        self.assertIn("MAE", metrics)
        self.assertTrue(pd.notna(metrics["ForecastAccuracyRate"]))


if __name__ == "__main__":
    unittest.main()
