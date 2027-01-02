# FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine

![Tests](https://github.com/shravani0765/FinOpsFlow/actions/workflows/tests.yml/badge.svg)

## Overview

FinOpsFlow is a multi-cloud financial analytics and unit economics platform built on the **FinOps Open Cost and Usage Specification (FOCUS)**. It ingests normalized cloud billing data across AWS, Microsoft Azure, and Google Cloud, pairs amortized spend with business demand telemetry (`orders.csv`), detects cost anomalies, evaluates spend forecasts, and surfaces optimization insights in an interactive Streamlit dashboard.

## Project Structure

```text
finopsflow/
├── data/
│   ├── raw/                  # Raw FOCUS CSV & orders.csv
│   └── processed/            # Cleaned Parquet files & validation_report.csv
├── docs/
│   ├── data_dictionary.md    # FOCUS & business metric definitions
│   └── project_report.md     # Final analytical report
├── src/
│   ├── generate_data.py      # 365-day synthetic FOCUS + orders.csv generator
│   ├── etl.py                # Cleaning, JSON tag parsing & FOCUS validation checks
│   ├── metrics.py            # Unit economics, commitment waste & allocation
│   └── models.py             # Z-score anomaly detection & spend forecasting
├── tests/
│   ├── test_pipeline.py      # Data generation and ETL tests
│   ├── test_metrics.py       # Unit economics and allocation tests
│   ├── test_models.py        # Anomaly and forecasting tests
│   └── test_dashboard.py     # Streamlit dashboard smoke test
├── app.py                    # 4-tab interactive Streamlit dashboard
├── requirements.txt
└── README.md
```

## Architecture & Pipeline

1. **Data Generation / Ingestion (`src/generate_data.py`):** Produces a 365-day FOCUS-conformant multi-cloud billing dataset and paired daily business orders, with realistic commitment amortization, an August 15 fleet downsizing (unused Savings Plan capacity), and a 5-day September S3 replication spike.
2. **ETL & Validation (`src/etl.py`):** Normalizes empty strings to `NULL`, parses UTC timestamps and JSON `Tags`, runs 9 automated FOCUS accounting validation checks, and computes Tag Coverage %.
3. **FinOps & Unit Economics Engine (`src/metrics.py`):** Calculates Cost per 1,000 Orders (on `EffectiveCost` and `Usage`-only `EffectiveCost`), `Used` vs. `Unused` commitment waste, utilization-target commitment sizing scenarios, resource efficiency metrics (Cost per GB Stored, Cost per 1M Tokens), and multi-cloud spend breakdowns.
4. **Modeling (`src/models.py`):** Detects positive Usage spend anomalies against the preceding 7-day baseline (`z >= 3`) by subaccount. Forecasts daily Usage EffectiveCost using a trailing-mean baseline, derives an empirical interval from walk-forward holdout errors, and reports MAE, RMSE, MAPE, Forecast Accuracy Rate, Forecast Variance, interval coverage, and mean interval width.
5. **Interactive Dashboard (`app.py`):** 4-tab Streamlit UI for Executive Unit Economics, Multi-Cloud Allocation & Tag Governance, Anomaly & Waste Tracking, and Forecasting.

## Quick Start

```bash
python -m venv .venv
# On Windows PowerShell: .venv\Scripts\Activate.ps1
# On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python src/generate_data.py --output-dir data/raw
python src/etl.py --focus-csv data/raw/focus_billing_2026.csv --orders-csv data/raw/orders.csv --output-dir data/processed
python src/models.py --focus-parquet data/processed/focus_billing_clean.parquet --output-dir data/processed
streamlit run app.py
```

To run the complete synthetic pipeline in one command:

```bash
python src/run_pipeline.py --year 2026 --seed 42 --raw-dir data/raw --processed-dir data/processed
```

The pipeline also writes `executive_summary.json` with core unit economics,
provider allocation, commitment utilization, anomaly, and forecast indicators.
It also writes `pipeline_manifest.json` with pipeline parameters and SHA-256
checksums for every generated artifact.
It also exports monthly effective-cost and Usage-effective-cost trends in
`monthly_trends.csv`, including month-over-month percentage change.
The run also generates `analysis_findings.md`, a data-backed summary of the
selected dataset's actual cost, allocation, commitment, anomaly, and forecast
results. It clearly labels findings as synthetic when generated data is used.

After writing the manifest, the pipeline verifies the available artifacts and
raises an error instead of reporting success when checksums or core report
content are invalid.

Validate output checksums and core ETL, forecast, and report files with:

```bash
python src/verify_outputs.py --manifest data/processed/pipeline_manifest.json
```

The modeling command writes `cost_anomalies.csv`, `spend_forecast.csv`, and `forecast_metrics.json` to the selected output directory. Forecast rows include non-negative lower and upper empirical bounds calibrated from absolute walk-forward holdout errors; these are indicative ranges, not formal guarantees. Metrics include holdout calibration coverage and interval width. Set `--horizon`, `--holdout-days`, `--window`, and `--threshold` to adjust the forecast horizon and rolling-baseline evaluation.

The dashboard defaults to `data/processed`. To use another processed-data directory, set `FINOPSFLOW_DATA_DIR` before running Streamlit.

An executive JSON snapshot can be generated with `src/reporting.py` after the pipeline has produced cleaned data.

## Project Report

See [FinOpsFlow project report](docs/project_report.md) for objectives, data scope, pipeline stages, KPI definitions, validation coverage, limitations, and reproduction instructions.

See [presentation outline](docs/presentation_outline.md) for the Week 2 midpoint deck structure.

See [50% midpoint checklist](docs/midpoint_completion.md) for completed Week 2 scope and remaining final-delivery items.

See [Week 1 and Week 2 progress summary](docs/week1_week2_summary.md) for a concise milestone brief.
