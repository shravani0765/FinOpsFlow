"""Run the complete FinOpsFlow data and modeling pipeline."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from src.etl import run_etl
from src.generate_data import generate_data
from src.models import run_models
from src.reporting import (
    build_monthly_trends,
    export_analysis_findings,
    export_executive_summary,
)
from src.verify_outputs import verify_outputs


def run_pipeline(
    *,
    year: int = 2026,
    seed: int = 42,
    raw_dir: str | Path = "data/raw",
    processed_dir: str | Path = "data/processed",
    horizon: int = 30,
    holdout_days: int = 30,
    window: int = 7,
    threshold: float = 3.0,
) -> dict[str, str]:
    """Generate data, run ETL, and export model results."""
    billing_path, orders_path = generate_data(raw_dir, year=year, seed=seed)

    etl_passed = run_etl(
        billing_path,
        orders_path,
        processed_dir,
    )
    if not etl_passed:
        raise RuntimeError("FOCUS ETL validation failed.")

    focus_parquet = Path(processed_dir) / "focus_billing_clean.parquet"
    anomalies_path, forecast_path, metrics_path = run_models(
        focus_parquet,
        processed_dir,
        horizon=horizon,
        holdout_days=holdout_days,
        window=window,
        threshold=threshold,
    )
    with Path(metrics_path).open("r", encoding="utf-8") as metrics_file:
        forecast_metrics = json.load(metrics_file)
    focus_data = pd.read_parquet(focus_parquet)
    orders_data = pd.read_parquet(Path(processed_dir) / "orders_clean.parquet")
    summary_path = export_executive_summary(
        focus_data,
        orders_data,
        Path(processed_dir) / "executive_summary.json",
        forecast_metrics,
    )
    monthly_trends_path = Path(processed_dir) / "monthly_trends.csv"
    monthly_trends = build_monthly_trends(focus_data)
    monthly_trends.to_csv(
        monthly_trends_path,
        index=False,
    )
    findings_path = export_analysis_findings(
        focus_data,
        orders_data,
        pd.read_csv(anomalies_path),
        pd.read_csv(forecast_path),
        forecast_metrics,
        Path(processed_dir) / "analysis_findings.md",
    )
    outputs = {
        "billing_csv": str(billing_path),
        "orders_csv": str(orders_path),
        "focus_parquet": str(focus_parquet),
        "validation_report": str(Path(processed_dir) / "validation_report.csv"),
        "anomalies_csv": str(anomalies_path),
        "forecast_csv": str(forecast_path),
        "forecast_metrics": str(metrics_path),
        "executive_summary": str(summary_path),
        "monthly_trends": str(monthly_trends_path),
        "analysis_findings": str(findings_path),
    }
    manifest = {
        "pipeline": {
            "year": year,
            "seed": seed,
            "horizon": horizon,
            "holdout_days": holdout_days,
            "window": window,
            "threshold": threshold,
        },
        "artifacts": {
            name: {
                "path": path,
                "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            }
            for name, path in outputs.items()
            if Path(path).is_file()
        },
    }
    manifest_path = Path(processed_dir) / "pipeline_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )
    outputs["manifest"] = str(manifest_path)
    verification = verify_outputs(manifest_path)
    if not verification["passed"]:
        raise RuntimeError(
            "Pipeline outputs failed verification: "
            + "; ".join(verification["errors"])
        )
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--raw-dir", default="data/raw")
    parser.add_argument("--processed-dir", default="data/processed")
    parser.add_argument("--horizon", type=int, default=30)
    parser.add_argument("--holdout-days", type=int, default=30)
    parser.add_argument("--window", type=int, default=7)
    parser.add_argument("--threshold", type=float, default=3.0)
    args = parser.parse_args()

    outputs = run_pipeline(
        year=args.year,
        seed=args.seed,
        raw_dir=args.raw_dir,
        processed_dir=args.processed_dir,
        horizon=args.horizon,
        holdout_days=args.holdout_days,
        window=args.window,
        threshold=args.threshold,
    )
    for name, path in outputs.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
