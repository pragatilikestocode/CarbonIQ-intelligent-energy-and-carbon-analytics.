/**
 * CarbonIQ API Service
 * Typed fetch wrapper for all backend endpoints.
 *
 * The API base URL is environment-driven:
 *   - Development:      VITE_API_BASE unset → same-origin `/api` via the Vite proxy.
 *   - Production:      set VITE_API_BASE to the backend origin in Vercel.
 * No hardcoded localhost URLs.
 */

function normalizeApiBase(value: string | undefined): string {
  const configuredBase = value?.trim();
  if (!configuredBase) return '';

  const withoutApiSuffix = configuredBase
    .replace(/\/+$/, '')
    .replace(/(?:\/api)+$/i, '');
  let url: URL;
  try {
    url = new URL(withoutApiSuffix);
  } catch {
    throw new Error('VITE_API_BASE must be an absolute backend URL, such as https://your-service.onrender.com');
  }

  if (!['http:', 'https:'].includes(url.protocol) || url.pathname !== '/' || url.search || url.hash) {
    throw new Error('VITE_API_BASE must be a backend origin without a path, query, or fragment');
  }
  return url.origin;
}

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE);

export interface OverviewData {
  workloads: number;
  device_instances: number;
  actual_energy_kwh: number;
  predicted_energy_kwh: number;
  actual_emissions_kg: number;
  optimized_emissions_kg: number;
  emissions_saved_kg: number;
  anomaly_count: number;
  anomaly_device_instances: number;
  anomaly_pct: number;
  carbon_intensity: number;
  model_perf: {
    val_mae: number | null; val_rmse: number | null; val_r2: number | null;
    test_mae: number | null; test_rmse: number | null; test_r2: number | null;
  };
  optimization: { energy_saved_kwh: number; emissions_saved_kg: number; pct_reduced: number; label: string };
}

export interface WorkloadRow {
  id_job: number; partition: string; job_type: string; priority: number;
  cpus_req: number; nodes_alloc: number; total_gpus_allocated: number;
  totalexecutiontime_sec: number; powerusage_watts_avg: number;
  actual_energy_joules: number; actual_energy_kwh: number;
  predicted_energy_joules: number; predicted_energy_kwh: number;
  actual_emissions_kg: number; actual_emissions_tonnes: number;
  is_anomaly: number; anomaly_type: string; anomaly_severity: string;
}

export interface WorkloadListResponse { total: number; skip: number; limit: number; items: WorkloadRow[]; }
export interface AnomalySummary {
  total_anomalies: number; total_workloads: number; anomaly_pct: number;
  total_anomaly_device_instances: number | null;
  by_type: Array<{ type: string; count: number; severity: string; pct: number }>;
  by_severity: Array<{ severity: string; count: number; pct: number }>;
  rules: Array<{ code: string; description: string; count: number; pct_of_anomalies: number }>;
  ground_truth_note: string;
}
export interface CarbonTrendRow { date: string; value: number; yoy_pct_change: number | null; rolling_mean_3: number | null; rolling_mean_12: number | null; year: number; month: number; }
export interface CarbonTrendResponse { rows: CarbonTrendRow[]; unit: string; source: string; }
export interface EmissionsSummary { total_jobs_measured: number; total_energy_kwh: number; total_emissions_kg: number; avg_energy_kwh: number; avg_emissions_kg: number; carbon_intensity_g_kwh: number; note: string; }
export interface OptimizationData { energy_kwh: number; emissions_kg: number; optimized_energy_kwh: number; optimized_emissions_kg: number; energy_saved_kwh: number; emissions_saved_kg: number; pct_saved: number; label: string; }
export interface DistributionBin { range_label: string; min_j: number; max_j: number; count: number; }
export interface DistributionResponse { bins: DistributionBin[]; total: number; note: string; }
export interface PartitionStat { partition: string; count: number; avg_predicted_kwh: number; total_predicted_kwh: number; avg_actual_kwh: number; total_actual_kwh: number; }
export interface JobTypeStat { job_type: string; count: number; avg_predicted_kwh: number; total_predicted_kwh: number; avg_actual_kwh: number; total_actual_kwh: number; }
export interface ModelPerfRow { Data_Split: string; Observations: number; MAE: number; RMSE: number; R_Squared: number; }
export interface ModelPerfResponse { rows: ModelPerfRow[]; note: string; }

export interface EnergyEvaluation {
  metrics: {
    observations: number; mae_j: number; mse_j?: number; rmse_j: number; r2: number;
    median_abs_error_j: number; p90_abs_error_j: number;
  };
  scatter: Array<{ actual_j: number; predicted_j: number }>;
  scatter_total: number;
  residual_histogram: Array<{ bin_start_j: number; bin_end_j: number; count: number }>;
  error_by_energy_band: Array<{ band: string; count: number; mae_j: number; rmse_j: number; mean_pct_error: number }>;
  experiment_comparison: Array<Record<string, unknown>>;
  note: string;
}

