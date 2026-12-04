import React from 'react';
import { Activity, BarChart3, CircleGauge, Leaf, ShieldCheck, Target } from 'lucide-react';

interface ModuleAccuracy {
  label: string;
  value: string;
  detail: string;
  accent: 'cyan' | 'emerald' | 'amber' | 'violet' | 'slate';
}

const MODULE_ACCURACY: Record<string, ModuleAccuracy> = {
  overview: {
    label: 'KEY MODEL SCORES',
    value: '44.97% · 83.82%',
    detail: 'Energy R² · Carbon R²',
    accent: 'cyan',
  },
  energy: {
    label: 'GPU ENERGY MODEL',
    value: '44.97%',
    detail: 'Test R² · RF rich v3',
    accent: 'amber',
  },
  anomalies: {
    label: 'ANOMALY DETECTION',
    value: 'N/A',
    detail: 'Rule-based · no ground-truth accuracy',
    accent: 'violet',
  },
  carbon: {
    label: 'CARBON INTENSITY MODEL',
    value: '83.82%',
    detail: 'Test R² · Ridge compact seasonal',
    accent: 'emerald',
  },
  optimization: {
    label: 'OPTIMIZATION METHOD',
    value: 'Hypothetical',
    detail: '10% scenario · no predictive accuracy',
    accent: 'amber',
  },
  twin: {
    label: 'DIGITAL TWIN',
    value: 'Visualization',
    detail: 'Uses recorded and predicted data',
    accent: 'cyan',
  },
  sas: {
    label: 'SAS MODEL EXPORT',
    value: '35.33%',
    detail: 'Baseline test R² · HPFOREST export',
    accent: 'violet',
  },
  report: {
    label: 'EXECUTIVE REPORT',
    value: 'Integrated',
    detail: 'Summary of model and analysis results',
    accent: 'slate',
  },
  system: {
    label: 'SYSTEM HEALTH',
    value: 'Live',
    detail: 'API, datasets and artifact checks',
    accent: 'emerald',
  },
};

const accentClasses: Record<ModuleAccuracy['accent'], string> = {
  cyan: 'border-cyan-500/30 bg-cyan-500/10 text-cyan-300',
  emerald: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  amber: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  violet: 'border-violet-500/30 bg-violet-500/10 text-violet-300',
  slate: 'border-slate-600/40 bg-slate-800/70 text-slate-300',
};

export const ModuleAccuracyBadge: React.FC<{ activeTab: string }> = ({ activeTab }) => {
  const metric = MODULE_ACCURACY[activeTab] ?? MODULE_ACCURACY.overview;
  const Icon = activeTab === 'carbon' ? Leaf
    : activeTab === 'anomalies' ? ShieldCheck
    : activeTab === 'overview' ? CircleGauge
    : activeTab === 'optimization' ? Target
    : activeTab === 'system' ? Activity
    : BarChart3;

  return (
    <div className="max-w-7xl w-full mx-auto px-4 sm:px-6 pt-4">
      <div className={`rounded-xl border px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 ${accentClasses[metric.accent]}`}>
        <div className="flex items-center gap-2 min-w-0">
          <Icon className="w-4 h-4 flex-shrink-0" />
          <span className="text-[10px] font-mono font-bold tracking-[0.16em] uppercase">
            {metric.label}
          </span>
          <span className="hidden sm:inline text-[10px] text-slate-500">•</span>
          <span className="text-[10px] font-mono text-slate-400 truncate">{metric.detail}</span>
        </div>
        <div className="flex items-baseline gap-2">
          <span className="text-[9px] font-mono uppercase tracking-wider text-slate-500">Highlighted score</span>
          <strong className="text-lg font-black text-white tracking-tight">{metric.value}</strong>
        </div>
      </div>
    </div>
  );
};
