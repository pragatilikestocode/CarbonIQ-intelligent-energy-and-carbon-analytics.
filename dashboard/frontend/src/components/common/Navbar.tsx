import React, { useEffect, useState } from 'react';
import {
  Cpu,
  LayoutDashboard,
  Zap,
  AlertTriangle,
  Leaf,
  TrendingDown,
  Box,
  BarChart3,
  ClipboardList,
  CheckCircle2,
  XCircle,
  Activity,
} from 'lucide-react';
import { apiService } from '../../services/apiService';

interface NavbarProps {
  activeTab: string;
  onTabChange: (tab: string) => void;
}

const NAV_ITEMS = [
  { id: 'overview',     label: 'Overview',               icon: LayoutDashboard },
  { id: 'energy',       label: 'GPU Energy',              icon: Zap },
  { id: 'anomalies',    label: 'Anomaly Detection',       icon: AlertTriangle },
  { id: 'carbon',       label: 'Carbon Intelligence',     icon: Leaf },
  { id: 'optimization', label: 'Optimization',            icon: TrendingDown },
  { id: 'twin',         label: '3D Digital Twin',         icon: Box },
  { id: 'sas',          label: 'SAS Visual Analytics',    icon: BarChart3 },
  { id: 'report',       label: 'Executive Summary',       icon: ClipboardList },
  { id: 'system',       label: 'System Health',           icon: Activity },
];

export const Navbar: React.FC<NavbarProps> = ({ activeTab, onTabChange }) => {
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let mounted = true;
    const check = () => {
      apiService
        .health()
        .then(() => mounted && setBackendOnline(true))
        .catch(() => mounted && setBackendOnline(false));
    };
    check();
    const interval = setInterval(check, 15000);
    return () => { mounted = false; clearInterval(interval); };
  }, []);

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-800/60 backdrop-blur-xl bg-[rgba(5,7,15,0.92)]">
      <div className="px-4 sm:px-6 py-3 flex items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center gap-3 flex-shrink-0">
          <div className="relative flex items-center justify-center w-10 h-10 rounded-lg bg-slate-900 border border-cyan-500/30">
            <Cpu className="w-5 h-5 text-cyan-400" />
            <div className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-emerald-400" />
          </div>
          <div className="hidden sm:block">
            <div className="flex items-center gap-2">
              <span className="text-sm font-black tracking-widest text-white">
                CARBON<span className="text-cyan-400">IQ</span>
              </span>
              <span className="text-[10px] px-1.5 py-0.5 rounded-sm font-mono font-bold bg-slate-800 text-slate-400 border border-slate-700">
                v4.0
              </span>
            </div>
            <p className="text-[10px] font-mono text-slate-500 tracking-wider uppercase">
              GPU Energy &amp; Carbon Intelligence
            </p>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex items-center gap-0.5 overflow-x-auto py-1 flex-1" style={{ scrollbarWidth: 'none' }}>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                aria-current={isActive ? 'page' : undefined}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium transition-colors duration-150 whitespace-nowrap border ${
                  isActive
                    ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/40'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 border-transparent'
                }`}
              >
                <Icon className={`w-3 h-3 flex-shrink-0 ${isActive ? 'text-cyan-400' : ''}`} />
                <span className="hidden sm:inline">{item.label}</span>
                <span className="sm:hidden">{item.id === 'overview' ? '01' : item.id === 'energy' ? '02' : item.id === 'anomalies' ? '03' : item.id === 'carbon' ? '04' : item.id === 'optimization' ? '05' : item.id === 'twin' ? '06' : item.id === 'sas' ? '07' : item.id === 'report' ? '08' : '09'}</span>
              </button>
            );
          })}
        </nav>

        {/* Backend Status */}
        <div className="flex-shrink-0 hidden lg:flex items-center gap-1.5">
          {backendOnline === null ? (
            <span className="text-[10px] font-mono text-slate-500 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-slate-600 animate-pulse" />
              Connecting
            </span>
          ) : backendOnline ? (
            <span className="text-[10px] font-mono text-emerald-400 flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" />
              API Online
            </span>
          ) : (
            <span className="text-[10px] font-mono text-red-400 flex items-center gap-1">
              <XCircle className="w-3 h-3" />
              API Offline
            </span>
          )}
        </div>
      </div>
    </header>
  );
};