export interface TwinRack {
  rack_id: string; node_count: number;
  avg_power_watts: number | null; max_power_watts: number | null;
  avg_sm_util_pct: number | null;
  total_actual_kwh: number | null; total_predicted_kwh: number | null;
  anomaly_count: number; note: string;
}
export interface TwinRacksResponse { racks: TwinRack[]; temperature_available: boolean; note: string; }

export interface SystemHealthResponse {
  status: string;
  checks: Record<string, { status: string; detail: string }>;
  latest_refresh_utc: string | null;
  version: string;
}

export interface CiCdWorkflowRun {
  id?: number;
  name?: string;
  branch?: string;
  event?: string;
  status?: string;
  conclusion?: string | null;
  created_at?: string;
  updated_at?: string;
  html_url?: string;
}

export interface CiCdResponse {
  configured: boolean;
  repo?: string | null;
  actions_url?: string;
  status: string;
  overall_status?: string;
  detail?: string;
  local_workflows?: string[];
  remote_workflows?: string[];
  backend_workflow?: CiCdWorkflowRun | null;
  frontend_workflow?: CiCdWorkflowRun | null;
  latest_run?: CiCdWorkflowRun;
  last_success?: CiCdWorkflowRun | null;
  recent_runs?: CiCdWorkflowRun[];
}

export interface DatasetsResponse {
  datasets: Array<{ name: string; category: string; rows: number | null; source: string }>;
  pdf_reports: number;
}

export interface CarbonForecastResponse {
  history: Array<{ date: string; actual: number | null; predicted: number | null; kind: string }>;
  forecast: Array<{ date: string; actual: number; predicted: number; lower: number | null; upper: number | null; kind: string; unit?: string }>;
  unit: string;
  note: string;
}

export interface StateRow { state: string; state_code: string; value: number; national_intensity: number | null; state_national_difference: number | null; }
export interface CarbonStateResponse { date: string; states: StateRow[]; unit: string; }
export interface PdfReport {
  id: string; filename: string; title: string; description: string;
  size_bytes: number; size_kb: number; url: string;
}
export interface ReportsResponse { reports: PdfReport[]; total: number; directory: string; }

export interface ExecutiveSummary {
  generated_at: string;
  workloads: { unique_jobs: number; device_instances: number };
  energy: {
    actual_kwh: number; predicted_kwh: number; avg_predicted_j: number;
    rf_test_mae_j: number | null; rf_test_rmse_j: number | null;
    rf_test_r2: number | null; rf_val_r2: number | null; rf_test_obs: number | null;
    by_partition: Array<{ partition: string; count: number; total_actual_kwh: number }>;
  };
  emissions: {
    total_actual_kg: number; total_actual_tonnes: number;
    avg_per_job_kg: number; carbon_intensity_g_kwh: number; source: string;
  };
  optimization: {
    baseline_energy_kwh: number; scenario_energy_kwh: number; energy_saved_kwh: number;
    baseline_emissions_kg: number; scenario_emissions_kg: number;
    emissions_saved_kg: number; pct_saved: number; label: string;
  };
  anomalies: { total: number; pct: number; by_type: Array<{ anomaly_type: string; anomaly_severity: string; count: number }> };
  carbon_models: Array<{ Model: string; RMSE: number; MAE: number; MSE: number }>;
  national_trend: { first_date: string; first_value: number; last_date: string; last_value: number; total_months: number; unit: string };
}

export type EvalSplitKey = 'TRAIN' | 'VALIDATION' | 'TEST';

export interface EnergySplitMetrics {
  observations: number;
  mae_j: number;
  mse_j: number;
  rmse_j: number;
  r2: number;
  mape_ge1kj_pct?: number | null;
  mape_excluded_lt1kj?: number;
}

export interface EnergySplitPayload {
  metrics: EnergySplitMetrics;
  scatter: Array<{ actual_j: number; predicted_j: number }>;
  ordered_trend: Array<{ order: number; id_job: number; actual_j: number; predicted_j: number; residual_j: number }>;
  residual_histogram: Array<{ bin_start_j: number; bin_end_j: number; bin_mid_j: number; count: number }>;
}

export interface CarbonSplitMetrics {
  observations: number;
  mae: number;
  mse: number;
  rmse: number;
  r2: number;
  mape: number;
}

