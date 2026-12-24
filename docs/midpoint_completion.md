# Week 2 / 50% Project Completion Checklist

## Completed

- Synthetic 365-day FOCUS-style multi-cloud billing generation.
- AWS, Microsoft Azure, and Google Cloud provider coverage.
- FOCUS ETL normalization, tag parsing, and nine-check validation.
- Effective-cost unit economics and daily order KPIs.
- Cost per GB and cost per 1M tokens calculations.
- Commitment used/unused cost and utilization analysis.
- Cloud provider allocation and tag coverage metrics.
- Trailing 7-day subaccount spend anomaly detection.
- Rolling-mean spend forecasting with holdout metrics.
- Four-tab interactive Streamlit dashboard.
- Executive JSON summary with FinOps recommendations.
- Pipeline manifest with SHA-256 artifact checksums.
- Project report and presentation outline.
- Unit, integration, and dashboard smoke tests.

## Reproducible Demo

```bash
python src/run_pipeline.py --year 2026 --seed 42
streamlit run app.py
```

## Midpoint Validation

1. Confirm the generator creates 365 daily order rows.
2. Confirm ETL validation reports nine passed checks.
3. Confirm the dashboard renders all four tabs.
4. Confirm anomaly and forecast reports are exported.
5. Confirm `executive_summary.json` contains recommendations.
6. Confirm `pipeline_manifest.json` records parameters and checksums.
7. Run `python -m unittest discover -s tests -v`.

## Remaining for Final Delivery

- Add slide-ready charts and a concise demonstration script.
- Improve forecast seasonality and uncertainty estimates.
- Validate against approved real or anonymized FOCUS data.
- Add deeper scenario analysis for commitment waste and cost allocation.
- Complete final model-evaluation and limitation appendix.
- Prepare final presentation and project demonstration.
