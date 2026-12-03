"""GPU Energy Intelligence endpoints: workloads, model performance, evaluation."""
from __future__ import annotations

import logging
from typing import Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

import backend.data as _data
from backend.data import (
    M1_OUTPUTS,
    OUTPUTS_DIR,
    read_csv_required,
    read_rf_test_predictions,
    to_records,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/energy", tags=["gpu-energy"])


def _require_workloads():
    df_workloads = _data.df_workloads
    if df_workloads is None or df_workloads.empty:
        raise HTTPException(status_code=404, detail={"error": "Workload dataset not loaded"})
    return df_workloads


# ---------------------------------------------------------------------------
# Workloads (paginated, filterable, sortable)
# ---------------------------------------------------------------------------
@router.get("/workloads")
def get_energy_workloads(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    partition: Optional[str] = None,
    job_type: Optional[str] = None,
    is_anomaly: Optional[int] = Query(None, ge=0, le=1),
    sort_by: Optional[str] = Query(
        None, pattern="^(actual_energy_joules|predicted_energy_joules|actual_emissions_kg)$"
    ),
):
    df = _require_workloads().copy()
    if partition:
        df = df[df["partition"] == partition]
    if job_type:
        df = df[df["job_type"] == job_type]
    if is_anomaly is not None and "is_anomaly" in df.columns:
        df = df[df["is_anomaly"] == is_anomaly]
    if sort_by and sort_by in df.columns:
        df = df.sort_values(by=sort_by, ascending=False)

    total = len(df)
    page = df.iloc[skip: skip + limit]
    return {"total": total, "skip": skip, "limit": limit, "items": to_records(page)}


@router.get("/workloads/{job_id}")
def get_workload_detail(job_id: int):
    df_details = _data.df_details
    if df_details is None or df_details.empty:
        raise HTTPException(status_code=404, detail={"error": "Detail dataset not loaded"})
    rows = df_details[df_details["id_job"] == job_id]
    if rows.empty:
        raise HTTPException(status_code=404, detail={"error": f"Job {job_id} not found"})
    return {"id_job": job_id, "devices": to_records(rows)}


# ---------------------------------------------------------------------------
# Model performance & evaluation
# ---------------------------------------------------------------------------
@router.get("/model-performance")
def get_model_performance():
    df = read_csv_required(M1_OUTPUTS / "rf_model_performance.csv")
    return {
        "rows": to_records(df),
        "note": (
            "Random Forest model trained on DCGM GPU telemetry (SAS PROC HPFOREST, 200 trees, "
            "maxdepth 20). Energy units: Joules. R² reflects fit quality on a highly variable "
            "energy distribution spanning 4 orders of magnitude."
        ),
    }


@router.get("/model-evaluation")
def get_model_evaluation(sample: int = Query(2000, ge=100, le=10000)):
    """
    Model evaluation experience: test-set actual-vs-predicted, residuals,
    errors by category, and a comparison against the improved models
    produced by the controlled experiments (if available).

    Serves the IMPROVED production model's test predictions
    (outputs/model_experiments/improved_test_predictions.csv) when present;
    the SAS baseline is reported alongside for comparison.
    """
    improved_path = OUTPUTS_DIR / "model_experiments" / "improved_test_predictions.csv"
    if improved_path.exists():
        df = pd.read_csv(improved_path).rename(
            columns={"actual_j": "target_energy", "predicted_j": "P_target_energy"}
        )
        current_model = "Improved Random Forest (controlled experiment, selected on validation)"
    else:
        try:
            df = read_rf_test_predictions()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail={"error": "Test predictions dataset not available", "file": str(exc)})
        current_model = "SAS PROC HPFOREST (original export)"

    df = df.dropna(subset=["target_energy", "P_target_energy"])
    actual = df["target_energy"].to_numpy(dtype=float)
    predicted = df["P_target_energy"].to_numpy(dtype=float)
    residuals = actual - predicted
    abs_err = np.abs(residuals)

    mae = float(np.mean(abs_err))
    mse = float(np.mean(residuals ** 2))
    rmse = float(np.sqrt(mse))
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0

    # Scatter sample (downsampled deterministically)
    rng = np.random.default_rng(42)
    n = min(sample, len(df))
    idx = rng.choice(len(df), size=n, replace=False)
    idx.sort()
    scatter = [
        {"actual_j": float(actual[i]), "predicted_j": float(predicted[i])}
        for i in idx
    ]

    # Residual histogram (30 bins over the 1st-99th percentile range)
    lo, hi = np.percentile(residuals, [1, 99])
    edges = np.linspace(lo, hi, 31)
    counts, _ = np.histogram(residuals, bins=edges)
    residual_hist = [
        {"bin_start_j": float(edges[i]), "bin_end_j": float(edges[i + 1]), "count": int(counts[i])}
        for i in range(len(counts))
    ]

    # Error by predicted-energy magnitude band (proxy for workload category)
    band_edges = np.log10(np.maximum(predicted, 1.0))
    band_labels = [
        (0, 3, "≤1 kJ"), (3, 4, "1–10 kJ"), (4, 5, "10–100 kJ"),
        (5, 6, "100 kJ–1 MJ"), (6, 12, ">1 MJ"),
    ]
    error_by_band = []
    for lo_b, hi_b, label in band_labels:
        mask = (band_edges >= lo_b) & (band_edges < hi_b)
        if mask.sum() > 0:
            pred_m = predicted[mask]
            valid = pred_m > 0
            error_by_band.append({
                "band": label,
                "count": int(mask.sum()),
                "mae_j": float(abs_err[mask].mean()),
                "rmse_j": float(np.sqrt((residuals[mask] ** 2).mean())),
                "mean_pct_error": float(
                    np.mean(abs_err[mask][valid] / pred_m[valid] * 100)
                ) if valid.any() else None,
            })

    # Experiment comparison (produced by experiments/run_energy_experiments.py)
    comparison: list[dict] = []
    reg_path = OUTPUTS_DIR / "model_experiments" / "energy_model_registry.csv"
    if reg_path.exists():
        comparison = to_records(pd.read_csv(reg_path))

    return {
        "metrics": {
            "observations": int(len(df)),
            "mae_j": mae,
            "mse_j": mse,
            "rmse_j": rmse,
            "r2": r2,
            "median_abs_error_j": float(np.median(abs_err)),
            "p90_abs_error_j": float(np.percentile(abs_err, 90)),
        },
        "current_model": current_model,
        "scatter": scatter,
        "scatter_total": int(len(df)),
        "residual_histogram": residual_hist,
        "error_by_energy_band": error_by_band,
        "experiment_comparison": comparison,
        "note": (
            "Evaluation on the untouched TEST split (14,633 workloads). Scatter points are a "
            "deterministic sample. The experiment comparison lists baseline vs improved models "
            "tuned only on the VALIDATION split."
        ),
    }


