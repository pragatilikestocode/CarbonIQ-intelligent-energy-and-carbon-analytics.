# CarbonIQ — Project Overview

**CarbonIQ** is an AI-powered GPU energy, carbon-emissions and data-center
intelligence platform. It monitors recorded GPU telemetry (DCGM), predicts
workload energy consumption with machine learning, detects energy anomalies
with a five-rule physical/statistical engine, converts recorded energy into
Scope 2 carbon emissions, and evaluates hypothetical optimization scenarios.

## Modules (target architecture)

| # | Module | Owner | Content |
|---|--------|-------|---------|
| 01 | Overview | — | Executive dashboard (GPU infrastructure, carbon, anomalies, optimization, system health) |
| 02 | GPU Energy | Member 2 | Random Forest energy prediction, model evaluation, workload table |
| 03 | Anomaly Detection | — | Five-rule engine statistics, severity/type breakdown, workload drill-down |
| 04 | Carbon Intelligence | Member 3 | India grid CO₂ intensity trends, state comparison, forecasting models, held-out test evaluation |
| 05 | Optimization | Member 3 | Baseline vs hypothetical (−10 %) energy/emissions scenarios |
| 06 | 3D Digital Twin | — | Interactive three.js rack visualization driven by real rack telemetry aggregates |
| 07 | SAS Visual Analytics | — | PDF report library (view, download, navigate) |
| 08 | Executive Summary | — | Full cross-module summary report page |
| 09 | System Health | — | Backend/data/model checks, dataset catalog, GitHub Actions CI/CD status |

## Stack

- **Backend:** Python 3.12+, FastAPI, pandas, NumPy, scikit-learn
  (`backend/app.py`, modular package with routes/services/data/config).
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts,
  three.js (@react-three/fiber + drei).
- **Analytics provenance:** SAS programs (PROC HPFOREST, PROC GRADBOOST,
  PROC FOREST, ARIMA) whose exported CSVs are the data backbone; Python
  controlled experiments extend them (see MACHINE_LEARNING_DOCUMENTATION.md).
- **CI/CD:** GitHub Actions (`.github/workflows/ci.yml`, `deploy.yml`).

## Headline figures (verified, from `carboniq_executive_summary.csv`)

- 74,849 unique workloads · 96,893 GPU device instances
- 9,566,449,316 J = 2,657.35 kWh recorded energy
- 1,634.73 kg CO₂ Scope 2 emissions (India grid average 615.17 gCO₂/kWh)
- 21,929 anomalous workloads (29.3 %) · 28,887 anomalous device instances
- GPU energy model: **test MAE 67,615 J, RMSE 126,173 J, R² 0.4402**
  (improved model; original SAS export: MAE 84,600 J, RMSE 135,612 J, R² 0.3533)
- Carbon intensity forecast (held-out 12 months): **RMSE 15.14 gCO₂/kWh,
  MAE 12.30, R² 0.86** (Ridge; see MODEL_PERFORMANCE_REPORT.md)

## How to run

```bash
# Backend (from repository root)
pip install -r requirements.txt
uvicorn backend.app:app --port 8000

# Frontend (separate terminal)
cd dashboard/frontend
npm install
npm run dev          # development, http://localhost:5173
npm run build        # production build → dist/
```

Both services must run for the dashboard to show data. The Overview page is
the default landing page and the URL hash (`#/overview`, `#/energy`, …)
survives refresh and direct navigation.

## Repository layout

```
backend/            FastAPI backend (app, config, data, routes, tests)
dashboard/frontend/ React + Vite frontend
data/processed/     Member 1 engineered features (master dataset, carbon features)
experiments/        Controlled ML experiment scripts (energy, carbon)
integration/        Master SAS integration program
member_1_data_preprocessing/  Member 1 SAS program folders
member_2_module_1_gpu_energy/ SAS datasets, RF model programs, exports
member_3_module_2_carbon_intelligence/ Carbon SAS programs & datasets
outputs/            SAS-exported CSVs served by the API (+ model_experiments/)
visualizations/     PDF report library (SAS Visual Analytics exports)
docs/               This documentation suite
.github/workflows/  CI and (prepared) deployment workflows
```
