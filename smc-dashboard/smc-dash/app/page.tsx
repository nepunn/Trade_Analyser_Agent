'use client';

import { mockData } from '@/lib/mockData';
import type { NewsItem as NewsItemType } from '@/lib/types';
import { useEffect, useState } from 'react';

export default function HomePage() {
  const [mounted, setMounted]       = useState(false);
  const [rawH, setRawH]             = useState(0);
  const [rawM, setRawM]             = useState(0);
  const [rawS, setRawS]             = useState(0);
  const [dateStr, setDateStr]       = useState('');
  const [isLiveWindow, setIsLiveWindow] = useState(false);
  const [session, setSession]       = useState({ icon: '🌙', label: 'Loading…', live: false });
  const [newsSort, setNewsSort]     = useState<'all' | 'buy' | 'sell'>('all');

  // Clock interactions
  const [is24hr, setIs24hr]         = useState(true);
  const [showDate, setShowDate]     = useState(false);
  const [copied, setCopied]         = useState(false);

  // Typewriter
  const [displayedText, setDisplayedText] = useState('');
  const [typingDone, setTypingDone] = useState(false);
  const [showCursor, setShowCursor] = useState(true);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    const tick = () => {
      const now  = new Date();
      const h    = now.getHours();
      const m    = now.getMinutes();
      const s    = now.getSeconds();
      setRawH(h); setRawM(m); setRawS(s);
      setDateStr(now.toLocaleDateString('en-IN', {
        weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
      }));
      const day  = now.getDay();
      const mins = h * 60 + m;
      const live = day >= 1 && day <= 5 && mins >= 555 && mins <= 930;
      setIsLiveWindow(live);
      if (day === 0 || day === 6) {
        setSession({ icon: '🗓', label: 'Weekend · Markets resume Monday', live: false });
      } else if (mins < 9 * 60 + 15) {
        setSession({ icon: '🌅', label: 'Pre-market · Opens at 9:15 AM', live: false });
      } else if (mins <= 15 * 60 + 30) {
        setSession({ icon: '📊', label: 'Live Market Window', live: true });
      } else {
        setSession({ icon: '🌙', label: 'After Hours · Session closed', live: false });
      }
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!mounted) return;
    const h = new Date().getHours();
    const text =
      h < 12 ? 'Good Morning, Trader' :
      h < 17 ? 'Good Afternoon, Trader' :
      h < 21 ? 'Good Evening, Trader'  : 'Good Night, Trader';
    let i = 0;
    const start = setTimeout(() => {
      const timer = setInterval(() => {
        i++;
        setDisplayedText(text.slice(0, i));
        if (i >= text.length) {
          clearInterval(timer);
          setTypingDone(true);
          setTimeout(() => setShowCursor(false), 1500);
        }
      }, 50);
      return () => clearInterval(timer);
    }, 300);
    return () => clearTimeout(start);
  }, [mounted]);

  // Derived clock values
  const displayH = is24hr
    ? String(rawH).padStart(2, '0')
    : String(rawH % 12 || 12).padStart(2, '0');
  const displayM  = String(rawM).padStart(2, '0');
  const displayS  = String(rawS).padStart(2, '0');
  const ampm      = rawH >= 12 ? 'PM' : 'AM';
  const copyTime  = `${String(rawH).padStart(2,'0')}:${displayM}:${displayS} IST`;

  const handleClockClick = async () => {
    try {
      await navigator.clipboard.writeText(copyTime);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch { /* clipboard unavailable */ }
  };

  if (!mounted) return null;

  const { backtest, news } = mockData;

  // Filter and sort news based on selected mode
  const filteredNews = (news as NewsItemType[]).filter(item => {
    if (newsSort === 'all') return true;
    return item.sentiment.toLowerCase() === newsSort;
  }).sort((a, b) => {
    if (newsSort === 'all') {
      // Sort by timestamp descending for all
      return new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime();
    } else {
      // Sort by confidence descending for buy/sell
      return b.confidence - a.confidence;
    }
  });

  return (
    <div className="space-y-6">
      {/* Hero */}
      <div className={`glass-card hero-panel ${isLiveWindow ? 'hero-open' : 'hero-closed'}`}>
        <div className="space-y-5">

          {/* Greeting + subtitle */}
          <div>
            <h1 className="hero-greeting">
              {displayedText || '\u00A0'}
              {showCursor && <span className="hero-cursor" aria-hidden="true">|</span>}
              {typingDone  && <span className="hero-wave"   aria-hidden="true"> 👋</span>}
            </h1>
            <p className={`hero-sub ${typingDone ? 'hero-sub-visible' : ''}`}>
              Professional dashboard for NSE cash session · Smart Money Concepts
            </p>
          </div>

          {/* Market badge */}
          <div className="flex flex-wrap items-center gap-3">
            <div className={`hero-badge ${isLiveWindow ? 'hero-badge-open' : 'hero-badge-closed'}`}>
              <span className={`hero-dot ${isLiveWindow ? 'hero-dot-pulse' : ''}`} aria-hidden="true" />
              {isLiveWindow ? 'Market Open' : 'Market Closed'}
            </div>
            <span className="hero-hours">NSE · 9:15 AM – 3:30 PM IST</span>
          </div>

          {/* Clock — click to copy · double-click 12/24hr · hover shows date */}
          <div
            className="hero-clock-wrap"
            onClick={handleClockClick}
            onDoubleClick={() => setIs24hr(f => !f)}
            onMouseEnter={() => setShowDate(true)}
            onMouseLeave={() => setShowDate(false)}
            role="button"
            tabIndex={0}
            aria-label={`Current time ${copyTime}. Click to copy, double-click to toggle 12/24-hour`}
            onKeyDown={e => e.key === 'Enter' && handleClockClick()}
          >
            <div className={`hero-clock ${isLiveWindow ? 'clock-live' : ''}`}>
              <span key={`h-${displayH}`} className="hero-digit">{displayH}</span>
              <span className="hero-colon" aria-hidden="true">:</span>
              <span key={`m-${displayM}`} className="hero-digit">{displayM}</span>
              <span className="hero-colon" aria-hidden="true">:</span>
              <span key={`s-${displayS}`} className="hero-digit">{displayS}</span>
              {is24hr
                ? <span className="hero-tz">IST</span>
                : <span className="hero-ampm">{ampm}</span>}
            </div>
            <div className={`hero-clock-hint ${showDate && !copied ? 'hint-show' : ''}`}>{dateStr}</div>
            <div className={`hero-copied ${copied ? 'copied-show' : ''}`} aria-live="polite">✓ Copied</div>
          </div>

          {/* Session indicator */}
          <div key={session.label} className={`hero-session ${session.live ? 'session-live' : ''}`} aria-live="polite">
            <span aria-hidden="true">{session.icon}</span>
            <span>{session.label}</span>
          </div>

        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Win Rate */}
        <div className="glass-card">
          <div className="text-sm text-slate-400 mb-1">Win Rate</div>
          <div className="text-3xl font-bold text-mint-500">{backtest.winRate}%</div>
          <div className="text-xs text-slate-500 mt-1">Target ≥ 65%</div>
        </div>

        {/* Profit Factor */}
        <div className="glass-card">
          <div className="text-sm text-slate-400 mb-1">Profit Factor</div>
          <div className="text-3xl font-bold text-mint-500">{backtest.profitFactor}x</div>
          <div className="text-xs text-slate-500 mt-1">Target ≥ 1.8</div>
        </div>

        {/* Net P&L */}
        <div className="glass-card">
          <div className="text-sm text-slate-400 mb-1">Net P&L</div>
          <div className="text-3xl font-bold text-mint-500">₹{backtest.netPnl.toLocaleString()}</div>
          <div className="text-xs text-slate-500 mt-1">{backtest.totalTrades} trades</div>
        </div>

        {/* Max Drawdown */}
        <div className="glass-card">
          <div className="text-sm text-slate-400 mb-1">Max Drawdown</div>
          <div className="text-3xl font-bold text-rose-500">{backtest.maxDrawdown}%</div>
          <div className="text-xs text-slate-500 mt-1">Limit ≤ 15%</div>
        </div>
      </div>

      {/* Market News & Sentiment */}
      <div className="glass-card">

        {/* ── News block header ── */}
        <div className="news-block-header">
          <div className="news-block-title-group">
            <div className="news-block-bar" aria-hidden="true" />
            <div>
              <h3 className="news-block-title">Market Intelligence</h3>
              <p className="news-block-sub">Live sentiment · NSE signals</p>
            </div>
          </div>
          <div className="news-block-meta">
            <span className="news-live-dot" aria-hidden="true" />
            <span className="news-count">{filteredNews.length} signals</span>
          </div>
        </div>

        {/* ── Filter controls ── */}
        <div className="news-filter-strip">
          {([
            { key: 'all',  label: 'All',  glyph: '◈' },
            { key: 'buy',  label: 'Buy',  glyph: '▲' },
            { key: 'sell', label: 'Sell', glyph: '▼' },
          ] as const).map(({ key, label, glyph }) => (
            <button
              key={key}
              onClick={() => setNewsSort(key)}
              className={`news-filter-btn news-filter-${key} ${newsSort === key ? 'news-filter-active' : ''}`}
            >
              <span className="news-filter-glyph">{glyph}</span>
              {label}
            </button>
          ))}
        </div>

        <div className="overflow-x-auto pb-4 news-scroll">
          <div className="flex gap-6 min-w-max px-2 py-4">
            {filteredNews.map((item, idx) => (
              <NewsItem key={idx} item={item} />
            ))}
          </div>
        </div>
      </div>

    </div>
  );
}

