#!/usr/bin/env python3 -u
# -*- coding: utf-8 -*-
"""
ATM Options Trading Bot
Trend-based: uptrend → buy ATM Call | downtrend → buy ATM Put
Supports stocks and indices (NSE F&O via Groww API)
"""

from growwapi import GrowwAPI
import os
import sys
import time
import logging
from datetime import datetime, time as dtime, timedelta
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')


# ══════════════════════════════════════════════════════════════
# 1. CONFIGURATION
# ══════════════════════════════════════════════════════════════

class Config:
#comment
    API_AUTH_TOKEN = os.getenv('GROWW_API_AUTH_TOKEN', 'eyJraWQiOiJaTUtjVXciLCJhbGciOiJFUzI1NiJ9.eyJleHAiOjE3ODIwODgyMDAsImlhdCI6MTc4MjA0NjA4OSwibmJmIjoxNzgyMDQ2MDg5LCJzdWIiOiJ7XCJ0b2tlblJlZklkXCI6XCI2NzA1MDZhMS0zNDA1LTQwZTktOTg3YS02ZWQzOGQ1MGU4N2JcIixcInZlbmRvckludGVncmF0aW9uS2V5XCI6XCJlMzFmZjIzYjA4NmI0MDZjODg3NGIyZjZkODQ5NTMxM1wiLFwidXNlckFjY291bnRJZFwiOlwiMGU2MmFkZjgtMGRkMi00YTkxLWE1OTItNWYxNDI4NDczODliXCIsXCJkZXZpY2VJZFwiOlwiZDg0ZmVlZGYtNmRlNi01MzM1LWFlMTMtYjY2ZmY1OTFhZWZlXCIsXCJzZXNzaW9uSWRcIjpcImUyZmU1Y2IyLTZiYWUtNDc1Ny04NDVmLTVhMTkzMTY2ZWI3MVwiLFwiYWRkaXRpb25hbERhdGFcIjpcIno1NC9NZzltdjE2WXdmb0gvS0EwYk4xVnZVdnR3NXpkQU91Q0VRNk5SNXBSTkczdTlLa2pWZDNoWjU1ZStNZERhWXBOVi9UOUxIRmtQejFFQisybTdRPT1cIixcInJvbGVcIjpcIm9yZGVyLWJhc2ljLGxpdmVfZGF0YS1iYXNpYyxub25fdHJhZGluZy1iYXNpYyxvcmRlcl9yZWFkX29ubHktYmFzaWMsYmFja190ZXN0XCIsXCJzb3VyY2VJcEFkZHJlc3NcIjpcIjEwNi4yMTkuMTYzLjE3MiwxNzIuNjkuMjAzLjEyOCwzNS4yNDEuMjMuMTIzXCIsXCJ0d29GYUV4cGlyeVRzXCI6MTc4MjA4ODIwMDAwMCxcInZlbmRvck5hbWVcIjpcImdyb3d3QXBpXCJ9IiwiaXNzIjoiYXBleC1hdXRoLXByb2QtYXBwIn0.EGII2fLPFSVYzVoAMsr8KZHq4aPz3Y1qYu5SquFewMD35VIoXj9o3kkz7vJ1qCO0oH8jGm2tiu5ljrMKe8YBZw')

    # Each instrument: symbol, type (INDEX/STOCK), strike_step, lot_size
    # Strike step: NIFTY=50, BANKNIFTY=100, FINNIFTY=50; stocks vary
    INSTRUMENTS: List[Dict] = [
        #{"symbol": "NIFTY", "type": "INDEX",  "strike_step": 50,  "lot_size": 100},      
    {"symbol": "RELIANCE",  "type": "STOCK",  "strike_step": 10,  "lot_size": 500},
        #{"symbol": "SOLARINDS",  "type": "STOCK",  "strike_step": 50,  "lot_size": 50}
    ]

    # Capital & risk
    CAPITAL           = 100_000     # Total capital (₹)
    MAX_LOTS          = 2          # Lots per trade (normal trades)
    DAILY_LOSS_LIMIT  = 0.03        # 3% of capital = hard stop
    MAX_TRADES_DAY    = 3

    # ── First Candle Trade (9:15 candle) ─────────────────────
    FC_ENABLED        = True        # Enable first-candle trade
    FC_LOTS           = 2           # Lots for first-candle trade (1 or 2)
    FC_MIN_BODY_PTS   = 25          # First candle body must be >= 25 NIFTY pts
    FC_MIN_BODY_RATIO = 0.45        # Body must be >= 45% of candle range (no doji)
    FC_TP_PTS         = 6           # Exit when premium gains 6 pts
    FC_SL_PTS         = 5           # Exit when premium loses 5 pts
    FC_MAX_HOLD       = 10          # Max 10 x 5m candles (~50 min) before force exit
    # Window: 9:21 (candle just closed) to 9:40 (wide enough to survive API lag)
    FC_WINDOW_START   = dtime(9, 20)
    FC_WINDOW_END     = dtime(9, 42)
    # Fast scan during opening so we don't miss the FC window
    OPENING_SCAN_SEC  = 15          # scan every 15s from 9:15-9:40

    # Trend detection
    EMA_FAST          = 9           # Fast EMA on 5m
    EMA_SLOW          = 21          # Slow EMA on 5m
    HTF_EMA           = 20          # EMA on 15m for HTF context
    ADX_PERIOD        = 14
    ADX_THRESHOLD     = 24          # ADX >= 24 → trending

    # Options exit rules (as % of entry premium)
    OPTION_SL_PCT     = 0.35        # Exit if option loses 35% of buy price
    OPTION_TP_PCT     = 0.60        # Exit if option gains 60% of buy price
    MAX_HOLD_CANDLES  = 15          # Force exit after 15 x 5m candles (~75 min)

    # Timeframes
    SCALP_TF          = 5           # Minutes – entry signal
    CONTEXT_TF        = 15          # Minutes – trend context

    # Kill zones (IST) – high-liquidity windows for options
    KZ1_START = dtime(9, 15)        # Start at market open to catch opening moves
    KZ1_END   = dtime(10, 35)
    KZ2_START = dtime(13, 5)
    KZ2_END   = dtime(14, 30)
    TIME_STOP = dtime(15, 10)       # No new trades after this

    # Opening session (9:15-9:45): uses gap + first-candle bias instead of EMA history
    OPENING_SESSION_END   = dtime(9, 45)
    OPENING_GAP_THRESHOLD = 0.25    # Gap >= 0.25% triggers opening bias

    SCAN_INTERVAL     = 60          # Seconds between scans

    # Volume filter
    RVOL_MIN          = 1.2         # Minimum relative volume to enter

    # ATR filter on underlying
    ATR_PERIOD        = 16
    ATR_MIN_PCT       = 0.25         # ATR must be >= 0.25% of price
    ATR_MAX_PCT       = 5.0         # ATR must be <= 5.0% of price

    # Expiry: 'WEEKLY' uses the nearest Thursday; 'MONTHLY' uses last Thursday of month
    EXPIRY_TYPE       = 'WEEKLY'

    DRY_RUN           = True        # True = paper trading

    # ── Backtesting (backtest.py) ─────────────────────────────
    BACKTEST_ENABLED      = True    # Run backtest before live/paper loop
    BACKTEST_DAYS         = 30      # Days of historical data to test
    BACKTEST_MIN_WIN_RATE = 45.0    # Must meet this win rate to proceed
    BACKTEST_MIN_PF       = 1.10    # Must meet this profit factor
    BACKTEST_MAX_DD       = 25.0    # Must not exceed this drawdown %
    BACKTEST_BLOCK_LIVE   = False   # True = abort live if backtest fails


