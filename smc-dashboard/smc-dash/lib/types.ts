// TypeScript types matching Python SMC strategy data structures

export interface Trade {
  date: string;
  symbol: string;
  side: 'BUY' | 'SHORT';
  setup: string;
  entry: number;
  sl: number;
  tp1: number;
  tp2: number;
  exit: number;
  qty: number;
  atr: number;
  gross_pnl: number;
  brokerage: number;
  net_pnl: number;
  result: 'WIN' | 'LOSS' | 'TIMEOUT';
  equity: number;
}

export interface IPDAData {
  high: number;
  low: number;
  current: number;
  rangeSize: number;
  equilibrium: number;
  premiumLine: number;
  discountLine: number;
  zone: 'PREMIUM' | 'DISCOUNT' | 'EQUILIBRIUM';
  pctInRange: number;
}

export interface OrderBlock {
  stock: string;
  type: 'BULL_OB' | 'BEAR_OB';
  top: number;
  bottom: number;
  time: string;
  strength: number;
  tested: boolean;
}

export interface Signal {
  stock: string;
  side: 'BUY' | 'SHORT';
  entry: number;
  sl: number;
  tp1: number;
  tp2: number;
  atr: number;
  setup: string;
  kz: 'KZ1' | 'KZ2';
  ipdaZone: 'PREMIUM' | 'DISCOUNT';
  riskAmt: number;
  qty: number;
  confidence: number;
}

export interface SetupBreakdown {
  trades: number;
  winRate: number;
  avgPnl: number;
}

export interface BacktestResults {
  totalTrades: number;
  winRate: number;
  profitFactor: number;
  maxDrawdown: number;
  sharpeRatio: number;
  netPnl: number;
  grossPnl: number;
  brokerage: number;
  finalCapital: number;
  setupBreakdown: {
    [key: string]: SetupBreakdown;
  };
}

export interface MarketStatus {
  isOpen: boolean;
  currentTime: string;
}

export interface NewsItem {
  headline: string;
  summary: string;
  sentiment: 'BUY' | 'SELL' | 'HOLD';
  confidence: number;
  timestamp: string;
  source: string;
}

export interface AccountDetails {
  available_cash:  number;
  portfolio_value: number;
  open_positions:  number;
  mode:            'live' | 'demo';
  fetched_at:      string;
}

export interface AlgoSettings {
  fixed_lots:         number;
  max_loss_per_day:   number;
  max_trades_per_day: number;
  dry_run:            boolean;
}

export interface AlgoStatus {
  running:     boolean;
  active_algo: string | null;
  pid:         number | null;
  started_at:  string | null;
  exit_code:   number | null;
}

export interface AlgoInfo {
  name:        string;
  description: string;
  timeframes:  string;
  capital:     number;
}

export interface DashboardData {
  generated_at: string;
  market_status: MarketStatus;
  backtest: BacktestResults;
  ipda: {
    [stock: string]: IPDAData;
  };
  orderBlocks: OrderBlock[];
  trades: Trade[];
  equityCurve: number[];
  signals: Signal[];
  news: NewsItem[];
}
