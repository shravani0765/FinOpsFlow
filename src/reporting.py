"""Executive reporting helpers for the FinOpsFlow pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.metrics import (
    calculate_commitment_utilization,
    calculate_daily_unit_economics,
    calculate_provider_allocation,
)
from src.models import detect_cost_anomalies


def _require_columns(frame: pd.DataFrame, columns: set[str]) -> None:
    missing = sorted(columns - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")


def _rounded_or_none(value: float, digits: int = 2) -> float | None:
    if pd.isna(value):
        return None
    return round(float(value), digits)


def build_monthly_trends(focus: pd.DataFrame) -> pd.DataFrame:
    """Aggregate effective and usage spend by UTC month."""
    _require_columns(
        focus,
        {"ChargePeriodStart", "ChargeCategory", "EffectiveCost"},
    )
    charges = focus[
        ["ChargePeriodStart", "ChargeCategory", "EffectiveCost"]
    ].copy()
    charges["Month"] = pd.to_datetime(
        charges.pop("ChargePeriodStart"), utc=True, errors="coerce"
    ).dt.tz_convert(None).dt.to_period("M").astype(str)
    charges["EffectiveCost"] = pd.to_numeric(
        charges["EffectiveCost"], errors="coerce"
    ).fillna(0)
    charges = charges.loc[charges["Month"].notna()]

    monthly = (
        charges.groupby("Month", as_index=False)["EffectiveCost"]
        .sum()
        .rename(columns={"EffectiveCost": "EffectiveCost"})
    )
    usage = (
        charges.loc[charges["ChargeCategory"].eq("Usage")]
        .groupby("Month", as_index=False)["EffectiveCost"]
        .sum()
        .rename(columns={"EffectiveCost": "UsageEffectiveCost"})
    )
    result = monthly.merge(usage, on="Month", how="left")
    result["UsageEffectiveCost"] = result["UsageEffectiveCost"].fillna(0)
    result["MonthOverMonthChangePercent"] = (
        result["EffectiveCost"].pct_change(fill_method=None) * 100
    )
    return result.sort_values("Month", ignore_index=True)


def build_executive_summary(
    focus: pd.DataFrame,
    orders: pd.DataFrame,
    forecast_metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a concise executive snapshot from cleaned FOCUS data."""
    _require_columns(
        focus,
        {
            "ChargePeriodStart",
            "ChargeCategory",
            "EffectiveCost",
            "ServiceProviderName",
            "SubAccountId",
            "CommitmentDiscountId",
            "CommitmentDiscountStatus",
        },
    )
    _require_columns(orders, {"Date", "Orders"})

    daily = calculate_daily_unit_economics(focus, orders)
    provider = calculate_provider_allocation(focus)
    commitments = calculate_commitment_utilization(focus)
    anomalies = detect_cost_anomalies(focus)

    total_effective_cost = float(pd.to_numeric(focus["EffectiveCost"], errors="coerce").fillna(0).sum())
    total_usage_cost = float(
        pd.to_numeric(
            focus.loc[focus["ChargeCategory"].eq("Usage"), "EffectiveCost"],
            errors="coerce",
        )
        .fillna(0)
        .sum()
    )
    total_orders = float(pd.to_numeric(orders["Orders"], errors="coerce").fillna(0).sum())

    provider_rows = {
        str(row["ServiceProviderName"]): round(float(row["EffectiveCost"]), 2)
        for _, row in provider.iterrows()
    }
    provider_shares = {
        str(row["ServiceProviderName"]): round(float(row["SpendPercent"]), 2)
        for _, row in provider.iterrows()
        if pd.notna(row["SpendPercent"])
    }
    commitment_used = float(commitments["UsedEffectiveCost"].sum()) if not commitments.empty else 0.0
    commitment_unused = float(commitments["UnusedEffectiveCost"].sum()) if not commitments.empty else 0.0
    commitment_total = commitment_used + commitment_unused
    commitment_utilization = (
        commitment_used / commitment_total * 100 if commitment_total > 0 else float("nan")
    )
    recommendations: list[str] = []
    if commitment_unused > 0:
        recommendations.append(
            "Review commitment purchasing and workload coverage for unused Savings Plan or Reservation cost."
        )
    if not provider.empty:
        largest_provider = provider.iloc[0]
        recommendations.append(
            f"Prioritize spend optimization in {largest_provider['ServiceProviderName']} "
            f"({largest_provider['SpendPercent']:.1f}% of effective cost)."
        )
    if anomalies is not None and not anomalies.empty:
        recommendations.append(
            f"Investigate {len(anomalies)} detected positive Usage cost anomaly period(s)."
        )
    if len(recommendations) == 0:
        recommendations.append(
            "Continue monitoring unit economics and maintain current commitment coverage."
        )

    return {
        "total_effective_cost": round(total_effective_cost, 2),
        "total_usage_effective_cost": round(total_usage_cost, 2),
        "total_orders": int(total_orders),
        "cost_per_1000_orders": _rounded_or_none(
            total_effective_cost * 1000 / total_orders if total_orders > 0 else float("nan")
        ),
        "usage_cost_per_1000_orders": _rounded_or_none(
            total_usage_cost * 1000 / total_orders if total_orders > 0 else float("nan")
        ),
        "provider_effective_cost": provider_rows,
        "provider_spend_share_percent": provider_shares,
        "commitment_used_effective_cost": round(commitment_used, 2),
        "commitment_unused_effective_cost": round(commitment_unused, 2),
        "commitment_utilization_percent": _rounded_or_none(commitment_utilization),
        "anomaly_count": int(len(anomalies)),
        "highest_z_score": round(float(anomalies["ZScore"].max()), 2)
        if not anomalies.empty
        else None,
        "forecast_metrics": forecast_metrics or {},
        "observation_days": int(len(daily)),
        "recommendations": recommendations,
    }


def export_executive_summary(
    focus: pd.DataFrame,
    orders: pd.DataFrame,
    output_path: str | Path,
    forecast_metrics: dict[str, Any] | None = None,
) -> Path:
    """Write an executive summary as formatted JSON."""
    summary = build_executive_summary(focus, orders, forecast_metrics)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as summary_file:
        json.dump(summary, summary_file, indent=2, allow_nan=False)
    return path
