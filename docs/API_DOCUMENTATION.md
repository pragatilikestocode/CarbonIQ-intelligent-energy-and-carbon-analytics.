# CarbonIQ — API Documentation

Base URL: `http://localhost:8000` (dev). Interactive docs at
`/api/docs` (Swagger UI) and `/api/redoc`.

All responses are JSON. Errors return `{"error": "…", "file": "…"}`
with status 404 (missing dataset), 422 (invalid params), or 500 (server).

---

## Health & System

### `GET /api/health`
```json
{"status": "HEALTHY", "version": "4.0.0",
 "datasets_loaded": {"workloads": 74849, "device_instances": 96893}}
```

### `GET /api/system/health`
Extended health: backend / data / model checks + last refresh UTC.

### `GET /api/system/ci-cd`
Real GitHub Actions status via GitHub API when `CARBONIQ_GITHUB_REPO` is
configured; otherwise `{"configured": false, "status": "Not configured", …}`.

### `GET /api/system/datasets`
Honest catalog of served datasets with real row counts + PDF report count.

---

## Overview

### `GET /api/overview`
```json
{
  "workloads": 74849, "device_instances": 96893,
  "actual_energy_kwh": 2657.35, "predicted_energy_kwh": 2641.69,
  "actual_emissions_kg": 1634.73, "optimized_emissions_kg": 1471.25,
  "emissions_saved_kg": 163.47,
  "anomaly_count": 21929, "anomaly_device_instances": 28887,
  "anomaly_pct": 29.3, "carbon_intensity": 615.17,
  "model_perf": {"val_mae": 84721, "val_rmse": 135665, "val_r2": 0.3683,
                  "test_mae": 84600, "test_rmse": 135612, "test_r2": 0.3533},
  "optimization": {"energy_saved_kwh": 265.73, "emissions_saved_kg": 163.47,
                    "pct_reduced": 10.0, "label": "ILLUSTRATIVE SCENARIO — …"}
}
```

---

## GPU Energy

### `GET /api/energy/workloads`
Query params: `skip` (≥0), `limit` (1–100), `partition`, `job_type`,
`is_anomaly` (0/1), `sort_by`
(`actual_energy_joules|predicted_energy_joules|actual_emissions_kg`).

```json
{"total": 74849, "skip": 0, "limit": 50, "items": [ … ]}
```

### `GET /api/energy/workloads/{job_id}`
Device-level detail for one job: `{"id_job": …, "devices": [ … ]}`. 404 if unknown.

### `GET /api/energy/model-performance`
SAS-exported RF validation/test metrics (baseline).

### `GET /api/energy/model-evaluation?sample=2000`
Current (improved) model evaluation on the test split:
- `metrics`: MAE, RMSE, R², median/p90 absolute error (Joules)
- `scatter`: deterministic sample of (actual, predicted) pairs
- `residual_histogram`: 30 bins, 1st–99th percentile
- `error_by_energy_band`: MAE/RMSE per predicted-energy band
- `experiment_comparison`: full registry table (baseline + variants)
- `current_model`: description of the served model

### `GET /api/energy/distribution`
Log₁₀-binned predicted-energy histogram (10 bins).

### `GET /api/energy/by-partition` · `GET /api/energy/by-jobtype`
Grouped totals (count, avg/total kWh recorded & predicted).

---

## Anomaly Detection

### `GET /api/anomalies/summary`
```json
{
  "total_anomalies": 21929, "total_workloads": 74849, "anomaly_pct": 29.3,
  "total_anomaly_device_instances": 28887,
  "by_type": [ {"type": "…", "count": …, "severity": "…", "pct": …} ],
  "by_severity": [ … ],
  "rules": [ {"code": "ZERO_ENERGY_ACTIVE_POWER", "description": "…",
              "count": …, "pct_of_anomalies": …} ],
  "ground_truth_note": "No labelled ground truth exists …"
}
```

### `GET /api/anomalies/workloads`
Query params: `skip`, `limit`, `anomaly_type` (substring), `anomaly_severity`
(CRITICAL/HIGH/MEDIUM/LOW). Ordered by severity then energy.

---

## Carbon Intelligence

### `GET /api/carbon/national-trend`
Monthly India CO₂ intensity series (value, rolling 3/12-month means).

### `GET /api/carbon/state-comparison`
Latest-date top-20 state intensities with national reference.

### `GET /api/carbon/emissions-summary`
Recorded totals, averages, carbon intensity; note explains the
national-average (not time-matched) basis.

### `GET /api/carbon/optimization`
Baseline vs hypothetical (−10 %) energy/emissions; clearly labelled
"ILLUSTRATIVE SCENARIO — Not a measured saving."

### `GET /api/carbon/model-comparison`
`training` (SAS export, training-set metrics), `validation`,
`experiments` (controlled experiments with chronological splits and
held-out TEST metrics).

### `GET /api/carbon/forecast`
History (train+validation) and 12-month held-out forecast with
validation-residual 80 % intervals. 404 with a clear hint until
`experiments/run_carbon_experiments.py` has been run.

---

## 3D Digital Twin

### `GET /api/twin/racks`
8 rack-level aggregates from real DCGM device rows: node_count, avg/max
power, SM utilisation, energy, anomaly counts. `temperature_available: false`
(no GPU temperature field exists in the recorded telemetry).

---

## SAS

### `GET /api/sas/tables`
Honest dataset catalog: real row/column counts of loaded DataFrames,
labelled `CSV (exported from SAS)` — no fabricated CAS metadata.

---

## Reports

### `GET /api/reports`
PDF list with title/description derived from filename, size, relative URL.

### `GET /api/reports/file/{filename}`
Serves a PDF. Rejects `/`, `\`, `..` (path traversal protection). 404 if missing.

---

## Response format & validation

- Pagination: `skip`/`limit` bounded (`limit` ≤ 100, `max_page_size` configurable).
- Sorting: whitelist-enforced per endpoint.
- All NaN/inf values converted to `null` before JSON serialization.
- CORS: configured origins only, GET methods only.
