'use client';

import { mockData } from '@/lib/mockData';
import { nseStocks } from '@/lib/nseStocks';
import type { Trade, AccountDetails, AlgoSettings, AlgoStatus } from '@/lib/types';
import { useState, useCallback, useEffect, useRef } from 'react';

// ── Types ─────────────────────────────────────────────────────
interface LiveStockData {
  symbol: string; ltp: number;
  signal: 'BUY' | 'SELL' | 'HOLD'; score: number;
  setup: string; edge: string;
  sl: number; tp1: number; tp2: number; atr: number;
  ipda_zone: 'PREMIUM' | 'DISCOUNT' | 'EQUILIBRIUM'; ipda_pct: number;
  range_high: number; range_low: number;
  mode: 'live' | 'demo'; fetched_at: string;
}
type ConnectStatus = 'idle' | 'loading' | 'connected' | 'error';
type AuthMode = 'disconnected' | 'live' | 'demo';
interface AuthSession {
  mode: AuthMode; message: string;
  connected_at: string | null; token_hint: string;
}

const ALGO_META: Record<string, { name: string; description: string; timeframes: string; capital: number; color: string }> = {
  nse_trading: {
    name: 'SMC Equity',
    description: 'Order Block + FVG + IPDA',
    timeframes: '5m / 15m / 30m',
    capital: 200_000,
    color: 'emerald',
  },
  trade: {
    name: 'ATM Options',
    description: 'EMA Trend + First Candle',
    timeframes: '5m / 15m',
    capital: 100_000,
    color: 'violet',
  },
};

const DEFAULT_SETTINGS: AlgoSettings = {
  fixed_lots: 1,
  max_loss_per_day: 5000,
  max_trades_per_day: 3,
  dry_run: true,
};

function loadSettingsFromStorage(): AlgoSettings {
  try {
    const raw = localStorage.getItem('smc_algo_settings');
    if (raw) return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
  } catch { /* ignore */ }
  return DEFAULT_SETTINGS;
}

