"""Anomaly Detection endpoints — five-rule engine statistics and workloads."""
from __future__ import annotations

import logging
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

import backend.data as _data
from backend.data import to_records

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/anomalies", tags=["anomalies"])


def _require_workloads():
    df_workloads = _data.df_workloads
    if df_workloads is None or df_workloads.empty:
        raise HTTPException(status_code=404, detail={"error": "Workload dataset not loaded"})
    return df_workloads


DETECTION_RULES = [
    {
        "code": "ZERO_ENERGY_ACTIVE_POWER",
        "description": "Workload reports positive average power draw but zero recorded energy (integral failure).",
        "severity_default": "CRITICAL",
    },
    {
        "code": "SENSOR_INTEGRAL_MISMATCH",
        "description": "Power×time integral deviates materially from the recorded energy integral.",
        "severity_default": "HIGH",
    },
    {
        "code": "PREDICTION_RESIDUAL_OUTLIER",
        "description": "Model residual exceeds 3× the robust scale of residuals (statistical outlier).",
        "severity_default": "HIGH",
    },
    {
        "code": "ZOMBIE_IDLE_WORKLOAD",
        "description": "Long-running workload with near-zero SM utilisation holding GPU allocation.",
        "severity_default": "HIGH",
    },
    {
        "code": "ZERO_POWER_POSITIVE_ENERGY",
        "description": "Zero reported power draw but positive recorded energy (physically inconsistent).",
        "severity_default": "CRITICAL",
    },
]


@router.get("/summary")
def get_anomaly_summary():
    df = _require_workloads()
    if "is_anomaly" not in df.columns:
        raise HTTPException(status_code=500, detail={"error": "Anomaly flags not present in workload dataset"})

    total_wl = len(df)
    anom = df[df["is_anomaly"] == 1]
    total_anom = len(anom)

    # Device-instance-level count from the executive summary (28,887) is the
    # detail-dataset figure; this endpoint reports unique workloads.
    device_anom = None
    try:
        from backend.data import OUTPUTS_DIR, read_csv_required
        exec_row = read_csv_required(OUTPUTS_DIR / "carboniq_executive_summary.csv").iloc[0]
        device_anom = int(exec_row["total_anomaly_detected_instances"])
    except Exception:
        pass

    by_type = (
        anom.groupby(["anomaly_type", "anomaly_severity"])
        .size()
        .reset_index(name="count")
        .rename(columns={"anomaly_type": "type", "anomaly_severity": "severity"})
    )
    by_type["pct"] = (by_type["count"] / total_anom * 100).round(2) if total_anom else 0
    by_type = by_type.sort_values("count", ascending=False)

    by_sev = anom.groupby("anomaly_severity").size().reset_index(name="count")
    by_sev["pct"] = (by_sev["count"] / total_anom * 100).round(2) if total_anom else 0

    # Rule-level detection statistics (overlap-aware: a workload can trigger >1 rule)
    rule_stats = []
    for rule in DETECTION_RULES:
        code = rule["code"]
        mask = anom["anomaly_type"].astype(str).str.contains(code, na=False)
        rule_stats.append({
            "code": code,
            "description": rule["description"],
            "count": int(mask.sum()),
            "pct_of_anomalies": round(float(mask.sum()) / total_anom * 100, 2) if total_anom else 0.0,
        })

    return {
        "total_anomalies": total_anom,
        "total_workloads": total_wl,
        "anomaly_pct": round(total_anom / total_wl * 100, 2) if total_wl else 0,
        "total_anomaly_device_instances": device_anom,
        "by_type": to_records(by_type),
        "by_severity": to_records(by_sev),
        "rules": rule_stats,
        "ground_truth_note": (
            "No labelled ground truth exists for this dataset, so precision/recall/F1 "
            "cannot be computed. The engine is rule-based, not a trained classifier."
        ),
    }


@router.get("/workloads")
def get_anomaly_workloads(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    anomaly_type: Optional[str] = None,
    anomaly_severity: Optional[str] = None,
):
    df = _require_workloads()
    if "is_anomaly" not in df.columns:
        raise HTTPException(status_code=500, detail={"error": "Anomaly flags not present in workload dataset"})

    anom = df[df["is_anomaly"] == 1]
    if anomaly_type:
        anom = anom[anom["anomaly_type"].astype(str).str.contains(anomaly_type, na=False)]
    if anomaly_severity:
        anom = anom[anom["anomaly_severity"].str.upper() == anomaly_severity.upper()]

    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    anom = anom.copy()
    anom["_sev_rank"] = anom["anomaly_severity"].map(lambda s: sev_order.get(str(s).upper(), 4))
    anom = anom.sort_values(["_sev_rank", "actual_energy_kwh"], ascending=[True, False])

    total = len(anom)
    page = anom.iloc[skip: skip + limit].drop(columns=["_sev_rank"])
    return {"total": total, "skip": skip, "limit": limit, "items": to_records(page)}