// News Item Component
function NewsItem({ item }: { item: NewsItemType }) {
  const [isPopupOpen, setIsPopupOpen] = useState(false);

  // Handle escape key to close popup
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isPopupOpen) {
        setIsPopupOpen(false);
      }
    };

    if (isPopupOpen) {
      document.addEventListener('keydown', handleEscape);
      return () => document.removeEventListener('keydown', handleEscape);
    }
  }, [isPopupOpen]);

  const sentimentColor =
    item.sentiment === 'BUY' ? 'bg-gradient-to-r from-emerald-500 to-green-600 text-white' :
    item.sentiment === 'SELL' ? 'bg-gradient-to-r from-red-500 to-rose-600 text-white' :
    'bg-gradient-to-r from-slate-500 to-gray-600 text-white';

  const sentimentBg =
    item.sentiment === 'BUY' ? 'bg-emerald-500/10 border-emerald-500/20 hover:border-emerald-400/40' :
    item.sentiment === 'SELL' ? 'bg-red-500/10 border-red-500/20 hover:border-red-400/40' :
    'bg-slate-500/10 border-slate-500/20 hover:border-slate-400/40';

  const confidenceBarColor =
    item.sentiment === 'BUY' ? 'from-emerald-400 to-green-500' :
    item.sentiment === 'SELL' ? 'from-red-400 to-rose-500' :
    'from-slate-400 to-gray-500';

  return (
    <div className="relative group hover:z-20">
      {/* Compact News Card - Fixed Height */}
      <div
        className={`news-card w-80 h-48 p-5 rounded-2xl border backdrop-blur-sm transition-all duration-300 hover:scale-[1.03] hover:shadow-2xl hover:-translate-y-0.5 cursor-pointer group/card ${sentimentBg} flex flex-col justify-between relative overflow-hidden transform-gpu`}
        onClick={() => setIsPopupOpen(true)}
      >
        {/* Click indicator */}
        <div className="absolute top-3 right-3 opacity-0 group-hover/card:opacity-100 transition-opacity duration-300">
          <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center">
            <span className="text-white text-xs">👁</span>
          </div>
        </div>
        {/* Header with Sentiment and Confidence */}
        <div className="flex items-center justify-between mb-4">
          <div className={`px-4 py-2 rounded-xl text-sm font-bold ${sentimentColor} shadow-xl ring-2 ring-white/20`}>
            {item.sentiment}
          </div>

          {/* Creative Confidence Block */}
          <div className="flex flex-col items-end">
            <div className="text-xs font-bold text-white mb-1">CONFIDENCE</div>
            <div className="relative">
              <div className="w-16 h-2 bg-slate-700/50 rounded-full overflow-hidden">
                <div
                  className={`h-full bg-gradient-to-r ${confidenceBarColor} transition-all duration-1000 ease-out rounded-full shadow-lg`}
                  style={{ width: `${item.confidence}%` }}
                ></div>
              </div>
              <div className="text-xs font-mono font-bold text-white mt-1 text-center">
                {item.confidence}%
              </div>
            </div>
          </div>
        </div>

        {/* Headline */}
        <h4 className="text-sm font-bold text-white mb-3 line-clamp-2 leading-tight flex-1">
          {item.headline}
        </h4>

        {/* Footer */}
        <div className="flex items-center justify-between text-xs">
          <span className="font-semibold text-slate-300 bg-slate-800/40 px-2 py-1 rounded-lg">
            {item.source}
          </span>
          <span className="font-mono text-slate-400 bg-slate-800/40 px-2 py-1 rounded-lg">
            {new Date(item.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
          </span>
        </div>
      </div>

      {/* Enhanced Click Popup with Better Glass Effect */}
      {isPopupOpen && (
        <div
          className="fixed inset-0 z-[200] flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm"
          onClick={() => setIsPopupOpen(false)}
        >
          <div
            className="bg-slate-900/95 backdrop-blur-2xl border border-white/30 rounded-3xl p-8 shadow-2xl shadow-black/50 animate-in fade-in-0 zoom-in-95 duration-300 ring-1 ring-white/20 max-w-lg w-full pointer-events-auto relative"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Close button */}
            <div className="flex justify-end mb-4">
              <button
                onClick={() => setIsPopupOpen(false)}
                className="text-slate-400 hover:text-white transition-colors duration-200"
              >
                ✕
              </button>
            </div>

            {/* Sentiment Badge */}
            <div className="flex items-center justify-center mb-6">
              <div className={`px-6 py-3 rounded-2xl text-lg font-black ${sentimentColor} shadow-2xl ring-4 ring-white/30 transform rotate-3`}>
                {item.sentiment} SIGNAL
              </div>
            </div>

            {/* Confidence Meter */}
            <div className="mb-6">
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-bold text-slate-300">Confidence Level</span>
                <span className="text-2xl font-black text-white">{item.confidence}%</span>
              </div>
              <div className="w-full h-3 bg-slate-700/50 rounded-full overflow-hidden shadow-inner">
                <div
                  className={`h-full bg-gradient-to-r ${confidenceBarColor} transition-all duration-1500 ease-out rounded-full shadow-lg`}
                  style={{ width: `${item.confidence}%` }}
                ></div>
              </div>
            </div>

            {/* Headline */}
            <h3 className="text-xl font-bold text-white mb-4 leading-tight text-center">
              {item.headline}
            </h3>

            {/* Summary */}
            <p className="text-sm text-slate-300 mb-6 leading-relaxed text-center">
              {item.summary}
            </p>

            {/* Footer Info */}
            <div className="flex items-center justify-between text-xs text-slate-400 border-t border-white/20 pt-4">
              <div className="flex items-center gap-2">
                <span className="font-bold text-slate-300">Source:</span>
                <span className="font-semibold">{item.source}</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-slate-300">Time:</span>
                <span className="font-mono">
                  {new Date(item.timestamp).toLocaleDateString()} • {new Date(item.timestamp).toLocaleTimeString()}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
