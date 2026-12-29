"""Interactive Streamlit dashboard for FinOpsFlow analytics."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.etl import tag_coverage_percent
from src.metrics import (
    analyze_commitment_scenarios,
    calculate_commitment_utilization,
    calculate_cost_per_resource_unit,
    calculate_daily_unit_economics,
    calculate_provider_allocation,
)
from src.models import detect_cost_anomalies, forecast_daily_spend


@st.cache_data(show_spinner="Loading processed billing data...")
def load_data(data_dir: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cleaned billing and order data from the configured directory."""
    directory = Path(data_dir)
    focus_path = directory / "focus_billing_clean.parquet"
    orders_path = directory / "orders_clean.parquet"
    if not focus_path.is_file() or not orders_path.is_file():
        missing = [str(path) for path in (focus_path, orders_path) if not path.is_file()]
        raise FileNotFoundError(
            "Processed dashboard data is missing: "
            + ", ".join(missing)
            + ". Run the generator, ETL, and modeling commands in README.md first."
        )
    return pd.read_parquet(focus_path), pd.read_parquet(orders_path)


def _currency(value: float) -> str:
    return f"${value:,.2f}" if pd.notna(value) else "N/A"


def _filter_dates(
    frame: pd.DataFrame,
    column: str,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    dates = pd.to_datetime(frame[column], utc=True, errors="coerce")
    return frame.loc[dates.dt.date.between(start.date(), end.date())].copy()


st.set_page_config(
    page_title="FinOpsFlow | Cloud Cost Intelligence",
    page_icon="☁️",
    layout="wide",
)
st.title("FinOpsFlow")
st.caption("Multi-cloud cost intelligence, unit economics, and spend forecasting")

data_dir = os.environ.get("FINOPSFLOW_DATA_DIR", "data/processed")
try:
    focus, orders = load_data(data_dir)
except FileNotFoundError as error:
    st.error(str(error))
    st.code(
        "python src/generate_data.py --output-dir data/raw\n"
        "python src/etl.py --focus-csv data/raw/focus_billing_2026.csv "
        "--orders-csv data/raw/orders.csv --output-dir data/processed\n"
        "python src/models.py --focus-parquet "
        "data/processed/focus_billing_clean.parquet --output-dir data/processed",
        language="bash",
    )
    st.stop()

focus["ChargePeriodStart"] = pd.to_datetime(
    focus["ChargePeriodStart"], utc=True, errors="coerce"
)
orders["Date"] = pd.to_datetime(orders["Date"], utc=True, errors="coerce")
valid_dates = focus["ChargePeriodStart"].dropna()
if valid_dates.empty:
    st.error("The processed billing file contains no valid ChargePeriodStart dates.")
    st.stop()

minimum_date = valid_dates.min().date()
maximum_date = valid_dates.max().date()
with st.sidebar:
    st.header("Filters")
    selected_dates = st.date_input(
        "Charge date range",
        value=(minimum_date, maximum_date),
        min_value=minimum_date,
        max_value=maximum_date,
    )
    st.caption(f"Data source: `{data_dir}`")

if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:
    st.info("Select a start and end date to view the dashboard.")
    st.stop()

start_date, end_date = (pd.Timestamp(day, tz="UTC") for day in selected_dates)
if start_date > end_date:
    st.error("The start date must be on or before the end date.")
    st.stop()

selected_focus = _filter_dates(focus, "ChargePeriodStart", start_date, end_date)
selected_orders = _filter_dates(orders, "Date", start_date, end_date)
daily_economics = calculate_daily_unit_economics(selected_focus, selected_orders)

executive_tab, allocation_tab, anomaly_tab, forecast_tab = st.tabs(
    [
        "Executive Unit Economics",
        "Cloud Allocation & Tag Governance",
        "Anomalies & Commitment Waste",
        "Spend Forecast",
    ]
)

with executive_tab:
    total_spend = float(pd.to_numeric(selected_focus["EffectiveCost"], errors="coerce").sum())
    total_orders = float(pd.to_numeric(selected_orders["Orders"], errors="coerce").sum())
    usage_spend = float(
        pd.to_numeric(
            selected_focus.loc[
                selected_focus["ChargeCategory"].eq("Usage"), "EffectiveCost"
            ],
            errors="coerce",
        ).sum()
    )
    cost_per_thousand = total_spend * 1000 / total_orders if total_orders > 0 else float("nan")
    usage_cost_per_thousand = usage_spend * 1000 / total_orders if total_orders > 0 else float("nan")

    first, second, third = st.columns(3)
    first.metric("Effective Cost", _currency(total_spend))
    second.metric("Cost per 1,000 Orders", _currency(cost_per_thousand))
    third.metric("Usage Cost per 1,000 Orders", _currency(usage_cost_per_thousand))

    spend_chart = px.line(
        daily_economics,
        x="Date",
        y=["EffectiveCost", "UsageEffectiveCost"],
        labels={"value": "Effective cost ($)", "variable": "Spend type"},
        title="Daily Effective Cost",
    )
    st.plotly_chart(spend_chart, use_container_width=True)
    unit_economics_chart = px.line(
        daily_economics,
        x="Date",
        y=["CostPer1000Orders", "UsageCostPer1000Orders"],
        labels={"value": "Cost per 1,000 orders ($)", "variable": "Spend type"},
        title="Daily Cost per 1,000 Orders",
    )
    st.plotly_chart(unit_economics_chart, use_container_width=True)

    storage_cost = calculate_cost_per_resource_unit(
        selected_focus, "Storage", "GB"
    )
    token_cost = calculate_cost_per_resource_unit(
        selected_focus,
        "AI and Machine Learning",
        "Tokens",
        quantity_scale=1_000_000,
    )
    first, second = st.columns(2)
    first.metric("Cost per GB Stored", _currency(storage_cost))
    second.metric("Cost per 1M Tokens", _currency(token_cost))

with allocation_tab:
    provider_allocation = calculate_provider_allocation(selected_focus)
    first, second = st.columns([3, 2])
    with first:
        allocation_chart = px.bar(
            provider_allocation,
            x="ServiceProviderName",
            y="EffectiveCost",
            color="ServiceProviderName",
            labels={
                "ServiceProviderName": "Cloud provider",
                "EffectiveCost": "Effective cost ($)",
            },
            title="Effective Cost by Cloud Provider",
        )
        st.plotly_chart(allocation_chart, use_container_width=True)
    with second:
        coverage = tag_coverage_percent(selected_focus)
        st.metric("Usage Cost Tag Coverage", f"{coverage:.1f}%" if pd.notna(coverage) else "N/A")
        if {"is_tagged", "tag_team"}.issubset(selected_focus.columns):
            tagged_usage = selected_focus.loc[
                selected_focus["ChargeCategory"].eq("Usage")
                & selected_focus["is_tagged"].fillna(False)
            ].copy()
            if not tagged_usage.empty:
                tagged_usage["EffectiveCost"] = pd.to_numeric(
                    tagged_usage["EffectiveCost"], errors="coerce"
                )
                team_costs = (
                    tagged_usage.groupby("tag_team", dropna=False)["EffectiveCost"]
                    .sum()
                    .rename("Tagged Effective Cost")
                    .reset_index()
                )
                st.subheader("Tagged Usage Cost by Team")
                st.dataframe(team_costs, use_container_width=True, hide_index=True)
            else:
                st.info("No tagged Usage records are present in this date range.")
        else:
            st.info("Parsed tag columns are unavailable in the processed dataset.")
    st.subheader("Provider allocation details")
    st.dataframe(provider_allocation, use_container_width=True, hide_index=True)

with anomaly_tab:
    st.caption("Anomaly baselines use the seven calendar days immediately before each charge date.")
    anomalies = detect_cost_anomalies(focus, window=7, threshold=3.0)
    anomaly_dates = pd.to_datetime(anomalies["Date"], utc=True, errors="coerce")
    visible_anomalies = anomalies.loc[
        anomaly_dates.dt.date.between(start_date.date(), end_date.date())
    ]
    if visible_anomalies.empty:
        st.success("No positive Usage cost anomalies detected in this date range.")
    else:
        st.metric("Detected spend spikes", len(visible_anomalies))
        st.dataframe(
            visible_anomalies.sort_values("ZScore", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

    commitment_usage = calculate_commitment_utilization(selected_focus)
    st.subheader("Commitment utilization and waste")
    if commitment_usage.empty:
        st.info("No used/unused commitment records in this date range.")
    else:
        st.dataframe(
            commitment_usage.sort_values("WastePercent", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("Commitment sizing scenario")
        target_utilization = st.slider(
            "Target commitment utilization (%)",
            min_value=50,
            max_value=100,
            value=85,
        )
        st.caption(
            "Directional estimate based on observed amortized cost; not a cloud-provider quote."
        )
        scenarios = analyze_commitment_scenarios(
            selected_focus,
            target_utilization_percent=float(target_utilization),
        )
        st.dataframe(
            scenarios.sort_values("PotentialUnusedCostReduction", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

with forecast_tab:
    st.caption("The trailing-mean baseline is evaluated with walk-forward predictions on the last 30 observed days.")
    try:
        forecast, forecast_metrics = forecast_daily_spend(
            focus, horizon=30, holdout_days=30, window=7
        )
    except ValueError as error:
        st.warning(f"Forecast unavailable: {error}")
    else:
        metric_columns = st.columns(7)
        metric_columns[0].metric("MAE", _currency(forecast_metrics["MAE"]))
        metric_columns[1].metric("RMSE", _currency(forecast_metrics["RMSE"]))
        metric_columns[2].metric(
            "MAPE",
            f"{forecast_metrics['MAPE']:.2f}%" if pd.notna(forecast_metrics["MAPE"]) else "N/A",
        )
        metric_columns[3].metric(
            "Forecast Accuracy",
            f"{forecast_metrics['ForecastAccuracyRate']:.1%}"
            if pd.notna(forecast_metrics["ForecastAccuracyRate"])
            else "N/A",
        )
        metric_columns[4].metric(
            "Forecast Variance",
            f"{forecast_metrics['ForecastVariance']:.1%}"
            if pd.notna(forecast_metrics["ForecastVariance"])
            else "N/A",
        )
        metric_columns[5].metric(
            "Holdout Calibration Coverage",
            f"{forecast_metrics['HoldoutCalibrationCoverage']:.1%}"
            if pd.notna(forecast_metrics["HoldoutCalibrationCoverage"])
            else "N/A",
        )
        metric_columns[6].metric(
            "Mean Interval Width",
            _currency(forecast_metrics["HoldoutMeanIntervalWidth"]),
        )

        recent_spend = (
            focus.loc[focus["ChargeCategory"].eq("Usage")]
            .assign(
                Date=lambda frame: frame["ChargePeriodStart"].dt.normalize(),
                EffectiveCost=lambda frame: pd.to_numeric(
                    frame["EffectiveCost"], errors="coerce"
                ),
            )
            .groupby("Date", as_index=False)["EffectiveCost"]
            .sum()
            .tail(90)
            .rename(columns={"EffectiveCost": "Spend"})
        )
        forecast_chart = go.Figure()
        forecast_chart.add_trace(
            go.Scatter(
                x=recent_spend["Date"],
                y=recent_spend["Spend"],
                name="Actual Usage Spend",
                mode="lines",
            )
        )
        forecast_chart.add_trace(
            go.Scatter(
                x=forecast["Date"],
                y=forecast["UpperBound"],
                name="95% empirical forecast band",
                mode="lines",
                line={"width": 0},
                showlegend=True,
            )
        )
        forecast_chart.add_trace(
            go.Scatter(
                x=forecast["Date"],
                y=forecast["LowerBound"],
                name="Holdout error range",
                mode="lines",
                line={"width": 0},
                fill="tonexty",
                fillcolor="rgba(0, 150, 200, 0.18)",
                showlegend=False,
            )
        )
        forecast_chart.add_trace(
            go.Scatter(
                x=forecast["Date"],
                y=forecast["ForecastedSpend"],
                name="Forecast",
                mode="lines",
                line={"color": "#007ea8"},
            )
        )
        forecast_chart.update_layout(
            xaxis_title="Charge date",
            yaxis_title="Effective cost ($)",
            title="Recent Actual and Forecast Usage Spend",
        )
        st.plotly_chart(forecast_chart, use_container_width=True)
        st.dataframe(forecast, use_container_width=True, hide_index=True)
