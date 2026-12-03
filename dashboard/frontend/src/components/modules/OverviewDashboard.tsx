import React, { useEffect, useState } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
  LineChart, Line, ReferenceLine,
} from 'recharts';
import {
  Cpu, Zap, Leaf, AlertTriangle, Globe, TrendingUp, Activity, Database,
  CheckCircle2, XCircle, RefreshCw, Server, BrainCircuit, GitBranch,
} from 'lucide-react';
import {
  apiService,
  OverviewData, SystemHealthResponse, CiCdResponse,
  AnomalySummary, CarbonTrendResponse, ModelPerformanceOverview,
} from '../../services/apiService';
import { ModelPerformanceAnalytics } from './ModelPerformanceAnalytics';

function fmt(n: number | null | undefined, dp = 2): string {
  if (n == null) return '—';
  return n.toLocaleString(undefined, { maximumFractionDigits: dp, minimumFractionDigits: dp });
}

const TIP = {
  background: '#0d1326', border: '1px solid #1e293b', borderRadius: 4, fontSize: 11,
} as const;

function KpiCard({ title, value, unit, icon: Icon, subtitle, accent = 'cyan' }: {
  title: string; value: string; unit?: string; icon: React.ElementType;
  subtitle?: string; accent?: 'cyan' | 'amber' | 'emerald' | 'violet' | 'red';
}) {
  const c = { cyan:'text-cyan-400', amber:'text-amber-400', emerald:'text-emerald-400', violet:'text-violet-400', red:'text-red-400' };
  return (
    <div className="rounded-lg p-4 bg-carbon-surface border border-slate-800 hover:border-slate-700 transition-colors">
      <div className="flex items-center justify-between mb-2">
        <span className="text-[10px] font-mono text-slate-500 uppercase tracking-widest">{title}</span>
        <Icon className={`w-3.5 h-3.5 ${c[accent]}`} />
      </div>
      <div className="flex items-baseline gap-1">
        <span className="text-xl font-bold text-white tabular-nums">{value}</span>
        {unit && <span className="text-[10px] text-slate-500 font-mono">{unit}</span>}
      </div>
      {subtitle && <p className="text-[10px] text-slate-600 font-mono mt-1">{subtitle}</p>}
    </div>
  );
}

function SectionCard({ title, icon: Icon, children, right, id }: {
  title: string; icon: React.ElementType; children: React.ReactNode;
  right?: React.ReactNode; id?: string;
}) {
  return (
    <div id={id} className="rounded-xl p-5 bg-carbon-surface border border-slate-800">
      <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <Icon className="w-4 h-4 text-cyan-400" />
          <h2 className="text-xs font-bold text-white uppercase font-mono tracking-widest">{title}</h2>
        </div>
        {right}
      </div>
      {children}
    </div>
  );
}

function MetricPill({ label, value, good }: { label: string; value: string; good?: boolean }) {
  return (
    <div className={`rounded-md px-3 py-2 border ${good === undefined ? 'border-slate-800 bg-slate-950/60' : good ? 'border-emerald-500/30 bg-emerald-500/8' : 'border-amber-500/30 bg-amber-500/8'}`}>
      <p className="text-[10px] font-mono text-slate-500 uppercase tracking-widest">{label}</p>
      <p className="text-sm font-bold text-white tabular-nums mt-0.5">{value}</p>
    </div>
  );
}

function LoadingBox() {
  return <div className="flex items-center justify-center h-32 text-slate-600 font-mono text-xs">Loading…</div>;
}