export interface CarbonSplitPayload {
  metrics: CarbonSplitMetrics | null;
  scatter: Array<{ date: string; actual: number; predicted: number }>;
  ordered_trend: Array<{ date: string; actual: number; predicted: number; lower: number | null; upper: number | null; residual: number }>;
  residual_histogram: Array<{ bin_start: number; bin_end: number; bin_mid: number; count: number }>;
}

export interface FeatureImportanceRow {
  feature: string;
  mdi_importance: number;
  perm_importance_rmse_j?: number;
  perm_std_rmse_j?: number;
  perm_importance_rmse?: number;
  perm_std_rmse?: number;
  model: string;
  importance_method: string;
}

export interface ModelPerformanceOverview {
  energy: {
    current_model: {
      model: string;
      version?: string;
      config?: string;
      test_mae_j: number;
      test_mse_j?: number;
      test_rmse_j: number;
      test_r2: number;
      test_observations?: number;
      evaluation_timestamp?: string;
      features?: string;
      model_file?: string;
    };
    train_metrics?: EnergySplitMetrics | null;
    val_metrics?: EnergySplitMetrics | null;
    test_metrics?: EnergySplitMetrics | null;
    baseline_sas_exported?: { val_mae_j?: number; val_rmse_j?: number; val_r2?: number; test_mae_j?: number; test_rmse_j?: number; test_r2?: number } | null;
    improvement_over_sas_baseline?: { mae_reduction_j: number; rmse_reduction_j: number; rmse_reduction_pct: number; r2_gain: number } | null;
    improvement_over_round2?: { mae_reduction_j: number; rmse_reduction_j: number; r2_gain: number } | null;
    mape_note?: string;
    comparison: Array<Record<string, unknown> & {
      model: string;
      model_version?: string;
      round?: number;
      train_mae_j?: number | null;
      train_rmse_j?: number | null;
      train_r2?: number | null;
      val_mae_j?: number | null;
      val_rmse_j: number | null;
      val_r2?: number | null;
      test_mae_j: number | null;
      test_rmse_j: number | null;
      test_r2: number | null;
      selected?: string;
    }>;
    scatter: Array<{ actual_j: number; predicted_j: number }>;
    residual_histogram: Array<{ bin_start_j?: number; bin_end_j?: number; bin_mid_j: number; count: number }>;
    error_by_band: Array<{ band: string; count: number; mae_j: number; rmse_j: number }>;
    splits?: Partial<Record<EvalSplitKey, EnergySplitPayload>>;
    feature_importance?: FeatureImportanceRow[];
    feature_importance_method?: string;
    x_axis_trend_note?: string;
    note: string;
  };
  carbon: {
    current_model: {
      model: string;
      version?: string;
      config?: string;
      test_rmse: number;
      test_mae: number;
      test_mse?: number;
      test_r2: number;
      test_mape: number;
      test_observations?: number;
      evaluation_timestamp?: string;
      interval_q10: number;
      interval_q90: number;
      interval_coverage_pct: number;
      model_file?: string;
    };
    train_metrics?: CarbonSplitMetrics | null;
    val_metrics?: CarbonSplitMetrics | null;
    test_metrics?: CarbonSplitMetrics | null;
    v3_baseline_test?: { model: string; test_rmse: number; test_mae: number; test_r2: number } | null;
    improvement_over_v3?: { rmse_reduction: number; mae_reduction: number; r2_gain: number } | null;
    comparison: Array<Record<string, unknown> & {
      model: string;
      model_version?: string;
      train_rmse?: number | null;
      train_mae?: number | null;
      train_r2?: number | null;
      val_rmse: number | null;
      val_mae?: number | null;
      val_r2?: number | null;
      cv_rmse_mean?: number | null;
      test_rmse: number | null;
      test_mae?: number | null;
      test_r2: number | null;
      test_mape?: number | null;
      selected?: string;
    }>;
    forecast: Array<{
      date: string; actual: number; predicted: number;
      lower: number | null; upper: number | null; kind: string; split?: EvalSplitKey;
    }>;
    splits?: Partial<Record<EvalSplitKey, CarbonSplitPayload>>;
    feature_importance?: FeatureImportanceRow[];
    feature_importance_method?: string;
    x_axis_trend_note?: string;
    note: string;
  };
  anomaly: {
    total_anomalous_workloads: number; total_workloads: number; anomaly_pct_workloads: number;
    by_type: Array<{ anomaly_type: string; anomaly_severity: string; count: number }>;
    by_severity: Array<{ anomaly_severity: string; count: number }>;
    ground_truth_note: string;
  };
}