# ══════════════════════════════════════════════════════════════
# 2. LOGGING
# ══════════════════════════════════════════════════════════════

script_dir = os.path.dirname(os.path.abspath(__file__))
log_dir    = os.path.join(script_dir, 'options_logs')
os.makedirs(log_dir, exist_ok=True)
log_file   = os.path.join(log_dir, f'options_{datetime.now().strftime("%Y%m%d")}.log')


class _Unbuffered(logging.StreamHandler):
    def emit(self, record):
        super().emit(record)
        self.flush()


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler(log_file, mode='a'),
        _Unbuffered(sys.stdout),
    ]
)
log = logging.getLogger('OPTIONS_BOT')


# ══════════════════════════════════════════════════════════════
# 3. DATA STRUCTURES
# ══════════════════════════════════════════════════════════════

@dataclass
class OptionSignal:
    symbol:       str          # Underlying (e.g. NIFTY)
    option_type:  str          # 'CE' or 'PE'
    strike:       float        # ATM strike
    expiry:       str          # e.g. '26JUN2025'
    option_symbol: str         # Full tradeable symbol
    lot_size:     int
    qty:          int          # lots * lot_size
    entry_price:  float        # Expected premium (LTP at signal time)
    sl_price:     float        # Premium SL (entry * (1 - SL_PCT))
    tp_price:     float        # Premium TP (entry * (1 + TP_PCT))
    trend:        str          # 'UPTREND' / 'DOWNTREND'
    confidence:   float        # 0-100
    setup:        str          # e.g. 'EMA+ADX+HTF'
    timestamp:    datetime = field(default_factory=datetime.now)
    exit_mode:    str   = 'PCT'   # 'PCT' = % of premium | 'PTS' = fixed points
    tp_pts:       float = 0.0     # used when exit_mode == 'PTS'
    sl_pts:       float = 0.0     # used when exit_mode == 'PTS'


@dataclass
class OpenPosition:
    signal:         OptionSignal
    entry_premium:  float
    candles_held:   int = 0
    last_candle_ts: Optional[datetime] = None   # tracks actual 5m candle boundaries


class PaperBook:
    """Tracks paper trading P&L and trade history in DRY_RUN mode."""

    def __init__(self, capital: float):
        self.capital    = capital
        self.equity     = capital
        self.trades:    List[Dict] = []
        self._peak      = capital

    def record(self, signal: OptionSignal, exit_premium: float, reason: str) -> float:
        pnl = (exit_premium - signal.entry_price) * signal.qty
        self.equity    += pnl
        self._peak      = max(self._peak, self.equity)
        entry = {
            'time':        signal.timestamp.strftime('%H:%M:%S'),
            'symbol':      signal.option_symbol,
            'trend':       signal.trend,
            'entry_prem':  signal.entry_price,
            'exit_prem':   round(exit_premium, 2),
            'qty':         signal.qty,
            'pnl':         round(pnl, 2),
            'result':      'WIN' if pnl > 0 else 'LOSS',
            'reason':      reason,
            'setup':       signal.setup,
            'confidence':  signal.confidence,
        }
        self.trades.append(entry)
        return pnl

    @property
    def drawdown_pct(self) -> float:
        return (self._peak - self.equity) / self._peak * 100 if self._peak > 0 else 0.0

    def summary(self) -> Dict:
        wins   = [t for t in self.trades if t['pnl'] > 0]
        losses = [t for t in self.trades if t['pnl'] <= 0]
        n      = len(self.trades)
        return {
            'trades':         n,
            'wins':           len(wins),
            'losses':         len(losses),
            'win_rate':       round(len(wins) / n * 100, 1) if n else 0,
            'net_pnl':        round(self.equity - self.capital, 2),
            'equity':         round(self.equity, 2),
            'max_drawdown':   round(self.drawdown_pct, 2),
        }

    def print_report(self) -> None:
        s = self.summary()
        log.info("\n" + "=" * 70)
        log.info("  [PAPER TRADING REPORT]")
        log.info("=" * 70)
        log.info(f"  Trades     : {s['trades']}  (W:{s['wins']} / L:{s['losses']})")
        log.info(f"  Win Rate   : {s['win_rate']}%")
        log.info(f"  Net P&L    : Rs.{s['net_pnl']:+,.2f}")
        log.info(f"  Equity     : Rs.{s['equity']:,.2f}")
        log.info(f"  Max DD     : {s['max_drawdown']:.2f}%")
        if self.trades:
            log.info(f"\n  {'Time':<10} {'Contract':<34} {'Trend':<11} "
                     f"{'EntPrm':>7} {'ExtPrm':>7} {'PnL':>10} {'Result':<7} Setup")
            log.info("  " + "-" * 100)
            for t in self.trades:
                log.info(f"  {t['time']:<10} {t['symbol']:<34} {t['trend']:<11} "
                         f"Rs.{t['entry_prem']:>5.2f} Rs.{t['exit_prem']:>5.2f} "
                         f"Rs.{t['pnl']:>+8,.0f} {t['result']:<7} {t['setup']}")
        log.info("=" * 70)


# ══════════════════════════════════════════════════════════════
# 4. GROWW API
# ══════════════════════════════════════════════════════════════

def init_groww() -> GrowwAPI:
    if not Config.API_AUTH_TOKEN:
        log.error("[ERROR] GROWW_API_AUTH_TOKEN not set.")
        sys.exit(1)
    try:
        groww = GrowwAPI(Config.API_AUTH_TOKEN)
        test  = groww.get_historical_candles(
            exchange=groww.EXCHANGE_NSE,
            segment=groww.SEGMENT_CASH,
            groww_symbol="NSE-ICICIBANK",
            start_time="2025-09-24 10:00:00",
            end_time="2025-09-24 12:00:00",
            candle_interval=groww.CANDLE_INTERVAL_MIN_30
        )
        log.info(f"[OK] Groww API connected. Test: {len(test.get('candles', []))} candles.")
        return groww
    except Exception as e:
        log.error(f"[ERROR] API init failed: {e}")
        sys.exit(1)


# ══════════════════════════════════════════════════════════════
# 5. CANDLE FETCHING
# ══════════════════════════════════════════════════════════════

_CANDLE_COLS = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'extra']

def fetch_candles(groww, symbol: str, interval, days: int = 5,
                  segment=None, exchange=None) -> pd.DataFrame:
    """Fetch candles for an underlying (cash segment)."""
    seg = segment or groww.SEGMENT_CASH
    exch = exchange or groww.EXCHANGE_NSE
    now  = datetime.now()
    since = (now - timedelta(days=days)).strftime('%Y-%m-%d 09:15:00')
    until = now.strftime('%Y-%m-%d 15:30:00')

    try:
        raw = groww.get_historical_candles(
            exchange=exch, segment=seg,
            groww_symbol=f"NSE-{symbol}",
            start_time=since, end_time=until,
            candle_interval=interval
        )
        candles = raw.get('candles', [])
        if not candles:
            return pd.DataFrame(columns=_CANDLE_COLS)
        df = pd.DataFrame(candles, columns=_CANDLE_COLS)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        df = df.dropna(subset=['open', 'high', 'low', 'close'])
        df = df.drop_duplicates('timestamp').sort_values('timestamp').reset_index(drop=True)
        return df
    except Exception as e:
        log.warning(f"[FETCH] {symbol} {interval}: {e}")
        return pd.DataFrame(columns=_CANDLE_COLS)