# ---------------------------------------------------------------------------
# Distributions & aggregations
# ---------------------------------------------------------------------------
@router.get("/distribution")
def get_energy_distribution():
    df = _require_workloads()
    vals = df["predicted_energy_joules"].dropna()
    vals = vals[vals > 0]

    log_vals = np.log10(vals)
    n_bins = 10
    edges = np.linspace(log_vals.min(), log_vals.max(), n_bins + 1)

    bins = []
    for i in range(n_bins):
        lo, hi = 10 ** edges[i], 10 ** edges[i + 1]
        count = int(((vals >= lo) & (vals < hi)).sum())
        bins.append({
            "range_label": (
                f"{lo/1000:.1f}k–{hi/1000:.1f}k J" if hi < 1e6
                else f"{lo/1e6:.2f}M–{hi/1e6:.2f}M J"
            ),
            "min_j": round(lo, 1),
            "max_j": round(hi, 1),
            "count": count,
        })

    return {
        "bins": bins,
        "total": len(vals),
        "note": "Log₁₀-scale bins of predicted energy in Joules (Random Forest model)",
    }


@router.get("/by-partition")
def get_energy_by_partition():
    df = _require_workloads()
    grp = df.groupby("partition").agg(
        count=("id_job", "count"),
        avg_predicted_kwh=("predicted_energy_kwh", "mean"),
        total_predicted_kwh=("predicted_energy_kwh", "sum"),
        avg_actual_kwh=("actual_energy_kwh", "mean"),
        total_actual_kwh=("actual_energy_kwh", "sum"),
    ).reset_index()
    return to_records(grp)


@router.get("/by-jobtype")
def get_energy_by_jobtype():
    df = _require_workloads()
    grp = df.groupby("job_type").agg(
        count=("id_job", "count"),
        avg_predicted_kwh=("predicted_energy_kwh", "mean"),
        total_predicted_kwh=("predicted_energy_kwh", "sum"),
        avg_actual_kwh=("actual_energy_kwh", "mean"),
        total_actual_kwh=("actual_energy_kwh", "sum"),
    ).reset_index()
    return to_records(grp)