export const OverviewDashboard: React.FC = () => {
  const [data, setData]       = useState<OverviewData | null>(null);
  const [health, setHealth]   = useState<SystemHealthResponse | null>(null);
  const [ciCd, setCiCd]       = useState<CiCdResponse | null>(null);
  const [anom, setAnom]       = useState<AnomalySummary | null>(null);
  const [trend, setTrend]     = useState<{ date: string; value: number; rolling_mean_12: number | null }[] | null>(null);
  const [perfData, setPerfData] = useState<ModelPerformanceOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);

  const load = () => {
    setLoading(true); setError(null);
    Promise.all([
      apiService.overview().catch((e: Error) => e.message),
      apiService.systemHealth().catch(() => null),
      apiService.ciCd().catch(() => null),
      apiService.anomalySummary().catch(() => null),
      apiService.carbonNationalTrend().catch(() => null),
      apiService.overviewModelPerformance().catch(() => null),
    ]).then(([ov, sh, cd, an, tr, mp]) => {
      if (typeof ov === 'string') setError(ov);
      else if (ov) setData(ov as OverviewData);
      setHealth(sh as SystemHealthResponse | null);
      setCiCd(cd as CiCdResponse | null);
      setAnom(an as AnomalySummary | null);
      const t = tr as CarbonTrendResponse | null;
      if (t) setTrend(t.rows.map(r => ({ date: r.date, value: r.value, rolling_mean_12: r.rolling_mean_12 })));
      setPerfData(mp as ModelPerformanceOverview | null);
      setLoading(false);
    });
  };

  useEffect(load, []);

  if (loading && !data) return (
    <div className="flex flex-col items-center justify-center h-64 text-slate-500 font-mono text-sm gap-3">
      <Activity className="w-6 h-6 animate-pulse text-cyan-400" />
      Loading executive overview…
    </div>
  );
  if (error || !data) return (
    <div className="rounded-xl p-8 bg-carbon-surface border border-red-500/30 text-center">
      <XCircle className="w-10 h-10 text-red-400 mx-auto mb-3" />
      <h2 className="text-lg font-bold text-white mb-2">Could not load overview data</h2>
      <p className="text-sm text-slate-400 font-mono mb-4">{error}</p>
      <p className="text-xs text-slate-500">Start the backend: <code className="text-cyan-300">uvicorn backend.app:app --port 8000</code></p>
      <button onClick={load} className="mt-4 px-4 py-2 rounded-md text-xs font-mono border border-slate-700 text-slate-300 hover:border-cyan-500/50 hover:text-cyan-300 transition-colors inline-flex items-center gap-2">
        <RefreshCw className="w-3 h-3" /> Retry
      </button>
    </div>
  );

  const avgEnergyPerWorkload  = data.workloads > 0 ? data.actual_energy_kwh / data.workloads : null;
  const avgEmissionsPerWorkload = data.workloads > 0 ? data.actual_emissions_kg / data.workloads : null;
  const criticalHigh = anom ? anom.by_severity.filter(s => s.severity === 'CRITICAL' || s.severity === 'HIGH').reduce((a,s) => a + s.count, 0) : null;
  const topCategory = anom && anom.by_type.length > 0 ? anom.by_type[0] : null;
  const potentialSavingsPct = data.actual_energy_kwh > 0 ? Math.abs(data.actual_energy_kwh - data.predicted_energy_kwh) / data.actual_energy_kwh * 100 : null;
  const compData = [
    { name: 'Baseline', value: +data.actual_emissions_kg.toFixed(1), fill: '#f59e0b' },
    { name: 'Hypothetical', value: +data.optimized_emissions_kg.toFixed(1), fill: '#10b981' },
  ];
  const trendChart = (trend ?? []).slice(-48).map(r => ({ date: r.date.slice(2), value: r.value, rolling: r.rolling_mean_12 }));

  return (
    <div className="space-y-6">

      {/* ===== HEADER ===== */}
      <div className="rounded-xl p-6 bg-carbon-surface border border-slate-800 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-r from-cyan-500/5 to-transparent pointer-events-none" />
        <div className="relative z-10">
          <div className="flex items-center gap-2 mb-2">
            <span className="px-2 py-0.5 rounded-sm text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 uppercase">01 · Executive Dashboard</span>
            <span className="text-[10px] font-mono text-emerald-400 flex items-center gap-1"><CheckCircle2 className="w-3 h-3" /> Live API data</span>
          </div>
          <h1 className="text-2xl font-black text-white tracking-tight">CarbonIQ Overview</h1>
          <p className="text-sm text-slate-400 mt-1 max-w-3xl">
            Integrated GPU energy, carbon, anomaly and optimization intelligence.
            All figures from real DCGM telemetry and SAS analysis outputs.
          </p>
        </div>
      </div>

      {/* ===== GPU INFRASTRUCTURE ===== */}
      <SectionCard title="GPU Infrastructure" icon={Cpu}>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          <KpiCard title="Total Workloads" value={data.workloads.toLocaleString()} icon={Cpu} subtitle="unique jobs" accent="cyan" />
          <KpiCard title="GPU Instances" value={data.device_instances.toLocaleString()} icon={Cpu} subtitle="device-level records" accent="cyan" />
          <KpiCard title="Recorded Energy" value={fmt(data.actual_energy_kwh, 1)} unit="kWh" icon={Zap} subtitle="DCGM measurements" accent="amber" />
          <KpiCard title="Predicted Energy" value={fmt(data.predicted_energy_kwh, 1)} unit="kWh" icon={TrendingUp} subtitle="RF improved model" accent="cyan" />
          <KpiCard title="Avg / Workload" value={fmt(avgEnergyPerWorkload, 4)} unit="kWh" icon={Zap} subtitle="recorded ÷ workloads" accent="violet" />
        </div>
      </SectionCard>

      {/* ===== CARBON + ANOMALY ===== */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <SectionCard title="Carbon Intelligence" icon={Leaf}>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
              <KpiCard title="Recorded Emissions" value={fmt(data.actual_emissions_kg, 1)} unit="kg CO₂" icon={Leaf} subtitle="Scope 2, national avg" accent="emerald" />
              <KpiCard title="Carbon Intensity" value={fmt(data.carbon_intensity, 1)} unit="gCO₂/kWh" icon={Globe} subtitle="India national avg" accent="violet" />
              <KpiCard title="Avg / Workload" value={fmt(avgEmissionsPerWorkload, 4)} unit="kg" icon={Leaf} subtitle="emissions ÷ workloads" accent="emerald" />
              <KpiCard title="Scenario (−10 %)" value={fmt(data.optimized_emissions_kg, 1)} unit="kg CO₂" icon={TrendingUp} subtitle="hypothetical only" accent="amber" />
            </div>
            <p className="text-[10px] font-mono text-slate-500 uppercase tracking-widest mb-2">Historical carbon intensity — India grid (gCO₂/kWh)</p>
            {trendChart.length === 0 ? <LoadingBox /> : (
              <ResponsiveContainer width="100%" height={160}>
                <LineChart data={trendChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 9 }} interval={11} />
                  <YAxis tick={{ fill: '#64748b', fontSize: 9 }} width={40} domain={['dataMin - 20', 'dataMax + 20']} />
                  <Tooltip contentStyle={TIP} formatter={(v: number, n: string) => [v.toFixed(1), n === 'value' ? 'Intensity' : '12-mo rolling']} />
                  <ReferenceLine y={data.carbon_intensity} stroke="#8b5cf6" strokeDasharray="4 4" label={{ value: 'avg', fill: '#8b5cf6', fontSize: 9, position: 'insideTopRight' }} />
                  <Line type="monotone" dataKey="value" stroke="#10b981" strokeWidth={1.5} dot={false} name="value" />
                  <Line type="monotone" dataKey="rolling" stroke="#64748b" strokeWidth={1} dot={false} strokeDasharray="4 2" name="rolling" />
                </LineChart>
              </ResponsiveContainer>
            )}
          </SectionCard>
        </div>

        <SectionCard title="Anomaly Intelligence" icon={AlertTriangle}>
          <div className="grid grid-cols-2 gap-3 mb-4">
            <KpiCard title="Anomalous Workloads" value={data.anomaly_count.toLocaleString()} icon={AlertTriangle}
              subtitle={`${data.anomaly_device_instances?.toLocaleString()} device instances`} accent="red" />
            <KpiCard title="Anomaly Rate" value={fmt(data.anomaly_pct, 1)} unit="%" icon={AlertTriangle} subtitle="of all workloads" accent="red" />
          </div>
          <div className="grid grid-cols-2 gap-3 mb-3">
            <div className="rounded-lg p-3 bg-slate-950/60 border border-red-500/20">
              <p className="text-[10px] font-mono text-slate-500 uppercase tracking-widest">Critical + High</p>
              <p className="text-lg font-bold text-red-300 tabular-nums">{criticalHigh != null ? criticalHigh.toLocaleString() : '—'}</p>
            </div>
            <div className="rounded-lg p-3 bg-slate-950/60 border border-slate-800">
              <p className="text-[10px] font-mono text-slate-500 uppercase tracking-widest">Top Category</p>
              <p className="text-[11px] font-mono text-amber-300 leading-tight mt-1 break-words">{topCategory ? topCategory.type : '—'}</p>
              {topCategory && <p className="text-[10px] text-slate-600 font-mono">{topCategory.count.toLocaleString()} · {fmt(topCategory.pct, 1)}%</p>}
            </div>
          </div>
          <p className="text-[10px] text-slate-600 font-mono leading-relaxed">
            Five-rule engine. No labelled ground truth — classifier accuracy unavailable. See Anomaly Detection module.
          </p>
        </SectionCard>
      </div>

      {/* ===== OPTIMIZATION + SYSTEM HEALTH ===== */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard title="Optimization (Hypothetical Scenario)" icon={TrendingUp}>
          <div className="p-2 mb-3 rounded-md bg-amber-500/10 border border-amber-500/30">
            <p className="text-[10px] font-mono text-amber-300">⚠ {data.optimization.label}</p>
          </div>
          <div className="grid grid-cols-2 gap-3 mb-4">
            <KpiCard title="Baseline Energy" value={fmt(data.actual_energy_kwh, 1)} unit="kWh" icon={Zap} subtitle="recorded" accent="amber" />
            <KpiCard title="Optimized (−10 %)" value={fmt(data.actual_energy_kwh * 0.9, 1)} unit="kWh" icon={TrendingUp} subtitle="hypothetical" accent="emerald" />
            <KpiCard title="Energy Savings" value={fmt(data.optimization.energy_saved_kwh, 1)} unit="kWh" icon={TrendingUp} subtitle="illustrative" accent="emerald" />
            <KpiCard title="Emissions Reduction" value={fmt(data.optimization.emissions_saved_kg, 1)} unit="kg CO₂" icon={Leaf} subtitle={`−${fmt(data.optimization.pct_reduced, 1)} %`} accent="emerald" />
          </div>
          <ResponsiveContainer width="100%" height={130}>
            <BarChart data={compData} barSize={36}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="name" tick={{ fill: '#64748b', fontSize: 10 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 10 }} unit=" kg" width={56} />
              <Tooltip contentStyle={TIP} cursor={{ fill: 'rgba(30,41,59,0.3)' }} />
              <Bar dataKey="value" name="kg CO₂" radius={[2,2,0,0]}>
                {compData.map((e, i) => <Cell key={i} fill={e.fill} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <p className="text-[10px] text-slate-600 font-mono mt-2">
            Prediction gap (recorded vs RF predicted): {potentialSavingsPct != null ? fmt(Math.abs(potentialSavingsPct), 2) : '—'} % — model accuracy, not an energy saving.
          </p>
        </SectionCard>

        <SectionCard title="System Health" icon={Server}
          right={health && <span className={`text-[10px] font-mono px-2 py-0.5 rounded-sm border ${health.status === 'HEALTHY' ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30' : 'bg-amber-500/10 text-amber-300 border-amber-500/30'}`}>{health.status}</span>}>
          <div className="space-y-2">
            {[
              { icon: Server, label: 'Backend API', ok: health?.checks?.backend?.status === 'UP' },
              { icon: Database, label: 'Data Availability', ok: health?.checks?.data?.status === 'UP' },
              { icon: BrainCircuit, label: 'Model Artifacts', ok: health?.checks?.models?.status === 'UP' },
            ].map(c => (
              <div key={c.label} className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                <div className="flex items-center gap-2">
                  <c.icon className={`w-3.5 h-3.5 ${c.ok ? 'text-emerald-400' : 'text-red-400'}`} />
                  <span className="text-xs font-mono text-slate-300">{c.label}</span>
                </div>
                <span className={`text-[10px] font-mono flex items-center gap-1 ${c.ok ? 'text-emerald-400' : 'text-red-400'}`}>
                  {c.ok ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
                  {c.ok ? 'UP' : 'DOWN'}
                </span>
              </div>
            ))}
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <div className="flex items-center gap-2"><RefreshCw className="w-3.5 h-3.5 text-cyan-400" /><span className="text-xs font-mono text-slate-300">Last Refresh</span></div>
              <span className="text-[10px] font-mono text-slate-400">{health?.latest_refresh_utc ? new Date(health.latest_refresh_utc).toUTCString() : '—'}</span>
            </div>
            <div className="flex items-center justify-between p-3 rounded-lg bg-slate-950/60 border border-slate-800">
              <div className="flex items-center gap-2"><GitBranch className="w-3.5 h-3.5 text-cyan-400" /><span className="text-xs font-mono text-slate-300">CI/CD Workflow</span></div>
              <span className={`text-[10px] font-mono ${
                ciCd?.overall_status === 'success' ? 'text-emerald-400'
                  : ciCd?.overall_status === 'failed' ? 'text-red-400'
                    : ciCd?.configured ? 'text-amber-300' : 'text-slate-500'
              }`}>
                {ciCd ? (ciCd.overall_status ?? ciCd.status) : '—'}
              </span>
            </div>
          </div>
          <a href="#/system" className="mt-3 inline-flex items-center gap-1.5 text-[11px] font-mono text-cyan-400 hover:underline">Open System Health module →</a>
        </SectionCard>
      </div>

      {/* ===================================================================
          MODEL PERFORMANCE & ACCURACY ANALYTICS
      =================================================================== */}
      <ModelPerformanceAnalytics perfData={perfData} loading={loading && !perfData} error={error} />

      <p className="text-[10px] text-slate-600 font-mono text-center">
        Sources: carboniq_executive_summary.csv · rf_model_performance.csv · carbon_optimization_summary.csv · national_carbon_features.csv · outputs/model_experiments/ — SAS-integrated and Python experiment exports.
      </p>
    </div>
  );
};