def fetch_option_ltp(groww, option_symbol: str) -> Optional[float]:
    """
    Fetch last traded price of an options contract.
    Groww F&O uses NFO exchange and FNO segment.
    Symbol format example: NSE-NIFTY-24800-CE-26JUN2025
    Adjust to match actual Groww options symbol convention.
    """
    try:
        quote = groww.get_quote(
            exchange=groww.EXCHANGE_NFO,
            segment=groww.SEGMENT_FNO,
            groww_symbol=option_symbol
        )
        ltp = quote.get('ltp') or quote.get('last_price') or quote.get('close')
        return float(ltp) if ltp else None
    except Exception as e:
        log.warning(f"[LTP] {option_symbol}: {e}")
        return None


# ══════════════════════════════════════════════════════════════
# 6. OPTIONS UTILITIES
# ══════════════════════════════════════════════════════════════

def nearest_expiry(expiry_type: str = 'WEEKLY') -> str:
    """
    Return nearest expiry date string in 'DDMMMYYYY' format (e.g. '26JUN2025').
    WEEKLY  → next Thursday (NSE weekly expiry day).
    MONTHLY → last Thursday of current month.
    """
    today = datetime.now().date()

    if expiry_type == 'WEEKLY':
        days_ahead = (3 - today.weekday()) % 7   # Thursday = weekday 3
        if days_ahead == 0:
            days_ahead = 7
        expiry = today + timedelta(days=days_ahead)
    else:  # MONTHLY
        # Find last Thursday of current month
        year, month = today.year, today.month
        # Start from last day, walk back to Thursday
        last_day = (datetime(year, month % 12 + 1, 1) - timedelta(days=1)).date() if month < 12 \
                   else datetime(year + 1, 1, 1).date() - timedelta(days=1)
        while last_day.weekday() != 3:
            last_day -= timedelta(days=1)
        expiry = last_day
        # If monthly expiry already passed, use next month
        if expiry < today:
            month_next = month % 12 + 1
            year_next  = year + (1 if month == 12 else 0)
            last_day   = (datetime(year_next, month_next % 12 + 1, 1) - timedelta(days=1)).date() \
                         if month_next < 12 else datetime(year_next + 1, 1, 1).date() - timedelta(days=1)
            while last_day.weekday() != 3:
                last_day -= timedelta(days=1)
            expiry = last_day

    return expiry.strftime('%d%b%Y').upper()   # e.g. '26JUN2025'


def atm_strike(price: float, step: int) -> int:
    """Round price to nearest strike step."""
    return int(round(price / step) * step)


def build_option_symbol(symbol: str, strike: int, option_type: str, expiry: str) -> str:
    """
    Build Groww options symbol.
    Format: NSE-{SYMBOL}-{STRIKE}-{CE/PE}-{EXPIRY}
    e.g.:   NSE-NIFTY-24800-CE-26JUN2025
    Adjust if Groww uses a different convention (e.g. NFO-NIFTY25JUN24800CE).
    """
    return f"NSE-{symbol}-{strike}-{option_type}-{expiry}"


# ══════════════════════════════════════════════════════════════
# 7. INDICATORS (from nse_trading.py, adapted)
# ══════════════════════════════════════════════════════════════

