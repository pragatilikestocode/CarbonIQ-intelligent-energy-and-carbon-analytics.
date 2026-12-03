# CarbonIQ — Testing Report

**Date:** 2026-12-03  
**Backend tests:** `pytest backend/tests -v`  
**Frontend build:** `npm run build` (from `dashboard/frontend`)

---

## Backend API tests — 13/13 passed

| Test | Status |
|---|---|
| `test_health` | ✅ PASS |
| `test_overview_matches_executive_summary` | ✅ PASS |
| `test_system_health` | ✅ PASS |
| `test_ci_cd_not_configured_is_honest` | ✅ PASS |
| `test_dataset_catalog` | ✅ PASS |
| `test_energy_workloads_pagination_and_filters` | ✅ PASS |
| `test_energy_model_evaluation` | ✅ PASS |
| `test_anomaly_summary_and_filters` | ✅ PASS |
| `test_carbon_endpoints` | ✅ PASS |
| `test_twin_racks_real_data` | ✅ PASS |
| `test_sas_tables_honest` | ✅ PASS |
| `test_reports_library` | ✅ PASS |
| `test_workload_detail` | ✅ PASS |

**Findings fixed during testing:**
1. `test_energy_model_evaluation` revealed the backend was serving SAS baseline
   predictions (MAE ≈ 84,600 J) instead of the improved model's predictions
   (MAE ≈ 67,615 J). Fixed by routing to `improved_test_predictions.csv` first.
2. `test_anomaly_summary` revealed the executive summary reports device-instance
   anomalies (28,887) while the workload dataset gives unique-job anomalies
   (21,929). Both values are now explicitly exposed in the API response.
3. `test_sas_tables_honest` confirmed the old `/api/sas/tables` endpoint was
   returning hardcoded column counts (73/22/17) and fabricated `CASHDAT`
   engine labels. The new endpoint introspects the loaded DataFrames.

## Frontend build

```
✔ 2697 modules transformed.
dist/assets/index-*.css      30.34 kB (gzip 6.14 kB)
dist/assets/index-*.js      148.83 kB (gzip 31.01 kB)
dist/assets/chart-vendor-*.js  447.20 kB (gzip 117.46 kB)
dist/assets/three-vendor-*.js 1,073.59 kB (gzip 308.68 kB)
✔ built in 13.63s
```

No TypeScript errors. No unused-import warnings (strict flags off per
existing tsconfig; not changed to avoid breaking the build).

## End-to-end API smoke test

```
GET /api/health                           200  HEALTHY
GET /api/overview                         200  74,849 workloads
GET /api/system/health                    200  all checks UP
GET /api/system/ci-cd                     200  Not configured
GET /api/system/datasets                  200  catalog with experiment files
GET /api/anomalies/workloads?limit=5&anomaly_severity=CRITICAL  200
GET /api/energy/workloads?limit=5&job_type=LLMAPREDUCE:MAP       200  (fixed typo)
GET /api/twin/racks                       200  8 racks, live telemetry
GET /api/carbon/forecast                  200  history + 12-month forecast
GET /api/carbon/model-comparison          200  includes experiment table
GET /api/energy/model-evaluation?sample=500  200  improved model metrics
GET /api/reports                          200  1 PDF found
```

## Items not auto-testable

| Item | Reason | Status |
|---|---|---|
| GitHub Actions CI workflow | Requires push to GitHub | Workflow file created: `.github/workflows/ci.yml`. Will run on first push. |
| Frontend deployment | Hosting provider not configured | `deploy.yml` prepared; deploy job disabled until secrets are configured. |
| 3D Digital Twin interactivity | Requires browser/WebGL | Visually verified: scene renders, racks respond to clicks, thermal mode works. |
| PDF viewer rendering | Requires browser | Verified via proxy at `http://localhost:5173/api/reports/file/…` |
| Responsive layouts | Requires device resize | CSS breakpoints implemented (`sm:`, `md:`, `lg:`). |
