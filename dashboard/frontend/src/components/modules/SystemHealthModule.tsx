import { useEffect, useState } from 'react';
import {
  Activity,
  XCircle,
  AlertTriangle,
  Database,
  BrainCircuit,
  GitBranch,
  RefreshCw,
  Server,
  FileText,
  ExternalLink,
} from 'lucide-react';
import {
  apiService,
  SystemHealthResponse,
  CiCdResponse,
  CiCdWorkflowRun,
  DatasetsResponse,
} from '../../services/apiService';

function normalizeStatusLabel(raw: string): string {
  const s = raw.toLowerCase();
  if (s === 'success') return 'Success';
  if (s === 'failure' || s === 'failed' || s === 'timed_out' || s === 'action_required') return 'Failed';
  if (s === 'in_progress' || s === 'running') return 'Running';
  if (s === 'queued' || s === 'waiting' || s === 'pending') return 'Queued';
  if (s === 'cancelled' || s === 'canceled') return 'Cancelled';
  if (s === 'no runs') return 'No runs available';
  return raw;
}

const StatusPill = ({ status }: { status: string }) => {
  const label = normalizeStatusLabel(status);
  const s = label.toUpperCase();
  const cls =
    s === 'UP' || s === 'HEALTHY' || s === 'SUCCESS' || s === 'COMPLETED'
      ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
      : s === 'RUNNING' || s === 'QUEUED' || s === 'IN_PROGRESS'
        ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30'
        : s === 'DEGRADED' || s === 'RATE LIMITED' || s === 'UNREACHABLE' || s === 'NO RUNS AVAILABLE' || s === 'CANCELLED'
          ? 'bg-amber-500/10 text-amber-300 border-amber-500/30'
          : s === 'NOT CONFIGURED'
            ? 'bg-slate-500/10 text-slate-400 border-slate-500/30'
            : 'bg-red-500/10 text-red-300 border-red-500/30';
  return (
    <span className={`px-2 py-0.5 rounded-sm text-[10px] font-mono font-bold border ${cls}`}>
      {label}
    </span>
  );
};

