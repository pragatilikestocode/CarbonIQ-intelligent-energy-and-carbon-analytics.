"""Carbon Intelligence endpoints: trends, emissions, optimization, model comparison."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException

from backend.data import (
    DATA_DIR,
    M2_OUTPUTS,
    OUTPUTS_DIR,
    read_carbon_intensity_reference,
    read_csv_required,
    to_records,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/carbon", tags=["carbon"])


@router.get("/national-trend")
def get_national_trend():
    path = DATA_DIR / "national_carbon_features.csv"
    try:
        df = read_csv_required(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={"error": "National carbon dataset not available", "file": str(exc)})

    co2 = df[df["variable"] == "CO2 intensity"].sort_values("date").reset_index(drop=True)
    if co2.empty:
        raise HTTPException(status_code=404, detail={"error": "No CO2 intensity rows in national carbon dataset"})

    rows = []
    for i, r in co2.iterrows():
        rows.append({
            "date": str(r["date"]),
            "value": float(r["value"]),
            "yoy_pct_change": None,
            "rolling_mean_3": round(float(co2["value"].iloc[max(0, i-2):i+1].mean()), 3),
            "rolling_mean_12": round(float(co2["value"].iloc[max(0, i-11):i+1].mean()), 3) if i >= 11 else None,
            "year": int(str(r["date"])[:4]),
            "month": int(str(r["date"])[5:7]),
        })

    return {
        "rows": rows,
        "unit": "gCO2/kWh",
        "source": "India national grid monthly CO₂ intensity (Member 3, Module 2 dataset)",
    }


@router.get("/state-comparison")
def get_state_comparison():
    path = DATA_DIR / "state_carbon_features.csv"
    try:
        df = read_csv_required(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={"error": "State carbon dataset not available", "file": str(exc)})

    latest_date = df["date"].max()
    latest = df[df["date"] == latest_date].nlargest(20, "value")
    national = float(df["national_intensity"].iloc[0]) if "national_intensity" in df.columns else None

    states = []
    for _, r in latest.iterrows():
        states.append({
            "state": str(r["state"]),
            "state_code": str(r.get("state_code", "")),
            "value": float(r["value"]),
            "national_intensity": national,
            "state_national_difference": float(r["value"]) - national if national is not None else None,
        })

    return {"date": str(latest_date), "states": states, "unit": "gCO2/kWh"}


@router.get("/emissions-summary")
def get_carbon_emissions_summary():
    try:
        df = read_csv_required(M2_OUTPUTS / "gpu_emissions_summary.csv")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={"error": "Emissions summary not available", "file": str(exc)})

    row = df.iloc[0]
    carbon_intensity = read_carbon_intensity_reference()
    return {
        "total_jobs_measured": int(row.get("Jobs", row.get("_FREQ_", 0))),
        "total_energy_kwh": float(row.get("Total_Energy_kWh", 0)),
        "total_emissions_kg": float(row.get("Total_Emissions_kg", 0)),
        "avg_energy_kwh": float(row.get("Average_Energy_kWh", 0)),
        "avg_emissions_kg": float(row.get("Average_Emissions_kg", 0)),
        "carbon_intensity_g_kwh": carbon_intensity,
        "note": (
            "Recorded DCGM energy measurements converted with Energy (kWh) = Energy (J) / 3,600,000. "
            "Scope 2 emissions use the India national grid average carbon intensity "
            f"({carbon_intensity:.2f} gCO₂/kWh) — a national-average estimate, not time-matched. "
            "Source: gpu_emissions_summary.csv"
        ),
    }


@router.get("/optimization")
def get_carbon_optimization():
    try:
        df = read_csv_required(M2_OUTPUTS / "carbon_optimization_summary.csv")
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={"error": "Optimization summary not available", "file": str(exc)})

    row = df.iloc[0]
    base_em  = float(row.get("emissions_kg", 0))
    opt_em   = float(row.get("optimized_emissions_kg", 0))
    saved    = float(row.get("emissions_saved_kg", 0))
    pct      = round(saved / base_em * 100, 2) if base_em > 0 else 0

    return {
        "energy_kwh": float(row.get("energy_kwh", 0)),
        "emissions_kg": base_em,
        "optimized_energy_kwh": float(row.get("optimized_energy_kwh", 0)),
        "optimized_emissions_kg": opt_em,
        "energy_saved_kwh": float(row.get("energy_saved_kwh", 0)),
        "emissions_saved_kg": saved,
        "pct_saved": pct,
        "label": (
            "ILLUSTRATIVE SCENARIO — 10 % algorithmic efficiency improvement applied "
            "to recorded energy measurements. Not a measured saving."
        ),
    }


@router.get("/model-comparison")
def get_carbon_model_comparison():
    train_path = M2_OUTPUTS / "model_training_comparison.csv"
    val_path   = M2_OUTPUTS / "model_validation_summary.csv"
    try:
        training = read_csv_required(train_path)
        validation = read_csv_required(val_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={"error": "Carbon model metrics not available", "file": str(exc)})

    # Experiment results (held-out test metrics) produced by the ML experiments
    experiment_path = OUTPUTS_DIR / "model_experiments" / "carbon_model_registry.csv"
    experiments = to_records(pd.read_csv(experiment_path)) if experiment_path.exists() else []

    return {
        "training": to_records(training),
        "validation": to_records(validation),
        "experiments": experiments,
        "note": (
            "Carbon intensity forecasting models. 'training'/'validation' contain the original "
            "SAS-exported metrics (training-set). 'experiments' contains the controlled "
            "experiments with chronological splits and held-out TEST metrics where available."
        ),
    }


@router.get("/forecast")
def get_carbon_forecast():
    """
    Historical vs forecast carbon intensity from the experiment best model,
    if the experiment artifacts exist. Otherwise a 404 with a clear message.
    """
    path = OUTPUTS_DIR / "model_experiments" / "carbon_forecast.csv"
    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail={"error": "Forecast artifact not available", "hint": "Run experiments/run_carbon_experiments.py first"},
        )
    df = pd.read_csv(path)
    return {
        "history": to_records(df[df["kind"] == "history"]),
        "forecast": to_records(df[df["kind"] == "forecast"]),
        "unit": "gCO2/kWh",
        "note": "Held-out test period predictions with the improved model; intervals where genuinely calculated.",
    }
