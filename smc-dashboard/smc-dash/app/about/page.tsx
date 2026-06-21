'use client';

import { mockData } from '@/lib/mockData';
import EquityCurveChart from '@/components/EquityCurveChart';
import SetupBreakdownChart from '@/components/SetupBreakdownChart';

export default function AboutPage() {
  const { backtest } = mockData;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold mb-2">ICT Institutional Framework</h1>
        <p className="text-slate-400">
          This system tracks institutional footprints via the Inner Circle Trader (ICT) methodology,
          specifically optimized for the NSE Cash segment.
        </p>
      </div>

      {/* Core Concepts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="glass-card">
          <h3 className="text-lg font-bold mb-4">Core Concepts</h3>
          <ul className="space-y-3 text-sm">
            <li className="flex gap-3">
              <span className="font-bold text-mint-500 min-w-[60px]">IPDA:</span>
              <span className="text-slate-300">Interbank Price Delivery Algorithm ranges</span>
            </li>
            <li className="flex gap-3">
              <span className="font-bold text-mint-500 min-w-[60px]">FVG:</span>
              <span className="text-slate-300">Fair Value Gaps (Price Imbalance)</span>
            </li>
            <li className="flex gap-3">
              <span className="font-bold text-mint-500 min-w-[60px]">OB:</span>
              <span className="text-slate-300">Order Blocks (Institutional Accumulation)</span>
            </li>
            <li className="flex gap-3">
              <span className="font-bold text-mint-500 min-w-[60px]">MS:</span>
              <span className="text-slate-300">Market Structure (BOS & ChoCH)</span>
            </li>
          </ul>
        </div>

        <div className="glass-card">
          <h3 className="text-lg font-bold mb-4">Trading Setups</h3>
          <div className="space-y-2 text-sm">
            <div className="p-3 rounded bg-white/5">
              <span className="font-bold">🦄 Unicorn:</span>
              <span className="text-slate-400 ml-2">OB + FVG + Discount</span>
            </div>
            <div className="p-3 rounded bg-white/5">
              <span className="font-bold">🎯 Silver Bullet:</span>
              <span className="text-slate-400 ml-2">KZ2 + BOS Confirmation</span>
            </div>
            <div className="p-3 rounded bg-white/5">
              <span className="font-bold">📦 OB Only:</span>
              <span className="text-slate-400 ml-2">High Volume Rejection</span>
            </div>
          </div>
        </div>
      </div>

      {/* Kill Zone Timeline */}
      <div className="glass-card">
        <h3 className="text-lg font-bold mb-6">Kill Zone Timeline · ICT Framework</h3>
        <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
          <KillZoneBlock 
            label="PRE-MARKET" 
            time="00:00–09:15" 
            desc="Preparation"
            color="slate"
          />
          <KillZoneBlock 
            label="KZ1 · PRIME" 
            time="09:15–10:15" 
            desc="India Open"
            stats="74.2% WR"
            color="mint"
            highlight
          />
          <KillZoneBlock 
            label="DEAD ZONE" 
            time="10:15–13:00" 
            desc="No trades"
            color="slate"
          />
          <KillZoneBlock 
            label="KZ2 · PRIME" 
            time="13:00–14:30" 
            desc="London Cross"
            stats="67.9% WR"
            color="mint"
            highlight
          />
          <KillZoneBlock 
            label="CAUTION" 
            time="14:30–15:15" 
            desc="Time stop soon"
            color="yellow"
          />
          <KillZoneBlock 
            label="CLOSED" 
            time="15:15–15:30" 
            desc="Force close"
            color="rose"
          />
        </div>
      </div>

      {/* Backtest Performance */}
      <div className="glass-card">
        <h3 className="text-lg font-bold mb-6">Backtest Performance · 60-Day Period</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <StatBox label="Total Trades" value={backtest.totalTrades.toString()} />
          <StatBox label="Win Rate" value={`${backtest.winRate}%`} target="≥65%" />
          <StatBox label="Profit Factor" value={`${backtest.profitFactor}x`} target="≥1.8" />
          <StatBox label="Sharpe Ratio" value={backtest.sharpeRatio.toFixed(2)} target="≥1.5" />
          <StatBox label="Max Drawdown" value={`${backtest.maxDrawdown}%`} target="≤15%" isNegative />
          <StatBox label="Net P&L" value={`₹${backtest.netPnl.toLocaleString()}`} />
          <StatBox label="Gross P&L" value={`₹${backtest.grossPnl.toLocaleString()}`} />
          <StatBox label="Brokerage" value={`₹${backtest.brokerage.toLocaleString()}`} isNegative />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <h4 className="text-sm font-semibold text-slate-400 mb-3">Equity Curve</h4>
            <EquityCurveChart />
          </div>
          <div>
            <h4 className="text-sm font-semibold text-slate-400 mb-3">Setup Performance</h4>
            <SetupBreakdownChart />
          </div>
        </div>
      </div>

      {/* Risk Management */}
      <div className="glass-card bg-rose-500/5 border-rose-500/20">
        <h3 className="text-lg font-bold mb-6">Risk Management Protocol</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <div className="text-2xl font-bold mb-2">2%</div>
            <div className="text-sm font-semibold mb-1">Per Trade</div>
            <div className="text-xs text-slate-400">Strict capital allocation</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-rose-500 mb-2">3%</div>
            <div className="text-sm font-semibold mb-1">Daily Limit</div>
            <div className="text-xs text-slate-400">Hard stop on losses</div>
          </div>
          <div>
            <div className="text-2xl font-bold mb-2">No Overnights</div>
            <div className="text-sm font-semibold mb-1">Cash MIS Only</div>
            <div className="text-xs text-slate-400">Force close at 15:15</div>
          </div>
        </div>
      </div>
    </div>
  );
}

// Kill Zone Block Component
function KillZoneBlock({ 
  label, 
  time, 
  desc, 
  stats, 
  color, 
  highlight 
}: { 
  label: string; 
  time: string; 
  desc: string; 
  stats?: string; 
  color: string; 
  highlight?: boolean;
}) {
  const colorClasses = {
    mint: 'bg-mint-500/20 border-mint-500/50 text-mint-400',
    rose: 'bg-rose-500/20 border-rose-500/50 text-rose-400',
    yellow: 'bg-yellow-500/20 border-yellow-500/50 text-yellow-400',
    slate: 'bg-slate-500/10 border-slate-500/30 text-slate-400',
  }[color] || '';

  return (
    <div className={`p-4 rounded-lg border-2 ${colorClasses} ${highlight ? 'ring-2 ring-mint-500/30' : ''}`}>
      <div className="font-bold text-xs mb-2">{label}</div>
      <div className="font-mono text-xs mb-1">{time}</div>
      <div className="text-xs opacity-80 mb-2">{desc}</div>
      {stats && <div className="text-xs font-semibold">{stats}</div>}
    </div>
  );
}

// Stat Box Component
function StatBox({ 
  label, 
  value, 
  target, 
  isNegative 
}: { 
  label: string; 
  value: string; 
  target?: string; 
  isNegative?: boolean;
}) {
  return (
    <div className="p-4 rounded-lg bg-white/5">
      <div className="text-xs text-slate-400 mb-2">{label}</div>
      <div className={`text-2xl font-bold mb-1 ${
        isNegative ? 'text-rose-500' : 'text-mint-500'
      }`}>
        {value}
      </div>
      {target && <div className="text-xs text-slate-500">Target {target}</div>}
    </div>
  );
}
