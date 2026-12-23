# FinOpsFlow Presentation Outline

## Slide 1: Title

- Project: FinOpsFlow
- Subtitle: Cloud Cost Intelligence and Unit Economics Engine
- Project period: Week 1 and Week 2 milestone

## Slide 2: Business Objective

- Normalize multi-cloud billing data.
- Convert invoice and usage signals into actionable cost decisions.
- Focus on AWS, Microsoft Azure, and Google Cloud.

## Slide 3: Architecture

- Synthetic FOCUS billing and order ingestion.
- ETL cleaning and nine-accounting-check validation.
- Unit economics and allocation calculations.
- Anomaly detection and spend forecasting.
- Four-tab interactive dashboard.

## Slide 4: FOCUS Data Model

- Provider and subaccount dimensions.
- Charge period, category, and service dimensions.
- `BilledCost` versus `EffectiveCost`.
- Commitment status and JSON tags.

## Slide 5: Unit Economics KPIs

- Cost per 1,000 orders.
- Cost per GB stored.
- Cost per 1M tokens.
- Tag coverage.
- Commitment utilization and waste.

## Slide 6: Synthetic Findings

- AWS Savings Plan used versus unused commitment cost.
- Tagged allocation by cloud team and provider.
- September Amazon S3 replication spike.
- August fleet downsizing context.

## Slide 7: Anomaly Detection

- Seven-day preceding rolling baseline.
- Z-score threshold of 3.
- Subaccount-level positive spend spikes.
- Intended demonstration of the September S3 event.

## Slide 8: Forecast Evaluation

- Trailing-mean baseline.
- Walk-forward holdout window.
- MAE, RMSE, MAPE.
- Forecast Accuracy Rate and signed Forecast Variance.

## Slide 9: Dashboard Demonstration

- Executive Unit Economics tab.
- Cloud Allocation and Tag Governance tab.
- Anomalies and Commitment Waste tab.
- Spend Forecast tab.

## Slide 10: Validation and Reproducibility

- 365-day synthetic data test.
- Nine FOCUS validation checks.
- Pipeline, metric, model, and dashboard tests.
- SHA-256 pipeline artifact manifest.

## Slide 11: Limitations

- Synthetic data is not a real invoice source.
- Trailing baseline is intentionally simple.
- Real-world validation requires an approved FOCUS export.

## Slide 12: 50% Milestone and Next Steps

- Completed generation, ETL, metrics, modeling, reporting, and dashboard.
- Next: improve seasonality, presentation visuals, and real-data validation.
