import React from 'react';
import { ServerRack } from '../../types';
import {
  X, Cpu, Zap, Activity, Gauge, Database, AlertTriangle, Info,
} from 'lucide-react';

interface RackViewerProps {
  rack: ServerRack | null;
  onClose: () => void;
}

const MetricTile = ({ icon: Icon, label, value, unit, accent = 'text-white' }: {
  icon: React.ElementType; label: string; value: string; unit?: string; accent?: string;
}) => (
  <div className="bg-slate-900/60 border border-slate-800 p-3 rounded-lg">
    <div className="text-[10px] font-mono text-slate-400 flex items-center gap-1 uppercase tracking-wider">
      <Icon className="w-3 h-3" /> {label}
    </div>
    <div className={`text-base font-bold font-mono mt-1 tabular-nums ${accent}`}>
      {value} {unit && <span className="text-[10px] text-slate-400">{unit}</span>}
    </div>
  </div>
);

export const RackViewer: React.FC<RackViewerProps> = ({ rack, onClose }) => {
  if (!rack) return null;

  const isLive = rack.source === 'live' && rack.telemetry;
  const t = rack.telemetry;

  return (
    <div className="fixed inset-y-0 right-0 z-50 w-full max-w-xl bg-carbon-surface border-l border-slate-700 p-6 overflow-y-auto shadow-2xl flex flex-col">
      <div>
        {/* Header */}
        <div className="flex items-start justify-between pb-4 border-b border-slate-700/80">
          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded-sm bg-cyan-500/15 text-cyan-300 text-xs font-mono font-semibold border border-cyan-500/30">
                {rack.id}
              </span>
              {isLive && (
                <span className="px-1.5 py-0.5 rounded-sm bg-emerald-500/10 text-emerald-400 text-[9px] font-mono font-bold border border-emerald-500/30">
                  LIVE TELEMETRY
                </span>
              )}
              {!isLive && (
                <span className="px-1.5 py-0.5 rounded-sm bg-amber-500/10 text-amber-400 text-[9px] font-mono font-bold border border-amber-500/30">
                  ILLUSTRATIVE
                </span>
              )}
            </div>
            <h3 className="text-xl font-bold text-white tracking-wide mt-1.5">{rack.name}</h3>
            <p className="text-xs text-slate-400 mt-1 font-mono">
              {isLive
                ? 'Rack-level aggregate computed from DCGM device telemetry'
                : `Cooling Architecture: ${rack.zone}`}
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg bg-slate-800/60 hover:bg-slate-700 text-slate-400 hover:text-white transition"
            aria-label="Close rack details"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {isLive && t ? (
          <>
            {/* Real rack-level telemetry */}
            <div className="grid grid-cols-2 gap-3 my-4">
              <MetricTile icon={Zap} label="Avg Power Draw" value={t.avg_power_watts?.toFixed(1) ?? '—'} unit="W" accent="text-amber-300" />
              <MetricTile icon={Zap} label="Max Power Draw" value={t.max_power_watts?.toFixed(1) ?? '—'} unit="W" accent="text-red-300" />
              <MetricTile icon={Gauge} label="Avg SM Utilisation" value={t.avg_sm_util_pct?.toFixed(1) ?? '—'} unit="%" accent="text-cyan-300" />
              <MetricTile icon={Cpu} label="Workloads Served" value={t.node_count.toLocaleString()} accent="text-white" />
              <MetricTile icon={Database} label="Recorded Energy" value={t.total_actual_kwh?.toFixed(2) ?? '—'} unit="kWh" accent="text-amber-300" />
              <MetricTile icon={Database} label="Predicted Energy" value={t.total_predicted_kwh?.toFixed(2) ?? '—'} unit="kWh" accent="text-cyan-300" />
            </div>

            <div className={`p-3 rounded-lg border flex items-start gap-2 ${
              t.anomaly_count > 0
                ? 'bg-red-500/10 border-red-500/25'
                : 'bg-emerald-500/10 border-emerald-500/25'
            }`}>
              <AlertTriangle className={`w-4 h-4 flex-shrink-0 mt-0.5 ${t.anomaly_count > 0 ? 'text-red-400' : 'text-emerald-400'}`} />
              <div>
                <p className="text-xs font-bold font-mono text-white">
                  {t.anomaly_count.toLocaleString()} anomalous device instance{t.anomaly_count === 1 ? '' : 's'}
                </p>
                <p className="text-[10px] text-slate-400 font-mono mt-0.5">
                  Flagged by the five-rule engine (ZERO_ENERGY_ACTIVE_POWER, SENSOR_INTEGRAL_MISMATCH,
                  PREDICTION_RESIDUAL_OUTLIER, ZOMBIE_IDLE_WORKLOAD, ZERO_POWER_POSITIVE_ENERGY).
                </p>
              </div>
            </div>

            <div className="p-3 mt-3 rounded-lg bg-slate-900/60 border border-slate-800 flex items-start gap-2">
              <Info className="w-4 h-4 text-cyan-400 flex-shrink-0 mt-0.5" />
              <p className="text-[10px] text-slate-400 font-mono leading-relaxed">
                Values are aggregated from real DCGM telemetry for all GPU devices on this rack.
                No GPU temperature field exists in the recorded telemetry. The 3D geometry is an
                illustrative layout. This dashboard does not control physical GPU hardware.
              </p>
            </div>
          </>
        ) : (
          <>
            {/* Illustrative rack — original mock display (kept for offline demo) */}
            <div className="grid grid-cols-3 gap-3 my-4">
              <MetricTile icon={Zap} label="Total Power" value={String(rack.totalPowerKw)} unit="kW" accent="text-amber-300" />
              <MetricTile icon={Activity} label="Avg Temp" value={String(rack.avgTempCelsius)} unit="°C" accent="text-rose-300" />
              <MetricTile icon={Cpu} label="PUE Impact" value={String(rack.pueContribution)} />
            </div>
            <p className="text-[10px] text-amber-300 font-mono p-3 rounded-lg bg-amber-500/10 border border-amber-500/25">
              Illustrative rack data — backend telemetry unavailable. Rack layout, temperatures
              and per-node power shown here are representative, not measured.
            </p>
          </>
        )}
      </div>

      <div className="pt-4 border-t border-slate-800/80 mt-6">
        <p className="text-[10px] text-slate-500 font-mono text-center leading-relaxed">
          Read-only telemetry view. CarbonIQ monitors and analyses GPU infrastructure —
          it does not control physical hardware, apply power caps, or modify scheduler
          behaviour.
        </p>
      </div>
    </div>
  );
};
