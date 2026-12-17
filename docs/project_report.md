# FinOpsFlow Project Report

## 1. Project Overview

FinOpsFlow is a multi-cloud cloud-cost intelligence project based on the FinOps Open Cost and Usage Specification (FOCUS). It combines a reproducible billing generator, accounting validation, unit economics, commitment analysis, anomaly detection, forecasting, and an interactive Streamlit dashboard.

## 2. Objectives

- Ingest and normalize billing data across AWS, Microsoft Azure, and Google Cloud.
- Distinguish invoiced `BilledCost` from amortized `EffectiveCost`.
- Measure cost efficiency by orders, storage volume, AI token usage, and cloud provider.
- Identify commitment waste and positive daily spend anomalies.
- Generate and evaluate a daily spend forecast.
- Present actionable findings in an interactive dashboard.

## 3. Data Sources and Scope

The repository includes a synthetic FOCUS-style dataset for a 365-day period. It contains:

- Daily multi-cloud billing rows.
- AWS, Microsoft Azure, and Google Cloud usage records.
- FOCUS charge categories and effective-cost fields.
- JSON service tags for team, job, and environment allocation.
- Daily customer order counts.
- Synthetic AWS Savings Plan usage and unused commitment rows.
- An AWS EC2 fleet downsizing event and a temporary Amazon S3 replication-spend spike.

## 4. Pipeline

1. `src/generate_data.py` creates reproducible billing and order CSV files.
2. `src/etl.py` normalizes timestamps and numeric fields, parses tags, validates nine accounting and schema conditions, and writes Parquet data.
3. `src/metrics.py` calculates daily unit economics, commitment utilization, resource efficiency, and provider allocation.
4. `src/models.py` identifies subaccount spend anomalies and creates walk-forward forecast evaluations.
5. `app.py` presents executive, allocation, anomaly/waste, and forecasting views.

## 5. Key KPI Definitions

- **Cost per 1,000 Orders:** `EffectiveCost * 1,000 / Orders`.
- **Cost per GB Stored:** Storage usage EffectiveCost divided by Storage ConsumedQuantity.
- **Cost per 1M Tokens:** AI usage EffectiveCost divided by token quantity, scaled to one million tokens.
- **Tag Coverage:** Percentage of Usage EffectiveCost associated with a non-empty tags object.
- **Commitment Utilization:** Used commitment EffectiveCost divided by Used plus Unused commitment EffectiveCost.
- **Forecast Accuracy:** `max(0, 1 - sum(abs(Forecast - Actual)) / sum(Actual))`.

## 6. Results and Validation

The project includes focused tests for:

- 365-day and leap-year synthetic data generation.
- Reproducible generated outputs.
- Nine FOCUS validation checks.
- Invalid cost and JSON tag handling.
- Daily unit economics and zero-order handling.
- Commitment utilization and provider allocation.
- Z-score anomaly detection.
- Rolling forecast evaluation and report exports.
- Four-tab Streamlit dashboard rendering.

Report output fields include:

- `cost_anomalies.csv`
- `spend_forecast.csv`
- `forecast_metrics.json`
- `validation_report.csv`

## 7. Findings to Confirm with Generated Data

The demonstration dataset is intended to produce visible findings in the dashboard:

- AWS Savings Plan usage and unused commitment cost after the downsizing event.
- A tagged-cost allocation view by team and cloud provider.
- A September S3 replication cost increase detected as an anomaly.
- A daily spend forecast with MAE, RMSE, MAPE, forecast accuracy, and signed forecast variance.

These findings should be refreshed by running the pipeline over the actual processed dataset before presenting results.

## 8. Limitations

- The billing source is synthetic and is not a representation of real customer invoices.
- The forecasting implementation uses a trailing mean rather than a trained statistical or machine-learning model.
- Z-score detection is sensitive to the selected baseline window and threshold.
- Cloud savings, taxes, credits, and tags are simplified for reproducible FinOps demonstrations.
- Dashboard values and findings require the processed Parquet files in `data/processed`.

## 9. Reproduction Instructions

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python src/generate_data.py --output-dir data/raw
python src/etl.py --focus-csv data/raw/focus_billing_2026.csv --orders-csv data/raw/orders.csv --output-dir data/processed
python src/models.py --focus-parquet data/processed/focus_billing_clean.parquet --output-dir data/processed
streamlit run app.py
```

## 10. Next Steps

- Add slide-ready charts and a concise findings summary.
- Improve forecast baselines with seasonality and uncertainty intervals.
- Compare commitment waste under alternative utilization targets.
- Validate the pipeline against an approved real or anonymized FOCUS export.
- Add a final model-evaluation appendix and project demonstration script.