// ── Main Page ─────────────────────────────────────────────────
export default function ArenaPage() {
  const { trades } = mockData as any;
  const typedTrades = trades as Trade[];

  // ── Trade log state ───────────────────────────────────────
  const [search, setSearch]   = useState('');
  const [filter, setFilter]   = useState<'all' | 'WIN' | 'LOSS'>('all');

  // ── NSE Explorer state ────────────────────────────────────
  const [stockQuery, setStockQuery]         = useState('');
  const [selectedSymbol, setSelectedSymbol] = useState('');
  const [strategyResult, setStrategyResult] = useState<{
    symbol: string; signal: 'BUY' | 'SELL' | 'HOLD'; score: number; edge: string;
  } | null>(null);
  const [batchResult, setBatchResult] = useState<{
    tested: number; buy: number; sell: number; hold: number;
  } | null>(null);

  // ── Block 1: Access token auth ────────────────────────────
  const [accessToken, setAccessToken]   = useState('');
  const [showToken,   setShowToken]     = useState(false);
  const [authStatus,  setAuthStatus]    = useState<ConnectStatus>('idle');
  const [authSession, setAuthSession]   = useState<AuthSession | null>(null);
  const [authError,   setAuthError]     = useState('');

  const handleAuthConnect = async () => {
    if (!accessToken.trim()) { setAuthError('Access token is required.'); return; }
    setAuthStatus('loading'); setAuthError('');
    try {
      const res = await fetch('/api/auth/connect', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ access_token: accessToken.trim() }),
      });
      const json = await res.json();
      if (!res.ok || !json.success) {
        setAuthError(json.message ?? json.detail ?? 'Connection failed.');
        setAuthStatus('error'); return;
      }
      setAuthSession({
        mode: json.mode, message: json.message,
        connected_at: json.connected_at,
        token_hint: json.token_hint ?? accessToken.slice(0, 20) + '…',
      });
      setAuthStatus('connected');
      // Auto-fetch account details and algo status after connect
      fetchAccountDetails();
      fetchAlgoStatus();
    } catch {
      setAuthError('Trading API unreachable. Run: python -m uvicorn api.main:app --reload --port 8000');
      setAuthStatus('error');
    }
  };

  const handleAuthDisconnect = async () => {
    await fetch('/api/auth/disconnect', { method: 'POST' }).catch(() => {});
    setAuthSession(null); setAuthStatus('idle'); setAuthError('');
    setAccessToken('');
    setLiveData(null); setConnectStatus('idle');
    setAccountDetails(null);
    setAlgoStatus(null);
  };

  // ── Block 2a: Account details ─────────────────────────────
  const [accountDetails, setAccountDetails] = useState<AccountDetails | null>(null);
  const [acctLoading,    setAcctLoading]    = useState(false);

  const fetchAccountDetails = useCallback(async () => {
    setAcctLoading(true);
    try {
      const res  = await fetch('/api/account/details');
      const json = await res.json();
      if (res.ok) setAccountDetails(json as AccountDetails);
    } catch { /* silently ignore */ }
    setAcctLoading(false);
  }, []);

  // ── Block 2b: Trading settings ────────────────────────────
  const [algoSettings,   setAlgoSettings]   = useState<AlgoSettings>(DEFAULT_SETTINGS);
  const [settingsDirty,  setSettingsDirty]  = useState(false);
  const [settingsSaving, setSettingsSaving] = useState(false);
  const [settingsSaved,  setSettingsSaved]  = useState(false);

  // Load from localStorage on mount
  useEffect(() => { setAlgoSettings(loadSettingsFromStorage()); }, []);

  const patchSetting = <K extends keyof AlgoSettings>(key: K, value: AlgoSettings[K]) => {
    setAlgoSettings(prev => ({ ...prev, [key]: value }));
    setSettingsDirty(true);
    setSettingsSaved(false);
  };

  const handleSaveSettings = async () => {
    setSettingsSaving(true);
    try {
      localStorage.setItem('smc_algo_settings', JSON.stringify(algoSettings));
      await fetch('/api/algo/settings', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(algoSettings),
      });
      setSettingsDirty(false);
      setSettingsSaved(true);
      setTimeout(() => setSettingsSaved(false), 2000);
    } catch { /* silently ignore */ }
    setSettingsSaving(false);
  };

  // ── Block 3: Algo selector ────────────────────────────────
  const [algoStatus,   setAlgoStatus]   = useState<AlgoStatus | null>(null);
  const [algoAction,   setAlgoAction]   = useState<'idle' | 'starting' | 'stopping'>('idle');

  const fetchAlgoStatus = useCallback(async () => {
    try {
      const res  = await fetch('/api/algo/status');
      const json = await res.json();
      if (res.ok) setAlgoStatus(json as AlgoStatus);
    } catch { /* silently ignore */ }
  }, []);

  // Poll algo status every 30s when connected
  useEffect(() => {
    if (authStatus !== 'connected') return;
    const id = setInterval(fetchAlgoStatus, 30_000);
    return () => clearInterval(id);
  }, [authStatus, fetchAlgoStatus]);

  const handleAlgoStart = async (algoKey: string) => {
    setAlgoAction('starting');
    try {
      const res  = await fetch('/api/algo/start', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ algo: algoKey }),
      });
      const json = await res.json();
      if (res.ok && json.success) {
        setAlgoStatus({ running: true, active_algo: algoKey, pid: json.pid, started_at: json.started_at, exit_code: null });
      }
    } catch { /* silently ignore */ }
    setAlgoAction('idle');
  };

  const handleAlgoStop = async () => {
    setAlgoAction('stopping');
    try {
      await fetch('/api/algo/stop', { method: 'POST' });
      setAlgoStatus(prev => prev ? { ...prev, running: false, active_algo: null, pid: null } : null);
    } catch { /* silently ignore */ }
    setAlgoAction('idle');
  };

  // ── Per-stock live data ───────────────────────────────────
  const [liveData,      setLiveData]      = useState<LiveStockData | null>(null);
  const [connectStatus, setConnectStatus] = useState<ConnectStatus>('idle');
  const [connectError,  setConnectError]  = useState('');

  const handleConnectApi = useCallback(async () => {
    setConnectStatus('loading'); setConnectError(''); setLiveData(null);
    try {
      const res  = await fetch(`/api/stock/${selectedSymbol}`);
      const json = await res.json();
      if (!res.ok) { setConnectError(json.error ?? json.detail ?? 'Unknown error'); setConnectStatus('error'); return; }
      setLiveData(json as LiveStockData); setConnectStatus('connected');
    } catch { setConnectError('Could not reach the trading API.'); setConnectStatus('error'); }
  }, [selectedSymbol]);

  // Auto-refresh stock every 30s while connected + market open
  const REFRESH_INTERVAL = 30_000;
  const [countdown,    setCountdown]    = useState(REFRESH_INTERVAL / 1000);
  const [autoRefresh,  setAutoRefresh]  = useState(true);
  const countdownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const isMarketOpen = () => {
    const now  = new Date();
    const day  = now.getDay();
    const mins = now.getHours() * 60 + now.getMinutes();
    return day >= 1 && day <= 5 && mins >= 555 && mins <= 930;
  };

  useEffect(() => {
    if (connectStatus !== 'connected' || !autoRefresh) {
      if (countdownRef.current) clearInterval(countdownRef.current);
      setCountdown(REFRESH_INTERVAL / 1000);
      return;
    }
    setCountdown(REFRESH_INTERVAL / 1000);
    countdownRef.current = setInterval(() => {
      setCountdown(prev => {
        if (prev <= 1) {
          if (isMarketOpen()) handleConnectApi();
          return REFRESH_INTERVAL / 1000;
        }
        return prev - 1;
      });
    }, 1000);
    return () => { if (countdownRef.current) clearInterval(countdownRef.current); };
  }, [connectStatus, autoRefresh, handleConnectApi]);

  useEffect(() => {
    setAutoRefresh(true);
    setCountdown(REFRESH_INTERVAL / 1000);
  }, [selectedSymbol]);

  // ── CSV export ────────────────────────────────────────────
  const exportToCSV = () => {
    const headers = ['Date','Stock','Side','Setup','Entry','SL','TP2','Exit','Qty','P&L','Result'];
    const rows    = typedTrades.map(t => [t.date,t.symbol,t.side,t.setup,t.entry,t.sl,t.tp2,t.exit,t.qty,t.net_pnl,t.result]);
    const csv     = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const a       = document.createElement('a');
    a.href        = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    a.download    = `smc_trades_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
  };

  // ── NSE helpers ───────────────────────────────────────────
  const query          = stockQuery.trim().toUpperCase();
  const filteredStocks = nseStocks.filter(s => s.symbol.includes(query) || s.name.toUpperCase().includes(query));
  const selectedStock  = nseStocks.find(s => s.symbol === selectedSymbol) ?? null;

  const getMockStrategy = (symbol: string) => {
    const code    = symbol.split('').reduce((sum, c) => sum + c.charCodeAt(0), 0);
    const signals = ['BUY', 'HOLD', 'SELL'] as const;
    const signal  = signals[code % signals.length];
    const score   = 60 + (code % 31);
    const edge    = signal === 'BUY' ? 'Order block support with rising momentum'
      : signal === 'SELL' ? 'Resistance zone with weak follow-through'
      : 'Range-bound; wait for confirmation';
    return { symbol, signal, score, edge };
  };

  const handleTestStrategy       = () => { if (selectedStock) setStrategyResult(getMockStrategy(selectedStock.symbol)); };
  const handleTestVisibleStocks  = () => {
    const counts = filteredStocks.reduce((acc, s) => {
      const r = getMockStrategy(s.symbol).signal;
      if (r === 'BUY') acc.buy++; else if (r === 'SELL') acc.sell++; else acc.hold++;
      acc.tested++; return acc;
    }, { tested: 0, buy: 0, sell: 0, hold: 0 });
    setBatchResult(counts);
  };
  const handleTestAllStocks = () => {
    const counts = nseStocks.reduce((acc, s) => {
      const r = getMockStrategy(s.symbol).signal;
      if (r === 'BUY') acc.buy++; else if (r === 'SELL') acc.sell++; else acc.hold++;
      acc.tested++; return acc;
    }, { tested: 0, buy: 0, sell: 0, hold: 0 });
    setBatchResult(counts);
  };

  // ── Status helpers ────────────────────────────────────────
  const isLive = authStatus === 'connected' && authSession?.mode === 'live';
  const isDemo = authStatus === 'connected' && authSession?.mode === 'demo';
  const isConn = authStatus === 'connected';

  return (
    <div className="space-y-6">

      {/* Page Title */}
      <div>
        <h1 className="text-3xl font-bold mb-2">Live Arena</h1>
        <p className="text-slate-400">Connect your Groww account · configure settings · run algos · explore NSE stocks</p>
      </div>

      {/* ════════════════════════════════════════════
          BLOCK 1 — ACCESS TOKEN AUTH
      ════════════════════════════════════════════ */}
      <div className="relative overflow-hidden rounded-3xl border border-white/10">

        {/* Gradient layers */}
        <div className="absolute inset-0 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900" />
        <div className={`absolute inset-0 transition-opacity duration-700 ${isLive ? 'opacity-100' : 'opacity-0'} bg-gradient-to-br from-emerald-950/60 via-slate-950 to-slate-950`} />
        <div className={`absolute inset-0 transition-opacity duration-700 ${isDemo ? 'opacity-100' : 'opacity-0'} bg-gradient-to-br from-amber-950/40 via-slate-950 to-slate-950`} />
        <div className={`absolute inset-0 transition-opacity duration-500 ${authStatus === 'error' ? 'opacity-100' : 'opacity-0'} bg-gradient-to-br from-rose-950/40 via-slate-950 to-slate-950`} />
        <div className={`absolute -top-20 -right-20 w-64 h-64 rounded-full blur-3xl transition-all duration-700 ${isLive ? 'bg-emerald-500/15' : isDemo ? 'bg-amber-500/10' : 'bg-indigo-500/8'}`} />

        <div className="relative p-7">

          {/* Header */}
          <div className="flex flex-wrap items-start justify-between gap-4 mb-7">
            <div className="flex items-center gap-4">
              <div className={`w-12 h-12 rounded-2xl flex items-center justify-center text-xl transition-all duration-500 ${isLive ? 'bg-emerald-500/20 shadow-lg shadow-emerald-500/20' : isDemo ? 'bg-amber-500/15' : 'bg-white/5'}`}>
                {isLive ? '🔗' : isDemo ? '🧪' : '🔑'}
              </div>
              <div>
                <div className="text-xs font-semibold uppercase tracking-[0.25em] text-slate-500 mb-1">Groww Trading</div>
                <h2 className="text-2xl font-bold text-white leading-tight">
                  {isLive ? 'Connected · Live' : isDemo ? 'Connected · Demo' : 'Access Token Auth'}
                </h2>
              </div>
            </div>
            {/* Status pill */}
            <div className={`flex items-center gap-2.5 px-4 py-2 rounded-full text-xs font-bold border backdrop-blur-sm transition-all duration-500 ${
              isLive                    ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300' :
              isDemo                    ? 'bg-amber-500/15  border-amber-500/40  text-amber-300'   :
              authStatus === 'error'    ? 'bg-rose-500/15   border-rose-500/40   text-rose-300'    :
              authStatus === 'loading'  ? 'bg-blue-500/15   border-blue-500/40   text-blue-300'    :
              'bg-white/5 border-white/10 text-slate-500'
            }`}>
              <span className={`w-2 h-2 rounded-full ${
                isLive                   ? 'bg-emerald-400 animate-pulse' :
                isDemo                   ? 'bg-amber-400 animate-pulse'   :
                authStatus === 'loading' ? 'bg-blue-400 animate-pulse'    :
                authStatus === 'error'   ? 'bg-rose-400'                   : 'bg-slate-600'
              }`} />
              {isLive ? 'Live' : isDemo ? 'Demo' : authStatus === 'loading' ? 'Connecting…' : authStatus === 'error' ? 'Failed' : 'Disconnected'}
            </div>
          </div>

          {isConn && authSession ? (
            /* Connected state */
            <div className="space-y-5">
              <div className="grid sm:grid-cols-3 gap-3">
                <div className="rounded-2xl bg-white/5 border border-white/8 p-4">
                  <div className="text-xs text-slate-500 uppercase tracking-widest mb-2">Access Token</div>
                  <div className="font-mono text-sm text-slate-200 truncate">{authSession.token_hint}</div>
                </div>
                <div className="rounded-2xl bg-white/5 border border-white/8 p-4">
                  <div className="text-xs text-slate-500 uppercase tracking-widest mb-2">Mode</div>
                  <div className={`text-sm font-bold ${isLive ? 'text-emerald-400' : 'text-amber-400'}`}>
                    {isLive ? '🟢 Live Groww API' : '🟡 Demo (pip install growwapi)'}
                  </div>
                </div>
                <div className="rounded-2xl bg-white/5 border border-white/8 p-4">
                  <div className="text-xs text-slate-500 uppercase tracking-widest mb-2">Connected at</div>
                  <div className="font-mono text-sm text-slate-200">
                    {authSession.connected_at ? new Date(authSession.connected_at).toLocaleTimeString() : '—'}
                  </div>
                </div>
              </div>
              <div className="text-xs text-slate-500 italic">{authSession.message}</div>
              <button
                onClick={handleAuthDisconnect}
                className="inline-flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 px-5 py-2.5 text-sm font-semibold text-rose-300 hover:bg-rose-500/20 transition-all"
              >
                <span>✕</span> Disconnect
              </button>
            </div>
          ) : (
            /* Token input */
            <div className="space-y-5">
              <div className="space-y-2">
                <label className="block text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                  Access Token
                  <span className="ml-2 normal-case tracking-normal text-slate-600 font-normal">
                    — from Groww Developer Portal
                  </span>
                </label>
                <div className="relative">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-600 text-sm select-none">🔑</div>
                  <input
                    type={showToken ? 'text' : 'password'}
                    placeholder="Paste your Groww access token…"
                    value={accessToken}
                    onChange={e => setAccessToken(e.target.value)}
                    disabled={authStatus === 'loading'}
                    onKeyDown={e => e.key === 'Enter' && handleAuthConnect()}
                    className="w-full rounded-2xl border border-white/10 bg-slate-950/70 pl-10 pr-20 py-3.5 text-sm text-white font-mono placeholder-slate-700 outline-none focus:border-emerald-500/60 focus:ring-2 focus:ring-emerald-500/15 transition-all disabled:opacity-50"
                  />
                  <button
                    type="button"
                    onClick={() => setShowToken(s => !s)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-xs font-semibold text-slate-500 hover:text-slate-300 transition"
                  >
                    {showToken ? 'Hide' : 'Show'}
                  </button>
                </div>
                <p className="text-xs text-slate-600">
                  Get your token at Groww Developer Portal → API Keys → Generate Access Token
                </p>
              </div>

              {authError && (
                <div className="flex items-start gap-3 rounded-2xl bg-rose-500/10 border border-rose-500/20 px-4 py-3 text-sm text-rose-300">
                  <span className="shrink-0 mt-0.5">⚠</span>
                  <span>{authError}</span>
                </div>
              )}

              <div className="flex flex-wrap items-center gap-4">
                <button
                  onClick={handleAuthConnect}
                  disabled={authStatus === 'loading' || !accessToken.trim()}
                  className={`relative inline-flex items-center gap-2.5 rounded-full px-7 py-3 text-sm font-bold transition-all duration-300 ${
                    authStatus === 'loading'
                      ? 'bg-slate-700 text-slate-400 cursor-wait'
                      : 'bg-gradient-to-r from-emerald-500 to-teal-500 text-slate-950 shadow-lg shadow-emerald-500/25 hover:shadow-emerald-500/40 hover:scale-[1.02] disabled:opacity-40 disabled:cursor-not-allowed disabled:scale-100'
                  }`}
                >
                  {authStatus === 'loading' ? <><span className="animate-spin">⟳</span> Connecting…</> : <><span>⚡</span> Connect to Groww</>}
                </button>
                <p className="text-xs text-slate-600 max-w-xs">
                  Token is sent only to your local FastAPI server — never stored or shared externally.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ════════════════════════════════════════════
          BLOCK 2 — ACCOUNT DETAILS + SETTINGS
          (visible only when connected)
      ════════════════════════════════════════════ */}
      {isConn && (
        <div className="grid gap-6 lg:grid-cols-2">

          {/* 2a — Account Details */}
          <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6">
            <div className="absolute -top-12 -right-12 w-40 h-40 rounded-full blur-3xl bg-cyan-500/8" />
            <div className="relative">

              <div className="flex items-center justify-between mb-5">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-cyan-500/15 flex items-center justify-center text-lg">💰</div>
                  <div>
                    <div className="text-xs text-slate-500 uppercase tracking-widest">Groww Account</div>
                    <h3 className="text-lg font-bold text-white">Account Details</h3>
                  </div>
                </div>
                <button
                  onClick={fetchAccountDetails}
                  disabled={acctLoading}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/5 border border-white/10 text-xs text-slate-400 hover:border-cyan-400/40 hover:text-slate-200 transition disabled:opacity-40"
                >
                  <span className={acctLoading ? 'animate-spin' : ''}>↻</span>
                  {acctLoading ? 'Fetching…' : 'Refresh'}
                </button>
              </div>

              {accountDetails ? (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-2xl bg-emerald-500/8 border border-emerald-500/15 p-4">
                      <div className="text-xs text-slate-500 mb-1">Available Cash</div>
                      <div className="text-2xl font-black text-emerald-300 font-mono">
                        ₹{accountDetails.available_cash.toLocaleString('en-IN')}
                      </div>
                    </div>
                    <div className="rounded-2xl bg-blue-500/8 border border-blue-500/15 p-4">
                      <div className="text-xs text-slate-500 mb-1">Portfolio Value</div>
                      <div className="text-2xl font-black text-blue-300 font-mono">
                        ₹{accountDetails.portfolio_value.toLocaleString('en-IN')}
                      </div>
                    </div>
                  </div>
                  <div className="rounded-2xl bg-white/5 border border-white/8 p-4 flex items-center justify-between">
                    <div>
                      <div className="text-xs text-slate-500 mb-1">Open Positions</div>
                      <div className="text-xl font-black text-white">{accountDetails.open_positions}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs text-slate-500 mb-1">Data Mode</div>
                      <div className={`text-sm font-bold ${accountDetails.mode === 'live' ? 'text-emerald-400' : 'text-amber-400'}`}>
                        {accountDetails.mode === 'live' ? '🟢 Live' : '🟡 Demo'}
                      </div>
                    </div>
                  </div>
                  <div className="text-xs text-slate-600 text-right">
                    Synced {new Date(accountDetails.fetched_at).toLocaleTimeString()}
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center justify-center py-10 text-center gap-3">
                  <div className="w-12 h-12 rounded-2xl bg-white/5 flex items-center justify-center text-xl">📊</div>
                  <div className="text-slate-400 text-sm">Click Refresh to load account data</div>
                </div>
              )}
            </div>
          </div>

          {/* 2b — Trading Settings */}
          <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6">
            <div className="absolute -top-12 -left-12 w-40 h-40 rounded-full blur-3xl bg-violet-500/8" />
            <div className="relative">

              <div className="flex items-center justify-between mb-5">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-violet-500/15 flex items-center justify-center text-lg">⚙️</div>
                  <div>
                    <div className="text-xs text-slate-500 uppercase tracking-widest">Configuration</div>
                    <h3 className="text-lg font-bold text-white">Trading Settings</h3>
                  </div>
                </div>
                {settingsDirty && (
                  <span className="text-xs text-amber-400 font-semibold animate-pulse">Unsaved</span>
                )}
              </div>

              <div className="space-y-4">

                {/* Fixed Lots */}
                <div>
                  <label className="text-xs text-slate-400 uppercase tracking-widest mb-2 block">Fixed Lots</label>
                  <div className="flex gap-2">
                    {[1, 2, 3, 5].map(n => (
                      <button
                        key={n}
                        onClick={() => patchSetting('fixed_lots', n)}
                        className={`flex-1 py-2 rounded-xl text-sm font-bold border transition ${
                          algoSettings.fixed_lots === n
                            ? 'bg-violet-500/20 border-violet-500/50 text-violet-300'
                            : 'bg-white/5 border-white/10 text-slate-400 hover:border-violet-400/40'
                        }`}
                      >
                        {n}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Max Loss / Day */}
                <div>
                  <label className="text-xs text-slate-400 uppercase tracking-widest mb-2 block">
                    Max Loss / Day <span className="text-slate-600 normal-case tracking-normal">(₹)</span>
                  </label>
                  <div className="flex gap-2">
                    {[2000, 5000, 10000, 20000].map(n => (
                      <button
                        key={n}
                        onClick={() => patchSetting('max_loss_per_day', n)}
                        className={`flex-1 py-2 rounded-xl text-xs font-bold border transition ${
                          algoSettings.max_loss_per_day === n
                            ? 'bg-rose-500/20 border-rose-500/50 text-rose-300'
                            : 'bg-white/5 border-white/10 text-slate-400 hover:border-rose-400/40'
                        }`}
                      >
                        {n >= 1000 ? `${n / 1000}k` : n}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Max Trades / Day */}
                <div>
                  <label className="text-xs text-slate-400 uppercase tracking-widest mb-2 block">Max Trades / Day</label>
                  <div className="flex gap-2">
                    {[1, 2, 3, 5].map(n => (
                      <button
                        key={n}
                        onClick={() => patchSetting('max_trades_per_day', n)}
                        className={`flex-1 py-2 rounded-xl text-sm font-bold border transition ${
                          algoSettings.max_trades_per_day === n
                            ? 'bg-amber-500/20 border-amber-500/50 text-amber-300'
                            : 'bg-white/5 border-white/10 text-slate-400 hover:border-amber-400/40'
                        }`}
                      >
                        {n}
                      </button>
                    ))}
                  </div>
                </div>

                {/* DRY_RUN toggle */}
                <div className="flex items-center justify-between p-4 rounded-2xl bg-white/5 border border-white/8">
                  <div>
                    <div className="text-sm font-semibold text-white">Paper Trading (DRY RUN)</div>
                    <div className="text-xs text-slate-500 mt-0.5">Orders simulated — no real trades placed</div>
                  </div>
                  <button
                    onClick={() => patchSetting('dry_run', !algoSettings.dry_run)}
                    className={`relative w-12 h-6 rounded-full transition-all duration-300 ${algoSettings.dry_run ? 'bg-emerald-500' : 'bg-rose-500'}`}
                  >
                    <span className={`absolute top-1 w-4 h-4 rounded-full bg-white shadow transition-all duration-300 ${algoSettings.dry_run ? 'left-1' : 'left-7'}`} />
                  </button>
                </div>

                {/* Save button */}
                <button
                  onClick={handleSaveSettings}
                  disabled={settingsSaving || !settingsDirty}
                  className={`w-full py-3 rounded-2xl text-sm font-bold transition-all ${
                    settingsSaved
                      ? 'bg-emerald-500/20 border border-emerald-500/40 text-emerald-300'
                      : settingsDirty
                      ? 'bg-gradient-to-r from-violet-500 to-purple-500 text-white shadow-lg shadow-violet-500/20 hover:scale-[1.01]'
                      : 'bg-white/5 border border-white/10 text-slate-600 cursor-not-allowed'
                  }`}
                >
                  {settingsSaving ? '⟳ Saving…' : settingsSaved ? '✓ Saved' : 'Save Settings'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════════════════════════════════
          BLOCK 3 — ALGO SELECTOR
          (visible only when connected)
      ════════════════════════════════════════════ */}
      {isConn && (
        <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6">
          <div className="absolute -bottom-16 -right-16 w-48 h-48 rounded-full blur-3xl bg-indigo-500/10" />
          <div className="relative">

            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-indigo-500/15 flex items-center justify-center text-lg">🤖</div>
                <div>
                  <div className="text-xs text-slate-500 uppercase tracking-widest">Strategy Engine</div>
                  <h3 className="text-xl font-bold text-white">Algo Selector</h3>
                </div>
              </div>
              {algoStatus?.running && (
                <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-xs font-bold text-emerald-300">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  Running · PID {algoStatus.pid}
                </div>
              )}
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              {Object.entries(ALGO_META).map(([key, meta]) => {
                const isActive  = algoStatus?.running && algoStatus.active_algo === key;
                const isRunning = algoStatus?.running && algoStatus.active_algo !== key;
                const accent    = meta.color === 'emerald' ? 'emerald' : 'violet';

                return (
                  <div
                    key={key}
                    className={`relative rounded-2xl border p-5 transition-all duration-300 ${
                      isActive
                        ? `border-${accent}-500/50 bg-${accent}-500/8 shadow-lg shadow-${accent}-500/10`
                        : 'border-white/10 bg-white/3 hover:border-white/20'
                    }`}
                  >
                    {/* Active glow */}
                    {isActive && (
                      <div className={`absolute -top-6 -right-6 w-24 h-24 rounded-full blur-2xl bg-${accent}-500/20`} />
                    )}

                    <div className="relative">
                      {/* Header */}
                      <div className="flex items-start justify-between mb-3">
                        <div>
                          <div className={`text-lg font-black ${isActive ? `text-${accent}-300` : 'text-white'}`}>
                            {meta.name}
                          </div>
                          <div className="text-xs text-slate-500 mt-0.5">{key}.py</div>
                        </div>
                        {isActive ? (
                          <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-bold bg-${accent}-500/20 text-${accent}-300 border border-${accent}-500/30`}>
                            <span className="w-1.5 h-1.5 rounded-full bg-current animate-pulse" />
                            Active
                          </div>
                        ) : (
                          <div className="px-2.5 py-1 rounded-full text-xs font-bold bg-slate-800 text-slate-500 border border-white/8">
                            Idle
                          </div>
                        )}
                      </div>

                      {/* Info grid */}
                      <div className="grid grid-cols-2 gap-2 mb-4">
                        <div className="rounded-xl bg-white/5 p-2.5">
                          <div className="text-xs text-slate-600 mb-1">Strategy</div>
                          <div className="text-xs font-semibold text-slate-300">{meta.description}</div>
                        </div>
                        <div className="rounded-xl bg-white/5 p-2.5">
                          <div className="text-xs text-slate-600 mb-1">Timeframes</div>
                          <div className="text-xs font-semibold text-slate-300">{meta.timeframes}</div>
                        </div>
                        <div className="rounded-xl bg-white/5 p-2.5">
                          <div className="text-xs text-slate-600 mb-1">Capital</div>
                          <div className="text-xs font-semibold text-emerald-400">
                            ₹{(meta.capital / 1000).toFixed(0)}k
                          </div>
                        </div>
                        <div className="rounded-xl bg-white/5 p-2.5">
                          <div className="text-xs text-slate-600 mb-1">Mode</div>
                          <div className={`text-xs font-semibold ${algoSettings.dry_run ? 'text-amber-400' : 'text-emerald-400'}`}>
                            {algoSettings.dry_run ? 'Paper' : 'Live'}
                          </div>
                        </div>
                      </div>

                      {/* Started at info */}
                      {isActive && algoStatus?.started_at && (
                        <div className="text-xs text-slate-500 mb-3">
                          Started {new Date(algoStatus.started_at).toLocaleTimeString()}
                        </div>
                      )}

                      {/* Action button */}
                      {isActive ? (
                        <button
                          onClick={handleAlgoStop}
                          disabled={algoAction !== 'idle'}
                          className="w-full py-2.5 rounded-xl text-sm font-bold border border-rose-500/30 bg-rose-500/10 text-rose-300 hover:bg-rose-500/20 transition disabled:opacity-40"
                        >
                          {algoAction === 'stopping' ? '⟳ Stopping…' : '■ Stop Algo'}
                        </button>
                      ) : (
                        <button
                          onClick={() => handleAlgoStart(key)}
                          disabled={algoAction !== 'idle' || isRunning}
                          className={`w-full py-2.5 rounded-xl text-sm font-bold transition disabled:opacity-40 ${
                            isRunning
                              ? 'bg-white/5 border border-white/10 text-slate-600 cursor-not-allowed'
                              : `bg-gradient-to-r from-${accent}-500/20 to-${accent}-600/20 border border-${accent}-500/30 text-${accent}-300 hover:from-${accent}-500/30 hover:to-${accent}-600/30`
                          }`}
                        >
                          {algoAction === 'starting' ? '⟳ Starting…' : isRunning ? 'Another algo running' : '▶ Start Algo'}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Disclaimer */}
            <div className="mt-4 flex items-start gap-2 p-3 rounded-xl bg-amber-500/5 border border-amber-500/15">
              <span className="text-amber-400 text-sm shrink-0 mt-0.5">⚠</span>
              <p className="text-xs text-amber-400/80">
                {algoSettings.dry_run
                  ? 'Paper trading mode — no real orders will be placed. Toggle DRY RUN off in settings to go live.'
                  : 'LIVE trading mode is active. Real orders will be placed. Max loss/day: ₹' + algoSettings.max_loss_per_day.toLocaleString('en-IN') + '.'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════════════════════════════════
          NSE STOCK EXPLORER  (existing, unchanged)
      ════════════════════════════════════════════ */}
      <div className="glass-card bg-slate-950/90 border-white/10">

        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold">NSE Stock Explorer</h2>
            <p className="text-sm text-slate-400 mt-1">
              {filteredStocks.length} of {nseStocks.length} symbols · select a stock · run strategy pulse
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button onClick={handleTestVisibleStocks}
              className="rounded-full bg-emerald-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400">
              Test Visible
            </button>
            <button onClick={handleTestAllStocks}
              className="rounded-full border border-white/10 bg-slate-900/80 px-4 py-2 text-sm font-semibold text-slate-100 transition hover:border-emerald-400 hover:bg-slate-950">
              Test All NSE
            </button>
          </div>
        </div>

        <input
          type="text"
          placeholder="Search NSE symbols or company names…"
          value={stockQuery}
          onChange={e => setStockQuery(e.target.value)}
          className="w-full rounded-2xl border border-white/10 bg-slate-950/60 px-4 py-3 text-sm text-white outline-none transition focus:border-emerald-500/60 focus:ring-2 focus:ring-emerald-500/15 mb-5"
        />

        <div className="grid gap-5 lg:grid-cols-[1.2fr_0.8fr] lg:items-start">

          <div className="flex flex-col">
            <div className="overflow-y-auto rounded-2xl border border-white/5 bg-slate-950/40 p-3" style={{ maxHeight: 'min(520px, 60vh)' }}>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 xl:grid-cols-4">
                {filteredStocks.map(stock => {
                  const isSel = stock.symbol === selectedSymbol;
                  return (
                    <button
                      key={stock.symbol}
                      onClick={() => { setSelectedSymbol(stock.symbol); setLiveData(null); setConnectStatus('idle'); }}
                      className={`rounded-xl border px-3 py-2.5 text-left transition-all duration-150 ${
                        isSel
                          ? 'border-emerald-400/60 bg-emerald-500/10 shadow-sm shadow-emerald-500/10'
                          : 'border-white/8 bg-slate-900/50 hover:border-emerald-400/40 hover:bg-slate-900'
                      }`}
                    >
                      <div className={`text-sm font-bold ${isSel ? 'text-emerald-300' : 'text-slate-200'}`}>{stock.symbol}</div>
                      <div className="text-xs text-slate-600 truncate mt-0.5">{stock.name}</div>
                    </button>
                  );
                })}
                {filteredStocks.length === 0 && (
                  <div className="col-span-full py-10 text-center text-slate-600 text-sm">No symbols match &quot;{stockQuery}&quot;</div>
                )}
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-white/10 bg-slate-950/70 p-5 space-y-5">
            {!selectedStock ? (
              <div className="flex flex-col items-center justify-center py-14 text-center gap-3">
                <div className="w-14 h-14 rounded-2xl bg-white/5 flex items-center justify-center text-2xl">📊</div>
                <div className="text-slate-400 font-semibold">No stock selected</div>
                <div className="text-xs text-slate-600 max-w-[180px]">Click any stock from the list to see signals and live data</div>
              </div>
            ) : (
              <>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-xs text-slate-500 uppercase tracking-widest mb-1">Selected</div>
                    <div className="text-3xl font-black text-white">{selectedStock.symbol}</div>
                    <div className="text-xs text-slate-500 mt-1 leading-relaxed">{selectedStock.name}</div>
                  </div>
                  <div className={`shrink-0 w-10 h-10 rounded-xl flex items-center justify-center text-lg font-black ${
                    strategyResult?.symbol === selectedStock.symbol
                      ? strategyResult.signal === 'BUY' ? 'bg-emerald-500/20 text-emerald-300'
                      : strategyResult.signal === 'SELL' ? 'bg-rose-500/20 text-rose-300'
                      : 'bg-slate-700 text-slate-300'
                      : 'bg-white/5 text-slate-500'
                  }`}>
                    {strategyResult?.symbol === selectedStock.symbol
                      ? strategyResult.signal === 'BUY' ? '↑' : strategyResult.signal === 'SELL' ? '↓' : '–'
                      : '?'}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button onClick={handleTestStrategy}
                    className="rounded-xl bg-white/5 border border-white/10 px-4 py-2 text-xs font-semibold text-slate-300 hover:border-emerald-400/40 hover:bg-slate-900 transition">
                    Strategy pulse
                  </button>
                </div>

                {strategyResult && strategyResult.symbol === selectedStock.symbol && (
                  <div className={`rounded-2xl border p-4 space-y-3 ${
                    strategyResult.signal === 'BUY'  ? 'border-emerald-500/20 bg-emerald-500/5'
                    : strategyResult.signal === 'SELL' ? 'border-rose-500/20 bg-rose-500/5'
                    : 'border-white/10 bg-white/3'
                  }`}>
                    <div className="flex items-center justify-between">
                      <span className={`rounded-lg px-3 py-1.5 text-sm font-black ${
                        strategyResult.signal === 'BUY'  ? 'bg-emerald-500/20 text-emerald-300'
                        : strategyResult.signal === 'SELL' ? 'bg-rose-500/20 text-rose-300'
                        : 'bg-slate-700 text-slate-200'
                      }`}>{strategyResult.signal}</span>
                      <span className="text-2xl font-black text-white">{strategyResult.score}%</span>
                    </div>
                    <p className="text-xs text-slate-400">{strategyResult.edge}</p>
                  </div>
                )}

                {batchResult && (
                  <div className="rounded-2xl border border-white/10 bg-white/3 p-4">
                    <div className="text-xs text-slate-500 mb-3">Batch scan · {batchResult.tested} stocks</div>
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="rounded-xl bg-emerald-500/10 py-2">
                        <div className="text-xs text-slate-500">BUY</div>
                        <div className="text-lg font-black text-emerald-300">{batchResult.buy}</div>
                      </div>
                      <div className="rounded-xl bg-rose-500/10 py-2">
                        <div className="text-xs text-slate-500">SELL</div>
                        <div className="text-lg font-black text-rose-300">{batchResult.sell}</div>
                      </div>
                      <div className="rounded-xl bg-slate-700/60 py-2">
                        <div className="text-xs text-slate-500">HOLD</div>
                        <div className="text-lg font-black text-slate-200">{batchResult.hold}</div>
                      </div>
                    </div>
                  </div>
                )}

                <div className="border-t border-white/8 pt-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="text-xs text-slate-500 uppercase tracking-widest">Live data · {selectedStock.symbol}</div>
                    <div className={`w-2 h-2 rounded-full ${
                      connectStatus === 'connected' ? 'bg-emerald-400 animate-pulse'
                      : connectStatus === 'error'   ? 'bg-rose-400'
                      : connectStatus === 'loading' ? 'bg-amber-400 animate-pulse'
                      : 'bg-slate-700'
                    }`} />
                  </div>

                  <button
                    onClick={handleConnectApi}
                    disabled={connectStatus === 'loading'}
                    className={`w-full rounded-xl px-4 py-2.5 text-sm font-bold transition-all ${
                      connectStatus === 'connected' ? 'bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/25'
                      : connectStatus === 'loading' ? 'bg-amber-500/10 border border-amber-500/20 text-amber-300 cursor-wait'
                      : connectStatus === 'error'   ? 'bg-rose-500/10 border border-rose-500/20 text-rose-300 hover:bg-rose-500/15'
                      : 'bg-white/5 border border-white/10 text-slate-300 hover:border-emerald-400/40 hover:bg-slate-800'
                    }`}
                  >
                    {connectStatus === 'loading'   ? '⟳ Fetching…'
                      : connectStatus === 'connected' ? '↻ Refresh'
                      : connectStatus === 'error'     ? '⚠ Retry'
                      : '⚡ Fetch Live Data'}
                  </button>

                  {connectStatus === 'error' && (
                    <p className="text-xs text-rose-400">{connectError}</p>
                  )}

                  {liveData && connectStatus === 'connected' && (
                    <div className="rounded-2xl border border-emerald-500/20 bg-emerald-500/5 p-4 space-y-3">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="text-xs text-slate-500 uppercase tracking-widest">LTP</div>
                          <div className="text-2xl font-black text-white font-mono">₹{liveData.ltp.toLocaleString('en-IN',{minimumFractionDigits:2})}</div>
                        </div>
                        <div className="text-right">
                          <div className={`rounded-lg px-2.5 py-1 text-xs font-black ${liveData.signal==='BUY'?'bg-emerald-500/20 text-emerald-300':liveData.signal==='SELL'?'bg-rose-500/20 text-rose-300':'bg-slate-700 text-slate-200'}`}>{liveData.signal}</div>
                          <div className="text-xs text-slate-500 mt-1">{liveData.score}%</div>
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="rounded-xl bg-slate-900/60 p-2.5">
                          <div className="text-xs text-slate-500">Setup</div>
                          <div className="text-sm font-bold text-amber-300">{liveData.setup}</div>
                        </div>
                        <div className="rounded-xl bg-slate-900/60 p-2.5">
                          <div className="text-xs text-slate-500">IPDA Zone</div>
                          <div className={`text-sm font-bold ${liveData.ipda_zone==='DISCOUNT'?'text-emerald-300':liveData.ipda_zone==='PREMIUM'?'text-rose-300':'text-slate-300'}`}>{liveData.ipda_zone}</div>
                        </div>
                      </div>
                      <div className="grid grid-cols-3 gap-2 text-center text-xs">
                        <div className="rounded-xl bg-rose-500/10 p-2"><div className="text-slate-500">SL</div><div className="font-mono font-bold text-rose-300">₹{liveData.sl}</div></div>
                        <div className="rounded-xl bg-slate-800/60 p-2"><div className="text-slate-500">TP1</div><div className="font-mono font-bold text-slate-200">₹{liveData.tp1}</div></div>
                        <div className="rounded-xl bg-emerald-500/10 p-2"><div className="text-slate-500">TP2</div><div className="font-mono font-bold text-emerald-300">₹{liveData.tp2}</div></div>
                      </div>
                      <p className="text-xs text-slate-500 italic">{liveData.edge}</p>
                      <div className="flex items-center justify-between text-xs text-slate-600">
                        <span>{liveData.mode === 'live' ? '🟢 Live' : '🟡 Demo'}</span>
                        <span>{new Date(liveData.fetched_at).toLocaleTimeString()}</span>
                      </div>
                      <div className="flex items-center justify-between pt-2 border-t border-white/8">
                        <button
                          onClick={() => setAutoRefresh(r => !r)}
                          className={`flex items-center gap-1.5 text-xs font-semibold transition ${autoRefresh ? 'text-emerald-400' : 'text-slate-600 hover:text-slate-400'}`}
                        >
                          <span className={`w-1.5 h-1.5 rounded-full ${autoRefresh ? 'bg-emerald-400 animate-pulse' : 'bg-slate-600'}`} />
                          {autoRefresh ? 'Auto-refresh on' : 'Auto-refresh off'}
                        </button>
                        {autoRefresh && (
                          <span className="text-xs text-slate-600 font-mono">
                            {isMarketOpen() ? `↻ ${countdown}s` : 'Market closed'}
                          </span>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* ════════════════════════════════════════════
          RECENT TRADE LOG  (existing, unchanged)
      ════════════════════════════════════════════ */}
      <div className="glass-card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold">Recent Trade Log</h2>
          <button onClick={exportToCSV}
            className="flex items-center gap-2 px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-xl font-bold text-sm transition-all">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
            </svg>
            Export CSV
          </button>
        </div>

        <div className="mb-4">
          <input type="text" placeholder="Search by stock symbol or setup…"
            value={search} onChange={e => setSearch(e.target.value)}
            className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30 placeholder-slate-600"/>
        </div>

        <div className="flex flex-wrap items-center gap-4 mb-4">
          <label className="text-sm text-slate-400">Filter:</label>
          <select value={filter} onChange={e => setFilter(e.target.value as 'all'|'WIN'|'LOSS')}
            className="px-3 py-2 bg-white/5 border border-white/10 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30">
            <option value="all">All Trades</option>
            <option value="WIN">Wins Only</option>
            <option value="LOSS">Losses Only</option>
          </select>
          <span className="text-sm text-slate-500">
            {typedTrades.filter(t => {
              if (filter !== 'all' && t.result !== filter) return false;
              if (search && !t.symbol.toUpperCase().includes(search.toUpperCase()) && !t.setup.toUpperCase().includes(search.toUpperCase())) return false;
              return true;
            }).length} trades
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-white/10">
              <tr className="text-left text-slate-500 text-xs uppercase tracking-widest">
                <th className="pb-3 pr-4 font-medium">Date</th>
                <th className="pb-3 pr-4 font-medium">Stock</th>
                <th className="pb-3 pr-4 font-medium">Side</th>
                <th className="pb-3 pr-4 font-medium">Setup</th>
                <th className="pb-3 pr-4 font-medium">Entry</th>
                <th className="pb-3 pr-4 font-medium">SL</th>
                <th className="pb-3 pr-4 font-medium">TP2</th>
                <th className="pb-3 pr-4 font-medium">Exit</th>
                <th className="pb-3 pr-4 font-medium">Qty</th>
                <th className="pb-3 pr-4 font-medium">P&amp;L</th>
                <th className="pb-3 pr-4 font-medium">Result</th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {typedTrades
                .filter(t => {
                  if (filter !== 'all' && t.result !== filter) return false;
                  if (search && !t.symbol.toUpperCase().includes(search.toUpperCase()) && !t.setup.toUpperCase().includes(search.toUpperCase())) return false;
                  return true;
                })
                .slice(0, 15)
                .map((trade, idx) => (
                  <tr key={idx} className="border-b border-white/5 hover:bg-white/5 transition">
                    <td className="py-3 pr-4 text-slate-500 text-xs">{trade.date}</td>
                    <td className="py-3 pr-4 font-semibold text-white">{trade.symbol}</td>
                    <td className={`py-3 pr-4 font-bold ${trade.side === 'BUY' ? 'text-emerald-400' : 'text-rose-400'}`}>{trade.side}</td>
                    <td className="py-3 pr-4 text-slate-400">{trade.setup}</td>
                    <td className="py-3 pr-4 text-slate-200">₹{trade.entry.toFixed(2)}</td>
                    <td className="py-3 pr-4 text-rose-400">₹{trade.sl.toFixed(2)}</td>
                    <td className="py-3 pr-4 text-emerald-400">₹{trade.tp2.toFixed(2)}</td>
                    <td className="py-3 pr-4 text-slate-200">₹{trade.exit.toFixed(2)}</td>
                    <td className="py-3 pr-4 text-slate-400">{trade.qty}</td>
                    <td className={`py-3 pr-4 font-bold ${trade.net_pnl > 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      ₹{trade.net_pnl.toLocaleString()}
                    </td>
                    <td className="py-3 pr-4">
                      <span className={`px-2 py-1 rounded-lg text-xs font-bold ${trade.result === 'WIN' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'}`}>
                        {trade.result}
                      </span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
}
