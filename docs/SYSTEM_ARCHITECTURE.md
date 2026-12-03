# CarbonIQ — System Architecture

## High-level data flow

```
DCGM GPU telemetry + Slurm scheduler records
        │
        ▼  (Member 1: preprocessing, SAS)
data/processed/master_dataset_integrated.csv
        │
        ▼  (Member 2: PROC HPFOREST RF)      (Member 3: GRADBOOST/FOREST/ARIMA)
RF energy predictions + metrics  ┐    ┌  Carbon intensity features & models
        │                         ┼────┤
        ▼                         │    ▼
integration/carboniq_full_integration.sas   (master program)
        │  joins members, runs 5-rule anomaly engine, computes emissions
        ▼
outputs/*.csv   (workload, detail, executive summary, optimization, …)
        │
        ▼
FastAPI backend (backend/app.py)  — loads large CSVs once at startup
        │  REST /api/* endpoints
        ▼
React frontend (dashboard/frontend) — apiService → modules
        │
        ├── 01 Overview (overview + system + anomaly + carbon trend)
        ├── 02 GPU Energy (workloads, model evaluation, distribution)
        ├── 03 Anomaly Detection (summary, rules, workload drill-down)
        ├── 04 Carbon Intelligence (trend, states, forecast, models)
        ├── 05 Optimization (baseline vs hypothetical)
        ├── 06 3D Digital Twin (real rack telemetry → three.js scene)
        ├── 07 SAS Visual Analytics (PDF library)
        ├── 08 Executive Summary
        └── 09 System Health (health, datasets, GitHub Actions)
```

A parallel **Python experiment track** (`experiments/`) reads the SAS training
datasets directly, runs controlled model experiments, and writes
`outputs/model_experiments/*` which the backend serves through the
model-evaluation and carbon-model-comparison endpoints.

## Backend package layout

```
backend/
  app.py        Application factory: logging, lifespan (dataset loading),
                CORS, routers, centralized exception handler, /api/health.
  config.py     Environment-based settings (pydantic-settings):
                CARBONIQ_ENV, CARBONIQ_CORS_ORIGINS, CARBONIQ_GITHUB_TOKEN,
                CARBONIQ_GITHUB_REPO, CARBONIQ_MAX_PAGE_SIZE.
  data.py       Data-access layer: startup caching of the two large CSVs,
                per-request readers for report CSVs, rack aggregation,
                unit-verified carbon intensity reference.
  routes/
    overview.py   /api/overview
    energy.py     /api/energy/*  (workloads, model-performance,
                  model-evaluation, distribution, aggregations)
    anomalies.py  /api/anomalies/* (summary with rule statistics, workloads)
    carbon.py     /api/carbon/* (trend, states, emissions, optimization,
                  model-comparison, forecast)
    twin.py       /api/twin/racks (real rack aggregates)
    reports.py    /api/reports* (PDF library, path-traversal-safe)
    sas.py        /api/sas/tables (honest dataset catalog)
    system.py     /api/system/* (health, ci-cd, datasets)
  tests/        13 API tests (pytest + FastAPI TestClient)
```

### Cross-cutting concerns

- **Caching:** `df_workloads` (74,849 × 22) and `df_details`
  (96,893 × selected columns) load once in the FastAPI lifespan.
- **Validation:** Query-parameter constraints (pagination bounds, sort
  whitelists, severity filters); 422/404/500 JSON error bodies.
- **Error handling:** central exception handler logs and returns
  structured `{"error": …}`; missing files produce explicit 404s.
- **CORS:** `CARBONIQ_CORS_ORIGINS` env list, GET-only methods,
  credentials disabled. Wildcards are not used.
- **Logging:** standard logging on all layers; startup reports loaded rows.

## Frontend architecture

- `src/services/apiService.ts` — single typed API client.
  Base URL: `VITE_API_BASE` env var; empty → same-origin `/api`
  (Vite dev proxy → `http://127.0.0.1:8000`).
- `src/App.tsx` — hash-based routing (`#/overview`, `#/energy`, …) with
  Overview as default; survives refresh and direct URLs.
- Module components consume only API data; the single remaining mock
  (3D rack layout) is used only as a clearly-labelled fallback when the
  twin endpoint is unavailable.
- 3D digital twin: `DataCenterScene` + `RackViewer` render live rack
  telemetry when `/api/twin/racks` returns data; geometry is illustrative
  and labelled as such.

## GitHub Actions

- `ci.yml` — on push/PR: backend (syntax, tests, live API smoke test) and
  frontend (type-check, production build) jobs.
- `deploy.yml` — builds artifacts; the deploy job is intentionally disabled
  (`if: false`) until provider secrets are configured
  (see DEPLOYMENT_GUIDE.md).