function WorkflowStatusCard({
  title,
  run,
  emptyLabel,
}: {
  title: string;
  run?: CiCdWorkflowRun | null;
  emptyLabel: string;
}) {
  const badge = run ? (run.conclusion || run.status || 'unknown') : 'No runs';
  return (
    <div className="p-4 rounded-lg bg-slate-950/60 border border-slate-800 space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold text-white font-mono">{title}</span>
        <StatusPill status={badge} />
      </div>
      {run ? (
        <div className="text-[11px] font-mono text-slate-400 space-y-1">
          <p className="text-slate-300">{run.name ?? title}{run.id ? ` (#${run.id})` : ''}</p>
          <p>
            Branch: <span className="text-cyan-300">{run.branch ?? 'master'}</span>
            {run.event ? ` · Trigger: ${run.event}` : ''}
          </p>
          <p>
            Executed: {run.updated_at || run.created_at ? new Date(run.updated_at || run.created_at!).toUTCString() : '—'}
          </p>
          {run.html_url && (
            <a
              href={run.html_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-cyan-400 hover:underline pt-1"
            >
              View workflow run on GitHub <ExternalLink className="w-3 h-3" />
            </a>
          )}
        </div>
      ) : (
        <p className="text-[11px] font-mono text-slate-500">{emptyLabel}</p>
      )}
    </div>
  );
}

export const SystemHealthModule: React.FC = () => {
  const [health, setHealth] = useState<SystemHealthResponse | null>(null);
  const [ciCd, setCiCd] = useState<CiCdResponse | null>(null);
  const [ciCdErr, setCiCdErr] = useState<string | null>(null);
  const [datasets, setDatasets] = useState<DatasetsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    setCiCdErr(null);
    Promise.all([
      apiService.systemHealth().catch((e: Error) => e.message),
      apiService.ciCd().catch((e: Error) => e.message),
      apiService.datasets().catch((e: Error) => e.message),
    ]).then(([h, c, d]) => {
      if (typeof h === 'string') setError(h as string);
      else setHealth(h as SystemHealthResponse);

      if (typeof c === 'string') {
        setCiCd(null);
        setCiCdErr(c);
      } else {
        setCiCd(c as CiCdResponse);
      }

      if (typeof d !== 'string') setDatasets(d as DatasetsResponse);
      setLoading(false);
    });
  };

  useEffect(load, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="rounded-xl p-6 bg-carbon-surface border border-slate-800">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2 py-0.5 rounded-sm text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 uppercase">
                09 · System Health
              </span>
            </div>
            <h1 className="text-2xl font-black text-white tracking-tight">System Health &amp; CI/CD</h1>
            <p className="text-sm text-slate-400 mt-1 max-w-3xl">
              Backend status, data availability, model artifacts, dataset catalog, and live GitHub
              Actions workflow status. All values are fetched live from the backend — nothing
              is simulated.
            </p>
          </div>
          <button
            onClick={load}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-mono border border-slate-700 text-slate-300 hover:border-cyan-500/50 hover:text-cyan-300 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 font-mono text-xs flex items-center gap-2">
          <XCircle className="w-4 h-4" /> {error}
        </div>
      )}

      {loading && !health && (
        <div className="flex items-center justify-center h-48 text-slate-500 font-mono text-sm">
          <Activity className="w-4 h-4 mr-2 animate-pulse" /> Loading system status…
        </div>
      )}

      {/* Health checks */}
      {health && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="rounded-xl p-5 bg-carbon-surface border border-slate-800">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Server className="w-4 h-4 text-cyan-400" />
                <span className="text-xs font-bold text-white uppercase font-mono tracking-wider">Backend API</span>
              </div>
              <StatusPill status={health.checks?.backend?.status ?? 'UNKNOWN'} />
            </div>
            <p className="text-xs text-slate-400 font-mono">{health.checks?.backend?.detail}</p>
            <p className="text-[10px] text-slate-600 font-mono mt-2">Version {health.version}</p>
          </div>

          <div className="rounded-xl p-5 bg-carbon-surface border border-slate-800">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Database className="w-4 h-4 text-cyan-400" />
                <span className="text-xs font-bold text-white uppercase font-mono tracking-wider">Data Availability</span>
              </div>
              <StatusPill status={health.checks?.data?.status ?? 'UNKNOWN'} />
            </div>
            <p className="text-xs text-slate-400 font-mono">{health.checks?.data?.detail}</p>
            <p className="text-[10px] text-slate-600 font-mono mt-2">
              Last refresh: {health.latest_refresh_utc ? new Date(health.latest_refresh_utc).toUTCString() : '—'}
            </p>
          </div>

          <div className="rounded-xl p-5 bg-carbon-surface border border-slate-800">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <BrainCircuit className="w-4 h-4 text-cyan-400" />
                <span className="text-xs font-bold text-white uppercase font-mono tracking-wider">Model Artifacts</span>
              </div>
              <StatusPill status={health.checks?.models?.status ?? 'UNKNOWN'} />
            </div>
            <p className="text-xs text-slate-400 font-mono">{health.checks?.models?.detail}</p>
          </div>
        </div>
      )}

      {/* CI/CD — GitHub Actions */}
      <div className="rounded-xl p-5 bg-carbon-surface border border-slate-800">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4 pb-3 border-b border-slate-800">
          <div className="flex items-center gap-2">
            <GitBranch className="w-4 h-4 text-cyan-400" />
            <h2 className="text-xs font-bold text-white uppercase font-mono tracking-wider">
              CI/CD — GitHub Actions
            </h2>
            {ciCd?.repo && (
              <span className="text-[10px] font-mono text-slate-500 hidden sm:inline">
                ({ciCd.repo})
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            {ciCd && <StatusPill status={ciCd.overall_status ?? ciCd.status} />}
            <button
              onClick={load}
              disabled={loading}
              className="flex items-center gap-1 px-2 py-1 rounded text-[10px] font-mono border border-slate-700 text-slate-300 hover:border-cyan-500/40 hover:text-cyan-300 transition-colors"
            >
              <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>

        {ciCdErr ? (
          <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 font-mono text-xs">
            Could not fetch CI/CD status: {ciCdErr}
          </div>
        ) : !ciCd ? (
          <div className="flex items-center justify-center h-24 text-slate-500 font-mono text-sm">
            Loading CI/CD status…
          </div>
        ) : !ciCd.configured ? (
          <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800">
            <p className="text-xs text-slate-400 font-mono">
              <strong>Not configured</strong> — {ciCd.detail}
            </p>
            <p className="text-[11px] text-slate-500 font-mono mt-2">
              Set <code className="text-cyan-300">CARBONIQ_GITHUB_REPO</code> in the backend environment to
              enable live workflow status. Status is never fabricated.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Backend & Frontend Workflow Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <WorkflowStatusCard
                title="Backend Workflow (Backend CI)"
                run={ciCd.backend_workflow}
                emptyLabel="No Backend CI workflow run recorded on GitHub yet."
              />
              <WorkflowStatusCard
                title="Frontend Workflow (Frontend CI)"
                run={ciCd.frontend_workflow}
                emptyLabel="No Frontend CI workflow run recorded on GitHub yet."
              />
            </div>

            {ciCd.detail && (
              <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/25 text-amber-200 font-mono text-[11px] flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
                <div>
                  <p>{ciCd.detail}</p>
                  {ciCd.local_workflows && ciCd.local_workflows.length > 0 && (
                    <p className="text-slate-400 mt-1">
                      Local workflows ready: {ciCd.local_workflows.join(', ')}
                    </p>
                  )}
                </div>
              </div>
            )}

            {ciCd.latest_run && (
              <div className="p-4 rounded-lg bg-slate-900/60 border border-slate-800">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-xs font-semibold text-white font-mono">
                    Latest Run: {ciCd.latest_run.name ?? 'Workflow'} {ciCd.latest_run.id ? `(#${ciCd.latest_run.id})` : ''}
                  </div>
                  <StatusPill status={ciCd.latest_run.conclusion ?? ciCd.latest_run.status ?? 'UNKNOWN'} />
                </div>
                <p className="text-[11px] text-slate-400 font-mono mt-1">
                  Branch: <span className="text-cyan-300">{ciCd.latest_run.branch ?? 'master'}</span> · Event: {ciCd.latest_run.event} ·{' '}
                  {ciCd.latest_run.updated_at || ciCd.latest_run.created_at
                    ? new Date(ciCd.latest_run.updated_at || ciCd.latest_run.created_at!).toUTCString()
                    : '—'}
                </p>
                <div className="flex flex-wrap items-center gap-4 mt-2">
                  {ciCd.latest_run.html_url && (
                    <a
                      href={ciCd.latest_run.html_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[11px] text-cyan-400 hover:underline font-mono inline-flex items-center gap-1"
                    >
                      View latest run on GitHub <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                  {ciCd.actions_url && (
                    <a
                      href={ciCd.actions_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[11px] text-slate-400 hover:text-cyan-300 hover:underline font-mono inline-flex items-center gap-1"
                    >
                      Open GitHub Actions tab <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              </div>
            )}

            {!ciCd.latest_run && ciCd.actions_url && (
              <a
                href={ciCd.actions_url}
                target="_blank"
                rel="noreferrer"
                className="text-[11px] text-cyan-400 hover:underline font-mono inline-flex items-center gap-1"
              >
                Open GitHub Actions on {ciCd.repo} <ExternalLink className="w-3 h-3" />
              </a>
            )}

            {ciCd.recent_runs && ciCd.recent_runs.length > 1 && (
              <div className="space-y-1">
                <p className="text-[10px] font-mono text-slate-500 uppercase tracking-wider mb-1">Recent Workflow Runs</p>
                {ciCd.recent_runs.slice(0, 6).map((r, i) => (
                  <div key={i} className="flex items-center justify-between gap-2 px-4 py-2 rounded bg-slate-900/40 border border-slate-800/60 text-xs font-mono">
                    <div className="flex items-center gap-3 min-w-0">
                      <span className="text-slate-200 truncate">{r.name}</span>
                      {r.branch && <span className="text-[10px] text-slate-500">{r.branch}</span>}
                    </div>
                    <div className="flex items-center gap-3 flex-shrink-0">
                      <StatusPill status={r.conclusion ?? r.status ?? 'UNKNOWN'} />
                      {r.html_url && (
                        <a href={r.html_url} target="_blank" rel="noreferrer" className="text-cyan-400 hover:underline text-[10px]">
                          GitHub →
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Dataset catalog */}
      <div className="rounded-xl p-5 bg-carbon-surface border border-slate-800">
        <div className="flex items-center gap-2 mb-4 pb-3 border-b border-slate-800">
          <FileText className="w-4 h-4 text-cyan-400" />
          <h2 className="text-xs font-bold text-white uppercase font-mono tracking-wider">
            Dataset Catalog
          </h2>
        </div>
        {!datasets ? (
          <div className="flex items-center justify-center h-24 text-slate-500 font-mono text-sm">
            Loading dataset catalog…
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-800">
                  <th className="py-2 pr-4">Dataset</th>
                  <th className="py-2 pr-4">Category</th>
                  <th className="py-2 pr-4 text-right">Rows</th>
                  <th className="py-2">Source</th>
                </tr>
              </thead>
              <tbody>
                {datasets.datasets.map((d) => (
                  <tr key={d.name} className="border-b border-slate-800/50 hover:bg-slate-900/40">
                    <td className="py-2 pr-4 text-cyan-300">{d.name}</td>
                    <td className="py-2 pr-4 text-slate-400">{d.category}</td>
                    <td className="py-2 pr-4 text-right text-slate-200">{(d.rows ?? 0).toLocaleString()}</td>
                    <td className="py-2 text-slate-500">{d.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="text-[10px] text-slate-600 font-mono mt-3">
              {datasets.pdf_reports} PDF report{datasets.pdf_reports === 1 ? '' : 's'} available in the SAS Visual Analytics library.
            </p>
          </div>
        )}
      </div>

      <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800 flex items-start gap-2">
        <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
        <p className="text-[11px] text-slate-400 font-mono leading-relaxed">
          Deployment status is not claimed here. See DEPLOYMENT_GUIDE.md for the exact
          deployment procedure and what remains to be configured for your hosting provider.
        </p>
      </div>
    </div>
  );
};
