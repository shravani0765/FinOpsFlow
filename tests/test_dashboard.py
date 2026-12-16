import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.etl import clean_orders_data, clean_focus_data
from src.generate_data import generate_data


class DashboardTests(unittest.TestCase):
    def test_dashboard_renders_four_tabs_from_processed_data(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with tempfile.TemporaryDirectory() as output_dir:
            raw_dir = Path(output_dir) / "raw"
            processed_dir = Path(output_dir) / "processed"
            billing_path, orders_path = generate_data(raw_dir, year=2026, seed=13)
            focus = clean_focus_data(pd.read_csv(billing_path))
            orders = clean_orders_data(pd.read_csv(orders_path))
            processed_dir.mkdir()
            focus.to_parquet(processed_dir / "focus_billing_clean.parquet", index=False)
            orders.to_parquet(processed_dir / "orders_clean.parquet", index=False)

            with patch.dict(os.environ, {"FINOPSFLOW_DATA_DIR": str(processed_dir)}):
                app = AppTest.from_file(str(app_path)).run(timeout=30)

        self.assertFalse(app.exception, [exception.message for exception in app.exception])
        self.assertEqual(
            [tab.label for tab in app.tabs],
            [
                "Executive Unit Economics",
                "Cloud Allocation & Tag Governance",
                "Anomalies & Commitment Waste",
                "Spend Forecast",
            ],
        )
        self.assertIn("Cost per 1,000 Orders", [metric.label for metric in app.metric])
        self.assertIn("Usage Cost Tag Coverage", [metric.label for metric in app.metric])


if __name__ == "__main__":
    unittest.main()