function buildUrl(path: string, params?: Record<string, string | number | boolean | undefined | null>): string {
  const baseUrl = API_BASE ? `${API_BASE}/` : window.location.origin;
  const url = new URL(path, baseUrl);
  if (params) Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null) url.searchParams.set(k, String(v)); });
  return url.toString();
}

async function apiFetch<T>(url: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, { signal: AbortSignal.timeout(20000) });
  } catch (error) {
    const reason = error instanceof Error ? error.message : String(error);
    const message = `Unable to reach API at ${url}: ${reason}`;
    console.error(`[CarbonIQ API] ${message}`, error);
    throw new Error(message);
  }

  if (!response.ok) {
    const body = await response.text().catch(() => '');
    let detail = body.slice(0, 200);
    try {
      const parsed = JSON.parse(body) as { detail?: unknown; error?: unknown };
      const apiDetail = parsed.detail ?? parsed.error;
      if (typeof apiDetail === 'string') detail = apiDetail;
      else if (apiDetail !== undefined) detail = JSON.stringify(apiDetail).slice(0, 200);
    } catch {
      // Keep the response text when the server does not return JSON.
    }
    const message = `API ${response.status} ${response.statusText}${detail ? `: ${detail}` : ''}`;
    console.error(`[CarbonIQ API] ${url} — ${message}`);
    throw new Error(message);
  }

  try {
    return await response.json() as T;
  } catch (error) {
    const reason = error instanceof Error ? error.message : String(error);
    const message = `Invalid JSON response from API at ${url}: ${reason}`;
    console.error(`[CarbonIQ API] ${message}`, error);
    throw new Error(message);
  }
}

export const apiService = {
  health: () => apiFetch<Record<string, unknown>>(buildUrl('/api/health')),
  overview: () => apiFetch<OverviewData>(buildUrl('/api/overview')),
  systemHealth: () => apiFetch<SystemHealthResponse>(buildUrl('/api/system/health')),
  ciCd: () => apiFetch<CiCdResponse>(buildUrl('/api/system/ci-cd')),
  datasets: () => apiFetch<DatasetsResponse>(buildUrl('/api/system/datasets')),
  energyWorkloads: (p?: Record<string, string | number | undefined | null>) => apiFetch<WorkloadListResponse>(buildUrl('/api/energy/workloads', p)),
  energyModelPerformance: () => apiFetch<ModelPerfResponse>(buildUrl('/api/energy/model-performance')),
  energyEvaluation: (sample = 2000) => apiFetch<EnergyEvaluation>(buildUrl('/api/energy/model-evaluation', { sample })),
  energyDistribution: () => apiFetch<DistributionResponse>(buildUrl('/api/energy/distribution')),
  energyByPartition: () => apiFetch<PartitionStat[]>(buildUrl('/api/energy/by-partition')),
  energyByJobType: () => apiFetch<JobTypeStat[]>(buildUrl('/api/energy/by-jobtype')),
  anomalySummary: () => apiFetch<AnomalySummary>(buildUrl('/api/anomalies/summary')),
  anomalyWorkloads: (p?: Record<string, string | number | undefined | null>) => apiFetch<WorkloadListResponse>(buildUrl('/api/anomalies/workloads', p)),
  carbonNationalTrend: () => apiFetch<CarbonTrendResponse>(buildUrl('/api/carbon/national-trend')),
  carbonStateComparison: () => apiFetch<CarbonStateResponse>(buildUrl('/api/carbon/state-comparison')),
  carbonEmissionsSummary: () => apiFetch<EmissionsSummary>(buildUrl('/api/carbon/emissions-summary')),
  carbonOptimization: () => apiFetch<OptimizationData>(buildUrl('/api/carbon/optimization')),
  carbonModelComparison: () => apiFetch<{ training: Record<string, unknown>[]; validation: Record<string, unknown>[]; experiments: Record<string, unknown>[]; note: string }>(buildUrl('/api/carbon/model-comparison')),
  carbonForecast: () => apiFetch<CarbonForecastResponse>(buildUrl('/api/carbon/forecast')),
  twinRacks: () => apiFetch<TwinRacksResponse>(buildUrl('/api/twin/racks')),
  reports: () => apiFetch<ReportsResponse>(buildUrl('/api/reports')),
  summary: () => apiFetch<ExecutiveSummary>(buildUrl('/api/summary')),
  overviewModelPerformance: () => apiFetch<ModelPerformanceOverview>(buildUrl('/api/overview/model-performance')),
};

/** Absolute URL for direct links (e.g. PDF download) — resolves relative API paths. */
export function absoluteApiUrl(path: string): string {
  if (/^https?:\/\//.test(path)) return path;
  const baseUrl = API_BASE ? `${API_BASE}/` : window.location.origin;
  return new URL(path, baseUrl).toString();
}
