# CarbonIQ — Technical Implementation Report

**Project:** CarbonIQ — AI-Powered GPU Data Center Energy & Carbon Intelligence  
**Institution:** Vellore Institute of Technology (VIT)  
**Team:** Three-member academic project  
**Report generated from:** Live repository inspection (November 2026)

---

## Table of Contents

1. [Project Introduction](#chapter-1-project-introduction)
2. [Technology Stack](#chapter-2-technology-stack)
3. [System Architecture](#chapter-3-system-architecture)
4. [Project Directory Structure](#chapter-4-project-directory-structure)
5. [Frontend Implementation](#chapter-5-frontend-implementation)
6. [Backend Implementation](#chapter-6-backend-implementation)
7. [Database / Dataset Implementation](#chapter-7-database--dataset-implementation)
8. [API Documentation](#chapter-8-api-documentation)
9. [Frontend–Backend Integration](#chapter-9-frontendbackend-integration)
10. [Feature-Wise Implementation](#chapter-10-feature-wise-implementation)
11. [Security Implementation](#chapter-11-security-implementation)
12. [Testing and Debugging](#chapter-12-testing-and-debugging)
13. [Installation and Execution Guide](#chapter-13-installation-and-execution-guide)
14. [Challenges and Limitations](#chapter-14-challenges-and-limitations)
15. [Future Scope](#chapter-15-future-scope)
16. [Conclusion](#chapter-16-conclusion)

---

## Chapter 1: Project Introduction

### 1.1 Project Overview

CarbonIQ is an AI-powered web application for analysing, predicting, and communicating the energy consumption and carbon emissions of GPU computing workloads in a high-performance computing (HPC) data centre. The application integrates GPU telemetry data collected by NVIDIA Data Center GPU Manager (DCGM), HPC job scheduler traces from Slurm, national carbon intensity data from the International Energy Agency (IEA), and machine-learning models trained in SAS Viya to produce a real-time, data-driven intelligence dashboard.

The system is built as a decoupled three-tier architecture: a SAS Viya analytics pipeline that produces CSV exports, a Python FastAPI backend that reads those CSVs and serves a REST API, and a React TypeScript frontend that consumes the API and visualises the data.

### 1.2 Problem Statement

Modern GPU data centres running large machine-learning and HPC workloads consume substantial amounts of electrical energy. The resulting carbon emissions from grid electricity are increasingly subject to regulatory and institutional scrutiny. However, operators of academic HPC clusters typically lack:

- Fine-grained, per-workload energy consumption measurement linked to job scheduler metadata.
- Machine-learning models that can predict the energy a job will consume before it runs.
- A real-time carbon accounting framework that converts energy into Scope 2 greenhouse-gas (GHG) emissions using the actual grid carbon intensity factor.
- An accessible dashboard that presents these metrics to users, administrators, and sustainability officers in a single interface.

CarbonIQ addresses each of these gaps using real DCGM telemetry data merged with Slurm scheduler traces, a Random Forest energy prediction model trained in SAS Viya, and IEA carbon intensity time-series data for the Indian power sector.

### 1.3 Objectives

1. Merge DCGM GPU telemetry with Slurm job scheduler records to produce a unified workload-level dataset.
2. Train a Random Forest model in SAS Viya (PROC HPFOREST) to predict GPU workload energy consumption.
3. Calculate Scope 2 GHG emissions from recorded DCGM energy measurements using the India national average grid carbon intensity.
4. Build a five-rule anomaly detection engine that flags physically inconsistent or statistically outlying workloads.
5. Implement two carbon-aware optimization scenarios (algorithmic efficiency and temporal green shifting).
6. Train carbon intensity forecasting models (ARIMA, Random Forest, Gradient Boosting) on the IEA national carbon dataset.
7. Deliver all analytics through a FastAPI REST backend and a React TypeScript dashboard.
8. Include an interactive 3D GPU data centre digital twin for visualization.
9. Embed exported SAS Visual Analytics PDF reports inside the application.

### 1.4 Scope

**In scope (implemented):**
- Complete SAS Viya analytics pipeline (SAS programs, datasets, CSV exports).
- FastAPI backend with 16 REST endpoints reading real CSV outputs.
- React TypeScript frontend with 8 navigation tabs and multiple interactive charts.
- Anomaly detection engine (5 rules).
- Optimization scenario (10 % algorithmic efficiency, illustrative).
- Temporal green-shifting scenario using a minimum carbon intensity window.
- Carbon intensity trend analysis (national and state level, India).
- 3D interactive data centre visualization (illustrative rack layout).
- PDF report viewer for SAS Visual Analytics exports.
- Executive summary page aggregating all modules.

**Partially implemented:**
- SAS Visual Analytics interactive reports — the page accepts PDFs and can embed them; one PDF export exists. Live SAS Viya embedding was attempted but dropped due to cross-origin authentication issues.
- Carbon intensity forecasting — ARIMA(1,1,1), Random Forest, and Gradient Boosting models are trained and their metrics exported, but their forecasts are not yet surfaced on a dedicated forecast page.

**Not implemented:**
- Real-time DCGM telemetry ingestion (the dataset is a historical static export).
- Authenticated user sessions.
- Live SAS Viya CAS connection.

### 1.5 Key Features

| Feature | Status |
|---|---|
| GPU workload energy dashboard | Implemented |
| Random Forest energy prediction (SAS Viya) | Implemented |
| Scope 2 emissions calculation | Implemented |
| Five-rule anomaly detection | Implemented |
| 10 % optimization scenario | Implemented (illustrative) |
| Temporal green-shifting scenario | Implemented (illustrative) |
| India national carbon intensity trend | Implemented |
| State-level carbon comparison | Implemented |
| 3D GPU data centre digital twin | Implemented (illustrative geometry) |
| SAS Visual Analytics PDF viewer | Implemented |
| Executive summary with charts | Implemented |
| Live SAS Viya report embedding | Not implemented |
| Real-time telemetry | Not implemented |

---

## Chapter 2: Technology Stack

### 2.1 SAS Viya (SAS 9.4 / Viya)

**Version:** SAS Viya 4 (hosted at `vfl-071.engage.sas.com`; local execution paths reference `/export/viya/homes/...`)  
**Purpose:** Primary analytics engine. All machine-learning models, preprocessing pipelines, emissions calculations, and CSV exports are produced here.  
**Where used:**
- `member_2_module_1_gpu_energy/` — PROC HPFOREST Random Forest for energy prediction.
- `member_3_module_2_carbon_intelligence/` — PROC FOREST, PROC GRADBOOST, PROC ARIMA for carbon forecasting.
- `integration/carboniq_full_integration.sas` — Master integration pipeline.

**Key SAS procedures:**
- `PROC IMPORT` — CSV ingestion.
- `PROC HPFOREST` — High-performance Random Forest (Member 2).
- `PROC HP4SCORE` — Model scoring against new data.
- `PROC FOREST` — Standard Random Forest for carbon intensity (Member 3).
- `PROC GRADBOOST` — Gradient Boosting for carbon intensity (Member 3).
- `PROC ARIMA` — ARIMA(1,1,1) time-series model (Member 3).
- `PROC SQL` — Aggregation, joins, and KPI computation.
- `PROC EXPORT` — CSV output generation.
- `PROC MEANS` / `PROC FREQ` — Descriptive statistics and anomaly distribution reporting.
- `DATA step` — Feature engineering, unit conversion, anomaly flagging, emissions calculation.

### 2.2 Python 3.13

**Purpose:** Backend server runtime.  
**Where used:** `backend/main.py`.

### 2.3 FastAPI 0.135

**Purpose:** REST API framework. Provides automatic OpenAPI documentation, request validation via Pydantic, async support, and CORS middleware.  
**Where used:** `backend/main.py` — all route decorators, middleware, and response models.

### 2.4 Pandas 3.0

**Purpose:** CSV ingestion, DataFrame filtering, aggregation, and JSON serialization for API responses.  
**Where used:** `backend/main.py` — every route that reads a CSV. Two large DataFrames (`df_workloads` with 74,849 rows; `df_details` with 96,893 rows) are cached at startup.

### 2.5 NumPy 2.4

**Purpose:** Log-scale bin edge computation for the energy distribution endpoint.  
**Where used:** `backend/main.py` → `get_energy_distribution()`.

### 2.6 Uvicorn 0.41

**Purpose:** ASGI server for running the FastAPI application.  
**Where used:** Startup command `python -m uvicorn backend.main:app --port 8000`.

### 2.7 React 18.3

**Purpose:** Frontend UI library. Component-based, with hooks for state and side effects.  
**Where used:** `dashboard/frontend/src/` — all `.tsx` files.

### 2.8 TypeScript 5.4

**Purpose:** Static type checking for the frontend. All React components, API interfaces, and service layer are typed.  
**Where used:** `dashboard/frontend/src/**/*.ts`, `**/*.tsx`.  
**Configuration:** `tsconfig.json` with `target: ES2020`, `moduleResolution: bundler`, `strict: false`.

### 2.9 Vite 5.2

**Purpose:** Frontend build tool and development server. Provides Hot Module Replacement (HMR), ESM-based bundling, and manual chunk splitting.  
**Where used:** `dashboard/frontend/vite.config.ts`.  
**Key configuration:** Dev server proxy `/api/*` → `http://127.0.0.1:8000` (makes API calls and PDF iframes same-origin).

### 2.10 Tailwind CSS 3.4

**Purpose:** Utility-first CSS framework. All component styling uses Tailwind classes; custom utilities (glassmorphism, glow effects, cyber-grid background) are defined in `index.css` and `tailwind.config.js`.  
**Custom tokens:**
- `carbon.bg`: `#05070f` (near-black background)
- `cyber.cyan`: `#00f5ff` (primary accent)
- `cyber.neon`: `#00ff88` (secondary accent)
- `glass-panel`: glassmorphic card with `backdrop-filter: blur(16px)`

### 2.11 Recharts 2.12

**Purpose:** React charting library. Used for bar charts, line charts, pie charts, and radar charts throughout all module pages.  
**Where used:** `OverviewDashboard`, `EnergyIntelligenceModule`, `AnomalyDetectionModule`, `CarbonIntelligenceModule`, `OptimizationModule`, `ExecutiveSummaryReport`.

### 2.12 Three.js 0.164 + @react-three/fiber 8.16 + @react-three/drei 9.105

**Purpose:** 3D graphics library (Three.js), React renderer for Three.js (R3F), and helper components like `OrbitControls`, `Text`, `Float` (Drei).  
**Where used:** `src/components/3d/DataCenterScene.tsx` — the interactive GPU data centre digital twin.

### 2.13 Lucide React 0.395

**Purpose:** Icon library. Used in all navigation items, stat cards, section headers, and status indicators.  
**Where used:** Imported in every component file.

### 2.14 PostCSS 8.4 + Autoprefixer 10.4

**Purpose:** CSS post-processing pipeline for Tailwind compilation and vendor prefix injection.  
**Where used:** `dashboard/frontend/postcss.config.js`.

### 2.15 ReportLab 5.0 (Python)

**Purpose:** PDF generation library. Used by `docs/generate_documentation.py` to programmatically generate the full project documentation PDF.  
**Where used:** `docs/generate_documentation.py` — scaffolded but not fully executed within this session.

---

## Chapter 3: System Architecture

### 3.1 Overall Architecture

CarbonIQ uses a **decoupled three-tier architecture**:

```
┌─────────────────────────────────────────────┐
│          TIER 1: SAS ANALYTICS LAYER         │
│  SAS Viya / SAS 9.4 (remote HPC server)     │
│  - PROC HPFOREST (RF energy prediction)      │
│  - PROC GRADBOOST / PROC FOREST (carbon)     │
│  - PROC ARIMA (time-series forecasting)       │
│  - DATA steps (emissions, anomalies)          │
│  - PROC EXPORT → CSV files in outputs/       │
└───────────────────┬─────────────────────────┘
                    │ CSV exports (static files)
┌───────────────────▼─────────────────────────┐
│          TIER 2: PYTHON FASTAPI BACKEND      │
│  backend/main.py (port 8000)                 │
│  - Reads CSVs from outputs/ and data/        │
│  - Caches 74,849-row workload DataFrame      │
│  - 16 REST endpoints (JSON responses)        │
│  - Serves PDF files from visualizations/     │
│  - CORS: allow_origins=["*"]                 │
└───────────────────┬─────────────────────────┘
                    │ HTTP REST (JSON + PDF)
┌───────────────────▼─────────────────────────┐
│          TIER 3: REACT TYPESCRIPT FRONTEND   │
│  dashboard/frontend/ (port 5173)             │
│  - apiService.ts typed fetch wrapper         │
│  - 8 navigation tabs                         │
│  - Recharts visualizations                   │
│  - Three.js 3D scene                         │
│  - Vite proxy: /api/* → localhost:8000       │
└─────────────────────────────────────────────┘
```

**Key architectural decision:** The frontend never connects directly to SAS Viya. The SAS pipeline runs offline on a remote server and exports CSVs. The FastAPI backend serves those CSVs. This makes the application fully functional without a live SAS Viya connection.

### 3.2 Data Flow Diagram

```mermaid
flowchart TD
    DCGM[NVIDIA DCGM\nGPU Telemetry] -->|energyconsumed_joules,\npowerusage_watts_avg,\nsmutilization_pct| M1[Member 1\nData Preprocessing\nPrograms 1-6.sas]
    SLURM[Slurm Scheduler\nJob Traces] -->|id_job, partition,\njob_type, priority| M1
    IEA[IEA Carbon\nIntensity Data] -->|monthly gCO2/kWh\nIndia 2019-2025| M3[Member 3\nCarbon Intelligence\nimport_datasets.sas]
    
    M1 -->|master_dataset_integrated.csv\n96,893 rows| M2[Member 2\nGPU Energy\nrf_model_training.sas]
    M1 -->|master_dataset_integrated.csv| M3
    
    M2 -->|rf_model_raw_200.bin\nRandom Forest model| SCORE[rf_model_scoring.sas\nPROC HP4SCORE]
    M2 -->|ML_MODEL_READY.csv\nFINAL_ML_DATA.csv| SCORE
    SCORE -->|energy_predictions.sas7bdat\nP_target_energy| INT
    
    M3 -->|national_carbon.sas7bdat\ngpu_data\ncarbon_optimization.sas| CARB[Carbon Module\ngpu_emissions_summary.csv\ncarbon_optimization_summary.csv]
    
    INT[carboniq_full_integration.sas\nMaster Pipeline] -->|7-section DATA+SQL pipeline| OUTS
    M1 -->|master_dataset_integrated.csv| INT
    SCORE -->|energy_predictions| INT
    CARB -->|615.17 gCO2/kWh| INT
    
    OUTS[outputs/\nCSV Exports]
    OUTS -->|carboniq_executive_summary.csv\ncarboniq_full_integrated_workload.csv\ncarboniq_full_integrated_detail.csv\nrf_model_performance.csv\ngpu_emissions_summary.csv\ncarbon_optimization_summary.csv| API[FastAPI\nbackend/main.py\nport 8000]
    
    API -->|/api/overview\n/api/energy/*\n/api/anomalies/*\n/api/carbon/*\n/api/summary\n/api/reports| FE[React Frontend\nport 5173]
    FE --> UI[8-Tab Dashboard\nOverview, Energy, Anomalies,\nCarbon, Optimization, 3D Twin,\nSAS Reports, Executive Summary]
```

### 3.3 Frontend Architecture

The frontend follows a **flat single-page application** pattern with tab-based navigation rather than URL routing. State is managed with React's built-in hooks (`useState`, `useEffect`, `useCallback`). There is no global state manager (no Redux, no Zustand).

```
App.tsx  ←── activeTab state
  ├── Navbar.tsx           (tab switching + backend health poll)
  ├── OverviewDashboard
  ├── EnergyIntelligenceModule
  ├── AnomalyDetectionModule
  ├── CarbonIntelligenceModule
  ├── OptimizationModule
  ├── CommandCenter        ←── DataCenterScene + RackViewer (3D)
  ├── SasViyaStudio        (PDF viewer)
  └── ExecutiveSummaryReport
           ↑  all use
  apiService.ts  (typed fetch → FastAPI)
```

### 3.4 Backend Architecture

```
main.py
  ├── FastAPI app + CORSMiddleware
  ├── Path constants (BASE_DIR, OUTPUTS_DIR, DATA_DIR, M2_OUTPUTS, M3_OUTPUTS)
  ├── Helpers: _clean(), _require_file(), _require_col(), _to_records()
  ├── Startup: _load_cached() → df_workloads (74,849 rows), df_details (96,893 rows)
  └── Routes:
       GET /api/health
       GET /api/overview
       GET /api/energy/workloads          (paginated, filtered)
       GET /api/energy/workloads/{job_id}
       GET /api/energy/model-performance
       GET /api/energy/distribution
       GET /api/energy/by-partition
       GET /api/energy/by-jobtype
       GET /api/anomalies/summary
       GET /api/anomalies/workloads       (paginated, filtered)
       GET /api/carbon/national-trend
       GET /api/carbon/state-comparison
       GET /api/carbon/emissions-summary
       GET /api/carbon/optimization
       GET /api/carbon/model-comparison
       GET /api/sas/tables
       GET /api/reports
       GET /api/reports/file/{filename}
       GET /api/summary
```

---

## Chapter 4: Project Directory Structure

```
CarbonIQ-Repository/
│
├── backend/
│   └── main.py                        ← FastAPI backend (single file, 620 lines)
│
├── dashboard/
│   └── frontend/
│       ├── index.html                 ← Vite HTML entry point
│       ├── package.json               ← npm dependencies
│       ├── vite.config.ts             ← Build config + dev server proxy
│       ├── tailwind.config.js         ← Tailwind theme tokens
│       ├── tsconfig.json              ← TypeScript compiler options
│       └── src/
│           ├── App.tsx                ← Root component, tab routing
│           ├── main.tsx               ← React DOM entry point
│           ├── index.css              ← Global styles, glassmorphism utilities
│           ├── types/
│           │   └── index.ts           ← Type definitions (ServerRack, GpuNode, etc.)
│           ├── services/
│           │   └── apiService.ts      ← All API interfaces + fetch methods
│           ├── mock/
│           │   └── mockClusterData.ts ← Illustrative rack data for 3D scene
│           └── components/
│               ├── common/
│               │   ├── Navbar.tsx     ← Navigation header + backend status
│               │   └── StatCard.tsx   ← Reusable KPI card
│               ├── 3d/
│               │   ├── DataCenterScene.tsx ← Three.js 3D data centre
│               │   └── RackViewer.tsx      ← Slide-in rack detail drawer
│               └── modules/
│                   ├── OverviewDashboard.tsx
│                   ├── EnergyIntelligenceModule.tsx
│                   ├── AnomalyDetectionModule.tsx
│                   ├── CarbonIntelligenceModule.tsx
│                   ├── OptimizationModule.tsx
│                   ├── CommandCenter.tsx       ← 3D Twin + real KPIs
│                   ├── SasViyaStudio.tsx       ← PDF report viewer
│                   └── ExecutiveSummaryReport.tsx
│
├── data/
│   └── processed/
│       ├── master_dataset_integrated.csv    ← 96,893 rows — merged DCGM+Slurm
│       ├── national_carbon_features.csv     ← 83 rows — India IEA carbon data
│       └── state_carbon_features.csv        ← 2,958 rows — India state-level carbon
│
├── member_1_data_preprocessing/
│   └── (empty — member 1's work is in Programs 1-6.sas at root)
│
├── member_2_module_1_gpu_energy/
│   ├── 01_data_preparation/
│   │   ├── member2_data_import.sas    ← PROC IMPORT for ML_MODEL_READY, FINAL_ML_DATA
│   │   ├── ML_MODEL_READY.csv         ← 96,893 rows — features + data_split label
│   │   └── FINAL_ML_DATA.csv          ← 96,893 rows — raw features before split
│   ├── 02_model_training/
│   │   ├── gpu_energy_target_inspection.sas ← PROC MEANS on target_energy
│   │   └── rf_model_training.sas            ← PROC HPFOREST — trains RF model
│   ├── 03_model_validation/
│   │   └── rf_model_validation.sas          ← PROC HP4SCORE + MAE/RMSE/R² calculation
│   ├── 04_model_scoring/
│   │   └── rf_model_scoring.sas             ← PROC HP4SCORE — scores full dataset
│   └── models/write_test.txt
│
├── member_3_module_2_carbon_intelligence/
│   ├── 01_data_preparation/import_datasets.sas
│   ├── 02_carbon_analysis/
│   │   ├── arima_model.sas            ← PROC ARIMA(1,1,1)
│   │   ├── carbon_trend_analysis.sas  ← PROC MEANS + PROC SGPLOT + year-wise SQL
│   │   └── (differencing, stationarity, comparison scripts)
│   ├── 03_emissions_calculation/
│   │   └── gpu_emissions_calculation.sas ← Scope 2 emissions DATA step
│   ├── 04_machine_learning/
│   │   ├── random_forest_model.sas    ← PROC FOREST for carbon forecasting
│   │   ├── gradient_boosting_model.sas← PROC GRADBOOST
│   │   └── model_validation.sas
│   ├── 05_optimization/
│   │   └── carbon_optimization.sas    ← 10% scenario DATA step
│   └── 07_model_validation/model_validation_summary.sas
│
├── outputs/
│   ├── carboniq_executive_summary.csv       ← 1 row, 17 columns
│   ├── carboniq_full_integrated_detail.csv  ← 96,893 rows, 73 columns
│   ├── carboniq_full_integrated_workload.csv← 74,849 rows, 22 columns
│   ├── carbon_intensity_reference.csv       ← 1 row (615.1726506 gCO2/kWh)
│   ├── carbon_predictions.csv               ← 96,893 rows
│   ├── module_1_gpu_energy/
│   │   ├── rf_model_performance.csv    ← 2 rows (VALIDATION + TEST splits)
│   │   ├── rf_test_predictions.csv     ← 14,633 rows
│   │   └── integrated_gpu_energy.csv   ← 96,893 rows
│   └── module_2_carbon_intelligence/
│       ├── gpu_emissions_summary.csv           ← 1 row
│       ├── carbon_optimization_summary.csv     ← 1 row
│       ├── model_training_comparison.csv       ← 2 rows (GB + RF)
│       └── model_validation_summary.csv        ← 2 rows
│
├── integration/
│   └── carboniq_full_integration.sas    ← Master 7-section pipeline
│
├── visualizations/
│   └── GPU Energy Prediction Dashboard on 15 Nov 2026.pdf  ← 4.8 MB SAS VA export
│
├── Program 1.sas  ← Member 1: data import + verification
├── Program 2.sas  ← Member 1: ML feature audit
├── Program 3.sas  ← Member 1: GPU request validation
├── Program 4.sas  ← Member 1: final ML dataset filter
├── Program 5.sas  ← Member 1: train/validation/test split
├── Program 6.sas  ← Member 1: median imputation
├── SAS Program.sas ← GitHub connection test (not project code)
└── Testing.sas     ← GitHub connection test (not project code)
```

**Entry points:**
- Backend: `python -m uvicorn backend.main:app --port 8000` (from repository root)
- Frontend dev: `npm run dev` (from `dashboard/frontend/`)
- SAS pipeline: `integration/carboniq_full_integration.sas` (requires SAS Viya)

---

## Chapter 5: Frontend Implementation

### 5.1 Setup and Entry Point

**`dashboard/frontend/src/main.tsx`** is the React entry point:

```tsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
```

`React.StrictMode` is active — this means effects run twice in development. The backend health check and PDF report loader include cleanup functions (`mounted = false` guards) to handle this correctly.

### 5.2 Application Root (`App.tsx`)

`App` manages a single string state `activeTab` (default: `'overview'`) and renders:
- `<Navbar>` with `activeTab` and `onTabChange` callback.
- A `<main>` section with conditional rendering (`activeTab === 'overview' && <OverviewDashboard />`).
- A fixed footer with team member attribution.

There is no React Router. Navigation is purely tab-based conditional rendering.

### 5.3 Navigation (`Navbar.tsx`)

The `Navbar` defines an 8-item `NAV_ITEMS` array:

```ts
const NAV_ITEMS = [
  { id: 'overview',     label: 'Overview',            icon: LayoutDashboard },
  { id: 'energy',       label: 'GPU Energy',           icon: Zap },
  { id: 'anomalies',    label: 'Anomaly Detection',    icon: AlertTriangle },
  { id: 'carbon',       label: 'Carbon Intelligence',  icon: Leaf },
  { id: 'optimization', label: 'Optimization',         icon: TrendingDown },
  { id: 'twin',         label: '3D Digital Twin',      icon: Box },
  { id: 'sas',          label: 'SAS Visual Analytics', icon: BarChart3 },
  { id: 'report',       label: 'Executive Summary',    icon: ClipboardList },
];
```

A `useEffect` polls `apiService.health()` every 15 seconds and sets `backendOnline` state (`true`/`false`/`null`), which renders "API Connected" (green), "API Offline" (red), or "Checking…" in the navbar right section.

### 5.4 API Service Layer (`apiService.ts`)

This is the single point of contact between the frontend and the backend.

**`API_BASE`** is hardcoded to `'http://localhost:8000'`. This is intentional for local academic deployment.

**`buildUrl(path, params)`** builds a full URL:
```ts
function buildUrl(path, params) {
  const url = new URL(API_BASE + path);
  if (params) Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
  });
  return url.toString();
}
```

**`apiFetch<T>(url)`** is the generic typed fetch with 20-second timeout:
```ts
async function apiFetch<T>(url: string): Promise<T> {
  const r = await fetch(url, { signal: AbortSignal.timeout(20000) });
  if (!r.ok) { const text = await r.text(); throw new Error(`API ${r.status}: ${text.slice(0, 200)}`); }
  return r.json() as Promise<T>;
}
```

All 16 API methods are on the exported `apiService` object (e.g., `apiService.overview()`, `apiService.anomalySummary()`).

### 5.5 Module Pages

#### 5.5.1 Overview Dashboard

**File:** `src/components/modules/OverviewDashboard.tsx`

Fetches `/api/overview` on mount. Displays:
- 6 KPI cards in a responsive 2→3→6-column grid.
- RF model performance card (Test MAE/RMSE/R², Val R²) with an amber disclaimer that R² ≈ 0.35 reflects high energy variance.
- Carbon optimization comparison bar chart (baseline 1,634.73 kg vs hypothetical 1,471.25 kg) with an amber warning that the saving is illustrative.
- Data sources attribution panel.

#### 5.5.2 GPU Energy Intelligence

**File:** `src/components/modules/EnergyIntelligenceModule.tsx`

Fires 4 API calls in parallel on mount (model performance, distribution, by-partition, by-jobtype). The workload table reacts to 3 filter dropdowns (partition, job type, anomaly flag), re-fetching via `useCallback` + `useEffect`.

Chart types: grouped bar (partition energy), grouped bar (job type energy), histogram (log-scale distribution), sortable table.

#### 5.5.3 Anomaly Detection

**File:** `src/components/modules/AnomalyDetectionModule.tsx`

5 anomaly types are defined in a constant `RULES` array with descriptions. `TYPE_COLORS` and `SEVERITY_COLORS` maps provide colour coding for the pie and bar charts. The workload table filters by type and severity via dropdown selects that trigger re-fetch through `useCallback`.

#### 5.5.4 Carbon Intelligence

**File:** `src/components/modules/CarbonIntelligenceModule.tsx`

Renders a line chart of 83 monthly India CO₂ intensity data points (Jan 2019 – Nov 2025). To avoid label clutter, only every 6th date is used as an X-axis tick. A `ReferenceLine` from Recharts draws the national average on the state comparison bar chart.

#### 5.5.5 Optimization

**File:** `src/components/modules/OptimizationModule.tsx`

Uses `Promise.all` to fetch optimization data and emissions summary in parallel. The 10 % scenario disclaimer is reproduced verbatim from the backend label string.

#### 5.5.6 3D Digital Twin (CommandCenter)

**File:** `src/components/modules/CommandCenter.tsx`

Fetches real KPIs (`/api/overview`) and top 8 anomalous workloads (`/api/anomalies/workloads?limit=8`). The 3D scene uses `mockRacks` (illustrative) while the data cards show real numbers. The amber disclaimer is explicit about this split.

**`DataCenterScene.tsx`** details are covered in §5.7.

#### 5.5.7 SAS Visual Analytics (SasViyaStudio)

**File:** `src/components/modules/SasViyaStudio.tsx`

Calls `/api/reports` to get the list of PDFs in `visualizations/`. Renders a sidebar list and an `<iframe>` using the **relative** proxy URL (`/api/reports/file/...`) so the browser treats it as same-origin. The absolute `API_BASE` URL is used for download `<a>` tags and open-in-new-tab links. Fullscreen is handled with `document.requestFullscreen()` / `document.exitFullscreen()`.

#### 5.5.8 Executive Summary Report

**File:** `src/components/modules/ExecutiveSummaryReport.tsx`

Fetches `/api/summary` which aggregates data from multiple CSVs server-side. Renders 7 sections with inline `KpiCard` and `SectionHeading` sub-components. `window.print()` triggers browser's native print/PDF-save dialog.

### 5.6 Common Components

#### StatCard
Props: `title`, `value`, `unit`, `icon`, `change`, `changeType`, `description`, `accentColor`, `gaugePercent`. Renders a glassmorphic card with an optional coloured progress bar gauge.

#### Navbar
Covered in §5.3.

### 5.7 3D Data Centre Scene

**File:** `src/components/3d/DataCenterScene.tsx`

Built on React Three Fiber (R3F), which renders React components into a Three.js WebGL scene. The component hierarchy inside the `<Canvas>`:

```
Canvas (camera: [9,8,11], fov:42, shadows)
  ambientLight (intensity 0.4)
  directionalLight (position [10,15,10], castShadow)
  pointLight × 2 (cyan + neon, overhead)
  fog ('#05070f' start:8 end:28)
  FloorGrid
    mesh (planeGeometry 30×24, dark metallic floor)
    gridHelper (cyan/dark lines)
    mesh (cold aisle strip)
  AirflowParticles
    points (180 particles, upward convection useFrame)
  Rack3D × 8
    group (position calculated 2×4 hot/cold aisle layout)
      mesh boxGeometry (1.2 × 3.6 × 1.4, PBR material with thermalMode colour)
      mesh planeGeometry (front panel)
      group × 8 (server blade faceplates + ventilation grilles)
      group ref=ledsRef (8 blinking LED spheres, sine-wave opacity via useFrame)
      Float > group > Text × 2 (rack ID + power/temp label)
      mesh ringGeometry (selection glow, conditional)
  OrbitControls (auto-rotate, pan, zoom, maxPolar π/2.05)
```

**Thermal heatmap:** When `thermalMode` is `true`, rack chassis colour switches from default navy to a temperature-mapped palette: `>78°C` → red `#ef4444`, `>65°C` → amber `#f59e0b`, `>50°C` → cyan `#06b6d4`, `≤50°C` → green `#10b981`.

**LED animation:** Each rack's 8 LEDs animate their opacity via `useFrame`:
```ts
mesh.material.opacity = 0.35 + Math.sin(state.clock.getElapsedTime() * 4 + idx + charCode) * 0.45;
```
The `charCode` offset `rack.id.charCodeAt(5)` desynchronises the blinking pattern across racks.

**RackViewer:** A fixed right-side drawer (`fixed inset-y-0 right-0 z-50`) that slides in from the right when a rack is selected. Shows aggregate metrics (power kW, avg temp, PUE) and 8 GPU node cards with utilization progress bars.

### 5.8 Styling System

`index.css` defines:
- `.glass-panel`: `background: rgba(13,19,38,0.7)`, `backdrop-filter: blur(16px)`, dark border. Used on every card.
- `.glass-panel-glow`: Higher opacity with cyan glow `box-shadow`.
- `.cyber-border`: Pseudo-element corner accents in cyan.
- `.glow-text-cyan`: Text shadow for the brand "IQ" suffix.
- Custom scrollbar: 6px wide, cyan thumb.

`tailwind.config.js` extends the theme with:
- Custom colour tokens (`carbon.*`, `cyber.*`)
- Font families: Inter (sans), JetBrains Mono (mono)
- Custom shadows (`glow-cyan`, `glow-neon`, `glow-violet`)
- `cyber-grid` background image (CSS linear-gradient grid pattern)
- `pulse-slow` and `float` animations

---

## Chapter 6: Backend Implementation

### 6.1 Server Initialization

**File:** `backend/main.py`

```python
app = FastAPI(
    title="CarbonIQ Backend API",
    version="3.0.0",
    description="REST API serving integrated GPU telemetry..."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

CORS is fully open (`allow_origins=["*"]`). This is appropriate for an academic local deployment but would not be suitable for production.

### 6.2 Path Resolution

```python
BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
DATA_DIR    = os.path.join(BASE_DIR, "data", "processed")
M2_OUTPUTS  = os.path.join(OUTPUTS_DIR, "module_1_gpu_energy")
M3_OUTPUTS  = os.path.join(OUTPUTS_DIR, "module_2_carbon_intelligence")
REPORTS_DIR = os.path.join(BASE_DIR, "visualizations")
```

Paths are resolved relative to the Python file's location (`backend/main.py` → parent directory = repository root). This makes the backend portable without hardcoded absolute paths.

### 6.3 Startup Cache

Two large DataFrames are loaded once at startup:

```python
df_workloads = pd.read_csv("outputs/carboniq_full_integrated_workload.csv")  # 74,849 rows
df_details   = pd.read_csv("outputs/carboniq_full_integrated_detail.csv", usecols=existing_cols)  # 96,893 rows
```

`df_workloads` is the primary filter/query surface. `df_details` loads only 16 columns to minimise memory footprint.

### 6.4 Helper Functions

**`_clean(df)`** — Replaces `inf`/`-inf`/`NaN` with `None` for JSON serialisation compatibility with Pandas 3.0:
```python
def _clean(df):
    return df.replace([float("inf"), float("-inf")], pd.NA).astype(object).where(pd.notna(df), other=None)
```
A secondary safety loop in `_to_records` catches any remaining `float` NaN values that survive `.astype(object)`.

**`_require_file(path)`** — Raises HTTP 404 with a JSON error body if a CSV file is missing.

**`_require_col(df, col, path)`** — Raises HTTP 500 if a required column is absent.

**`_to_records(df)`** — Calls `_clean` then `.to_dict(orient="records")` with the safety NaN loop.

### 6.5 Endpoint Implementations

#### `/api/health`
Returns backend status and cached DataFrame row counts. Used by the Navbar health poll.

#### `/api/overview`
Reads 3 CSVs: `carboniq_executive_summary.csv`, `rf_model_performance.csv`, `carbon_optimization_summary.csv`. Extracts the first row of each, splits model performance by `Data_Split` label, and returns a composite JSON object.

#### `/api/energy/workloads`
Applies up to 4 filters against `df_workloads`: `partition`, `job_type`, `is_anomaly`, and `sort_by`. Implements pagination via `skip`/`limit` (max 100 per page). The `sort_by` parameter is validated via a regex pattern to prevent injection: `^(actual_energy_joules|predicted_energy_joules|actual_emissions_kg)$`.

#### `/api/energy/distribution`
Computes a 10-bin log₁₀-scale histogram of `predicted_energy_joules` from `df_workloads`:
```python
log_vals = np.log10(vals)
edges    = np.linspace(min_log, max_log, n_bins + 1)
# Each bin: lo = 10**edges[i], hi = 10**edges[i+1]
```

#### `/api/anomalies/summary`
Groups anomalous rows by `(anomaly_type, anomaly_severity)`, counts, and calculates percentage of total workloads. Also groups by severity.

#### `/api/anomalies/workloads`
Filters `df_workloads` to `is_anomaly == 1`, then optionally by `anomaly_type` and `anomaly_severity`. Sorts by severity priority (CRITICAL → HIGH → MEDIUM → LOW → NORMAL) then by `actual_energy_joules` descending.

#### `/api/carbon/national-trend`
Reads `national_carbon_features.csv`, filters to `variable == 'CO2 intensity'`, sorts by date, returns selected columns.

#### `/api/carbon/state-comparison`
Reads `state_carbon_features.csv`, finds the latest date, selects top 20 states by CO₂ intensity.

#### `/api/reports/file/{filename}`
Serves PDF files with `Content-Disposition: inline` (not `attachment`), `X-Frame-Options: SAMEORIGIN`, and `Access-Control-Allow-Origin: *`. Path traversal is prevented by checking `os.path.abspath(filepath).startswith(os.path.abspath(REPORTS_DIR))`.

#### `/api/summary`
Aggregates data from 5+ CSVs and `df_workloads`. Runs partition groupby, anomaly groupby, and national trend first/last row extraction server-side to avoid multiple round trips from the client.

### 6.6 Error Handling

- Missing files → HTTP 404 with `{"error": "Dataset not available", "file": "relative/path.csv"}`.
- Missing columns → HTTP 500 with column name and file.
- Invalid parameters → FastAPI/Pydantic 422 Unprocessable Entity (automatic).
- Empty DataFrames (file exists but empty) → HTTP 404 with `{"error": "Dataset not loaded"}`.

---

## Chapter 7: Database / Dataset Implementation

CarbonIQ does not use a relational database. All persistent data is stored as CSV files. The SAS programs play the role of the data processing and transformation layer.

### 7.1 Primary Input Dataset

**File:** `data/processed/master_dataset_integrated.csv`  
**Rows:** 96,893  
**Columns:** 47  
**Produced by:** Member 1's preprocessing programs (Programs 1–6)

This is the foundational dataset, produced by joining DCGM GPU telemetry metrics (one row per GPU device per job) with Slurm scheduler job records (one row per job). Key columns:

| Column | Type | Unit | Description |
|---|---|---|---|
| `Node` | string | — | HPC compute node hostname (e.g., `r9170217-n750018`) |
| `energyconsumed_joules` | float | Joules | DCGM-measured GPU energy for this device instance |
| `powerusage_watts_avg` | float | Watts | Average GPU power draw during job |
| `powerusage_watts_max` | float | Watts | Peak power during job |
| `smutilization_pct_avg` | float | % | Average SM (Streaming Multiprocessor) utilization |
| `totalexecutiontime_sec` | float | seconds | Total GPU execution time |
| `id_job` | int64 | — | Slurm job ID |
| `gpu_id` | int | — | GPU device index (0-based, per node) |
| `cpus_req` | float | — | Number of CPUs requested by job |
| `partition` | string | — | Slurm partition (normal, gaia, test) |
| `job_type` | string | — | Scheduler job type (OTHER, LLSUB:BATCH, LLSUB:INTERACTIVE, LLMAPREDUCE:MAP) |
| `priority` | float | — | Slurm job priority |
| `gres_req` | string | — | Generic resource request (e.g., `gpu:volta:1`) |
| `gpu_count` | float | — | Number of GPUs allocated |
| `mem_req_kb` | float | KB | Memory requested (KB). Missing when unspecified. |
| `timelimit` | float | seconds | Job wall-time limit. 4294967295 = unspecified sentinel. |
| `time_start` / `time_end` | datetime | — | Job start/end timestamps |
| `mem_req_unspecified` | int | flag | 1 if memory not explicitly requested |

**Note on timestamps:** The dates in `time_start`/`time_end` show values from 1970. These are artefacts of the HPC export format and do not indicate incorrect data. The energy measurements themselves are valid.

### 7.2 ML Feature Datasets

**File:** `member_2_module_1_gpu_energy/01_data_preparation/ML_MODEL_READY.csv`  
**Rows:** 96,893  **Columns:** 15 (after imputation)

| Column | Type | Description |
|---|---|---|
| `id_job` | int | Slurm job ID (key) |
| `cpus_req` | int | CPUs requested |
| `partition` | string | Scheduler partition (nominal feature) |
| `priority` | int | Slurm priority |
| `job_type` | string | Job type (nominal feature) |
| `mem_req_kb` | float | Memory (KB). Missing when unspecified. |
| `target_energy` | float | Joules — the RF prediction target |
| `requested_gpu_count` | int | Extracted from `gres_req` |
| `memory_missing_flag` | int | 1 if `mem_req_unspecified` |
| `timelimit_unspecified` | int | 1 if timelimit = 4294967295 |
| `clean_timelimit` | float | Actual timelimit or null if unspecified |
| `log_energy` | float | `LOG(1 + target_energy)` — not used in final model |
| `data_split` | string | TRAIN / VALIDATION / TEST (70/15/15 by job ID) |
| `mem_req_kb_imp` | float | `mem_req_kb` imputed with training-set median |
| `clean_timelimit_imp` | float | `clean_timelimit` imputed with training-set median |

**Train/validation/test split (Program 5.sas):** Splits are assigned at the **job level** (not observation level), using `CALL STREAMINIT(20261114)` and `RAND("UNIFORM")`: `< 0.70` → TRAIN, `< 0.85` → VALIDATION, else → TEST.

### 7.3 RF Model Performance

**File:** `outputs/module_1_gpu_energy/rf_model_performance.csv`  
**Rows:** 2

| Data_Split | Observations | MAE | RMSE | R_Squared |
|---|---|---|---|---|
| VALIDATION | 14,744 | 84,720.99 J | 135,665.29 J | 0.3683 |
| TEST | 14,633 | 84,599.87 J | 135,612.20 J | 0.3533 |

**Interpretation:** R² ≈ 0.35 means the model explains approximately 35 % of the variance in GPU workload energy. The low R² is expected given that energy consumption spans approximately 4 orders of magnitude — from near-zero for failed or cancelled jobs to hundreds of thousands of Joules for large batch training jobs. RMSE of ~135,600 J is the benchmark threshold: residuals exceeding 3 × RMSE (406,836 J) are flagged as `PREDICTION_RESIDUAL_OUTLIER` anomalies.

### 7.4 Integrated Outputs

**File:** `outputs/carboniq_executive_summary.csv` — 1 row, 17 columns

| Column | Value | Unit |
|---|---|---|
| `total_unique_workloads` | 74,849 | jobs |
| `total_gpu_device_instances` | 96,893 | DCGM instances |
| `total_actual_energy_joules` | 9,566,449,316 | J |
| `total_actual_energy_kwh` | 2,657.35 | kWh |
| `total_predicted_energy_joules` | 9,510,078,130 | J |
| `total_predicted_energy_kwh` | 2,641.69 | kWh |
| `total_actual_emissions_kg` | 1,634.73 | kg CO₂ |
| `total_optimized_emissions_kg` | 1,471.25 | kg CO₂ |
| `total_emissions_saved_kg` | 163.47 | kg CO₂ |
| `pct_emissions_reduced` | 10.0 | % |
| `total_anomaly_detected_instances` | 28,887 | DCGM instances |
| `grid_carbon_intensity_factor` | 615.1726506 | gCO₂/kWh |

**File:** `outputs/carboniq_full_integrated_workload.csv` — 74,849 rows, 22 columns  
One row per unique Slurm job. Contains `is_anomaly`, `anomaly_type`, `anomaly_severity`, energy totals, and emissions.

**File:** `outputs/module_2_carbon_intelligence/gpu_emissions_summary.csv` — 1 row  
Job count: 91,899 (non-zero energy jobs only). Total energy: 2,657.35 kWh. Total emissions: 1,634.73 kg CO₂.

**File:** `data/processed/national_carbon_features.csv` — 83 rows  
Monthly India power sector CO₂ intensity from January 2019 to November 2025, with lag features (lag_1, lag_3, lag_6, lag_12), rolling means, and year-over-year change columns. Source: IEA data processed by Member 3.

**File:** `data/processed/state_carbon_features.csv` — 2,958 rows  
State-level CO₂ intensity for all Indian states, same date range, plus `national_intensity` and `state_national_difference` join columns.

### 7.5 Emissions Calculation

The emissions formula applied in `integration/carboniq_full_integration.sas` Section 4:

```
actual_energy_kwh = energyconsumed_joules / 3,600,000
actual_emissions_kg = (actual_energy_kwh × 615.1726506) / 1,000
```

This is the **Scope 2 market-based** method: grid consumption (kWh) × location-based average emission factor (gCO₂/kWh) ÷ 1,000 (to convert grams to kilograms).

The **optimized** scenario applies a 10 % efficiency multiplier:
```
optimized_energy_kwh = actual_energy_kwh × 0.90
optimized_emissions_kg = (optimized_energy_kwh × 615.1726506) / 1,000
```

The **temporal green shifting** scenario uses the minimum observed carbon intensity window (518.52 gCO₂/kWh):
```
shifted_emissions_kg = (actual_energy_kwh × 518.52) / 1,000
```

---

## Chapter 8: API Documentation

### Complete Endpoint Reference

| Endpoint | Method | Purpose | Query Params | Response |
|---|---|---|---|---|
| `/api/health` | GET | Backend + dataset status | — | `{status, version, datasets_loaded}` |
| `/api/overview` | GET | Aggregate executive KPIs | — | `{workloads, device_instances, actual_energy_kwh, predicted_energy_kwh, actual_emissions_kg, optimized_emissions_kg, emissions_saved_kg, anomaly_count, anomaly_pct, carbon_intensity, model_perf, optimization}` |
| `/api/energy/workloads` | GET | Paginated workload list | `skip`, `limit` (max 100), `partition`, `job_type`, `is_anomaly`, `sort_by` | `{total, skip, limit, items: WorkloadRow[]}` |
| `/api/energy/workloads/{job_id}` | GET | Device-level detail for one job | — | `{id_job, devices: []}` |
| `/api/energy/model-performance` | GET | RF validation + test metrics | — | `{rows: [{Data_Split, Observations, MAE, RMSE, R_Squared}], note}` |
| `/api/energy/distribution` | GET | Log-scale energy histogram | — | `{bins: [{range_label, min_j, max_j, count}], total, note}` |
| `/api/energy/by-partition` | GET | Energy aggregated by partition | — | `[{partition, count, avg_predicted_kwh, total_predicted_kwh, avg_actual_kwh, total_actual_kwh}]` |
| `/api/energy/by-jobtype` | GET | Energy aggregated by job type | — | Same structure as by-partition |
| `/api/anomalies/summary` | GET | Anomaly counts, types, severities | — | `{total_anomalies, total_workloads, anomaly_pct, by_type, by_severity}` |
| `/api/anomalies/workloads` | GET | Filtered anomalous workload list | `skip`, `limit`, `anomaly_type`, `anomaly_severity` | `{total, skip, limit, items}` |
| `/api/carbon/national-trend` | GET | India CO₂ intensity time series | — | `{rows: [{date, value, yoy_pct_change, rolling_mean_3, rolling_mean_12}], unit, source}` |
| `/api/carbon/state-comparison` | GET | Top 20 state intensities, latest date | — | `{date, states: [{state, state_code, value, national_intensity, state_national_difference}], unit}` |
| `/api/carbon/emissions-summary` | GET | Total recorded emissions summary | — | `{total_jobs_measured, total_energy_kwh, total_emissions_kg, avg_energy_kwh, avg_emissions_kg, carbon_intensity_g_kwh, note}` |
| `/api/carbon/optimization` | GET | 10% optimization scenario | — | `{energy_kwh, emissions_kg, optimized_energy_kwh, optimized_emissions_kg, energy_saved_kwh, emissions_saved_kg, pct_saved, label}` |
| `/api/carbon/model-comparison` | GET | Carbon forecasting model metrics | — | `{training: [{Model, RMSE, MAE, MSE}], validation: [...], note}` |
| `/api/sas/tables` | GET | SAS CAS table metadata | — | `[{tableName, rowCount, columnCount, engine, status}]` |
| `/api/reports` | GET | List of PDF reports in visualizations/ | — | `{reports: [{id, filename, title, description, size_kb, url}], total, directory}` |
| `/api/reports/file/{filename}` | GET | Serve PDF inline | — | PDF binary (Content-Disposition: inline) |
| `/api/summary` | GET | Full executive summary aggregate | — | `{generated_at, workloads, energy, emissions, optimization, anomalies, carbon_models, national_trend}` |

### Sample Request and Response

**Request:** `GET http://localhost:8000/api/overview`

**Response:**
```json
{
  "workloads": 74849,
  "device_instances": 96893,
  "actual_energy_kwh": 2657.3470322,
  "predicted_energy_kwh": 2641.6883693,
  "actual_emissions_kg": 1634.727217,
  "optimized_emissions_kg": 1471.254496,
  "emissions_saved_kg": 163.472722,
  "anomaly_count": 28887,
  "anomaly_pct": 38.59,
  "carbon_intensity": 615.1726506,
  "model_perf": {
    "val_mae": 84720.989167,
    "val_rmse": 135665.29332,
    "val_r2": 0.3682959933,
    "test_mae": 84599.870614,
    "test_rmse": 135612.20194,
    "test_r2": 0.3533482431
  },
  "optimization": {
    "energy_saved_kwh": 265.73470322,
    "emissions_saved_kg": 163.47272174,
    "pct_reduced": 10.0,
    "label": "ILLUSTRATIVE SCENARIO — 10% algorithmic efficiency improvement..."
  }
}
```

---

## Chapter 9: Frontend–Backend Integration

### 9.1 Communication Mechanism

The frontend communicates with the backend via standard browser `fetch` calls, routed through the Vite development server proxy. The proxy is configured in `vite.config.ts`:

```ts
proxy: {
  '/api': {
    target: 'http://127.0.0.1:8000',
    changeOrigin: false,
    secure: false,
  },
},
```

This proxy serves two purposes:
1. **CORS avoidance:** The browser sees all requests as going to `localhost:5173` (same origin), so the browser does not send a preflight CORS request. The FastAPI backend still has CORS middleware (`allow_origins=["*"]`), but the proxy makes cross-origin requests unnecessary.
2. **PDF iframe embedding:** The `<iframe src="/api/reports/file/...">` in `SasViyaStudio` uses a relative URL, making the PDF request same-origin. Without this proxy, browsers block cross-origin iframe PDF rendering even when the server sets `X-Frame-Options: SAMEORIGIN`.

For production builds, the proxy only applies to `npm run dev`. In production, an Nginx reverse proxy or similar must be configured to forward `/api/*` to the FastAPI backend.

### 9.2 API Call Patterns

All modules follow the same pattern:

```tsx
useEffect(() => {
  apiService.overview()
    .then(setData)
    .catch((e: Error) => setError(e.message))
    .finally(() => setLoading(false));
}, []);
```

Each section has independent error state, so a failure in one API call does not blank the entire page. The `mounted` guard prevents state updates after component unmount (important for React StrictMode double-mount):

```tsx
useEffect(() => {
  let mounted = true;
  apiService.reports()
    .then(res => { if (mounted) setReports(res.reports); })
    ...
  return () => { mounted = false; };
}, []);
```

### 9.3 Data Display Flow (End-to-End Example: Anomaly Detection)

1. User clicks "Anomaly Detection" tab → `App.tsx` sets `activeTab = 'anomalies'`.
2. React renders `<AnomalyDetectionModule />`.
3. `useEffect` fires → `apiService.anomalySummary()` → `GET /api/anomalies/summary`.
4. Vite proxy forwards request to `http://127.0.0.1:8000/api/anomalies/summary`.
5. FastAPI handler filters `df_workloads[df_workloads["is_anomaly"] == 1]`, groups by type+severity, returns JSON.
6. JSON is typed as `AnomalySummary` → React state `setSummary(data)`.
7. Component re-renders → `PieChart` and `BarChart` receive `pieData` and `severityData` derived from `summary`.
8. Second `useEffect` fires for the workload table → `apiService.anomalyWorkloads({limit: 50})` → table rows.

### 9.4 No Authentication

There is no authentication layer in the current implementation. All API endpoints are publicly accessible to anyone who can reach port 8000. The CORS wildcard confirms this is intentional for local academic use.

---

## Chapter 10: Feature-Wise Implementation

### 10.1 GPU Energy Prediction (Random Forest)

**Feature description:** Predict the energy consumption of a GPU workload from job metadata before or during execution.

**Files involved:**
- `Programs 1–6.sas` (Member 1) — feature preparation
- `member_2_module_1_gpu_energy/02_model_training/rf_model_training.sas` — training
- `member_2_module_1_gpu_energy/03_model_validation/rf_model_validation.sas` — evaluation
- `member_2_module_1_gpu_energy/04_model_scoring/rf_model_scoring.sas` — batch scoring
- `outputs/module_1_gpu_energy/rf_model_performance.csv` — results
- `backend/main.py` → `/api/energy/model-performance`
- `frontend/src/components/modules/EnergyIntelligenceModule.tsx`

**SAS Training Program:**
```sas
proc hpforest
    data=gpu.ML_MODEL_READY
    (where=(upcase(data_split)='TRAIN'))
    maxtrees=200
    maxdepth=20
    leafsize=1
    seed=12345;

    target target_energy / level=interval;

    input cpus_req requested_gpu_count
          mem_req_kb_imp priority clean_timelimit_imp
          / level=interval;

    input memory_missing_flag timelimit_unspecified
          job_type partition
          / level=nominal;

    id id_job;

    save file="/export/.../rf_model_raw_200.bin";
run;
```

**Model parameters:**
- Algorithm: Random Forest (PROC HPFOREST)
- Trees: 200
- Max depth: 20
- Leaf size: 1 (minimum observations per leaf)
- Seed: 12345 (reproducibility)
- Target: `target_energy` (Joules, continuous/interval)
- Interval features: `cpus_req`, `requested_gpu_count`, `mem_req_kb_imp`, `priority`, `clean_timelimit_imp`
- Nominal features: `memory_missing_flag`, `timelimit_unspecified`, `job_type`, `partition`

**Train/val/test split:** 70/15/15 at job level (not observation level). Jobs are split first, then all DCGM device instances for each job inherit the same split label.

**Validation metrics calculation** (from `rf_model_validation.sas`):
```sas
data work.errors;
    set &input;
    residual        = target_energy - P_target_energy;
    absolute_error  = abs(residual);
    squared_error   = residual**2;
run;

proc sql noprint;
    select mean(target_energy) into :actual_mean from work.errors;
quit;

/* R² = 1 - SS_res / SS_tot */
case
    when sum((target_energy-&actual_mean)**2)>0
    then 1-sum(squared_error)/sum((target_energy-&actual_mean)**2)
    else .
end as R_Squared
```

**Frontend execution flow:**
1. `EnergyIntelligenceModule` mounts → fires 4 parallel API calls.
2. `/api/energy/model-performance` reads `rf_model_performance.csv` → returns VALIDATION and TEST rows.
3. Component renders MAE, RMSE, R² KPI cards + amber note about variance.

### 10.2 Five-Rule Anomaly Detection Engine

**Feature description:** Flag GPU workloads with physically inconsistent or statistically outlying telemetry.

**Files involved:**
- `integration/carboniq_full_integration.sas` Section 3
- `outputs/carboniq_full_integrated_workload.csv` (columns: `is_anomaly`, `anomaly_type`, `anomaly_severity`)
- `backend/main.py` → `/api/anomalies/summary` and `/api/anomalies/workloads`
- `frontend/src/components/modules/AnomalyDetectionModule.tsx`

**The five rules (from integration.sas):**

| Rule | Condition | Type | Severity | Score |
|---|---|---|---|---|
| 1 | `actual_energy_joules = 0` AND `powerusage_watts_avg > 0` | `ZERO_ENERGY_ACTIVE_POWER` | HIGH | 85 |
| 2 | `energy_integral_diff > 100,000 J` (where integral = P_avg × t_exec) | `SENSOR_INTEGRAL_MISMATCH` | MEDIUM | 65 |
| 3 | `energy_abs_error_joules > 3 × 135,612.2 J = 406,836 J` | `PREDICTION_RESIDUAL_OUTLIER` | MEDIUM | 55 |
| 4 | `powerusage_watts_avg > 80` AND `avgsmutilization_pct < 1` AND `totalexecutiontime_sec > 300` | `ZOMBIE_IDLE_WORKLOAD` | CRITICAL | 95 |
| 5 | `actual_energy_joules > 0` AND `powerusage_watts_avg = 0` | `ZERO_POWER_POSITIVE_ENERGY` | LOW | 40 |

Rules are evaluated in priority order (highest first applies). The `anomaly_score` is an informational field (0–100) indicating anomaly confidence.

**Anomaly counts in the dataset:**
- SENSOR_INTEGRAL_MISMATCH: 16,986 (22.69 % of workloads)
- ZERO_ENERGY_ACTIVE_POWER: 2,614 (3.49 %)
- ZOMBIE_IDLE_WORKLOAD: 1,257 (1.68 %)
- PREDICTION_RESIDUAL_OUTLIER: 1,072 (1.43 %)

### 10.3 Scope 2 Emissions Calculation

**Feature description:** Convert recorded DCGM energy measurements into GHG emissions using the India national average grid carbon intensity.

**Files involved:**
- `member_3_module_2_carbon_intelligence/03_emissions_calculation/gpu_emissions_calculation.sas`
- `member_3_module_2_carbon_intelligence/05_optimization/carbon_optimization.sas`
- `integration/carboniq_full_integration.sas` Section 4
- `outputs/module_2_carbon_intelligence/gpu_emissions_summary.csv`
- `backend/main.py` → `/api/carbon/emissions-summary` and `/api/carbon/optimization`
- `frontend/src/components/modules/CarbonIntelligenceModule.tsx`, `OptimizationModule.tsx`

**Formula (SAS DATA step):**
```sas
energy_kwh = energyconsumed_joules / 3600000;
carbon_intensity = 615.1726506; /* gCO2/kWh — India national average */
emissions_kg = energy_kwh * carbon_intensity / 1000;
```

**Important limitation documented in the codebase:** Predicted-energy emissions are explicitly NOT calculated or displayed. The energy prediction model outputs are in Joules, but the unit has not been validated relative to the DCGM recorded values (e.g., whether the prediction captures peak, average, or total energy in a comparable way). The frontend shows an amber `AlertCircle` banner: *"Calculated from recorded DCGM energy measurements only. Predicted energy emissions are NOT shown."*

### 10.4 PDF Report Viewer

**Feature description:** Display SAS Visual Analytics PDF exports inside the application without requiring a live SAS server connection.

**Files involved:**
- `visualizations/GPU Energy Prediction Dashboard on 15 Nov 2026.pdf` (4.8 MB)
- `backend/main.py` → `/api/reports` + `/api/reports/file/{filename}`
- `frontend/src/components/modules/SasViyaStudio.tsx`
- `dashboard/frontend/vite.config.ts` (proxy config)

**Key implementation detail — inline Content-Disposition:**
The root cause of the PDF not displaying in the iframe was `FileResponse` defaulting to `Content-Disposition: attachment`. The fix:
```python
return FileResponse(
    filepath,
    media_type="application/pdf",
    headers={
        "Content-Disposition": f'inline; filename="{safe_name}"',
        "X-Frame-Options": "SAMEORIGIN",
        "Access-Control-Allow-Origin": "*",
    },
)
```

The iframe uses the relative proxy URL for same-origin embedding:
```tsx
const iframeSrc = selectedReport ? selectedReport.url : '';   // "/api/reports/file/..."
const pdfUrl    = selectedReport ? `${API_BASE}${selectedReport.url}` : ''; // for downloads
```

---

## Chapter 11: Security Implementation

### 11.1 Implemented Security Measures

**Path traversal prevention (implemented):**  
In `/api/reports/file/{filename}`:
```python
if not os.path.abspath(filepath).startswith(os.path.abspath(REPORTS_DIR)):
    raise HTTPException(status_code=403, detail="Access denied")
```
This prevents requests like `../backend/main.py` from escaping the `visualizations/` directory.

**Input validation on `sort_by` parameter (implemented):**  
The `sort_by` query parameter is validated via regex to prevent arbitrary column names from reaching the DataFrame:
```python
sort_by: Optional[str] = Query(None, pattern="^(actual_energy_joules|predicted_energy_joules|actual_emissions_kg)$")
```

**NaN/Inf sanitization (implemented):**  
The `_clean()` and `_to_records()` functions prevent raw floating-point special values from reaching JSON responses, which would cause serialization failures.

**FastAPI automatic input validation (implemented):**  
Query parameters with type annotations (`int`, `Optional[str]`) are validated by FastAPI's Pydantic dependency. Invalid types return HTTP 422.

### 11.2 Security Measures Not Implemented

| Measure | Status | Notes |
|---|---|---|
| Authentication | Not implemented | All endpoints are publicly accessible |
| Authorization / RBAC | Not implemented | No user roles |
| Rate limiting | Not implemented | No throttling on any endpoint |
| HTTPS | Not implemented | Dev server uses HTTP |
| CORS restriction | Not implemented | `allow_origins=["*"]` |
| API key / token | Not implemented | No auth tokens |
| Input sanitization (SQL/injection) | N/A | No SQL database |
| Secret management | N/A | No secrets — only public CSV data |
| Audit logging | Not implemented | Uvicorn access log only |

For an academic local deployment, the absence of authentication is acceptable. The application is not intended to be exposed to the public internet.

---

## Chapter 12: Testing and Debugging

### 12.1 Testing Approach

No automated test suite (no pytest, Vitest, or Cypress files) was found in the repository. All testing performed during development was manual.

**Manual API testing (implemented):** During development, every API endpoint was tested using PowerShell `Invoke-RestMethod` and .NET `HttpClient` calls:
```powershell
Invoke-RestMethod -Uri 'http://localhost:8000/api/health' -Method Get
```
Results were compared against CSV source values to verify correctness.

**TypeScript compilation check (implemented):** `npm run build` runs `tsc --noEmit` before the Vite build, catching type errors. The build was verified to pass with 0 errors.

**Manual browser testing (implemented):** Each frontend page was visually verified against the backend data. For example, the overview dashboard total emissions (1,634.73 kg) was compared against the `carboniq_executive_summary.csv` value.

### 12.2 Known Bugs Fixed During Development

| Bug | Root Cause | Fix |
|---|---|---|
| PDF not displaying in iframe | `FileResponse(filename=...)` sets `Content-Disposition: attachment` | Changed to explicit `Content-Disposition: inline` header |
| National trend endpoint returns 500 | Pandas 3.0 `NaN` values not cleaned before JSON serialization | Rewrote `_clean()` using `pd.NA` + `.astype(object)` |
| SAS Viya iframe blocked | Cross-origin iframe blocked by browser security | Added Vite proxy `/api → localhost:8000` |

### 12.3 Known Limitations

- **R² = 0.35** for the RF energy prediction model — expected given the 4-orders-of-magnitude energy variance, but limits the model's usefulness for per-workload prediction.
- **Anomaly count discrepancy:** `carboniq_executive_summary.csv` reports 28,887 `total_anomaly_detected_instances` (device-level), while `carboniq_full_integrated_workload.csv` aggregated to job level shows 21,929 anomalous workloads. The frontend consistently uses workload-level counts.
- **1970 timestamps:** Job time fields in the dataset show 1970 epoch dates, which are HPC export artefacts. Date-based filtering is not implemented because of this.
- **Carbon forecasting models not surfaced:** ARIMA, RF, and GB forecasting models are trained and exported, but their output forecasts are not visualized in the dashboard (only the training metrics are shown).

---

## Chapter 13: Installation and Execution Guide

### 13.1 Prerequisites

| Software | Version | Required for |
|---|---|---|
| Python | 3.10+ | FastAPI backend |
| Node.js | 18+ | React frontend |
| npm | 9+ | Frontend package management |
| Git | Any | Repository cloning |

### 13.2 Repository Setup

```bash
git clone <repository-url>
cd CarbonIQ-Repository
```

### 13.3 Backend Installation and Startup

```bash
# Install Python dependencies
pip install fastapi uvicorn pandas numpy

# Start the backend from the repository root
python -m uvicorn backend.main:app --port 8000 --host 127.0.0.1
```

The backend will start and load the two large DataFrames:
```
INFO: Application startup complete.
INFO: Uvicorn running on http://127.0.0.1:8000
```

Verify: `http://localhost:8000/api/health` → `{"status": "HEALTHY"}`

### 13.4 Frontend Installation and Startup

```bash
cd dashboard/frontend
npm install

# Development server (with proxy to backend)
npm run dev
```

The dev server starts on `http://localhost:5173`.

### 13.5 Production Build

```bash
cd dashboard/frontend
npm run build      # TypeScript check + Vite bundle
npm run preview    # Serve the dist/ build locally
```

The production build outputs to `dashboard/frontend/dist/`. For production deployment, configure a reverse proxy (e.g., Nginx) to serve the `dist/` folder and proxy `/api/*` to the FastAPI backend.

### 13.6 Running the SAS Pipeline

The SAS programs require SAS Viya 4 access. Run in order from the SAS environment at `vfl-071.engage.sas.com`:

```
1. Programs 1-6.sas              (Member 1 — data preprocessing)
2. member2_data_import.sas        (Member 2 — data import)
3. rf_model_training.sas          (Member 2 — train RF model)
4. rf_model_validation.sas        (Member 2 — evaluate model)
5. rf_model_scoring.sas           (Member 2 — score full dataset)
6. import_datasets.sas            (Member 3 — import carbon data)
7. carbon_trend_analysis.sas      (Member 3 — trend analysis)
8. gpu_emissions_calculation.sas  (Member 3 — emissions)
9. gradient_boosting_model.sas    (Member 3 — GB model)
10. carbon_optimization.sas       (Member 3 — optimization)
11. carboniq_full_integration.sas (Master — final integration)
```

The exported CSVs in `outputs/` and `data/processed/` are already committed to the repository, so the FastAPI backend works without re-running the SAS pipeline.

---

## Chapter 14: Challenges and Limitations

### 14.1 Technical Challenges

**Unit ambiguity in energy predictions:** The RF model's target (`target_energy`, `P_target_energy`) is in Joules as measured by DCGM. However, the relationship between these Joule values and the kWh conversions used in emissions calculations required careful explicit documentation. The integration program explicitly avoids computing emissions from predicted energy until this is validated.

**Cross-origin PDF embedding:** The initial SAS Visual Analytics integration attempt used live SAS Viya embedding (`authenticationType="guest"`). This failed because SAS Viya's server-side session management requires cookies that the browser will not forward in a cross-origin context. The solution was to switch to static PDF exports. The PDF iframe cross-origin issue was separately resolved by the Vite proxy.

**Pandas 3.0 NaN serialisation:** Pandas 3.0 changed behaviour around NA handling. The `_clean()` function required a specific workaround using `pd.NA` and `.astype(object)` to handle all NaN/Inf types correctly.

**R² = 0.35:** The energy prediction model's accuracy is limited. GPU workload energy spans from 0 J (cancelled jobs) to 528,000 J (heavy batch jobs), a range of approximately 10⁵. A single-target regression model struggles with this variance without log-transform or multi-stratum training.

### 14.2 Implementation Limitations

- No real-time data ingestion — the dataset is a static historical snapshot.
- No user-specific views or access control.
- The 10 % optimization saving is completely illustrative — no algorithmic optimisation has actually been applied to the cluster.
- The temporal green-shifting scenario uses a fixed minimum intensity value (518.52 gCO₂/kWh) rather than actual time-of-day scheduling.
- Carbon forecasting outputs (ARIMA forecasts, model predictions) are computed in SAS but not surfaced in the frontend.
- The 3D data centre geometry (8 racks, DGX H100 nodes) is illustrative and not derived from the actual cluster topology.

### 14.3 Performance Considerations

- `df_workloads` (74,849 rows) and `df_details` (96,893 rows) are loaded into memory at startup. DataFrame filtering operations are synchronous and run in the main thread. For large query volumes, this would be a bottleneck.
- The distribution endpoint recomputes log-scale bins on every request rather than caching them.
- The Vite production bundle includes Three.js (1,073 KB gzipped: 309 KB), which is the dominant bundle size contributor.

---

## Chapter 15: Future Scope

### 15.1 Real-Time Data Integration

Replace static CSV imports with a live DCGM streaming ingestion pipeline (e.g., DCGM Exporter → Prometheus → backend). This would enable the KPI cards to show genuinely live values.

### 15.2 Improved Energy Prediction Model

- Log-transform the `target_energy` target to stabilize variance across orders of magnitude.
- Train separate models per job type (e.g., one model for LLSUB:BATCH, another for OTHER).
- Experiment with gradient boosting (which outperformed RF on the carbon forecasting task) as an alternative energy prediction model.

### 15.3 Carbon Forecasting Dashboard

Surface the ARIMA, RF, and GB model forecasts on the Carbon Intelligence page. The SAS programs already produce `arima_forecast.sas7bdat` and model comparison CSVs — a new frontend component and additional backend endpoint would complete this feature.

### 15.4 User Authentication

Implement JWT-based authentication so users can log in and see only their own workloads' energy and emissions. This would require a user database (e.g., SQLite or PostgreSQL) and a login flow.

### 15.5 Live SAS Viya Connection

Add an optional mode where the application queries SAS Viya CAS tables directly (instead of static CSVs) if a valid SAS Viya session is available. The backend could implement a SAS Viya REST client that falls back to CSV mode when the server is unreachable.

### 15.6 Per-Workload Energy Budget

Allow HPC users to set a per-job energy budget before submitting. The prediction model could estimate whether a job will exceed its budget based on its feature profile (CPUs, GPUs, memory, time limit).

### 15.7 Automated Report Generation

Implement a scheduled job that runs the SAS integration pipeline on new DCGM exports and auto-generates a weekly PDF report, distributing it to cluster administrators.

---

## Chapter 16: Conclusion

CarbonIQ is a complete, data-driven academic project that successfully integrates GPU telemetry, HPC job scheduling data, machine-learning energy prediction, Scope 2 carbon accounting, and anomaly detection into a single interactive web dashboard.

**What was actually built:**

The SAS analytics layer spans 20+ SAS programs across three modules. Member 1's preprocessing pipeline (Programs 1–6) produced a merged 96,893-row dataset. Member 2's Random Forest model (200 trees, PROC HPFOREST) achieved Test R² = 0.35 on 14,633 test observations, with MAE = 84,600 J. Member 3's carbon module computed 1,634.73 kg of Scope 2 CO₂ from 2,657.35 kWh of recorded energy using the India national average intensity of 615.17 gCO₂/kWh, and trained ARIMA, Random Forest, and Gradient Boosting models on 83 months of IEA carbon intensity data. The master integration program assembled all outputs into three final CSVs, detecting 21,929 anomalous workloads across 5 rule types.

The FastAPI backend serves 19 REST endpoints, loading 74,849 workload rows and 96,893 device-instance rows at startup. The React TypeScript frontend provides 8 navigation tabs with charts (bar, line, pie, radar, histogram), interactive filters, a 3D GPU data centre digital twin built in Three.js, an inline PDF viewer for SAS Visual Analytics exports, and an executive summary page that aggregates all modules.

**Key architectural decision:** The decoupled design — SAS analytics produces CSV exports; FastAPI reads CSVs; React consumes the API — makes the application completely functional as a standalone local application without any live SAS Viya connection. This was the correct architectural choice for an academic project where the SAS environment may not always be accessible during demonstrations.

**Honest assessment of limitations:** The R² of 0.35 for the energy prediction model is low but physically expected given 4-orders-of-magnitude energy variance. The 10 % optimization scenario is explicitly labelled illustrative throughout the codebase. Predicted-energy emissions are deliberately excluded until the unit relationship is validated. These are not oversights but deliberate documentation of the system's honest capabilities.

---

*This report was generated from live repository inspection. All technical details, file paths, row counts, column names, model metrics, and code snippets are based on the actual source files at the time of inspection.*
