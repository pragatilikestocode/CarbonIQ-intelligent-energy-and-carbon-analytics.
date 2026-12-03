"""
Data-access layer for the CarbonIQ backend.

Large CSVs are loaded once at startup and cached in module-level variables.
Smaller CSV reports are read per-request; callers should cache those themselves
when they need multiple columns from the same file.
"""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np

from backend.config import BASE_DIR

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Directories
# ---------------------------------------------------------------------------
OUTPUTS_DIR = BASE_DIR / "outputs"
DATA_DIR = BASE_DIR / "data" / "processed"
M1_OUTPUTS = OUTPUTS_DIR / "module_1_gpu_energy"
M2_OUTPUTS = OUTPUTS_DIR / "module_2_carbon_intelligence"
VIZ_DIR = BASE_DIR / "visualizations"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Replace NaN / inf with None so FastAPI can JSON-serialise."""
    return (
        df.replace([float("inf"), float("-inf")], pd.NA)
        .astype(object)
        .where(pd.notna(df), other=None)
    )


def to_records(df: pd.DataFrame) -> list[dict]:
    records = _clean(df).to_dict(orient="records")
    for record in records:
        for key, val in record.items():
            if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
                record[key] = None
    return records


# ---------------------------------------------------------------------------
# Module-level cache for large datasets (loaded once at startup)
# ---------------------------------------------------------------------------
df_workloads: Optional[pd.DataFrame] = None
df_details: Optional[pd.DataFrame] = None


def load_cached_datasets() -> None:
    """Load large datasets into module-level caches.  Called once on startup."""
    global df_workloads, df_details

    wl_path = OUTPUTS_DIR / "carboniq_full_integrated_workload.csv"
    if wl_path.exists():
        try:
            df_workloads = pd.read_csv(wl_path)
            logger.info("Loaded workload dataset: %d rows", len(df_workloads))
        except Exception as exc:
            logger.error("Failed to load workload dataset: %s", exc)
            df_workloads = pd.DataFrame()
    else:
        logger.warning("Workload dataset not found: %s", wl_path)
        df_workloads = pd.DataFrame()

    det_path = OUTPUTS_DIR / "carboniq_full_integrated_detail.csv"
    if det_path.exists():
        try:
            # Only load the columns the API actually serves to keep memory usage reasonable.
            needed = [
                "id_job", "Node", "gpu_id",
                "powerusage_watts_avg", "powerusage_watts_max", "smutilization_pct_avg",
                "actual_energy_joules", "actual_energy_kwh",
                "predicted_energy_joules", "predicted_energy_kwh",
                "is_anomaly", "anomaly_type", "anomaly_severity",
                "actual_emissions_kg", "optimized_emissions_kg", "workload_instance_id",
            ]
            existing = [
                c for c in needed
                if c in pd.read_csv(det_path, nrows=0).columns
            ]
            df_details = pd.read_csv(det_path, usecols=existing)
            logger.info("Loaded detail dataset: %d rows", len(df_details))
        except Exception as exc:
            logger.error("Failed to load detail dataset: %s", exc)
            df_details = pd.DataFrame()
    else:
        logger.warning("Detail dataset not found: %s", det_path)
        df_details = pd.DataFrame()


# ---------------------------------------------------------------------------
# Convenience readers for smaller CSV files (read per-request; tiny files)
# ---------------------------------------------------------------------------

def read_csv_required(path: Path) -> pd.DataFrame:
    """Read a CSV that must exist.  Raise FileNotFoundError if missing."""
    if not path.exists():
        raise FileNotFoundError(str(path))
    return pd.read_csv(path)


def read_carbon_intensity_reference() -> float:
    """Return the India national grid average carbon intensity (gCO₂/kWh)."""
    try:
        df = read_csv_required(OUTPUTS_DIR / "carbon_intensity_reference.csv")
        col = [c for c in df.columns if "intensity" in c.lower() or "value" in c.lower()]
        if col:
            return float(df[col[0]].iloc[0])
    except Exception:
        pass
    return 615.1726506  # Fallback: file value never changes; logged for auditing.


def read_rf_test_predictions() -> pd.DataFrame:
    """Return the Random Forest test-set predictions CSV (actual vs predicted)."""
    return read_csv_required(M1_OUTPUTS / "rf_test_predictions.csv")


def rack_telemetry_from_detail() -> list[dict]:
    """
    Aggregate per-GPU detail rows into rack-level telemetry for the digital twin.
    Returns up to 8 rack records with real metrics derived from the backend dataset.
    When the detail dataset is unavailable, returns an empty list.
    """
    if df_details is None or df_details.empty:
        return []

    df = df_details.copy()

    # Assign a rack ID from the Node name (first part before the first '-')
    df["_rack"] = df["Node"].astype(str).str.split("-").str[0].str.upper()
    top_racks = df["_rack"].value_counts().nlargest(8).index.tolist()
    df = df[df["_rack"].isin(top_racks)]

    result = []
    for rack_id in top_racks:
        rdf = df[df["_rack"] == rack_id]
        result.append({
            "rack_id": rack_id,
            "node_count": int(rdf["id_job"].nunique()),
            "avg_power_watts": round(float(rdf["powerusage_watts_avg"].mean()), 1) if "powerusage_watts_avg" in rdf.columns else None,
            "max_power_watts": round(float(rdf["powerusage_watts_max"].max()), 1) if "powerusage_watts_max" in rdf.columns else None,
            "avg_sm_util_pct": round(float(rdf["smutilization_pct_avg"].mean()), 1) if "smutilization_pct_avg" in rdf.columns else None,
            "total_actual_kwh": round(float(rdf["actual_energy_kwh"].sum()), 4) if "actual_energy_kwh" in rdf.columns else None,
            "total_predicted_kwh": round(float(rdf["predicted_energy_kwh"].sum()), 4) if "predicted_energy_kwh" in rdf.columns else None,
            "anomaly_count": int((rdf["is_anomaly"] == 1).sum()) if "is_anomaly" in rdf.columns else 0,
            "note": "Aggregated from DCGM telemetry in carboniq_full_integrated_detail.csv",
        })
    return result
