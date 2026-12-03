"""Overview & Model Performance Analytics endpoints."""
from __future__ import annotations

import json
import logging

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException

import backend.data as _data
from backend.data import (
    M1_OUTPUTS,
    M2_OUTPUTS,
    OUTPUTS_DIR,
    read_carbon_intensity_reference,
    read_csv_required,
    to_records,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/overview", tags=["overview"])


def _build_split_payload_energy(
    actual: np.ndarray,
    predicted: np.ndarray,
    ids: np.ndarray | None = None,
    n_scatter: int = 500,
    n_trend: int = 120,
    n_bins: int = 25,
) -> dict:
    """Compute scatter, residual histogram, ordered workload sample, and metrics for one split."""
    residuals = actual - predicted
    abs_err = np.abs(residuals)
    mse = float(np.mean(residuals ** 2))
    rmse = float(np.sqrt(mse))
    mae = float(np.mean(abs_err))
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0

    # Scatter sample (deterministic)
    rng = np.random.default_rng(42)
    n_sc = min(n_scatter, len(actual))
    idx_sc = np.sort(rng.choice(len(actual), size=n_sc, replace=False)) if len(actual) > n_sc else np.arange(len(actual))
    scatter = [
        {"actual_j": float(actual[i]), "predicted_j": float(predicted[i])}
        for i in idx_sc
    ]

    # Ordered sample for Trend chart (sorted by sample order / id_job)
    step = max(1, len(actual) // n_trend)
    trend_idx = np.arange(0, len(actual), step)[:n_trend]
    ordered_trend = [
        {
            "order": int(pos + 1),
            "id_job": int(ids[i]) if ids is not None else int(i + 1),
            "actual_j": round(float(actual[i]), 1),
            "predicted_j": round(float(predicted[i]), 1),
            "residual_j": round(float(residuals[i]), 1),
        }
        for pos, i in enumerate(trend_idx)
    ]

    # Residual histogram (2nd-98th percentile, centered bins)
    lo, hi = np.percentile(residuals, [2, 98])
    if hi <= lo:
        lo, hi = float(residuals.min()), float(residuals.max()) + 1.0
    counts, edges = np.histogram(residuals, bins=n_bins, range=(lo, hi))
    residual_hist = [
        {
            "bin_start_j": float(edges[i]),
            "bin_end_j": float(edges[i + 1]),
            "bin_mid_j": float((edges[i] + edges[i + 1]) / 2.0),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]

    return {
        "metrics": {
            "observations": int(len(actual)),
            "mae_j": round(mae, 2),
            "mse_j": round(mse, 2),
            "rmse_j": round(rmse, 2),
            "r2": round(r2, 6),
        },
        "scatter": scatter,
        "ordered_trend": ordered_trend,
        "residual_histogram": residual_hist,
    }


def _build_split_payload_carbon(df_split: pd.DataFrame) -> dict:
    """Compute scatter, residual histogram, ordered chronological trend, and metrics for one split."""
    if df_split.empty:
        return {"metrics": None, "scatter": [], "ordered_trend": [], "residual_histogram": []}
    actual = df_split["actual"].to_numpy(dtype=float)
    predicted = df_split["predicted"].to_numpy(dtype=float)
    residuals = actual - predicted
    mse = float(np.mean(residuals ** 2))
    rmse = float(np.sqrt(mse))
    mae = float(np.mean(np.abs(residuals)))
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    r2 = float(1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0
    mape = float(np.mean(np.abs(residuals / actual)) * 100.0)

    scatter = [
        {"date": str(r["date"]), "actual": round(float(r["actual"]), 2), "predicted": round(float(r["predicted"]), 2)}
        for _, r in df_split.iterrows()
    ]
    ordered_trend = [
        {
            "date": str(r["date"])[:7],
            "actual": round(float(r["actual"]), 2),
            "predicted": round(float(r["predicted"]), 2),
            "lower": round(float(r["lower"]), 2) if pd.notna(r.get("lower")) else None,
            "upper": round(float(r["upper"]), 2) if pd.notna(r.get("upper")) else None,
            "residual": round(float(r["actual"]) - float(r["predicted"]), 2),
        }
        for _, r in df_split.iterrows()
    ]

    n_bins = min(10, max(4, len(residuals) // 2))
    lo, hi = float(residuals.min()), float(residuals.max())
    if hi <= lo:
        hi = lo + 1.0
    counts, edges = np.histogram(residuals, bins=n_bins, range=(lo, hi))
    residual_hist = [
        {
            "bin_start": round(float(edges[i]), 2),
            "bin_end": round(float(edges[i + 1]), 2),
            "bin_mid": round(float((edges[i] + edges[i + 1]) / 2.0), 2),
            "count": int(counts[i]),
        }
        for i in range(len(counts))
    ]

    return {
        "metrics": {
            "observations": int(len(actual)),
            "mae": round(mae, 4),
            "mse": round(mse, 4),
            "rmse": round(rmse, 4),
            "r2": round(r2, 4),
            "mape": round(mape, 2),
        },
        "scatter": scatter,
        "ordered_trend": ordered_trend,
        "residual_histogram": residual_hist,
    }


@router.get("")
def get_overview():
    """Executive overview from actual SAS integration outputs."""
    try:
        exec_df = read_csv_required(OUTPUTS_DIR / "carboniq_executive_summary.csv")
        perf_df = read_csv_required(M1_OUTPUTS / "rf_model_performance.csv")
        opt_df = read_csv_required(M2_OUTPUTS / "carbon_optimization_summary.csv")
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "Required dataset not available", "file": str(exc)},
        )

    row = exec_df.iloc[0]
    carbon_intensity = read_carbon_intensity_reference()
    df_workloads = _data.df_workloads

    perf_val = perf_df[perf_df["Data_Split"] == "VALIDATION"].iloc[0] if "VALIDATION" in perf_df["Data_Split"].values else None
    perf_test = perf_df[perf_df["Data_Split"] == "TEST"].iloc[0] if "TEST" in perf_df["Data_Split"].values else None

    model_perf = {
        "val_mae": float(perf_val["MAE"]) if perf_val is not None else None,
        "val_rmse": float(perf_val["RMSE"]) if perf_val is not None else None,
        "val_r2": float(perf_val["R_Squared"]) if perf_val is not None else None,
        "test_mae": float(perf_test["MAE"]) if perf_test is not None else None,
        "test_rmse": float(perf_test["RMSE"]) if perf_test is not None else None,
        "test_r2": float(perf_test["R_Squared"]) if perf_test is not None else None,
    }

    opt_row = opt_df.iloc[0]
    total_wl = int(row["total_unique_workloads"])
    anom_devices = int(row["total_anomaly_detected_instances"])

    anom_workloads = 0
    if df_workloads is not None and not df_workloads.empty and "is_anomaly" in df_workloads.columns:
        anom_workloads = int((df_workloads["is_anomaly"] == 1).sum())
    anom_pct = round(anom_workloads / total_wl * 100, 2) if total_wl > 0 else 0.0

    base_em = float(opt_row.get("emissions_kg", 0))
    saved_em = float(opt_row.get("emissions_saved_kg", 0))
    pct_red = round(saved_em / base_em * 100, 2) if base_em > 0 else 0.0

    return {
        "workloads": total_wl,
        "device_instances": int(row["total_gpu_device_instances"]),
        "actual_energy_kwh": float(row["total_actual_energy_kwh"]),
        "predicted_energy_kwh": float(row.get("total_predicted_energy_kwh", 0)),
        "actual_emissions_kg": float(row["total_actual_emissions_kg"]),
        "optimized_emissions_kg": float(row.get("total_optimized_emissions_kg", 0)),
        "emissions_saved_kg": float(row.get("total_emissions_saved_kg", 0)),
        "anomaly_count": anom_workloads,
        "anomaly_device_instances": anom_devices,
        "anomaly_pct": anom_pct,
        "carbon_intensity": carbon_intensity,
        "model_perf": model_perf,
        "optimization": {
            "energy_saved_kwh": float(opt_row.get("energy_saved_kwh", 0)),
            "emissions_saved_kg": saved_em,
            "pct_reduced": pct_red,
            "label": (
                "ILLUSTRATIVE SCENARIO — 10 % algorithmic efficiency improvement applied "
                "to recorded energy measurements. Not a measured saving."
            ),
        },
    }


def build_executive_summary() -> dict:
    """Aggregate all module CSV outputs into the unified /api/summary response."""
    try:
        exec_df = read_csv_required(OUTPUTS_DIR / "carboniq_executive_summary.csv")
        perf_df = read_csv_required(M1_OUTPUTS / "rf_model_performance.csv")
        opt_df = read_csv_required(M2_OUTPUTS / "carbon_optimization_summary.csv")
        em_df = read_csv_required(M2_OUTPUTS / "gpu_emissions_summary.csv")
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "Required summary dataset not available", "file": str(exc)},
        )

    exec_row = exec_df.iloc[0]
    opt_row = opt_df.iloc[0]
    em_row = em_df.iloc[0]
    carbon_intensity = read_carbon_intensity_reference()
    df_workloads = _data.df_workloads

    test_row = perf_df[perf_df["Data_Split"] == "TEST"].iloc[0] if "TEST" in perf_df["Data_Split"].values else None
    val_row = perf_df[perf_df["Data_Split"] == "VALIDATION"].iloc[0] if "VALIDATION" in perf_df["Data_Split"].values else None

    part_summary = []
    if df_workloads is not None and not df_workloads.empty:
        grp = df_workloads.groupby("partition").agg(
            count=("id_job", "count"),
            total_actual_kwh=("actual_energy_kwh", "sum"),
        ).reset_index()
        part_summary = to_records(grp)

    anom_summary: dict = {"total": 0, "pct": 0.0, "by_type": []}
    if df_workloads is not None and not df_workloads.empty and "is_anomaly" in df_workloads.columns:
        anom_df = df_workloads[df_workloads["is_anomaly"] == 1]
        by_type = (
            anom_df.groupby(["anomaly_type", "anomaly_severity"])
            .size()
            .reset_index(name="count")
            .sort_values("count", ascending=False)
        )
        anom_summary = {
            "total": int(len(anom_df)),
            "pct": round(len(anom_df) / len(df_workloads) * 100, 2) if len(df_workloads) else 0.0,
            "by_type": to_records(by_type),
        }

    carbon_models = []
    mc_train = M2_OUTPUTS / "model_training_comparison.csv"
    if mc_train.exists():
        carbon_models = to_records(pd.read_csv(mc_train))

    nat_trend: dict = {}
    nat_path = _data.DATA_DIR / "national_carbon_features.csv"
    if nat_path.exists():
        df_nat = pd.read_csv(nat_path)
        df_nat = df_nat[df_nat["variable"] == "CO2 intensity"].sort_values("date")
        if not df_nat.empty:
            nat_trend = {
                "first_date": str(df_nat.iloc[0]["date"]),
                "first_value": float(df_nat.iloc[0]["value"]),
                "last_date": str(df_nat.iloc[-1]["date"]),
                "last_value": float(df_nat.iloc[-1]["value"]),
                "total_months": int(len(df_nat)),
                "unit": "gCO2/kWh",
            }

    base_em = float(opt_row.get("emissions_kg", 0))
    saved_em = float(opt_row.get("emissions_saved_kg", 0))
    pct_saved = round(saved_em / base_em * 100, 2) if base_em > 0 else 0.0

    return {
        "generated_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "workloads": {
            "unique_jobs": int(exec_row["total_unique_workloads"]),
            "device_instances": int(exec_row["total_gpu_device_instances"]),
        },
        "energy": {
            "actual_kwh": float(exec_row["total_actual_energy_kwh"]),
            "predicted_kwh": float(exec_row.get("total_predicted_energy_kwh", 0)),
            "avg_predicted_j": float(exec_row.get("avg_predicted_energy_joules", 0)),
            "rf_test_mae_j": float(test_row["MAE"]) if test_row is not None else None,
            "rf_test_rmse_j": float(test_row["RMSE"]) if test_row is not None else None,
            "rf_test_r2": float(test_row["R_Squared"]) if test_row is not None else None,
            "rf_val_r2": float(val_row["R_Squared"]) if val_row is not None else None,
            "rf_test_obs": int(test_row["Observations"]) if test_row is not None else None,
            "by_partition": part_summary,
        },
        "emissions": {
            "total_actual_kg": float(em_row.get("Total_Emissions_kg", 0)),
            "total_actual_tonnes": float(em_row.get("Total_Emissions_Tonnes", 0)),
            "avg_per_job_kg": float(em_row.get("Average_Emissions_kg", 0)),
            "carbon_intensity_g_kwh": carbon_intensity,
            "source": "India national grid average. Ember/IEA data via Member 3 Module 2.",
        },
        "optimization": {
            "baseline_energy_kwh": float(opt_row.get("energy_kwh", 0)),
            "scenario_energy_kwh": float(opt_row.get("optimized_energy_kwh", 0)),
            "energy_saved_kwh": float(opt_row.get("energy_saved_kwh", 0)),
            "baseline_emissions_kg": base_em,
            "scenario_emissions_kg": float(opt_row.get("optimized_emissions_kg", 0)),
            "emissions_saved_kg": saved_em,
            "pct_saved": pct_saved,
            "label": "ILLUSTRATIVE — 10% algorithmic efficiency improvement on recorded energy. Not a measured saving.",
        },
        "anomalies": anom_summary,
        "carbon_models": carbon_models,
        "national_trend": nat_trend,
    }


@router.get("/model-performance")
def get_overview_model_performance():
    """
    Comprehensive Model Performance & Accuracy Analytics endpoint.
    Serves real evaluation metrics across Training, Validation, and Test splits,
    candidate model comparison, scatter samples, residual distributions,
    ordered samples, and genuine feature importances for both GPU Energy
    Prediction and Carbon Intensity Forecasting.
    """
    exp_dir = OUTPUTS_DIR / "model_experiments"

    # ---- 1. GPU Energy Prediction ----
    energy_reg_path = exp_dir / "energy_model_registry.csv"
    improved_preds = exp_dir / "improved_test_predictions.csv"
    split_preds_path = exp_dir / "energy_split_predictions.csv"
    energy_fi_path = exp_dir / "energy_feature_importance.csv"
    energy_report = exp_dir / "energy_experiment_report.json"

    energy_comparison: list[dict] = []
    energy_scatter: list[dict] = []
    energy_residual: list[dict] = []
    energy_band: list[dict] = []
    energy_current: dict = {}
    energy_report_data: dict = {}
    energy_splits: dict[str, dict] = {}
    energy_fi: list[dict] = []
    energy_fi_method = ""

    if energy_report.exists():
        energy_report_data = json.loads(energy_report.read_text(encoding="utf-8"))
        sel = energy_report_data.get("selected_model", {})
        tm = energy_report_data.get("test_metrics", {})
        energy_current = {
            "model": sel.get("model", "RF rich v3"),
            "version": energy_report_data.get("model_version", "v3.0"),
            "config": sel.get("config"),
            "test_mae_j": tm.get("mae_j"),
            "test_mse_j": tm.get("mse_j"),
            "test_rmse_j": tm.get("rmse_j"),
            "test_r2": tm.get("r2"),
            "test_observations": tm.get("observations"),
            "evaluation_timestamp": energy_report_data.get("generated_at"),
            "features": "log1p(cpus/mem/timelimit/priority) + ratios (cpus/gpu, mem/cpu, mem/gpu) + interactions + nominal one-hot",
            "model_file": sel.get("model_file"),
        }

    if energy_reg_path.exists():
        reg_df = pd.read_csv(energy_reg_path)
        sas_base = energy_report_data.get("baseline_sas_exported", {})
        sas_baseline = {
            "model": "SAS HPFOREST (exported baseline)",
            "model_version": "sas-baseline",
            "round": 0,
            "train_observations": None,
            "train_mae_j": None,
            "train_mse_j": None,
            "train_rmse_j": None,
            "train_r2": None,
            "val_observations": 14744,
            "val_mae_j": sas_base.get("val_mae_j", 84720.99),
            "val_mse_j": sas_base.get("val_mse_j", 18405070910.78),
            "val_rmse_j": sas_base.get("val_rmse_j", 135665.29),
            "val_r2": sas_base.get("val_r2", 0.368296),
            "test_observations": 14633,
            "test_mae_j": sas_base.get("test_mae_j", 84599.87),
            "test_mse_j": sas_base.get("test_mse_j", 18390668788.84),
            "test_rmse_j": sas_base.get("test_rmse_j", 135612.20),
            "test_r2": sas_base.get("test_r2", 0.353348),
            "selected": "BASELINE",
        }
        energy_comparison = [sas_baseline] + to_records(reg_df)

    if improved_preds.exists():
        df_preds = pd.read_csv(improved_preds).dropna()
        actual = df_preds["actual_j"].to_numpy(dtype=float)
        predicted = df_preds["predicted_j"].to_numpy(dtype=float)
        residuals = actual - predicted
        abs_err = np.abs(residuals)

        test_built = _build_split_payload_energy(actual, predicted)
        energy_scatter = test_built["scatter"]
        energy_residual = test_built["residual_histogram"]

        log10_pred = np.log10(np.maximum(predicted, 1.0))
        for lo_b, hi_b, label in [(0, 3, "≤1 kJ"), (3, 4, "1–10 kJ"), (4, 5, "10–100 kJ"), (5, 6, "100 kJ–1 MJ"), (6, 12, ">1 MJ")]:
            mask = (log10_pred >= lo_b) & (log10_pred < hi_b)
            if mask.sum() > 0:
                energy_band.append({
                    "band": label,
                    "count": int(mask.sum()),
                    "mae_j": round(float(abs_err[mask].mean()), 1),
                    "rmse_j": round(float(np.sqrt((residuals[mask] ** 2).mean())), 1),
                })

    if split_preds_path.exists():
        sdf = pd.read_csv(split_preds_path)
        metric_map = {
            "TRAIN": energy_report_data.get("train_metrics"),
            "VALIDATION": energy_report_data.get("val_metrics"),
            "TEST": energy_report_data.get("test_metrics"),
        }
        for sp_name in ("TRAIN", "VALIDATION", "TEST"):
            sub = sdf[sdf["split"] == sp_name].sort_values("sample_order")
            if not sub.empty:
                built = _build_split_payload_energy(
                    sub["actual_j"].to_numpy(dtype=float),
                    sub["predicted_j"].to_numpy(dtype=float),
                    sub["id_job"].to_numpy(dtype=int),
                )
                # Use full split metrics from experiment report (while plots use deterministic sample)
                if metric_map.get(sp_name):
                    built["metrics"] = metric_map[sp_name]
                energy_splits[sp_name] = built

    if energy_fi_path.exists():
        fidf = pd.read_csv(energy_fi_path)
        if not fidf.empty:
            energy_fi_method = str(fidf["importance_method"].iloc[0])
            energy_fi = to_records(fidf)

    # ---- 2. Carbon Intensity Forecasting ----
    carbon_reg_path = exp_dir / "carbon_model_registry.csv"
    carbon_forecast_path = exp_dir / "carbon_forecast.csv"
    carbon_fi_path = exp_dir / "carbon_feature_importance.csv"
    carbon_rpt_path = exp_dir / "carbon_experiment_report.json"

    carbon_comparison: list[dict] = []
    carbon_forecast_rows: list[dict] = []
    carbon_current: dict = {}
    carbon_report_data: dict = {}
    carbon_splits: dict[str, dict] = {}
    carbon_fi: list[dict] = []
    carbon_fi_method = ""

    if carbon_rpt_path.exists():
        carbon_report_data = json.loads(carbon_rpt_path.read_text(encoding="utf-8"))
        tm = carbon_report_data.get("test_metrics", {})
        carbon_current = {
            "model": carbon_report_data.get("selected_model", "Ridge compact seasonal (α=5.0)"),
            "version": carbon_report_data.get("model_version", "v4.0"),
            "config": carbon_report_data.get("config"),
            "test_rmse": tm.get("rmse"),
            "test_mae": tm.get("mae"),
            "test_mse": tm.get("mse"),
            "test_r2": tm.get("r2"),
            "test_mape": tm.get("mape"),
            "test_observations": tm.get("observations"),
            "evaluation_timestamp": carbon_report_data.get("generated_at"),
            "interval_q10": carbon_report_data.get("forecast_interval_q10"),
            "interval_q90": carbon_report_data.get("forecast_interval_q90"),
            "interval_coverage_pct": carbon_report_data.get("interval_coverage_pct"),
            "model_file": carbon_report_data.get("model_file"),
        }

    if carbon_reg_path.exists():
        creg = pd.read_csv(carbon_reg_path)
        sas_carbon_baselines = [
            {
                "model": "SAS Gradient Boosting (training RMSE only)",
                "model_version": "sas-train-only",
                "train_rmse": 3.9811,
                "train_mae": 2.8395,
                "val_rmse": None,
                "test_rmse": None,
                "test_r2": None,
                "selected": "SAS-TRAIN-ONLY",
                "note": "Training-set metrics only — not test accuracy",
            },
            {
                "model": "SAS Random Forest (training RMSE only)",
                "model_version": "sas-train-only",
                "train_rmse": 14.5418,
                "train_mae": 10.8719,
                "val_rmse": None,
                "test_rmse": None,
                "test_r2": None,
                "selected": "SAS-TRAIN-ONLY",
                "note": "Training-set metrics only — not test accuracy",
            },
        ]
        carbon_comparison = sas_carbon_baselines + to_records(creg)

    if carbon_forecast_path.exists():
        cf = pd.read_csv(carbon_forecast_path)
        carbon_forecast_rows = to_records(
            cf[["date", "actual", "predicted", "lower", "upper", "kind"]].dropna(subset=["date"])
        )
        if "split" in cf.columns:
            for sp_name in ("TRAIN", "VALIDATION", "TEST"):
                carbon_splits[sp_name] = _build_split_payload_carbon(cf[cf["split"] == sp_name])

    if carbon_fi_path.exists():
        cfidf = pd.read_csv(carbon_fi_path)
        if not cfidf.empty:
            carbon_fi_method = str(cfidf["importance_method"].iloc[0])
            carbon_fi = to_records(cfidf)

    # ---- 3. Rule-Based Anomaly Detection (no fabricated classification metrics) ----
    anomaly_summary: dict = {}
    df_wl = _data.df_workloads
    if df_wl is not None and not df_wl.empty and "is_anomaly" in df_wl.columns:
        anom = df_wl[df_wl["is_anomaly"] == 1]
        by_type = (
            anom.groupby(["anomaly_type", "anomaly_severity"])
            .size()
            .reset_index(name="count")
            .sort_values("count", ascending=False)
        )
        by_sev = anom.groupby("anomaly_severity").size().reset_index(name="count")
        anomaly_summary = {
            "total_anomalous_workloads": int(len(anom)),
            "total_workloads": int(len(df_wl)),
            "anomaly_pct_workloads": round(len(anom) / len(df_wl) * 100, 2),
            "by_type": to_records(by_type),
            "by_severity": to_records(by_sev),
            "ground_truth_note": (
                "No labelled ground truth is available. This engine is rule-based, not a "
                "trained classifier. Precision, recall, F1 and confusion matrix cannot be "
                "computed without future expert annotation."
            ),
        }

    return {
        "energy": {
            "current_model": energy_current,
            "train_metrics": energy_report_data.get("train_metrics"),
            "val_metrics": energy_report_data.get("val_metrics"),
            "test_metrics": energy_report_data.get("test_metrics"),
            "baseline_sas_exported": energy_report_data.get("baseline_sas_exported"),
            "improvement_over_sas_baseline": energy_report_data.get("improvement_over_sas_baseline"),
            "improvement_over_round2": energy_report_data.get("improvement_over_round2"),
            "mape_note": energy_report_data.get("mape_note"),
            "comparison": energy_comparison,
            "scatter": energy_scatter,
            "residual_histogram": energy_residual,
            "error_by_band": energy_band,
            "splits": energy_splits,
            "feature_importance": energy_fi,
            "feature_importance_method": energy_fi_method,
            "x_axis_trend_note": "Workload sample order (sorted by id_job; submit timestamps are anonymized 1970 epoch values and do not represent chronological calendar time).",
            "note": (
                "All test metrics evaluated once on the untouched 14,633-workload TEST split "
                "(zero id_job overlap across splits). Candidate selection used VALIDATION only."
            ),
        },
        "carbon": {
            "current_model": carbon_current,
            "train_metrics": carbon_report_data.get("train_metrics"),
            "val_metrics": carbon_report_data.get("val_metrics"),
            "test_metrics": carbon_report_data.get("test_metrics"),
            "v3_baseline_test": carbon_report_data.get("v3_baseline_test"),
            "improvement_over_v3": carbon_report_data.get("improvement_over_v3"),
            "comparison": carbon_comparison,
            "forecast": carbon_forecast_rows,
            "splits": carbon_splits,
            "feature_importance": carbon_fi,
            "feature_importance_method": carbon_fi_method,
            "x_axis_trend_note": "Chronological monthly time series (YYYY-MM, 2020-01 to 2025-11).",
            "note": (
                "MAPE is mathematically valid here because CO₂ intensity (~530–670 gCO₂/kWh) is "
                "strictly positive and far from zero. SAS rows are training-set metrics only."
            ),
        },
        "anomaly": anomaly_summary,
    }