def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    tr = pd.concat([
        df['high'] - df['low'],
        (df['high'] - df['close'].shift()).abs(),
        (df['low']  - df['close'].shift()).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def calculate_rvol(df: pd.DataFrame, lookback: int = 20) -> float:
    if len(df) < lookback + 1:
        return 1.0
    avg = df['volume'].iloc[-(lookback + 1):-1].mean()
    return round(df['volume'].iloc[-1] / avg, 2) if avg > 0 else 1.0


def adx(df: pd.DataFrame, period: int = 14) -> Tuple[float, float, float]:
    """Returns (ADX, +DI, -DI)."""
    if len(df) < period * 2 + 1:
        return 0.0, 0.0, 0.0

    up   = df['high'].diff()
    down = -df['low'].diff()
    pdm  = np.where((up > down) & (up > 0), up, 0.0)
    ndm  = np.where((down > up) & (down > 0), down, 0.0)

    tr = pd.concat([
        df['high'] - df['low'],
        (df['high'] - df['close'].shift()).abs(),
        (df['low']  - df['close'].shift()).abs(),
    ], axis=1).max(axis=1)

    atr_s  = pd.Series(tr).ewm(span=period, adjust=False).mean()
    pdi    = 100 * pd.Series(pdm).ewm(span=period, adjust=False).mean() / atr_s
    ndi    = 100 * pd.Series(ndm).ewm(span=period, adjust=False).mean() / atr_s
    di_sum = (pdi + ndi).replace(0, np.nan)
    dx     = (100 * (pdi - ndi).abs() / di_sum).fillna(0)
    adx_v  = dx.ewm(span=period, adjust=False).mean().iloc[-1]

    return round(adx_v, 2), round(pdi.iloc[-1], 2), round(ndi.iloc[-1], 2)


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


# ══════════════════════════════════════════════════════════════
# 8. TREND DETECTION
# ══════════════════════════════════════════════════════════════

def _today_candles(df: pd.DataFrame) -> pd.DataFrame:
    """Return only today's candles from a dataframe."""
    today = datetime.now().date()
    return df[df['timestamp'].dt.date == today]


def detect_opening_bias(df_5m: pd.DataFrame) -> Dict:
    """
    Used during 9:15–9:45 only.
    Looks at gap vs yesterday's close and the first 1-3 candles' direction.
    Much faster and more accurate than EMA-based trend at market open
    because EMAs carry previous-day bias.

    Returns same shape as detect_trend result dict.
    """
    result = {'trend': 'NEUTRAL', 'confidence': 0.0, 'setup': [], 'price': 0.0,
               'adx': 0.0, 'ema_fast': 0.0, 'ema_slow': 0.0, 'htf_ema': 0.0}

    today_df = _today_candles(df_5m)
    if len(today_df) < 1:
        return result

    # Previous day's last close
    prev_df = df_5m[df_5m['timestamp'].dt.date < datetime.now().date()]
    if prev_df.empty:
        return result
    prev_close = prev_df.iloc[-1]['close']
    today_open = today_df.iloc[0]['open']

    gap_pct = (today_open - prev_close) / prev_close * 100
    current_price = today_df.iloc[-1]['close']
    result['price'] = round(current_price, 2)

    bull_pts = 0
    bear_pts = 0
    setup    = []

    # ── Gap direction (weight 30) ──────────────────────────────
    if gap_pct >= Config.OPENING_GAP_THRESHOLD:
        bull_pts += 30
        setup.append(f'GAP_UP_{gap_pct:+.2f}%')
    elif gap_pct <= -Config.OPENING_GAP_THRESHOLD:
        bear_pts += 30
        setup.append(f'GAP_DN_{gap_pct:+.2f}%')

    # ── First candle direction vs prev close (weight 25) ──────
    first_close = today_df.iloc[0]['close']
    if first_close < prev_close:
        bear_pts += 25
        setup.append('OPEN_BELOW_PREV')
    else:
        bull_pts += 25
        setup.append('OPEN_ABOVE_PREV')

    # ── Current price vs today's open (weight 25) ─────────────
    if current_price < today_open:
        bear_pts += 25
        setup.append('PRICE_BELOW_OPEN')
    else:
        bull_pts += 25
        setup.append('PRICE_ABOVE_OPEN')

    # ── Candle body direction of recent today candles (weight 20)
    if len(today_df) >= 2:
        recent_today = today_df.tail(min(3, len(today_df)))
        closes = recent_today['close'].values
        opens  = recent_today['open'].values
        bear_candles = sum(1 for c, o in zip(closes, opens) if c < o)
        bull_candles = len(recent_today) - bear_candles
        if bear_candles > bull_candles:
            bear_pts += 20
            setup.append('BEAR_CANDLES')
        elif bull_candles > bear_candles:
            bull_pts += 20
            setup.append('BULL_CANDLES')

    total = bull_pts + bear_pts
    if total == 0:
        return result

    if bull_pts > bear_pts and bull_pts / total >= 0.55:   # slightly lower threshold at open
        result['trend']      = 'UPTREND'
        result['confidence'] = round(bull_pts / total * 100, 1)
    elif bear_pts > bull_pts and bear_pts / total >= 0.55:
        result['trend']      = 'DOWNTREND'
        result['confidence'] = round(bear_pts / total * 100, 1)

    result['setup'] = setup
    return result


def detect_trend(df_5m: pd.DataFrame, df_15m: pd.DataFrame) -> Dict:
    """
    Multi-confluence trend detection:
      - EMA9 / EMA21 crossover on 5m
      - Price vs EMA20 on 15m (HTF context)
      - ADX on 15m for trend strength
      - Recent price structure (swing highs/lows) on 5m

    Returns dict: trend ('UPTREND'/'DOWNTREND'/'NEUTRAL'), confidence, details.
    """
    result = {
        'trend':      'NEUTRAL',
        'confidence': 0.0,
        'adx':        0.0,
        'ema_fast':   0.0,
        'ema_slow':   0.0,
        'htf_ema':    0.0,
        'price':      0.0,
        'setup':      [],
    }

    if len(df_5m) < 30 or len(df_15m) < 25:
        return result

    price = df_5m['close'].iloc[-1]
    result['price'] = round(price, 2)

    # ── 5m EMA crossover ──────────────────────────────────────
    fast = ema(df_5m['close'], Config.EMA_FAST)
    slow = ema(df_5m['close'], Config.EMA_SLOW)
    ema_fast_v  = fast.iloc[-1]
    ema_slow_v  = slow.iloc[-1]
    ema_bull_5m = ema_fast_v > ema_slow_v
    # Confirm cross happened recently (last 3 candles)
    ema_cross_recent = (fast.iloc[-3] <= slow.iloc[-3]) and ema_bull_5m
    ema_bear_cross   = (fast.iloc[-3] >= slow.iloc[-3]) and not ema_bull_5m

    result['ema_fast'] = round(ema_fast_v, 2)
    result['ema_slow'] = round(ema_slow_v, 2)

    # ── 15m HTF EMA ───────────────────────────────────────────
    htf_ema_series = ema(df_15m['close'], Config.HTF_EMA)
    htf_ema_v  = htf_ema_series.iloc[-1]
    htf_price  = df_15m['close'].iloc[-1]
    # Use only same-day 15m candles for "rising" check to avoid yesterday's bias.
    # If fewer than 2 today-candles exist (pre-9:30), compare vs yesterday's close.
    today_15m  = _today_candles(df_15m)
    if len(today_15m) >= 2:
        htf_rising = today_15m.iloc[-1]['close'] > today_15m.iloc[0]['close']
    elif len(today_15m) == 1:
        prev_15m_close = df_15m[df_15m['timestamp'].dt.date < datetime.now().date()].iloc[-1]['close'] \
                         if not df_15m[df_15m['timestamp'].dt.date < datetime.now().date()].empty else htf_price
        htf_rising = today_15m.iloc[-1]['close'] > prev_15m_close
    else:
        htf_rising = df_15m['close'].iloc[-1] > df_15m['close'].iloc[-3]
    htf_bull   = htf_price > htf_ema_v and htf_rising
    htf_bear   = htf_price < htf_ema_v and not htf_rising
    result['htf_ema'] = round(htf_ema_v, 2)

    # ── ADX on 15m ────────────────────────────────────────────
    adx_v, pdi, ndi = adx(df_15m, Config.ADX_PERIOD)
    trending = adx_v >= Config.ADX_THRESHOLD
    result['adx'] = adx_v

    # ── Price structure on 5m (last 10 candles) ───────────────
    recent = df_5m.tail(10)
    highs  = recent['high'].values
    lows   = recent['low'].values
    hh     = highs[-1] > highs[:-1].max()   # new high → bullish structure
    ll     = lows[-1]  < lows[:-1].min()    # new low  → bearish structure

    # ── Score bullish confluence ──────────────────────────────
    bull_pts = 0
    bear_pts = 0
    setup    = []

    if ema_bull_5m:
        bull_pts += 25
        setup.append('EMA_BULL')
    else:
        bear_pts += 25
        setup.append('EMA_BEAR')

    if ema_cross_recent:
        bull_pts += 10
        setup.append('EMA_CROSS_UP')
    elif ema_bear_cross:
        bear_pts += 10
        setup.append('EMA_CROSS_DN')

    if htf_bull:
        bull_pts += 30
        setup.append('HTF_BULL')
    elif htf_bear:
        bear_pts += 30
        setup.append('HTF_BEAR')

    if trending:
        if pdi > ndi:
            bull_pts += 20
            setup.append('ADX_BULL')
        else:
            bear_pts += 20
            setup.append('ADX_BEAR')

    if hh:
        bull_pts += 15
        setup.append('HH')
    elif ll:
        bear_pts += 15
        setup.append('LL')

    total = bull_pts + bear_pts
    if total == 0:
        return result

    if bull_pts > bear_pts and bull_pts / total >= 0.60:
        result['trend']      = 'UPTREND'
        result['confidence'] = round(bull_pts / total * 100, 1)
    elif bear_pts > bull_pts and bear_pts / total >= 0.60:
        result['trend']      = 'DOWNTREND'
        result['confidence'] = round(bear_pts / total * 100, 1)

    result['setup'] = setup
    return result


# ══════════════════════════════════════════════════════════════
# 9. FIRST CANDLE TRADE  (9:15 candle → enter at 9:20)
# ══════════════════════════════════════════════════════════════

def detect_first_candle(groww, instrument: Dict, df_5m: pd.DataFrame) -> Optional[OptionSignal]:
    """
    Looks at the very first 5m candle of the day (9:15–9:20).
    If it has a strong directional body (no doji), enters ATM option
    in that direction with fixed point-based TP/SL.

    Rules:
      - Body >= FC_MIN_BODY_PTS  (e.g. 25 NIFTY pts)
      - Body >= FC_MIN_BODY_RATIO of the candle range  (e.g. 45%)
      - Bearish candle → ATM PUT | Bullish candle → ATM CALL
      - TP = entry_premium + FC_TP_PTS  (e.g. +8 pts)
      - SL = entry_premium - FC_SL_PTS  (e.g. -5 pts)
    """
    symbol      = instrument['symbol']
    strike_step = instrument['strike_step']
    lot_size    = instrument['lot_size']

    today_df = _today_candles(df_5m)
    if today_df.empty:
        return None

    first = today_df.iloc[0]
    candle_range = first['high'] - first['low']
    body         = abs(first['close'] - first['open'])

    if candle_range <= 0:
        return None

    body_ratio = body / candle_range
    if body < Config.FC_MIN_BODY_PTS:
        log.info(f"  [{symbol}] FC: body {body:.1f} pts < {Config.FC_MIN_BODY_PTS} – skip")
        return None
    if body_ratio < Config.FC_MIN_BODY_RATIO:
        log.info(f"  [{symbol}] FC: body ratio {body_ratio:.2f} < {Config.FC_MIN_BODY_RATIO} (doji) – skip")
        return None

    is_bearish  = first['close'] < first['open']
    option_type = 'PE' if is_bearish else 'CE'
    trend       = 'DOWNTREND' if is_bearish else 'UPTREND'
    direction   = 'BEAR' if is_bearish else 'BULL'

    current_price = df_5m.iloc[-1]['close']
    strike        = atm_strike(current_price, strike_step)
    expiry        = nearest_expiry(Config.EXPIRY_TYPE)
    option_symbol = build_option_symbol(symbol, strike, option_type, expiry)
    qty           = Config.FC_LOTS * lot_size

    entry_premium = fetch_option_ltp(groww, option_symbol)
    if entry_premium is None or entry_premium <= 0:
        if Config.DRY_RUN:
            atr_v = calculate_atr(df_5m, Config.ATR_PERIOD).iloc[-1]
            entry_premium = round(atr_v * 2.5, 2) if not pd.isna(atr_v) else 80.0
            log.info(f"  [{symbol}] FC paper: estimated premium Rs.{entry_premium}")
        else:
            log.warning(f"  [{symbol}] FC: could not fetch option LTP – skip")
            return None

    tp_price = round(entry_premium + Config.FC_TP_PTS, 2)
    sl_price = round(entry_premium - Config.FC_SL_PTS, 2)

    log.info(f"\n{'='*70}")
    log.info(f"  [FIRST CANDLE SIGNAL]  {symbol} {option_type}")
    log.info(f"{'='*70}")
    log.info(f"  Candle    : O={first['open']:.1f}  H={first['high']:.1f}  "
             f"L={first['low']:.1f}  C={first['close']:.1f}  ({direction})")
    log.info(f"  Body      : {body:.1f} pts ({body_ratio*100:.0f}% of range)")
    log.info(f"  Contract  : {option_symbol}")
    log.info(f"  Qty       : {qty} ({Config.FC_LOTS} lot x {lot_size})")
    log.info(f"  Entry Prm : Rs.{entry_premium}")
    log.info(f"  TP        : Rs.{tp_price}  (+{Config.FC_TP_PTS} pts)")
    log.info(f"  SL        : Rs.{sl_price}  (-{Config.FC_SL_PTS} pts)")
    log.info(f"  Max Hold  : {Config.FC_MAX_HOLD} candles (~{Config.FC_MAX_HOLD*5} min)")
    log.info(f"{'='*70}")

    return OptionSignal(
        symbol=symbol,
        option_type=option_type,
        strike=strike,
        expiry=expiry,
        option_symbol=option_symbol,
        lot_size=lot_size,
        qty=qty,
        entry_price=entry_premium,
        sl_price=sl_price,
        tp_price=tp_price,
        trend=trend,
        confidence=100.0,
        setup=f'FC_{direction}_{body:.0f}PTS',
        exit_mode='PTS',
        tp_pts=Config.FC_TP_PTS,
        sl_pts=Config.FC_SL_PTS,
    )


# ══════════════════════════════════════════════════════════════
# 10. SIGNAL GENERATION  (normal kill-zone trades)
# ══════════════════════════════════════════════════════════════

def generate_option_signal(
    groww,
    instrument: Dict,
    df_5m: pd.DataFrame,
    df_15m: pd.DataFrame,
    trend_data: Dict = None,    # pass already-computed trend to avoid re-running
) -> Optional[OptionSignal]:
    """
    Generate ATM options signal based on trend detection.
    UPTREND   → buy ATM Call (CE)
    DOWNTREND → buy ATM Put  (PE)
    """
    symbol      = instrument['symbol']
    strike_step = instrument['strike_step']
    lot_size    = instrument['lot_size']

    # ── Trend ─────────────────────────────────────────────────
    if trend_data is None:
        t_now = datetime.now().time()
        trend_data = (detect_opening_bias(df_5m)
                      if t_now <= Config.OPENING_SESSION_END
                      else detect_trend(df_5m, df_15m))
    trend      = trend_data['trend']
    confidence = trend_data['confidence']

    if trend == 'NEUTRAL':
        return None

    # ── Volume & volatility filters ───────────────────────────
    rvol = calculate_rvol(df_5m)
    if rvol < Config.RVOL_MIN:
        log.info(f"  [{symbol}] RVOL {rvol:.2f} < {Config.RVOL_MIN} – skip")
        return None

    price = df_5m['close'].iloc[-1]
    atr_v = calculate_atr(df_5m, Config.ATR_PERIOD).iloc[-1]
    if pd.isna(atr_v) or atr_v <= 0:
        return None
    atr_pct = atr_v / price * 100
    if not (Config.ATR_MIN_PCT <= atr_pct <= Config.ATR_MAX_PCT):
        log.info(f"  [{symbol}] ATR {atr_pct:.2f}% outside filter – skip")
        return None

    # ── Build option details ───────────────────────────────────
    option_type   = 'CE' if trend == 'UPTREND' else 'PE'
    strike        = atm_strike(price, strike_step)
    expiry        = nearest_expiry(Config.EXPIRY_TYPE)
    option_symbol = build_option_symbol(symbol, strike, option_type, expiry)
    qty           = Config.MAX_LOTS * lot_size

    # ── Fetch option LTP for SL/TP calc ───────────────────────
    entry_premium = fetch_option_ltp(groww, option_symbol)
    if entry_premium is None or entry_premium <= 0:
        # In paper mode fall back to ATR-based premium estimate
        if Config.DRY_RUN:
            entry_premium = round(atr_v * 2.5, 2)
            log.info(f"  [{symbol}] Paper mode: estimated premium Rs.{entry_premium} (ATR proxy)")
        else:
            log.warning(f"  [{symbol}] Could not fetch option LTP – skip")
            return None

    sl_price = round(entry_premium * (1 - Config.OPTION_SL_PCT), 2)
    tp_price = round(entry_premium * (1 + Config.OPTION_TP_PCT), 2)

    setup_str = '+'.join(trend_data['setup'])

    return OptionSignal(
        symbol=symbol,
        option_type=option_type,
        strike=strike,
        expiry=expiry,
        option_symbol=option_symbol,
        lot_size=lot_size,
        qty=qty,
        entry_price=entry_premium,
        sl_price=sl_price,
        tp_price=tp_price,
        trend=trend,
        confidence=confidence,
        setup=setup_str,
    )


# ══════════════════════════════════════════════════════════════
# 10. ORDER EXECUTION
# ══════════════════════════════════════════════════════════════

def place_buy_order(groww, signal: OptionSignal) -> bool:
    if Config.DRY_RUN:
        log.info(f"[PAPER] BUY {signal.qty} x {signal.option_symbol} @ Rs.{signal.entry_price}")
        return True
    try:
        order = groww.place_order(
            segment=groww.SEGMENT_FNO,
            exchange=groww.EXCHANGE_NFO,
            trading_symbol=signal.option_symbol,
            transaction_type=groww.TRANSACTION_TYPE_BUY,
            quantity=signal.qty,
            order_type=groww.ORDER_TYPE_MARKET,
            product_type=groww.PRODUCT_MIS,
            validity=groww.VALIDITY_DAY
        )
        if order.get('status') == 'success':
            log.info(f"[OK] BUY order: {order.get('order_id')}")
            return True
        log.error(f"[ERROR] BUY failed: {order.get('message')}")
        return False
    except Exception as e:
        log.error(f"[ERROR] BUY order error: {e}")
        return False


def place_exit_order(groww, position: OpenPosition, reason: str) -> bool:
    signal = position.signal
    if Config.DRY_RUN:
        log.info(f"[PAPER] EXIT {reason}: SELL {signal.qty} x {signal.option_symbol}")
        return True
    try:
        order = groww.place_order(
            segment=groww.SEGMENT_FNO,
            exchange=groww.EXCHANGE_NFO,
            trading_symbol=signal.option_symbol,
            transaction_type=groww.TRANSACTION_TYPE_SELL,
            quantity=signal.qty,
            order_type=groww.ORDER_TYPE_MARKET,
            product_type=groww.PRODUCT_MIS,
            validity=groww.VALIDITY_DAY
        )
        if order.get('status') == 'success':
            log.info(f"[OK] EXIT ({reason}) order: {order.get('order_id')}")
            return True
        log.error(f"[ERROR] EXIT failed: {order.get('message')}")
        return False
    except Exception as e:
        log.error(f"[ERROR] EXIT order error: {e}")
        return False


# ══════════════════════════════════════════════════════════════
# 11. POSITION MONITORING
# ══════════════════════════════════════════════════════════════

def monitor_position(groww, position: OpenPosition) -> Tuple[bool, float, str]:
    """
    Check if open position should be exited.
    Returns (should_exit, current_premium, reason).
    """
    # Advance candle counter only when a new 5m candle has started (not on every poll)
    now = datetime.now()
    candle_floor = now.replace(second=0, microsecond=0)
    candle_floor = candle_floor - timedelta(minutes=candle_floor.minute % 5)
    if position.last_candle_ts is None:
        position.last_candle_ts = candle_floor
    elif candle_floor > position.last_candle_ts:
        position.candles_held += 1
        position.last_candle_ts = candle_floor

    signal = position.signal

    # Fetch current premium
    current = fetch_option_ltp(groww, signal.option_symbol)
    if current is None:
        log.warning(f"[MONITOR] Could not fetch LTP for {signal.option_symbol}")
        return False, signal.entry_price, 'NO_DATA'

    # ── Exit checks ───────────────────────────────────────────
    if signal.exit_mode == 'PTS':
        # Point-based exits (first-candle trade)
        max_hold = Config.FC_MAX_HOLD
        if current >= position.entry_premium + signal.tp_pts:
            return True, current, 'TP_HIT'
        if current <= position.entry_premium - signal.sl_pts:
            return True, current, 'SL_HIT'
    else:
        # Percentage-based exits (normal trades)
        max_hold = Config.MAX_HOLD_CANDLES
        if current >= signal.tp_price:
            return True, current, 'TP_HIT'
        if current <= signal.sl_price:
            return True, current, 'SL_HIT'

    # Time-based exit
    if position.candles_held >= max_hold:
        return True, current, 'TIMEOUT'

    # EOD stop
    if datetime.now().time() >= Config.TIME_STOP:
        return True, current, 'EOD'

    pnl_pts = current - position.entry_premium
    pnl_pct = pnl_pts / position.entry_premium * 100
    entry_time = signal.timestamp.strftime('%H:%M')
    if signal.exit_mode == 'PTS':
        log.info(f"  [HOLD] {signal.symbol} {signal.option_type} {signal.strike} | "
                 f"Entry@{entry_time} | Candle {position.candles_held}/{max_hold} | "
                 f"LTP: Rs.{current:.2f} | PnL: {pnl_pts:+.1f}pts ({pnl_pct:+.1f}%) | "
                 f"TP: +{signal.tp_pts}pts  SL: -{signal.sl_pts}pts")
    else:
        log.info(f"  [HOLD] {signal.symbol} {signal.option_type} {signal.strike} | "
                 f"Entry@{entry_time} | Candle {position.candles_held}/{max_hold} | "
                 f"LTP: Rs.{current:.2f} | PnL: {pnl_pts:+.1f}pts ({pnl_pct:+.1f}%) | "
                 f"TP: Rs.{signal.tp_price}  SL: Rs.{signal.sl_price}")
    return False, current, 'HOLD'


# ══════════════════════════════════════════════════════════════
# 12. KILL ZONE
# ══════════════════════════════════════════════════════════════

def in_kill_zone(t: dtime) -> bool:
    return (Config.KZ1_START <= t <= Config.KZ1_END or
            Config.KZ2_START <= t <= Config.KZ2_END)


def log_trade_open(signal: OptionSignal, tag: str = 'TRADE') -> None:
    """Single-line trade summary printed immediately after a buy order fills."""
    candle_time = signal.timestamp.strftime('%H:%M')
    mode = 'PTS' if signal.exit_mode == 'PTS' else 'PCT'
    tp_str = (f"+{signal.tp_pts}pts" if mode == 'PTS'
              else f"Rs.{signal.tp_price} (+{Config.OPTION_TP_PCT*100:.0f}%)")
    sl_str = (f"-{signal.sl_pts}pts" if mode == 'PTS'
              else f"Rs.{signal.sl_price} (-{Config.OPTION_SL_PCT*100:.0f}%)")
    log.info(
        f"\n  >>> [{tag}] {signal.symbol} | BUY {signal.option_type} "
        f"Strike {signal.strike} | Expiry {signal.expiry} | "
        f"Candle {candle_time} | Entry Rs.{signal.entry_price:.2f} | "
        f"Qty {signal.qty} ({signal.qty // signal.lot_size} lot) | "
        f"TP {tp_str} | SL {sl_str} <<<"
    )


# ══════════════════════════════════════════════════════════════
# 13. MAIN TRADING LOOP
# ══════════════════════════════════════════════════════════════

def main():
    print(f"[LOG] {log_file}")
    log.info("=" * 70)
    log.info("  ATM OPTIONS TRADING BOT")
    log.info("=" * 70)
    log.info(f"  Capital    : Rs.{Config.CAPITAL:,}")
    log.info(f"  Max Trades : {Config.MAX_TRADES_DAY}/day")
    log.info(f"  Max Lots   : {Config.MAX_LOTS}")
    log.info(f"  Expiry     : {Config.EXPIRY_TYPE} | Next: {nearest_expiry(Config.EXPIRY_TYPE)}")
    log.info(f"  SL / TP    : -{Config.OPTION_SL_PCT*100:.0f}% / +{Config.OPTION_TP_PCT*100:.0f}% of premium")
    log.info(f"  Backtest   : {'ON  (' + str(Config.BACKTEST_DAYS) + ' days)' if Config.BACKTEST_ENABLED else 'OFF'}")
    log.info(f"  Mode       : {'[PAPER]' if Config.DRY_RUN else '[LIVE]'}")
    log.info("=" * 70)

    groww = init_groww()

    # ── Backtest gate ──────────────────────────────────────────
    if Config.BACKTEST_ENABLED:
        log.info("\n[*] Running backtests before trading (set BACKTEST_ENABLED=False to skip)\n")
        try:
            from backtest import run_all_backtests, all_passed
            bt_results = run_all_backtests(groww, days=Config.BACKTEST_DAYS)
            passed     = all_passed(bt_results)

            if not passed:
                log.warning("\n[BT] One or more instruments FAILED backtest criteria.")
                if Config.BACKTEST_BLOCK_LIVE and not Config.DRY_RUN:
                    log.error("[BT] BACKTEST_BLOCK_LIVE=True and not DRY_RUN → aborting.")
                    sys.exit(1)
                else:
                    mode = "PAPER" if Config.DRY_RUN else "LIVE"
                    log.warning(f"[BT] Continuing in {mode} mode despite backtest failure.")
            else:
                log.info("\n[BT] All instruments passed backtest criteria.")

            input("\nPress ENTER to start trading...")
        except ImportError:
            log.warning("[BT] backtest.py not found — skipping backtest gate.")

    # Session state
    trades_today  = 0
    daily_pnl     = 0.0
    open_position: Optional[OpenPosition] = None
    trade_log:    List[Dict] = []
    scan_count    = 0
    paper         = PaperBook(Config.CAPITAL) if Config.DRY_RUN else None
    fc_done       = False   # First-candle trade attempted only once per day

    log.info("\n[*] Starting options scan...\n")

    try:
        _session_date = datetime.now().date()
        while True:
            now  = datetime.now()
            t    = now.time()

            # Reset daily flags at midnight (multi-day runs)
            if now.date() != _session_date:
                _session_date = now.date()
                trades_today  = 0
                daily_pnl     = 0.0
                fc_done       = False
                log.info(f"[NEW DAY] {_session_date} — counters reset")

            # ── Wait for market open ───────────────────────────
            if t < dtime(9, 15):
                secs = int((datetime.combine(now.date(), dtime(9, 15)) - now).total_seconds())
                log.info(f"[PRE-MARKET] Opens in {secs//60}m {secs%60}s")
                time.sleep(min(secs, 60))
                continue

            # ── Market closed ──────────────────────────────────
            if t > Config.TIME_STOP:
                log.info("[EOD] Past TIME_STOP. Session done.")
                break

            # ── Daily loss limit ───────────────────────────────
            if daily_pnl <= -(Config.CAPITAL * Config.DAILY_LOSS_LIMIT):
                log.info(f"[RISK STOP] Daily loss limit: Rs.{daily_pnl:,.0f}")
                break

            # ── Monitor open position ──────────────────────────
            if open_position is not None:
                should_exit, ltp, reason = monitor_position(groww, open_position)
                if should_exit:
                    sig    = open_position.signal
                    pnl    = (ltp - open_position.entry_premium) * open_position.signal.qty
                    daily_pnl += pnl
                    pnl_pct_exit = (ltp - open_position.entry_premium) / open_position.entry_premium * 100
                    log.info(f"\n  >>> [EXIT-{reason}] {sig.symbol} {sig.option_type} "
                             f"Strike {sig.strike} | "
                             f"Entry Rs.{open_position.entry_premium:.2f} → "
                             f"Exit Rs.{ltp:.2f} ({pnl_pct_exit:+.1f}%) | "
                             f"PnL: Rs.{pnl:+,.0f} | "
                             f"Candles held: {open_position.candles_held} <<<")
                    place_exit_order(groww, open_position, reason)
                    if paper is not None:
                        paper.record(sig, ltp, reason)
                    trade_log.append({
                        'time':    sig.timestamp.strftime('%H:%M:%S'),
                        'symbol':  sig.option_symbol,
                        'trend':   sig.trend,
                        'entry':   open_position.entry_premium,
                        'exit':    ltp,
                        'pnl':     round(pnl, 2),
                        'reason':  reason,
                        'held':    open_position.candles_held,
                        'setup':   sig.setup,
                    })
                    open_position = None
                # Poll faster when position is open (especially FC point-based trades)
                _pos_sleep = (Config.OPENING_SCAN_SEC
                              if (open_position and open_position.signal.exit_mode == 'PTS')
                              else Config.SCAN_INTERVAL)
                time.sleep(_pos_sleep)
                continue

            # ── Trade limit ────────────────────────────────────
            if trades_today >= Config.MAX_TRADES_DAY:
                log.info(f"[LIMIT] {trades_today}/{Config.MAX_TRADES_DAY} trades done. Waiting EOD...")
                time.sleep(60)
                continue

            # ── First-candle trade ─────────────────────────────
            # Window: 9:21 (first candle closed) → FC_WINDOW_END (9:40)
            # fc_done is only set True once we successfully get data and run the check.
            # If the API returns empty data we keep retrying every 15s (OPENING_SCAN_SEC).
            if Config.FC_ENABLED and not fc_done and Config.FC_WINDOW_START <= t <= Config.FC_WINDOW_END:
                log.info(f"[FC-CHECK] {t.strftime('%H:%M:%S')} — scanning first-candle signal")
                _got_data = False

                for inst in Config.INSTRUMENTS:
                    sym = inst['symbol']
                    try:
                        df_5m_fc  = fetch_candles(groww, sym,
                                                   groww.CANDLE_INTERVAL_MIN_5, days=2)
                        today_fc  = _today_candles(df_5m_fc)

                        log.info(f"  [{sym}] FC fetch: {len(df_5m_fc)} rows total, "
                                 f"{len(today_fc)} today")

                        if df_5m_fc.empty:
                            log.warning(f"  [{sym}] FC: API returned 0 rows — will retry")
                            continue

                        if today_fc.empty:
                            log.warning(f"  [{sym}] FC: 0 today candles "
                                        f"(latest ts={df_5m_fc['timestamp'].iloc[-1]}) — will retry")
                            continue

                        _got_data = True   # data is good; mark fc_done after this loop
                        first = today_fc.iloc[0]
                        body  = abs(first['close'] - first['open'])
                        rang  = first['high'] - first['low']
                        log.info(f"  [{sym}] 9:15 candle → "
                                 f"O={first['open']:.1f}  H={first['high']:.1f}  "
                                 f"L={first['low']:.1f}  C={first['close']:.1f}  "
                                 f"Body={body:.1f}pts  Range={rang:.1f}pts  "
                                 f"Ratio={body/rang*100:.0f}%  "
                                 f"{'BEAR' if first['close'] < first['open'] else 'BULL'}")

                        fc_signal = detect_first_candle(groww, inst, df_5m_fc)
                        if fc_signal:
                            if place_buy_order(groww, fc_signal):
                                trades_today  += 1
                                open_position  = OpenPosition(
                                    signal=fc_signal,
                                    entry_premium=fc_signal.entry_price,
                                )
                                log_trade_open(fc_signal, tag='FC-TRADE')
                                log.info(f"  Trades: {trades_today}/{Config.MAX_TRADES_DAY}")
                                break
                        else:
                            log.info(f"  [{sym}] FC: candle did not meet criteria — no trade")

                    except Exception as e:
                        log.error(f"  [{sym}] FC error: {e}")
                        import traceback; traceback.print_exc()

                if _got_data:
                    fc_done = True   # data was available — don't retry even if no signal
                else:
                    log.warning("[FC] All instruments returned empty data — retrying next scan")

            # ── Kill zone check ────────────────────────────────
            if not in_kill_zone(t):
                kz1 = f"KZ1 {Config.KZ1_START.strftime('%H:%M')}-{Config.KZ1_END.strftime('%H:%M')}"
                kz2 = f"KZ2 {Config.KZ2_START.strftime('%H:%M')}-{Config.KZ2_END.strftime('%H:%M')}"
                _sleep_kz = (Config.OPENING_SCAN_SEC
                             if t <= Config.FC_WINDOW_END
                             else Config.SCAN_INTERVAL)
                log.info(f"[WAIT] {t.strftime('%H:%M:%S')} outside kill zones | {kz1} | {kz2} | "
                         f"next check in {_sleep_kz}s")
                time.sleep(_sleep_kz)
                continue

            # ── Scan instruments ───────────────────────────────
            scan_count += 1
            kz = "KZ1" if Config.KZ1_START <= t <= Config.KZ1_END else "KZ2"
            log.info(f"\n[SCAN #{scan_count}] {t.strftime('%H:%M:%S')} | {kz}")
            log.info("-" * 60)

            for inst in Config.INSTRUMENTS:
                sym = inst['symbol']
                try:
                    df_5m  = fetch_candles(groww, sym, groww.CANDLE_INTERVAL_MIN_5,  days=5)
                    df_15m = fetch_candles(groww, sym, groww.CANDLE_INTERVAL_MIN_15, days=5)

                    if df_5m.empty or df_15m.empty or len(df_5m) < 30:
                        log.warning(f"  [{sym}] Insufficient data – skip")
                        continue

                    price  = df_5m['close'].iloc[-1]
                    rvol   = calculate_rvol(df_5m)
                    atr_v  = calculate_atr(df_5m, Config.ATR_PERIOD).iloc[-1]
                    adx_v, _, _ = adx(df_15m)

                    # Opening session 9:15–9:45: use gap+first-candle bias.
                    # After 9:45: switch to normal EMA/ADX/HTF trend detection.
                    is_opening = t <= Config.OPENING_SESSION_END
                    td = detect_opening_bias(df_5m) if is_opening else detect_trend(df_5m, df_15m)
                    mode_tag = "[OPEN]" if is_opening else "[TREND]"

                    log.info(f"  [{sym}] Price: Rs.{price:.2f} | RVOL: {rvol:.2f} "
                             f"| ATR: {atr_v:.2f} | ADX: {adx_v:.1f} "
                             f"| {mode_tag} {td['trend']} ({td['confidence']:.0f}%)")

                    if td['trend'] == 'NEUTRAL':
                        log.info(f"  [{sym}] Trend NEUTRAL – skip")
                        continue

                    signal = generate_option_signal(groww, inst, df_5m, df_15m, trend_data=td)
                    if not signal:
                        log.info(f"  [{sym}] No signal")
                        continue

                    # ── Signal found ───────────────────────────
                    log.info("\n" + "=" * 70)
                    log.info(f"  [OPTION SIGNAL]")
                    log.info("=" * 70)
                    log.info(f"  Underlying   : {signal.symbol}  ({signal.trend})")
                    log.info(f"  Option       : {signal.option_type}  Strike: {signal.strike}")
                    log.info(f"  Contract     : {signal.option_symbol}")
                    log.info(f"  Expiry       : {signal.expiry}")
                    log.info(f"  Qty          : {signal.qty} ({Config.MAX_LOTS} lot x {signal.lot_size})")
                    log.info(f"  Entry Prem.  : Rs.{signal.entry_price}")
                    log.info(f"  SL Premium   : Rs.{signal.sl_price}  (-{Config.OPTION_SL_PCT*100:.0f}%)")
                    log.info(f"  TP Premium   : Rs.{signal.tp_price}  (+{Config.OPTION_TP_PCT*100:.0f}%)")
                    log.info(f"  Max P&L      : +Rs.{(signal.tp_price - signal.entry_price)*signal.qty:,.0f}"
                             f" / -Rs.{(signal.entry_price - signal.sl_price)*signal.qty:,.0f}")
                    log.info(f"  Setup        : {signal.setup}")
                    log.info(f"  Confidence   : {signal.confidence}%")
                    log.info("=" * 70)

                    if place_buy_order(groww, signal):
                        trades_today  += 1
                        open_position  = OpenPosition(
                            signal=signal,
                            entry_premium=signal.entry_price,
                        )
                        log_trade_open(signal, tag='TRADE')
                        log.info(f"  Trades today : {trades_today}/{Config.MAX_TRADES_DAY}")
                        break   # One position at a time; wait until it closes

                except Exception as e:
                    log.error(f"  [{sym}] Error: {e}")
                    import traceback; traceback.print_exc()

            # Use fast scan during opening (9:15-9:40) so FC window is never missed
            _sleep = (Config.OPENING_SCAN_SEC
                      if t <= Config.FC_WINDOW_END
                      else Config.SCAN_INTERVAL)
            time.sleep(_sleep)

    except KeyboardInterrupt:
        log.info("\n[STOPPED] Ctrl+C")

        # Force-exit any open position
        if open_position is not None:
            log.info(f"[CLEANUP] Exiting open position: {open_position.signal.option_symbol}")
            ltp = fetch_option_ltp(groww, open_position.signal.option_symbol) or open_position.entry_premium
            place_exit_order(groww, open_position, 'MANUAL_EXIT')
            pnl = (ltp - open_position.entry_premium) * open_position.signal.qty
            daily_pnl += pnl
            if paper is not None:
                paper.record(open_position.signal, ltp, 'MANUAL_EXIT')

    except Exception as e:
        log.error(f"\n[FATAL] {e}")
        import traceback; traceback.print_exc()

    finally:
        log.info("\n" + "=" * 70)
        log.info("  [SESSION SUMMARY]")
        log.info("=" * 70)
        log.info(f"  Date        : {datetime.now().strftime('%Y-%m-%d')}")
        log.info(f"  Total Scans : {scan_count}")
        log.info(f"  Trades Done : {trades_today}/{Config.MAX_TRADES_DAY}")
        log.info(f"  Daily PnL   : Rs.{daily_pnl:+,.2f}")
        log.info(f"  Mode        : {'[PAPER]' if Config.DRY_RUN else '[LIVE]'}")
        log.info("=" * 70)

        if paper is not None:
            paper.print_report()
        elif trade_log:
            log.info("\n[Trade Log]")
            log.info(f"  {'Time':<10} {'Contract':<35} {'Trend':<12} "
                     f"{'Entry':>7} {'Exit':>7} {'PnL':>10} {'Reason':<12} {'Setup'}")
            log.info("  " + "-" * 100)
            for t in trade_log:
                log.info(f"  {t['time']:<10} {t['symbol']:<35} {t['trend']:<12} "
                         f"Rs.{t['entry']:>6.2f} Rs.{t['exit']:>6.2f} "
                         f"Rs.{t['pnl']:>+9,.0f} {t['reason']:<12} {t['setup']}")

        log.info("\n[OK] Session ended")


if __name__ == '__main__':
    main()
