"""Verify pipeline artifact checksums and core report consistency."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd


def verify_outputs(manifest_path: str | Path) -> dict[str, Any]:
    """Return a verification report; malformed or missing artifacts fail explicitly."""
    manifest_file = Path(manifest_path)
    if not manifest_file.is_file():
        raise FileNotFoundError(f"Pipeline manifest not found: {manifest_file}")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        raise ValueError("Pipeline manifest contains no artifact checksums.")

    errors: list[str] = []
    checked_artifacts = 0
    artifact_paths: dict[str, Path] = {}
    for name, metadata in artifacts.items():
        path = Path(metadata["path"])
        artifact_paths[name] = path
        if not path.is_file():
            errors.append(f"{name}: file missing ({path})")
            continue
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_hash != metadata.get("sha256"):
            errors.append(f"{name}: SHA-256 checksum mismatch")
        else:
            checked_artifacts += 1

    validation_path = artifact_paths.get("validation_report")
    if validation_path is None or not validation_path.is_file():
        errors.append("validation_report: required artifact missing from manifest or disk")
    else:
        validation = pd.read_csv(validation_path)
        if not {"check", "passed"}.issubset(validation.columns):
            errors.append("validation_report: expected check and passed columns")
        elif validation.empty or not validation["passed"].astype(bool).all():
            errors.append("validation_report: one or more ETL checks failed")

    forecast_path = artifact_paths.get("forecast_csv")
    if forecast_path is None or not forecast_path.is_file():
        errors.append("forecast_csv: required artifact missing from manifest or disk")
    else:
        forecast = pd.read_csv(forecast_path)
        required_forecast_columns = {
            "Date",
            "ForecastedSpend",
            "LowerBound",
            "UpperBound",
        }
        if not required_forecast_columns.issubset(forecast.columns):
            errors.append("forecast_csv: required forecast/bound columns are missing")
        elif forecast.empty:
            errors.append("forecast_csv: no forecast rows")
        else:
            numeric = forecast[
                ["ForecastedSpend", "LowerBound", "UpperBound"]
            ].apply(pd.to_numeric, errors="coerce")
            if not numeric.map(math.isfinite).all().all():
                errors.append("forecast_csv: non-finite forecast or bound value")
            elif (numeric["LowerBound"] < 0).any():
                errors.append("forecast_csv: lower bound below zero")
            elif (numeric["LowerBound"] > numeric["ForecastedSpend"]).any():
                errors.append("forecast_csv: lower bound exceeds forecast")
            elif (numeric["UpperBound"] < numeric["ForecastedSpend"]).any():
                errors.append("forecast_csv: upper bound is below forecast")

    metrics_path = artifact_paths.get("forecast_metrics")
    if metrics_path is None or not metrics_path.is_file():
        errors.append("forecast_metrics: required artifact missing from manifest or disk")
    else:
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        for key in ("MAE", "RMSE", "ForecastAccuracyRate"):
            if key not in metrics or not math.isfinite(float(metrics[key])):
                errors.append(f"forecast_metrics: missing or invalid {key}")

    summary_path = artifact_paths.get("executive_summary")
    if summary_path is None or not summary_path.is_file():
        errors.append("executive_summary: required artifact missing from manifest or disk")
    else:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if "recommendations" not in summary or not isinstance(
            summary["recommendations"], list
        ):
            errors.append("executive_summary: recommendations list missing")

    findings_path = artifact_paths.get("analysis_findings")
    if findings_path is None or not findings_path.is_file():
        errors.append("analysis_findings: required artifact missing from manifest or disk")
    elif findings_path.stat().st_size == 0:
        errors.append("analysis_findings: report is empty")

    return {
        "passed": not errors,
        "checked_artifacts": checked_artifacts,
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="data/processed/pipeline_manifest.json")
    args = parser.parse_args()
    result = verify_outputs(args.manifest)
    if result["passed"]:
        print(f"Pipeline outputs verified ({result['checked_artifacts']} checksums).")
        return
    for error in result["errors"]:
        print(f"ERROR: {error}")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
