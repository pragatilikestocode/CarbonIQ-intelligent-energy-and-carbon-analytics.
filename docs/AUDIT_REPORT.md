# CarbonIQ Repository Audit Report
**Audit date:** 2026-12-03 · **Auditor:** Kiro (Phase 1 of the production-enhancement plan)
**Scope:** Entire repository, backend, frontend, SAS programs, datasets, outputs, CI/CD, documentation.

---

## 1. What is already implemented (working)

| Area | Status | Evidence |
|---|---|---|
| FastAPI backend, 20 endpoints under `/api` | Working | `backend/main.py` (~726 lines) |
| Real SAS-exported CSVs served by the API | Working | `outputs/carboniq_full_integrated_workload.csv` (18.8 MB, 74,849 rows), `..._detail.csv` (83.8 MB, 96,893 rows) |
| Executive summary figures (real, SAS-derived) | Working | `outputs/carboniq_executive_summary.csv` |
| GPU Energy module page (5 real API calls, filters, table, charts) | Working | `EnergyIntelligenceModule.tsx` |
| Anomaly Detection page (real API, 5 documented rules) | Working | `AnomalyDetectionModule.tsx` |
| Carbon Intelligence page (4 real API calls) | Working | `CarbonIntelligenceModule.tsx` |
| Optimization page (real API, clearly labelled hypothetical scenario) | Working | `OptimizationModule.tsx` |
| 3D Digital Twin (three.js scene, 8 racks, thermal mode, rack selection) | Working, **mock data** | `DataCenterScene.tsx` + `mockClusterData.ts` |
| SAS Visual Analytics PDF viewer (list, iframe, download, prev/next, error states) | Working | `SasViyaStudio.tsx`, 1 real PDF (4.8 MB) in `visualizations/` |
| RF energy model (SAS PROC HPFOREST, 200 trees, depth 20) | Trained, metrics exported | `rf_model_performance.csv` |
| Carbon models (SAS PROC GRADBOOST / FOREST, ARIMA programs) | Trained, **training metrics only** | `model_training_comparison.csv` |
| Master SAS integration program (data lineage for all backend CSVs) | Complete | `integration/carboniq_full_integration.sas` |

## 2. Partially implemented / misleading

| Item | Problem |
|---|---|
| Carbon "validation summary" CSV | Contains **training-set metrics only** (GB RMSE 3.9811, RF RMSE 14.5418) despite the filename; test metrics were never exported. |
| `/api/sas/tables` | Column counts (73/22/17) and "CASHDAT / LOADED" status are **hardcoded literals simulating a CAS session**. No real CAS exists. |
| 3D Digital Twin telemetry | Rack layout, temperatures, power and job IDs come from `mockClusterData.ts` (labelled illustrative, but not backend-driven). |
| Model evaluation in frontend | Only KPI numbers; no scatter/residual/comparison charts. |
| Navigation | Tab state is lost on refresh; no URL routing, so direct navigation to a page is impossible. |

## 3. Missing or broken

1. **Backend launch block is broken** — `backend/main.py:725-726` runs `uvicorn.run("main:app", reload=True)` at module level with **no `if __name__ == "__main__":` guard**. Importing the module (e.g. `uvicorn backend.main:app`) attempts to start a second server on port 8000 → `WinError 10048` / address-in-use. **This is the primary reason the Overview page "does not render": the backend fails to start, so `/api/overview` returns nothing and the Overview error panel shows.**
2. Hardcoded constants in backend: carbon intensity `615.1726506` (duplicated, although `outputs/carbon_intensity_reference.csv` holds the value), `pct_saved: 10.0` in `/api/summary`.
3. CORS is `allow_origins=["*"]` with credentials — insecure, and required only because the frontend hardcodes `API_BASE = http://localhost:8000`.
4. Frontend `API_BASE` is hardcoded; ignores the Vite proxy and env vars.
5. Empty 0-byte file: `member_3_module_2_carbon_intelligence/07_model_validation/model_validation_summary.sas`.
6. `visualizations/README.md` references a nonexistent `CarbonIQ_Dashboard.pdf`.
7. Empty placeholder trees: `reports/**`, `outputs/*/analysis|predictions|visualizations`, `data/raw`, member-1 program folders.
8. Root `Program 1.sas` imports a CSV from a foreign absolute path (`/home/u64595053/...`) not present in the repo.
9. No `.github/workflows/` — no CI/CD at all.
10. No tests anywhere (backend or frontend).
11. Dead frontend dependencies (`@sassoftware/va-report-components`, `hls.js`, `framer-motion`, `clsx`, `tailwind-merge` declared, never imported); dead CSS classes (`animate-in`, `scrollbar-none`, `bg-radial-gradient`, `shadow-glow-rose`).
12. Frontend filter bug: job-type option `'LLMAPREDU CE:MAP'` contains a stray space and can never match.
13. No System Health / CI-CD page or panel.
14. No documentation set (only `Technical_Implementation_Report.md` and a PDF explainer).

## 4. Real vs sample data

| Real (SAS/DCGM-derived) | Sample / hardcoded |
|---|---|
| All workload, device, energy, emission, anomaly figures | 10 % optimization saving (illustrative scenario, labelled as such) |
| RF test/val metrics | `pct_saved: 10.0` literal in `/api/summary` |
| National & state carbon trends | 3D rack layout, temperatures, per-GPU power |
| Executive summary | `/api/sas/tables` column counts & "CASHDAT" engine string |
| PDF report (1 real export) | — |

## 5. Model baseline metrics (verified from files)

**GPU Energy RF (SAS HPFOREST):**
- VALIDATION: 14,744 obs · MAE 84,720.99 J · RMSE 135,665.29 J · R² 0.3683
- TEST: 14,633 obs · MAE 84,599.87 J · RMSE 135,612.20 J · R² 0.3533

**Carbon intensity (training set only):**
- Gradient Boosting: RMSE 3.9811 · MAE 2.8395 · MSE 15.849
- Random Forest: RMSE 14.5418 · MAE 10.8719 · MSE 211.465

**Anomaly engine:** 28,887 flagged / 74,849 workloads = 38.6 % — an aggressive rate that needs severity calibration review; no labelled ground truth exists, so classifier accuracy cannot be computed (must be stated, not implied).

**Executive totals:** 74,849 workloads · 96,893 device instances · 2,657.35 kWh recorded · 1,634.73 kg CO₂ (615.17 gCO₂/kWh India national average) · 28,887 anomalies.

## 6. Required changes for deployability (the plan)

1. Fix backend launch block + restructure backend into a modular package (routes/services/data/config), env-based CORS, no hardcoded constants, caching, pagination, health, error handling, tests.
2. Add URL-based (hash) routing with Overview as default landing page; fix filter value; wire all pages to the central API service with env-based base URL.
3. Run controlled ML experiments (Python/sklearn, same splits, tuning on validation only) for the energy model and carbon forecasting; export genuine test metrics, model registry, and prediction artifacts; add model-evaluation charts to the frontend.
4. Replace the mock 3D telemetry with backend-driven telemetry (where data exists), keeping the illustrative label.
5. Add GitHub Actions CI (backend tests, frontend build) and a prepared deployment workflow; add a System Health page consuming a real status endpoint (GitHub integration optional, "Not configured" when absent).
6. Professional design-system refinement of the existing components (preserve structure).
7. Complete documentation set + .env templates + deployment guide.

**Verdict:** the platform is substantially real but not deployable today. The critical path starts with the backend launch bug (blocks the Overview page), then modularization, ML experiments, and CI/CD.
