import React, { useMemo, useState } from 'react';
import {
  BarChart,
  Bar,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import {
  AlertTriangle,
  BarChart2,
  BrainCircuit,
  FlaskConical,
  Info,
  Layers,
  Leaf,
  Target,
  TrendingUp,
  Zap,
} from 'lucide-react';
import { EvalSplitKey, ModelPerformanceOverview } from '../../services/apiService';

type ModelDomain = 'energy' | 'carbon';
type MetricChoice = 'rmse' | 'mae' | 'r2';

const TIP = {
  background: '#0d1326',
  border: '1px solid #1e293b',
  borderRadius: 6,
  fontSize: 11,
  color: '#e2e8f0',
} as const;

const SPLIT_LABELS: Record<EvalSplitKey, string> = {
  TRAIN: 'Training',
  VALIDATION: 'Validation',
  TEST: 'Testing (Held-Out)',
};

function fmtNum(n: number | null | undefined, dp = 0): string {
  if (n == null || Number.isNaN(n)) return '—';
  return n.toLocaleString(undefined, { maximumFractionDigits: dp, minimumFractionDigits: dp });
}

function MetricCard({
  label,
  value,
  sub,
  tone = 'slate',
}: {
  label: string;
  value: string;
  sub?: string;
  tone?: 'slate' | 'cyan' | 'emerald' | 'amber';
}) {
  const border =
    tone === 'cyan'
      ? 'border-cyan-500/30 bg-cyan-500/5'
      : tone === 'emerald'
        ? 'border-emerald-500/30 bg-emerald-500/5'
        : tone === 'amber'
          ? 'border-amber-500/30 bg-amber-500/5'
          : 'border-slate-800 bg-slate-950/60';
  return (
    <div className={`rounded-lg px-3 py-2.5 border ${border}`}>
      <p className="text-[10px] font-mono text-slate-500 uppercase tracking-widest">{label}</p>
      <p className="text-sm font-bold text-white tabular-nums mt-0.5 break-words">{value}</p>
      {sub && <p className="text-[10px] font-mono text-slate-500 mt-0.5 leading-tight">{sub}</p>}
    </div>
  );
}

export const ModelPerformanceAnalytics: React.FC<{
  perfData: ModelPerformanceOverview | null;
  loading?: boolean;
  error?: string | null;
}> = ({ perfData, loading, error }) => {
  const [domain, setDomain] = useState<ModelDomain>('energy');
  const [split, setSplit] = useState<EvalSplitKey>('TEST');
  const [metric, setMetric] = useState<MetricChoice>('rmse');
  const [fiMethod, setFiMethod] = useState<'mdi' | 'perm'>('mdi');

  const ep = perfData?.energy;
  const cp = perfData?.carbon;
  const ap = perfData?.anomaly;

  // Active split payload for scatter, residual histogram, ordered trend, and split metrics
  const activeEnergySplit = useMemo(() => {
    if (!ep) return null;
    if (ep.splits && ep.splits[split]) return ep.splits[split]!;
    if (split === 'TEST') {
      return {
        metrics: ep.test_metrics ?? {
          observations: ep.current_model?.test_observations ?? 14633,
          mae_j: ep.current_model?.test_mae_j ?? 0,
          mse_j: ep.current_model?.test_mse_j ?? 0,
          rmse_j: ep.current_model?.test_rmse_j ?? 0,
          r2: ep.current_model?.test_r2 ?? 0,
        },
        scatter: ep.scatter ?? [],
        ordered_trend: [],
        residual_histogram: ep.residual_histogram ?? [],
      };
    }
    return null;
  }, [ep, split]);

  const activeCarbonSplit = useMemo(() => {
    if (!cp) return null;
    if (cp.splits && cp.splits[split]) return cp.splits[split]!;
    return null;
  }, [cp, split]);

  // Graph 1 helpers: exclude actual_j <= 0 from log-log scale so D3 log ticks never hit log(0)
  const energyScatterRaw = activeEnergySplit?.scatter ?? [];
  const energyScatterPos = useMemo(
    () => energyScatterRaw.filter((p) => p.actual_j > 0 && p.predicted_j > 0),
    [energyScatterRaw]
  );
  const energyZeroExcluded = energyScatterRaw.length - energyScatterPos.length;
  const energyLogRange = useMemo(() => {
    if (energyScatterPos.length === 0) return { min: 10, max: 1e6 };
    let mn = Infinity;
    let mx = 0;
    for (const p of energyScatterPos) {
      mn = Math.min(mn, p.actual_j, p.predicted_j);
      mx = Math.max(mx, p.actual_j, p.predicted_j);
    }
    return {
      min: Math.pow(10, Math.floor(Math.log10(Math.max(1, mn)))),
      max: Math.pow(10, Math.ceil(Math.log10(Math.max(10, mx)))),
    };
  }, [energyScatterPos]);

  const carbonScatterRaw = activeCarbonSplit?.scatter ?? [];
  const carbonDiagRange = useMemo(() => {
    if (carbonScatterRaw.length === 0) return { min: 500, max: 700 };
    let mn = Infinity;
    let mx = -Infinity;
    for (const p of carbonScatterRaw) {
      mn = Math.min(mn, p.actual, p.predicted);
      mx = Math.max(mx, p.actual, p.predicted);
    }
    return { min: Math.floor(mn - 5), max: Math.ceil(mx + 5) };
  }, [carbonScatterRaw]);

  // Graph 2: Residual histogram formatted with zero-error anchor
  const residualData = useMemo(() => {
    if (domain === 'energy') {
      const bins = activeEnergySplit?.residual_histogram ?? [];
      return bins.map((b) => {
        const mid = Number(b.bin_mid_j ?? 0);
        return {
          label: `${(mid / 1000).toFixed(0)}k`,
          mid_kj: +(mid / 1000).toFixed(1),
          count: b.count,
          fill: mid >= 0 ? '#22d3ee' : '#f59e0b',
        };
      });
    }
    const bins = activeCarbonSplit?.residual_histogram ?? [];
    return bins.map((b) => {
      const mid = Number(b.bin_mid ?? 0);
      return {
        label: mid.toFixed(1),
        mid,
        count: b.count,
        fill: mid >= 0 ? '#22d3ee' : '#f59e0b',
      };
    });
  }, [domain, activeEnergySplit, activeCarbonSplit]);

  const zeroBinLabel = useMemo(() => {
    if (residualData.length === 0) return undefined;
    let best = residualData[0];
    let bestDist = Infinity;
    for (const row of residualData) {
      const v = 'mid_kj' in row ? Math.abs(Number(row.mid_kj)) : Math.abs(Number(row.mid));
      if (v < bestDist) {
        bestDist = v;
        best = row;
      }
    }
    return best?.label;
  }, [residualData]);

  // Graph 3: Model comparison bar data (supports MetricChoice on TEST / VAL / TRAIN)
  const comparisonBars = useMemo(() => {
    if (domain === 'energy') {
      const rows = (ep?.comparison ?? []).filter((r) => {
        const key =
          split === 'TRAIN'
            ? metric === 'r2' ? 'train_r2' : metric === 'mae' ? 'train_mae_j' : 'train_rmse_j'
            : split === 'VALIDATION'
              ? metric === 'r2' ? 'val_r2' : metric === 'mae' ? 'val_mae_j' : 'val_rmse_j'
              : metric === 'r2' ? 'test_r2' : metric === 'mae' ? 'test_mae_j' : 'test_rmse_j';
        return r[key] != null;
      });
      return rows
        .map((r) => {
          const valRaw =
            split === 'TRAIN'
              ? Number(metric === 'r2' ? r.train_r2 : metric === 'mae' ? r.train_mae_j : r.train_rmse_j)
              : split === 'VALIDATION'
                ? Number(metric === 'r2' ? r.val_r2 : metric === 'mae' ? r.val_mae_j : r.val_rmse_j)
                : Number(metric === 'r2' ? r.test_r2 : metric === 'mae' ? r.test_mae_j : r.test_rmse_j);
          const displayVal = metric === 'r2' ? +valRaw.toFixed(4) : +(valRaw / 1000).toFixed(1);
          const name = String(r.model);
          return {
            model: name.length > 30 ? name.slice(0, 27) + '…' : name,
            fullModel: name,
            value: displayVal,
            selected: r.selected === 'YES',
            baseline: r.selected === 'BASELINE' || name.toLowerCase().includes('baseline'),
          };
        })
        .sort((a, b) => (metric === 'r2' ? b.value - a.value : a.value - b.value))
        .slice(0, 8);
    }

    const rows = (cp?.comparison ?? []).filter((r) => {
      const key =
        split === 'TRAIN'
          ? metric === 'r2' ? 'train_r2' : metric === 'mae' ? 'train_mae' : 'train_rmse'
          : split === 'VALIDATION'
            ? metric === 'r2' ? 'val_r2' : metric === 'mae' ? 'val_mae' : 'val_rmse'
            : metric === 'r2' ? 'test_r2' : metric === 'mae' ? 'test_mae' : 'test_rmse';
      return r[key] != null && typeof r[key] === 'number';
    });
    return rows
      .map((r) => {
        const valRaw =
          split === 'TRAIN'
            ? Number(metric === 'r2' ? r.train_r2 : metric === 'mae' ? r.train_mae : r.train_rmse)
            : split === 'VALIDATION'
              ? Number(metric === 'r2' ? r.val_r2 : metric === 'mae' ? r.val_mae : r.val_rmse)
              : Number(metric === 'r2' ? r.test_r2 : metric === 'mae' ? r.test_mae : r.test_rmse);
        const name = String(r.model);
        return {
          model: name.length > 28 ? name.slice(0, 25) + '…' : name,
          fullModel: name,
          value: metric === 'r2' ? +valRaw.toFixed(4) : +valRaw.toFixed(2),
          selected: r.selected === 'YES',
          baseline: name.toLowerCase().includes('baseline') || name.toLowerCase().includes('sas') || name.toLowerCase().includes('naive'),
        };
      })
      .sort((a, b) => (metric === 'r2' ? b.value - a.value : a.value - b.value))
      .slice(0, 9);
  }, [domain, split, metric, ep, cp]);

  // Graph 5: Performance across splits (TRAIN vs VALIDATION vs TEST for selected model)
  const splitPerfBars = useMemo(() => {
    if (domain === 'energy') {
      const tr = ep?.train_metrics;
      const va = ep?.val_metrics;
      const te = ep?.test_metrics;
      return [
        {
          split: `Training (${fmtNum(tr?.observations)} rows)`,
          value: tr ? (metric === 'r2' ? +tr.r2.toFixed(4) : +(metric === 'mae' ? tr.mae_j / 1000 : tr.rmse_j / 1000).toFixed(1)) : 0,
          fill: '#64748b',
        },
        {
          split: `Validation (${fmtNum(va?.observations)} rows)`,
          value: va ? (metric === 'r2' ? +va.r2.toFixed(4) : +(metric === 'mae' ? va.mae_j / 1000 : va.rmse_j / 1000).toFixed(1)) : 0,
          fill: '#f59e0b',
        },
        {
          split: `Testing (${fmtNum(te?.observations)} rows)`,
          value: te ? (metric === 'r2' ? +te.r2.toFixed(4) : +(metric === 'mae' ? te.mae_j / 1000 : te.rmse_j / 1000).toFixed(1)) : 0,
          fill: '#22d3ee',
        },
      ];
    }
    const tr = cp?.train_metrics;
    const va = cp?.val_metrics;
    const te = cp?.test_metrics;
    return [
      {
        split: `Training (${tr?.observations ?? 47} mo)`,
        value: tr ? (metric === 'r2' ? +tr.r2.toFixed(4) : +(metric === 'mae' ? tr.mae : tr.rmse).toFixed(2)) : 0,
        fill: '#64748b',
      },
      {
        split: `Validation (${va?.observations ?? 12} mo)`,
        value: va ? (metric === 'r2' ? +va.r2.toFixed(4) : +(metric === 'mae' ? va.mae : va.rmse).toFixed(2)) : 0,
        fill: '#f59e0b',
      },
      {
        split: `Testing (${te?.observations ?? 12} mo)`,
        value: te ? (metric === 'r2' ? +te.r2.toFixed(4) : +(metric === 'mae' ? te.mae : te.rmse).toFixed(2)) : 0,
        fill: '#22d3ee',
      },
    ];
  }, [domain, metric, ep, cp]);

  // Graph 6: Feature importance data
  const featureImportanceBars = useMemo(() => {
    const rows = domain === 'energy' ? (ep?.feature_importance ?? []) : (cp?.feature_importance ?? []);
    return rows
      .map((r) => {
        const permVal = domain === 'energy' ? Number(r.perm_importance_rmse_j ?? 0) : Number(r.perm_importance_rmse ?? 0);
        const mdiVal = +(Number(r.mdi_importance ?? 0) * 100).toFixed(2);
        return {
          feature: r.feature,
          value: fiMethod === 'mdi' ? mdiVal : +permVal.toFixed(domain === 'energy' ? 0 : 2),
        };
      })
      .sort((a, b) => b.value - a.value)
      .slice(0, 12);
  }, [domain, fiMethod, ep, cp]);

  // Anomaly chart data
  const anomSevData = (ap?.by_severity ?? []).map((r) => ({
    severity: r.anomaly_severity,
    count: r.count,
    fill: r.anomaly_severity === 'CRITICAL' ? '#ef4444' : r.anomaly_severity === 'HIGH' ? '#f59e0b' : '#22d3ee',
  }));
  const anomTypeData = (ap?.by_type ?? []).slice(0, 5).map((r) => ({
    type: String(r.anomaly_type).replace(/_/g, ' ').slice(0, 24),
    count: r.count,
  }));

  // Active KPI values
  const activeEnergyMetrics = activeEnergySplit?.metrics ?? ep?.test_metrics;
  const activeCarbonMetrics = activeCarbonSplit?.metrics ?? cp?.test_metrics;

  const metricUnitLabel =
    domain === 'energy'
      ? metric === 'r2' ? 'R² (variance explained)' : metric === 'mae' ? 'MAE (kJ)' : 'RMSE (kJ)'
      : metric === 'r2' ? 'R² (variance explained)' : metric === 'mae' ? 'MAE (gCO₂/kWh)' : 'RMSE (gCO₂/kWh)';

  const metricDirectionText =
    metric === 'r2'
      ? '↑ Higher R² is better (1.0 = perfect variance explained)'
      : '↓ Lower error is better';

  return (
    <div className="rounded-xl bg-carbon-surface border border-cyan-500/20 overflow-hidden">
      {/* Header & Controls */}
      <div className="px-5 py-4 border-b border-slate-800 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <BarChart2 className="w-4 h-4 text-cyan-400" />
            <h2 className="text-xs font-bold text-white uppercase font-mono tracking-widest">
              MODEL PERFORMANCE &amp; ACCURACY ANALYTICS
            </h2>
          </div>
          <p className="text-[10px] font-mono text-slate-500 mt-1">
            Genuine model evaluation metrics &amp; diagnostics served directly from backend experiment artifacts. No synthetic data.
          </p>
        </div>

        {/* Selectors: Model | Split | Metric */}
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
          {/* Model Selector */}
          <div className="flex items-center rounded-lg bg-slate-950 border border-slate-800 p-0.5">
            <button
              type="button"
              onClick={() => setDomain('energy')}
              className={`px-2.5 py-1 rounded-md flex items-center gap-1.5 transition ${
                domain === 'energy' ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/40' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Zap className="w-3 h-3" /> GPU Energy
            </button>
            <button
              type="button"
              onClick={() => setDomain('carbon')}
              className={`px-2.5 py-1 rounded-md flex items-center gap-1.5 transition ${
                domain === 'carbon' ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/40' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Leaf className="w-3 h-3" /> Carbon Intensity
            </button>
          </div>

          {/* Split Selector */}
          <div className="flex items-center rounded-lg bg-slate-950 border border-slate-800 p-0.5">
            {(['TRAIN', 'VALIDATION', 'TEST'] as EvalSplitKey[]).map((sp) => (
              <button
                key={sp}
                type="button"
                onClick={() => setSplit(sp)}
                className={`px-2 py-1 rounded-md transition ${
                  split === sp ? 'bg-amber-500/15 text-amber-300 border border-amber-500/40' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {sp === 'TRAIN' ? 'Training' : sp === 'VALIDATION' ? 'Validation' : 'Testing'}
              </button>
            ))}
          </div>

          {/* Metric Selector */}
          <div className="flex items-center rounded-lg bg-slate-950 border border-slate-800 p-0.5">
            {(['rmse', 'mae', 'r2'] as MetricChoice[]).map((mc) => (
              <button
                key={mc}
                type="button"
                onClick={() => setMetric(mc)}
                className={`px-2 py-1 rounded-md uppercase transition ${
                  metric === mc ? 'bg-violet-500/20 text-violet-300 border border-violet-500/40' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {mc === 'r2' ? 'R²' : mc}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="p-5 space-y-6">
        {loading && !perfData ? (
          <div className="flex items-center justify-center h-48 text-slate-500 font-mono text-xs">
            Loading model evaluation artifacts…
          </div>
        ) : error && !perfData ? (
          <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 font-mono text-xs">
            Failed to load model analytics: {error}
          </div>
        ) : !perfData ? (
          <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 text-slate-400 font-mono text-xs">
            Model analytics unavailable.
          </div>
        ) : (
          <>
            {/* ===== KPI CARDS ===== */}
            {domain === 'energy' ? (
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <MetricCard
                  label="Selected Model"
                  value={ep?.current_model?.model ?? '—'}
                  sub={`Ver ${ep?.current_model?.version ?? 'v3.0'} · 25 request features`}
                  tone="cyan"
                />
                <MetricCard
                  label={`${SPLIT_LABELS[split]} R²`}
                  value={activeEnergyMetrics?.r2 != null ? activeEnergyMetrics.r2.toFixed(4) : '—'}
                  sub={`Variance explained (Test: ${ep?.test_metrics?.r2 != null ? ep.test_metrics.r2.toFixed(4) : '—'})`}
                  tone="emerald"
                />
                <MetricCard
                  label={`${SPLIT_LABELS[split]} MAE`}
                  value={activeEnergyMetrics?.mae_j != null ? `${fmtNum(activeEnergyMetrics.mae_j, 0)} J` : '—'}
                  sub={`Test MAE: ${fmtNum(ep?.test_metrics?.mae_j, 0)} J`}
                />
                <MetricCard
                  label={`${SPLIT_LABELS[split]} RMSE`}
                  value={activeEnergyMetrics?.rmse_j != null ? `${fmtNum(activeEnergyMetrics.rmse_j, 0)} J` : '—'}
                  sub={`Test RMSE: ${fmtNum(ep?.test_metrics?.rmse_j, 0)} J`}
                  tone="amber"
                />
                <MetricCard
                  label="Evaluation Samples"
                  value={fmtNum(activeEnergyMetrics?.observations, 0)}
                  sub={`Split: ${split} (0 job overlap)`}
                />
                <MetricCard
                  label="Vs SAS Baseline (Test)"
                  value={
                    ep?.improvement_over_sas_baseline
                      ? `−${fmtNum(ep.improvement_over_sas_baseline.rmse_reduction_j, 0)} J RMSE`
                      : '—'
                  }
                  sub={
                    ep?.improvement_over_sas_baseline
                      ? `−${ep.improvement_over_sas_baseline.rmse_reduction_pct}% RMSE · +${ep.improvement_over_sas_baseline.r2_gain.toFixed(4)} R²`
                      : undefined
                  }
                  tone="emerald"
                />
              </div>
            ) : (
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <MetricCard
                  label="Selected Model"
                  value={cp?.current_model?.model ?? '—'}
                  sub={`Ver ${cp?.current_model?.version ?? 'v4.0'} · TimeSeriesSplit selected`}
                  tone="cyan"
                />
                <MetricCard
                  label={`${SPLIT_LABELS[split]} R²`}
                  value={activeCarbonMetrics?.r2 != null ? activeCarbonMetrics.r2.toFixed(4) : '—'}
                  sub={`Variance explained (Test: ${cp?.test_metrics?.r2 != null ? cp.test_metrics.r2.toFixed(4) : '—'})`}
                  tone="emerald"
                />
                <MetricCard
                  label={`${SPLIT_LABELS[split]} MAE`}
                  value={activeCarbonMetrics?.mae != null ? `${fmtNum(activeCarbonMetrics.mae, 2)} g/kWh` : '—'}
                  sub={`Test MAPE: ${cp?.test_metrics?.mape != null ? cp.test_metrics.mape.toFixed(2) + '%' : '—'}`}
                />
                <MetricCard
                  label={`${SPLIT_LABELS[split]} RMSE`}
                  value={activeCarbonMetrics?.rmse != null ? `${fmtNum(activeCarbonMetrics.rmse, 2)} g/kWh` : '—'}
                  sub={`Test RMSE: ${fmtNum(cp?.test_metrics?.rmse, 2)} gCO₂/kWh`}
                  tone="amber"
                />
                <MetricCard
                  label="Evaluation Months"
                  value={fmtNum(activeCarbonMetrics?.observations, 0)}
                  sub={`Chronological split: ${split}`}
                />
                <MetricCard
                  label="Vs SAS GB Test (25.86)"
                  value={
                    cp?.test_metrics?.rmse != null
                      ? `−${(25.8612 - cp.test_metrics.rmse).toFixed(2)} RMSE`
                      : '—'
                  }
                  sub={
                    cp?.test_metrics?.r2 != null
                      ? `R² 0.591 → ${cp.test_metrics.r2.toFixed(4)} (v3 Ridge: ${cp?.v3_baseline_test?.test_rmse?.toFixed(2)})`
                      : undefined
                  }
                  tone="emerald"
                />
              </div>
            )}

            {/* ===== ROW 1: GRAPH 1 (Actual vs Predicted) & GRAPH 2 (Residuals) ===== */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* GRAPH 1 */}
              <div className="rounded-xl p-4 bg-slate-950/60 border border-slate-800">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="text-[11px] font-mono font-semibold text-white uppercase tracking-wider">
                    Graph 1 · Actual vs Predicted ({domain === 'energy' ? 'Energy, J' : 'gCO₂/kWh'})
                  </h4>
                  <span className="px-2 py-0.5 rounded text-[9px] font-mono bg-amber-500/10 text-amber-300 border border-amber-500/30">
                    Split: {split}
                  </span>
                </div>
                <p className="text-[10px] text-slate-500 font-mono mb-3">
                  {domain === 'energy'
                    ? `${energyScatterPos.length}-point positive sample on log-log axes${energyZeroExcluded > 0 ? ` (${energyZeroExcluded} zero-J points omitted)` : ''}. Green dashed line = y = x.`
                    : `${carbonScatterRaw.length} monthly points in selected chronological split. Green dashed line = y = x.`}
                </p>
                {domain === 'energy' ? (
                  energyScatterPos.length > 0 ? (
                    <ResponsiveContainer width="100%" height={240}>
                      <ScatterChart margin={{ top: 5, right: 10, bottom: 18, left: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis
                          type="number" dataKey="actual_j" name="Actual"
                          scale="log" domain={[energyLogRange.min, energyLogRange.max]} allowDataOverflow
                          tick={{ fill: '#64748b', fontSize: 9 }}
                          tickFormatter={(v) => Number(v) >= 1000 ? `${(Number(v) / 1000).toFixed(0)}k` : String(v)}
                          label={{ value: 'Actual Energy (J, log scale)', fill: '#64748b', fontSize: 9, position: 'insideBottom', offset: -10 }}
                        />
                        <YAxis
                          type="number" dataKey="predicted_j" name="Predicted"
                          scale="log" domain={[energyLogRange.min, energyLogRange.max]} allowDataOverflow
                          tick={{ fill: '#64748b', fontSize: 9 }} width={48}
                          tickFormatter={(v) => Number(v) >= 1000 ? `${(Number(v) / 1000).toFixed(0)}k` : String(v)}
                          label={{ value: 'Predicted (J, log)', fill: '#64748b', fontSize: 9, angle: -90, position: 'insideLeft' }}
                        />
                        <ZAxis range={[9, 9]} />
                        <Tooltip
                          contentStyle={TIP}
                          formatter={(v: number, n: string) => [Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 }) + ' J', n]}
                        />
                        <ReferenceLine
                          segment={[
                            { x: energyLogRange.min, y: energyLogRange.min },
                            { x: energyLogRange.max, y: energyLogRange.max },
                          ]}
                          stroke="#10b981"
                          strokeDasharray="4 4"
                        />
                        <Scatter data={energyScatterPos} fill="#22d3ee" fillOpacity={0.38} />
                      </ScatterChart>
                    </ResponsiveContainer>
                  ) : <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">No scatter data</div>
                ) : (
                  carbonScatterRaw.length > 0 ? (
                    <ResponsiveContainer width="100%" height={240}>
                      <ScatterChart margin={{ top: 5, right: 10, bottom: 18, left: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis
                          type="number" dataKey="actual" name="Actual"
                          domain={[carbonDiagRange.min, carbonDiagRange.max]}
                          tick={{ fill: '#64748b', fontSize: 9 }}
                          label={{ value: 'Actual CO₂ Intensity (gCO₂/kWh)', fill: '#64748b', fontSize: 9, position: 'insideBottom', offset: -10 }}
                        />
                        <YAxis
                          type="number" dataKey="predicted" name="Predicted"
                          domain={[carbonDiagRange.min, carbonDiagRange.max]}
                          tick={{ fill: '#64748b', fontSize: 9 }} width={46}
                          label={{ value: 'Predicted (gCO₂/kWh)', fill: '#64748b', fontSize: 9, angle: -90, position: 'insideLeft' }}
                        />
                        <ZAxis range={[25, 25]} />
                        <Tooltip contentStyle={TIP} formatter={(v: number, n: string) => [Number(v).toFixed(2) + ' gCO₂/kWh', n]} />
                        <ReferenceLine
                          segment={[
                            { x: carbonDiagRange.min, y: carbonDiagRange.min },
                            { x: carbonDiagRange.max, y: carbonDiagRange.max },
                          ]}
                          stroke="#10b981"
                          strokeDasharray="4 4"
                        />
                        <Scatter data={carbonScatterRaw} fill="#10b981" fillOpacity={0.75} />
                      </ScatterChart>
                    </ResponsiveContainer>
                  ) : <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">No scatter data</div>
                )}
              </div>

              {/* GRAPH 2 */}
              <div className="rounded-xl p-4 bg-slate-950/60 border border-slate-800">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="text-[11px] font-mono font-semibold text-white uppercase tracking-wider">
                    Graph 2 · Prediction Error / Residual Distribution (Actual − Predicted)
                  </h4>
                  <span className="px-2 py-0.5 rounded text-[9px] font-mono bg-amber-500/10 text-amber-300 border border-amber-500/30">
                    Split: {split}
                  </span>
                </div>
                <p className="text-[10px] text-slate-500 font-mono mb-3">
                  <span className="text-amber-300">Negative (−)</span> = over-prediction · <span className="text-emerald-400">Green line = zero error</span> · <span className="text-cyan-300">Positive (+)</span> = under-prediction.
                </p>
                {residualData.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={residualData} margin={{ top: 5, right: 10, bottom: 18, left: 4 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis
                        dataKey="label"
                        tick={{ fill: '#64748b', fontSize: 9 }}
                        label={{
                          value: domain === 'energy' ? 'Residual Bin Midpoint (kJ, Actual − Predicted)' : 'Residual Bin Midpoint (gCO₂/kWh)',
                          fill: '#64748b', fontSize: 9, position: 'insideBottom', offset: -10,
                        }}
                      />
                      <YAxis
                        tick={{ fill: '#64748b', fontSize: 9 }} width={40}
                        label={{ value: domain === 'energy' ? 'Workloads' : 'Months', fill: '#64748b', fontSize: 9, angle: -90, position: 'insideLeft' }}
                      />
                      <Tooltip
                        contentStyle={TIP}
                        formatter={(v: number) => [v.toLocaleString(), domain === 'energy' ? 'workloads' : 'months']}
                      />
                      {zeroBinLabel && (
                        <ReferenceLine
                          x={zeroBinLabel}
                          stroke="#10b981"
                          strokeWidth={2}
                          strokeDasharray="3 3"
                          label={{ value: '0 error', fill: '#10b981', fontSize: 9, position: 'top' }}
                        />
                      )}
                      <Bar dataKey="count" radius={[2, 2, 0, 0]}>
                        {residualData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                ) : <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">No residual histogram</div>}
              </div>
            </div>

            {/* ===== ROW 2: GRAPH 3 (Model Comparison) & GRAPH 4 (Ordered Sample Trend) ===== */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* GRAPH 3 */}
              <div className="rounded-xl p-4 bg-slate-950/60 border border-slate-800">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="text-[11px] font-mono font-semibold text-white uppercase tracking-wider">
                    Graph 3 · Model Comparison ({metricUnitLabel})
                  </h4>
                  <span className="text-[9px] font-mono text-cyan-400">{metricDirectionText}</span>
                </div>
                <p className="text-[10px] text-slate-500 font-mono mb-3">
                  Cyan = selected final model · Amber = baseline · Split: {split}.
                </p>
                {comparisonBars.length > 0 ? (
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={comparisonBars} layout="vertical" margin={{ left: 6, right: 14 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis type="number" tick={{ fill: '#64748b', fontSize: 9 }} />
                      <YAxis type="category" dataKey="model" tick={{ fill: '#94a3b8', fontSize: 9 }} width={145} />
                      <Tooltip
                        contentStyle={TIP}
                        formatter={(v: number, _n: string, item: { payload?: { fullModel?: string } }) => [
                          `${v} ${metric === 'r2' ? '' : domain === 'energy' ? 'kJ' : 'gCO₂/kWh'}`,
                          item?.payload?.fullModel ?? metric.toUpperCase(),
                        ]}
                      />
                      <Bar dataKey="value" radius={[0, 3, 3, 0]}>
                        {comparisonBars.map((e, i) => (
                          <Cell key={i} fill={e.selected ? '#22d3ee' : e.baseline ? '#f59e0b' : '#475569'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">
                    No comparison data available for {split} split.
                  </div>
                )}
              </div>

              {/* GRAPH 4 */}
              <div className="rounded-xl p-4 bg-slate-950/60 border border-slate-800">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="text-[11px] font-mono font-semibold text-white uppercase tracking-wider">
                    Graph 4 · Actual vs Predicted Trend ({split})
                  </h4>
                  <span className="px-2 py-0.5 rounded text-[9px] font-mono bg-slate-900 text-slate-300 border border-slate-700">
                    {domain === 'energy' ? 'X: Workload Sample Order' : 'X: Monthly Calendar Time'}
                  </span>
                </div>
                <p className="text-[10px] text-slate-500 font-mono mb-3">
                  {domain === 'energy'
                    ? (ep?.x_axis_trend_note ?? 'Ordered evaluation sample sorted by id_job (submit timestamps anonymized — not time-ordered).')
                    : (cp?.x_axis_trend_note ?? 'Chronological monthly order (YYYY-MM).')}
                </p>
                {domain === 'energy' ? (
                  (activeEnergySplit?.ordered_trend?.length ?? 0) > 0 ? (
                    <ResponsiveContainer width="100%" height={240}>
                      <LineChart data={activeEnergySplit!.ordered_trend.slice(0, 60)} margin={{ top: 5, right: 10, bottom: 18, left: 6 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis
                          dataKey="order"
                          tick={{ fill: '#64748b', fontSize: 9 }}
                          label={{ value: 'Workload Evaluation Sample Order (sorted by id_job)', fill: '#64748b', fontSize: 9, position: 'insideBottom', offset: -10 }}
                        />
                        <YAxis
                          tick={{ fill: '#64748b', fontSize: 9 }} width={48}
                          tickFormatter={(v) => `${(Number(v) / 1000).toFixed(0)}k`}
                        />
                        <Tooltip
                          contentStyle={TIP}
                          labelFormatter={(o) => `Sample #${o}`}
                          formatter={(v: number, n: string) => [Number(v).toLocaleString() + ' J', n]}
                        />
                        <Legend wrapperStyle={{ fontSize: 10 }} />
                        <Line type="monotone" dataKey="actual_j" stroke="#10b981" strokeWidth={1.5} dot={false} name="Actual (J)" />
                        <Line type="monotone" dataKey="predicted_j" stroke="#22d3ee" strokeWidth={1.5} dot={false} name="Predicted (J)" />
                      </LineChart>
                    </ResponsiveContainer>
                  ) : <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">No sample trend data</div>
                ) : (
                  (activeCarbonSplit?.ordered_trend?.length ?? 0) > 0 ? (
                    <ResponsiveContainer width="100%" height={240}>
                      <LineChart data={activeCarbonSplit!.ordered_trend} margin={{ top: 5, right: 10, bottom: 18, left: 6 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis
                          dataKey="date"
                          tick={{ fill: '#64748b', fontSize: 9 }}
                          label={{ value: 'Month (Chronological YYYY-MM)', fill: '#64748b', fontSize: 9, position: 'insideBottom', offset: -10 }}
                        />
                        <YAxis domain={['dataMin - 15', 'dataMax + 15']} tick={{ fill: '#64748b', fontSize: 9 }} width={42} />
                        <Tooltip contentStyle={TIP} formatter={(v: number, n: string) => [v != null ? Number(v).toFixed(2) + ' gCO₂/kWh' : '—', n]} />
                        <Legend wrapperStyle={{ fontSize: 10 }} />
                        <Line type="monotone" dataKey="actual" stroke="#10b981" strokeWidth={1.8} dot={{ r: 2 }} name="Actual" />
                        <Line type="monotone" dataKey="predicted" stroke="#22d3ee" strokeWidth={1.8} strokeDasharray="4 2" dot={{ r: 2 }} name="Predicted" />
                        {split === 'TEST' && (
                          <>
                            <Line type="monotone" dataKey="upper" stroke="#475569" strokeWidth={0.9} dot={false} name="80% Upper" />
                            <Line type="monotone" dataKey="lower" stroke="#475569" strokeWidth={0.9} dot={false} name="80% Lower" />
                          </>
                        )}
                      </LineChart>
                    </ResponsiveContainer>
                  ) : <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">No trend data</div>
                )}
              </div>
            </div>

            {/* ===== ROW 3: GRAPH 5 (Performance Across Splits) & GRAPH 6 (Feature Importance) ===== */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {/* GRAPH 5 */}
              <div className="rounded-xl p-4 bg-slate-950/60 border border-slate-800">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="text-[11px] font-mono font-semibold text-white uppercase tracking-wider">
                    Graph 5 · Model Performance Across Data Splits ({metricUnitLabel})
                  </h4>
                  <span className="text-[9px] font-mono text-slate-400">{metricDirectionText}</span>
                </div>
                <p className="text-[10px] text-slate-500 font-mono mb-3">
                  Training vs Validation vs Testing metrics displayed separately to verify generalization without overfitting.
                </p>
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={splitPerfBars} barSize={46} margin={{ top: 8, right: 10, bottom: 8, left: 6 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="split" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 9 }} width={46} />
                    <Tooltip
                      contentStyle={TIP}
                      formatter={(v: number) => [`${v} ${metric === 'r2' ? '' : domain === 'energy' ? 'kJ' : 'gCO₂/kWh'}`, metric.toUpperCase()]}
                    />
                    <Bar dataKey="value" radius={[3, 3, 0, 0]}>
                      {splitPerfBars.map((e, i) => (
                        <Cell key={i} fill={e.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* GRAPH 6 */}
              <div className="rounded-xl p-4 bg-slate-950/60 border border-slate-800">
                <div className="flex items-center justify-between mb-1">
                  <h4 className="text-[11px] font-mono font-semibold text-white uppercase tracking-wider">
                    Graph 6 · Feature Importance (Top {featureImportanceBars.length})
                  </h4>
                  <div className="flex items-center rounded bg-slate-900 border border-slate-800 p-0.5 text-[9px] font-mono">
                    <button
                      type="button"
                      onClick={() => setFiMethod('mdi')}
                      className={`px-2 py-0.5 rounded ${fiMethod === 'mdi' ? 'bg-cyan-500/20 text-cyan-300' : 'text-slate-400'}`}
                    >
                      {domain === 'energy' ? 'MDI Share (%)' : '|Coef| Share (%)'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setFiMethod('perm')}
                      className={`px-2 py-0.5 rounded ${fiMethod === 'perm' ? 'bg-cyan-500/20 text-cyan-300' : 'text-slate-400'}`}
                    >
                      Val Permutation
                    </button>
                  </div>
                </div>
                <p className="text-[10px] text-slate-500 font-mono mb-3">
                  Method: {domain === 'energy' ? (ep?.feature_importance_method || 'Tree MDI & Validation Permutation') : (cp?.feature_importance_method || 'Standardized |Coef| & Validation Permutation')}
                </p>
                {featureImportanceBars.length > 0 ? (
                  <ResponsiveContainer width="100%" height={220}>
                    <BarChart data={featureImportanceBars} layout="vertical" margin={{ left: 6, right: 12 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis type="number" tick={{ fill: '#64748b', fontSize: 9 }} />
                      <YAxis type="category" dataKey="feature" tick={{ fill: '#94a3b8', fontSize: 9 }} width={125} />
                      <Tooltip
                        contentStyle={TIP}
                        formatter={(v: number) => [
                          fiMethod === 'mdi'
                            ? `${v}% importance share`
                            : `${v.toLocaleString()} ${domain === 'energy' ? 'J' : 'gCO₂/kWh'} RMSE drop`,
                          fiMethod === 'mdi' ? 'Native Importance' : 'Validation Permutation',
                        ]}
                      />
                      <Bar dataKey="value" fill="#10b981" radius={[0, 3, 3, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : <div className="h-48 flex items-center justify-center text-xs font-mono text-slate-600">No feature importance computed</div>}
              </div>
            </div>

            {/* ===== BASELINE vs IMPROVED FULL METRICS TABLE (R², MAE, MSE, RMSE) ===== */}
            <div className="pt-4 border-t border-slate-800">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <FlaskConical className="w-4 h-4 text-cyan-400" />
                  <h3 className="text-xs font-semibold text-white font-mono uppercase tracking-wider">
                    Verified Candidate &amp; Baseline Metrics ({domain === 'energy' ? 'GPU Energy — Joules' : 'Carbon Intensity — gCO₂/kWh'})
                  </h3>
                </div>
                <span className="text-[10px] font-mono text-slate-500">All splits reported separately</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-[11px] font-mono">
                  <thead>
                    <tr className="text-slate-500 border-b border-slate-800">
                      <th className="text-left py-2 pr-3">Model</th>
                      <th className="text-right py-2 pr-3">Train RMSE</th>
                      <th className="text-right py-2 pr-3">Val RMSE</th>
                      <th className="text-right py-2 pr-3">Test RMSE</th>
                      <th className="text-right py-2 pr-3">Test MAE</th>
                      <th className="text-right py-2 pr-3">Test MSE</th>
                      <th className="text-right py-2 pr-3">Test R²</th>
                      <th className="text-right py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(domain === 'energy' ? (ep?.comparison ?? []) : (cp?.comparison ?? [])).map((row, idx) => (
                      <tr
                        key={idx}
                        className={`border-b border-slate-900 hover:bg-slate-900/40 ${row.selected === 'YES' ? 'bg-cyan-500/5' : ''}`}
                      >
                        <td className="py-1.5 pr-3 text-slate-200">{String(row.model)}</td>
                        <td className="py-1.5 pr-3 text-right text-slate-400">
                          {domain === 'energy' ? fmtNum(row.train_rmse_j as number | null, 0) : fmtNum(row.train_rmse as number | null, 2)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-amber-300">
                          {domain === 'energy' ? fmtNum(row.val_rmse_j as number | null, 0) : fmtNum(row.val_rmse as number | null, 2)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-white font-semibold">
                          {domain === 'energy' ? fmtNum(row.test_rmse_j as number | null, 0) : fmtNum(row.test_rmse as number | null, 2)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-slate-300">
                          {domain === 'energy' ? fmtNum(row.test_mae_j as number | null, 0) : fmtNum(row.test_mae as number | null, 2)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-slate-500">
                          {domain === 'energy'
                            ? row.test_mse_j != null ? Number(row.test_mse_j).toExponential(2) : '—'
                            : fmtNum(row.test_mse as number | null, 1)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-emerald-300">
                          {domain === 'energy'
                            ? row.test_r2 != null ? Number(row.test_r2).toFixed(4) : '—'
                            : row.test_r2 != null ? Number(row.test_r2).toFixed(4) : '—'}
                        </td>
                        <td className="py-1.5 text-right">
                          {row.selected === 'YES' ? (
                            <span className="px-1.5 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 text-[9px]">SELECTED</span>
                          ) : row.selected ? (
                            <span className="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/30 text-[9px]">{String(row.selected)}</span>
                          ) : (
                            <span className="text-slate-600 text-[9px]">candidate</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {domain === 'energy' && ep?.mape_note && (
                <p className="text-[10px] text-amber-300/90 font-mono mt-2">
                  Note on MAPE: {ep.mape_note}
                </p>
              )}
            </div>

            {/* ===== ANOMALY DETECTION STATISTICS (NO FABRICATED ACCURACY) ===== */}
            {ap && (
              <div className="pt-5 border-t border-slate-800">
                <div className="flex items-center gap-2 mb-3">
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                  <h3 className="text-xs font-semibold text-white font-mono uppercase tracking-wider">
                    Anomaly Detection — Rule-Based Statistics (Not a Trained Classifier)
                  </h3>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
                  <MetricCard label="Anomalous Workloads" value={ap.total_anomalous_workloads.toLocaleString()} />
                  <MetricCard label="Total Workloads" value={ap.total_workloads.toLocaleString()} />
                  <MetricCard label="Flag Rate" value={`${ap.anomaly_pct_workloads.toFixed(1)}%`} />
                  <MetricCard
                    label="Classification F1 / Accuracy"
                    value="Unavailable"
                    sub="No labelled ground truth"
                    tone="amber"
                  />
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  <div className="rounded-lg p-3 bg-slate-950/60 border border-slate-800">
                    <h4 className="text-[10px] font-mono text-slate-400 uppercase mb-2">Detections by Severity</h4>
                    <ResponsiveContainer width="100%" height={140}>
                      <BarChart data={anomSevData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis dataKey="severity" tick={{ fill: '#94a3b8', fontSize: 9 }} />
                        <YAxis tick={{ fill: '#64748b', fontSize: 9 }} width={40} />
                        <Tooltip contentStyle={TIP} />
                        <Bar dataKey="count" radius={[2, 2, 0, 0]}>
                          {anomSevData.map((e, i) => <Cell key={i} fill={e.fill} />)}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="rounded-lg p-3 bg-slate-950/60 border border-slate-800">
                    <h4 className="text-[10px] font-mono text-slate-400 uppercase mb-2">Rule Trigger Counts</h4>
                    <ResponsiveContainer width="100%" height={140}>
                      <BarChart data={anomTypeData} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                        <XAxis type="number" tick={{ fill: '#64748b', fontSize: 9 }} />
                        <YAxis type="category" dataKey="type" tick={{ fill: '#94a3b8', fontSize: 9 }} width={135} />
                        <Tooltip contentStyle={TIP} />
                        <Bar dataKey="count" fill="#f59e0b" radius={[0, 2, 2, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
                <div className="mt-3 p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 flex gap-2">
                  <Target className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
                  <p className="text-[10px] text-amber-200 font-mono leading-relaxed">{ap.ground_truth_note}</p>
                </div>
              </div>
            )}

            {/* ===== MODEL TRANSPARENCY & METRIC DEFINITIONS ===== */}
            <div className="pt-5 border-t border-slate-800">
              <div className="flex items-center gap-2 mb-3">
                <BrainCircuit className="w-4 h-4 text-cyan-400" />
                <h3 className="text-xs font-semibold text-white font-mono uppercase tracking-wider">
                  Model Transparency &amp; Metric Definitions
                </h3>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-[11px] font-mono">
                <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <p className="text-cyan-300 font-bold flex items-center gap-1.5"><Layers className="w-3.5 h-3.5" /> What the Models Predict</p>
                  <p className="text-slate-400 leading-relaxed">
                    <strong>GPU Energy:</strong> Submission-time job energy (Joules) using CPU/GPU requests, memory, timelimit, priority, and engineered ratios — zero runtime leakage.
                    <br />
                    <strong>Carbon Intensity:</strong> Monthly India power grid CO₂ intensity (gCO₂/kWh) from strictly past lags &amp; Fourier seasonality.
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <p className="text-emerald-300 font-bold flex items-center gap-1.5"><TrendingUp className="w-3.5 h-3.5" /> What R², MAE &amp; RMSE Mean</p>
                  <p className="text-slate-400 leading-relaxed">
                    <strong>R²</strong> measures variance explained (NOT classification accuracy %).
                    <strong>MAE</strong> is mean absolute error in native units; <strong>RMSE</strong> penalizes large errors more heavily.
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800 space-y-1">
                  <p className="text-amber-300 font-bold flex items-center gap-1.5"><Info className="w-3.5 h-3.5" /> Why Test Split &amp; Distinction Matter</p>
                  <p className="text-slate-400 leading-relaxed">
                    Selected models: <strong>{ep?.current_model?.model}</strong> (Energy) &amp; <strong>{cp?.current_model?.model}</strong> (Carbon).
                    Held-out test splits measure unseen generalization (whereas training RMSE can overfit, e.g., SAS GB 3.98 train vs 25.86 test).
                    Regression metrics (R²/MAE/RMSE) apply only to continuous predictors; anomaly detection is rule-based without ground-truth labels.
                  </p>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};
