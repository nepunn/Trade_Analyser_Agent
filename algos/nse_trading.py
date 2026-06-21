#!/usr/bin/env python3 -u
# -*- coding: utf-8 -*-
"""
Groww SMC Trading Bot - Production Ready
Smart Money Concepts (SMC) based equity trading system
Optimized for small capital (₹10k-50k)
"""
from growwapi import GrowwAPI
import os
import sys
import time
import logging
from datetime import datetime, time as dtime, timedelta
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')
## Start the trading API (from smc-dashboard/ root)
## python -m uvicorn api.main:app --reload --port 8000


# ══════════════════════════════════════════════════════════════
# 1. CONFIGURATION - EDIT THIS SECTION
# ══════════════════════════════════════════════════════════════

class Config:
    """Trading system configuration"""
    
    # ── API Credentials (REQUIRED) ────────────────────────────
    # Option 1: Set as environment variables (recommended)
    # export GROWW_API_KEY="your_api_key_here"
    # export GROWW_API_SECRET="your_secret_here"
    
    # Paste the token from Groww Pro app → Profile → API → Generate Token
    API_AUTH_TOKEN = os.getenv('GROWW_API_AUTH_TOKEN', 'eyJraWQiOiJaTUtjVXciLCJhbGciOiJFUzI1NiJ9.eyJleHAiOjE3ODE3NDI2MDAsImlhdCI6MTc4MTY5MjMyOCwibmJmIjoxNzgxNjkyMzI4LCJzdWIiOiJ7XCJ0b2tlblJlZklkXCI6XCJlYmE1MDQ2NS03ZWIwLTQ0MTUtODNmMS0zMWNkZmQzMTQyMjFcIixcInZlbmRvckludGVncmF0aW9uS2V5XCI6XCJlMzFmZjIzYjA4NmI0MDZjODg3NGIyZjZkODQ5NTMxM1wiLFwidXNlckFjY291bnRJZFwiOlwiMGU2MmFkZjgtMGRkMi00YTkxLWE1OTItNWYxNDI4NDczODliXCIsXCJkZXZpY2VJZFwiOlwiZDg0ZmVlZGYtNmRlNi01MzM1LWFlMTMtYjY2ZmY1OTFhZWZlXCIsXCJzZXNzaW9uSWRcIjpcImQwNDc0YTlkLTQxOWEtNDdhNC04Mjk2LWJkMjgzYTZlZjQxN1wiLFwiYWRkaXRpb25hbERhdGFcIjpcIno1NC9NZzltdjE2WXdmb0gvS0EwYk4xVnZVdnR3NXpkQU91Q0VRNk5SNXBSTkczdTlLa2pWZDNoWjU1ZStNZERhWXBOVi9UOUxIRmtQejFFQisybTdRPT1cIixcInJvbGVcIjpcIm9yZGVyLWJhc2ljLGxpdmVfZGF0YS1iYXNpYyxub25fdHJhZGluZy1iYXNpYyxvcmRlcl9yZWFkX29ubHktYmFzaWMsYmFja190ZXN0XCIsXCJzb3VyY2VJcEFkZHJlc3NcIjpcIjEwNi4yMTkuMTYzLjE3MiwxNzIuNjkuMTE5LjYxLDM1LjI0MS4yMy4xMjNcIixcInR3b0ZhRXhwaXJ5VHNcIjoxNzgxNzQyNjAwMDAwLFwidmVuZG9yTmFtZVwiOlwiZ3Jvd3dBcGlcIn0iLCJpc3MiOiJhcGV4LWF1dGgtcHJvZC1hcHAifQ.dymATT6nefgwtbxy9i1Iyy-fJ-QzzQ8T63om5zzJFt9xsWWm2NZB-__aP_X86HeZ0r55sdokUaOy2BujR_g3mQ')

    # ── Trading Parameters ────────────────────────────────────
    CAPITAL = 200000                    # Total trading capital (₹)
    POSITION_SIZE_PCT = 0.02           # 2% risk per trade
    DAILY_LOSS_LIMIT = 0.03            # Stop trading at 3% daily loss
    MAX_TRADES_DAY = 2                 # Max trades per day
    
    # ── Stocks to Trade ───────────────────────────────────────
    # Add multiple stocks here (comma-separated)
    STOCKS = ["MCX"]
    
    
    # ── Backtesting Settings ──────────────────────────────────
    BACKTEST_DAYS = 7                # Test on last 60 days
    BACKTEST_ENABLED = True           # Run backtest before live trading
    MIN_WIN_RATE = 50.0                # Minimum 50% win rate to go live
    MIN_PROFIT_FACTOR = 1.1            # Minimum 1.1 profit factor
    MAX_DRAWDOWN = 22.0                # Maximum 22% drawdown allowed
    
    # ── SMC Parameters ────────────────────────────────────────
    OB_BODY_RATIO = 0.70               # Order block body ratio
    SWING_LOOKBACK = 7                 # Swing high/low lookback
    IPDA_LOOKBACK = 30                 # IPDA zone lookback
    FVG_MIN_SIZE = 2.0                 # Min FVG size (₹)
    
    # ── Trading Hours (IST) ───────────────────────────────────
    KZ1_START = dtime(9, 25)           # Kill zone 1 start
    KZ1_END = dtime(10, 15)             # Kill zone 1 end
    KZ2_START = dtime(13, 15)          # Kill zone 2 start
    KZ2_END = dtime(14, 45)            # Kill zone 2 end
    TIME_STOP = dtime(15, 5)           # Stop new trades
    
    # ── Risk Management ───────────────────────────────────────
    ATR_PERIOD = 14                    # ATR calculation period
    ATR_SL_MULT = 2.5                  # Stop loss = 2.5x ATR
    RR_RATIO = 2.5                     # Risk:Reward = 1:2.5
    BROKERAGE_PCT = 0.0003             # 0.03% brokerage
    
    # ── Technical Settings ────────────────────────────────────
    SCALP_INTERVAL = 5                 # Entry timeframe (5min)
    CONTEXT_INTERVAL = 15              # Context timeframe (15min)
    SCAN_INTERVAL = 60                 # Scan frequency (seconds)
    
    # ── Filter Thresholds ────────────────────────────────────
    RVOL_MIN = 1.2                      # Min relative volume to take a trade
    ATR_FILTER_MIN_PCT = 0.3            # ATR must be at least 0.3% of price
    ATR_FILTER_MAX_PCT = 4.0            # ATR must not exceed 4% of price
    GAP_UP_THRESHOLD   = 2.0            # Gap% >= +2% = gap-up day
    GAP_DOWN_THRESHOLD = -2.0           # Gap% <= -2% = gap-down day
    SECTOR_STRENGTH_PERIODS = 12        # Candles back for sector strength calc

    # ── Signal Generator Settings ────────────────────────────
    HTF_EMA_PERIOD = 20                 # EMA period for HTF trend check
    ADX_PERIOD = 14                     # ADX period for market regime
    ADX_TRENDING_THRESHOLD = 22         # ADX >= 22 = trending market
    ORB_MINUTES = 30                    # Opening range window (mins from 9:15)
    LIQ_SWEEP_VOL_MULT = 1.8            # Volume must be 1.8x avg for sweep confirm
    LIQ_SWEEP_WICK_RATIO = 0.55         # Wick must be 55% of candle range

    # ── Trading Mode ──────────────────────────────────────────
    DRY_RUN = True                     # True = Paper trading, False = Live


# ══════════════════════════════════════════════════════════════
# 2. LOGGING SETUP
# ══════════════════════════════════════════════════════════════

# Create logs in same directory as script (always works!)
script_dir = os.path.dirname(os.path.abspath(__file__))
log_dir = os.path.join(script_dir, 'trading_logs')

# Create logs directory if it doesn't exist
try:
    os.makedirs(log_dir, exist_ok=True)
except PermissionError:
    # Fallback: use current working directory
    log_dir = os.getcwd()
    print(f"⚠️  Using current directory for logs: {log_dir}")

log_file = os.path.join(log_dir, f'trading_{datetime.now().strftime("%Y%m%d")}.log')

# Force unbuffered output for real-time logs
class UnbufferedStreamHandler(logging.StreamHandler):
    def emit(self, record):
        super().emit(record)
        self.flush()  # Force immediate output

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler(log_file, mode='a'),  # Append mode
        UnbufferedStreamHandler(sys.stdout)  # Real-time console output
    ]
)
log = logging.getLogger("SMC_TRADING")

print(f"[LOG] Log file: {log_file}")


# ══════════════════════════════════════════════════════════════
# 3. GROWW API SETUP
# ══════════════════════════════════════════════════════════════

def initialize_groww():
    """Initialize Groww API with auth token"""
    if not Config.API_AUTH_TOKEN:
        log.error("[ERROR] API_AUTH_TOKEN is empty. Paste your token from Groww Pro → Profile → API.")
        sys.exit(1)

    try:
        groww = GrowwAPI(Config.API_AUTH_TOKEN)
        log.info(f"[OK] GrowwAPI initialized with token: {Config.API_AUTH_TOKEN[:40]}...")

        # Test connection using get_historical_candles (same as o.py)
        test = groww.get_historical_candles(
            exchange=groww.EXCHANGE_NSE,
            segment=groww.SEGMENT_CASH,
            groww_symbol="NSE-ICICIBANK",
            start_time="2025-09-24 10:56:00",
            end_time="2025-09-24 12:00:00",
            candle_interval=groww.CANDLE_INTERVAL_MIN_30
        )
        candle_count = len(test.get('candles', []))
        log.info(f"[OK] API connected! Test fetch returned {candle_count} candles.")

        return groww

    except Exception as e:
        log.error(f"[ERROR] Groww API initialization failed: {e}")
        sys.exit(1)


# ══════════════════════════════════════════════════════════════
# 4. DATA STRUCTURES
# ══════════════════════════════════════════════════════════════

@dataclass
class TradeSignal:
    """Trade signal data structure"""
    symbol: str
    side: str              # 'BUY' or 'SELL'
    entry: float
    sl: float              # Stop loss
    tp1: float             # Take profit 1
    tp2: float             # Take profit 2
    qty: int
    risk_amt: float
    reward_amt: float
    setup: str             # e.g., 'OB+FVG'
    confidence: float      # 0-100
    timestamp: datetime


# ══════════════════════════════════════════════════════════════
# 5. HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════

def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Average True Range"""
    high = df['high']
    low = df['low']
    close = df['close']
    
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    
    return tr.rolling(window=period).mean()


def is_kill_zone(current_time: dtime) -> bool:
    """Check if current time is in kill zone"""
    kz1 = Config.KZ1_START <= current_time <= Config.KZ1_END
    kz2 = Config.KZ2_START <= current_time <= Config.KZ2_END
    return kz1 or kz2


def detect_order_block(df: pd.DataFrame) -> Optional[Dict]:
    """
    Detect bullish/bearish order blocks
    Returns: {'type': 'bullish'/'bearish', 'price': float, 'strength': float}
    """
    if len(df) < 3:
        return None
    
    last_3 = df.tail(3)
    
    # Bullish OB: Down candle followed by strong up move
    if (last_3.iloc[0]['close'] < last_3.iloc[0]['open'] and  # Down candle
        last_3.iloc[1]['close'] > last_3.iloc[1]['open'] and  # Up candle
        last_3.iloc[2]['close'] > last_3.iloc[2]['open']):    # Continuation

        candle_range = last_3.iloc[1]['high'] - last_3.iloc[1]['low']
        if candle_range <= 0:
            return None
        body_ratio = (last_3.iloc[1]['close'] - last_3.iloc[1]['open']) / candle_range

        if body_ratio >= Config.OB_BODY_RATIO:
            return {
                'type': 'bullish',
                'price': last_3.iloc[0]['low'],
                'strength': body_ratio
            }

    # Bearish OB: Up candle followed by strong down move
    if (last_3.iloc[0]['close'] > last_3.iloc[0]['open'] and  # Up candle
        last_3.iloc[1]['close'] < last_3.iloc[1]['open'] and  # Down candle
        last_3.iloc[2]['close'] < last_3.iloc[2]['open']):    # Continuation

        candle_range = last_3.iloc[1]['high'] - last_3.iloc[1]['low']
        if candle_range <= 0:
            return None
        body_ratio = (last_3.iloc[1]['open'] - last_3.iloc[1]['close']) / candle_range

        if body_ratio >= Config.OB_BODY_RATIO:
            return {
                'type': 'bearish',
                'price': last_3.iloc[0]['high'],
                'strength': body_ratio
            }
    
    return None


def detect_fvg(df: pd.DataFrame) -> Optional[Dict]:
    """
    Detect Fair Value Gaps
    Returns: {'type': 'bullish'/'bearish', 'top': float, 'bottom': float, 'size': float}
    """
    if len(df) < 3:
        return None
    
    last_3 = df.tail(3)
    
    # Bullish FVG: Gap between candle 0 high and candle 2 low
    gap_bull = last_3.iloc[2]['low'] - last_3.iloc[0]['high']
    if gap_bull >= Config.FVG_MIN_SIZE:
        return {
            'type': 'bullish',
            'top': last_3.iloc[2]['low'],
            'bottom': last_3.iloc[0]['high'],
            'size': gap_bull
        }
    
    # Bearish FVG: Gap between candle 0 low and candle 2 high
    gap_bear = last_3.iloc[0]['low'] - last_3.iloc[2]['high']
    if gap_bear >= Config.FVG_MIN_SIZE:
        return {
            'type': 'bearish',
            'top': last_3.iloc[0]['low'],
            'bottom': last_3.iloc[2]['high'],
            'size': gap_bear
        }
    
    return None


def calculate_ipda_zone(df: pd.DataFrame) -> str:
    """
    Calculate IPDA (Interbank Price Delivery Algorithm) zone
    Returns: 'PREMIUM', 'DISCOUNT', or 'EQUILIBRIUM'
    """
    lookback = min(Config.IPDA_LOOKBACK, len(df))
    recent = df.tail(lookback)
    
    high = recent['high'].max()
    low = recent['low'].min()
    current = df.iloc[-1]['close']
    
    range_pct = (current - low) / (high - low) if (high - low) > 0 else 0.5
    
    if range_pct > 0.7:
        return 'PREMIUM'
    elif range_pct < 0.3:
        return 'DISCOUNT'
    else:
        return 'EQUILIBRIUM'


# ── Relative Volume (RVOL) ────────────────────────────────────
def calculate_rvol(df: pd.DataFrame, lookback: int = 20) -> float:
    """
    Relative Volume = Current candle volume / Average volume of last N candles.
    RVOL > 1.5  → high activity (good for entries)
    RVOL < 0.5  → dead market (avoid trades)
    """
    if len(df) < lookback + 1:
        return 1.0
    avg_vol = df['volume'].iloc[-(lookback + 1):-1].mean()
    if avg_vol <= 0:
        return 1.0
    current_vol = df['volume'].iloc[-1]
    return round(current_vol / avg_vol, 2)


# ── ATR Filter ────────────────────────────────────────────────
def check_atr_filter(atr: float, price: float) -> bool:
    """
    ATR as % of price must be between MIN and MAX to trade.
    Too low  → stock not moving (choppy, spread eats profit)
    Too high → stock too volatile (stop gets blown)
    Tune MIN_ATR_PCT / MAX_ATR_PCT in Config as needed.
    """
    atr_pct = (atr / price) * 100
    return Config.ATR_FILTER_MIN_PCT <= atr_pct <= Config.ATR_FILTER_MAX_PCT


# ── Gap Analysis ──────────────────────────────────────────────
def calculate_gap(df_daily: pd.DataFrame) -> Dict:
    """
    Gap % = (Today Open - Yesterday Close) / Yesterday Close * 100
    Returns dict with gap_pct, gap_type, and whether to trade.
    Gap >  2%  → gap-up  (avoid BUY; wait for fill or trade pullback)
    Gap < -2%  → gap-down (avoid SELL; wait for fill)
    """
    if len(df_daily) < 2:
        return {'gap_pct': 0.0, 'gap_type': 'FLAT', 'tradeable': True}

    yesterday_close = df_daily.iloc[-2]['close']
    today_open      = df_daily.iloc[-1]['open']

    if yesterday_close <= 0:
        return {'gap_pct': 0.0, 'gap_type': 'FLAT', 'tradeable': True}

    gap_pct = ((today_open - yesterday_close) / yesterday_close) * 100
    gap_pct = round(gap_pct, 2)

    if gap_pct >= Config.GAP_UP_THRESHOLD:
        gap_type = 'GAP_UP'
    elif gap_pct <= Config.GAP_DOWN_THRESHOLD:
        gap_type = 'GAP_DOWN'
    else:
        gap_type = 'FLAT'

    # Extreme gaps (>3%) are untradeable at open; wait for gap fill
    tradeable = abs(gap_pct) < 3.0

    return {'gap_pct': gap_pct, 'gap_type': gap_type, 'tradeable': tradeable}


# ── Sector Strength ───────────────────────────────────────────
# Maps each stock to its NSE sector index symbol for strength check
SECTOR_MAP: Dict[str, str] = {
    "HDFCBANK":   "NIFTY BANK",    "AXISBANK":    "NIFTY BANK",
    "SBIN":       "NIFTY BANK",    "ICICIBANK":   "NIFTY BANK",
    "KOTAKBANK":  "NIFTY BANK",    "RELIANCE":    "NIFTY 50",
    "INFY":       "NIFTY IT",      "TCS":         "NIFTY IT",
    "WIPRO":      "NIFTY IT",      "HCLTECH":     "NIFTY IT",
    "ADANIPORTS": "NIFTY INFRA",   "ASIANPAINT":  "NIFTY FMCG",
    "BAJFINANCE": "NIFTY FIN SVC", "BAJAJ-AUTO":  "NIFTY AUTO",
    "MARUTI":     "NIFTY AUTO",    "SUNPHARMA":   "NIFTY PHARMA",
}

def calculate_sector_strength(df_stock: pd.DataFrame, df_nifty50: pd.DataFrame) -> Dict:
    """
    Sector strength = stock return vs Nifty 50 return over last N candles.
    Positive → stock outperforming market (add to BUY confidence)
    Negative → stock lagging market      (add to SELL confidence)
    df_nifty50 should be same interval as df_stock.
    """
    if len(df_stock) < 2 or len(df_nifty50) < 2:
        return {'relative_strength': 0.0, 'outperforming': False}

    periods = min(Config.SECTOR_STRENGTH_PERIODS, len(df_stock) - 1, len(df_nifty50) - 1)
    stock_ret  = (df_stock.iloc[-1]['close']  - df_stock.iloc[-periods]['close'])  / df_stock.iloc[-periods]['close']
    market_ret = (df_nifty50.iloc[-1]['close'] - df_nifty50.iloc[-periods]['close']) / df_nifty50.iloc[-periods]['close']

    relative_strength = round((stock_ret - market_ret) * 100, 2)
    return {
        'relative_strength': relative_strength,
        'outperforming': relative_strength > 0,
        'stock_ret_pct':  round(stock_ret * 100, 2),
        'market_ret_pct': round(market_ret * 100, 2),
    }


# ── Liquidity Sweep + Volume Spike ────────────────────────────
def detect_liquidity_sweep(df: pd.DataFrame) -> Optional[Dict]:
    """
    Detects stop hunts (liquidity sweeps) followed by institutional volume.
    Bullish sweep: wick pierces recent swing low then closes above it.
    Bearish sweep: wick pierces recent swing high then closes below it.
    Volume on sweep candle >= LIQ_SWEEP_VOL_MULT * avg = FII/DII footprint.
    """
    if len(df) < Config.SWING_LOOKBACK + 2:
        return None

    last     = df.iloc[-1]
    lookback = df.iloc[-(Config.SWING_LOOKBACK + 1):-1]
    swing_low  = lookback['low'].min()
    swing_high = lookback['high'].max()
    avg_vol    = lookback['volume'].mean()
    vol_spike  = avg_vol > 0 and last['volume'] >= avg_vol * Config.LIQ_SWEEP_VOL_MULT

    candle_range = last['high'] - last['low']
    if candle_range <= 0:
        return None

    # wick sizes (body-relative)
    if last['close'] >= last['open']:  # bullish candle
        lower_wick = last['open']  - last['low']
        upper_wick = last['high']  - last['close']
    else:                              # bearish candle
        lower_wick = last['close'] - last['low']
        upper_wick = last['high']  - last['open']

    # Bullish sweep: spike below swing low, closes back above
    if (last['low'] < swing_low and last['close'] > swing_low and
            lower_wick / candle_range >= Config.LIQ_SWEEP_WICK_RATIO):
        return {'type': 'bullish', 'swept_level': round(swing_low, 2), 'vol_spike': vol_spike}

    # Bearish sweep: spike above swing high, closes back below
    if (last['high'] > swing_high and last['close'] < swing_high and
            upper_wick / candle_range >= Config.LIQ_SWEEP_WICK_RATIO):
        return {'type': 'bearish', 'swept_level': round(swing_high, 2), 'vol_spike': vol_spike}

    return None


# ── Higher Timeframe Confirmation ─────────────────────────────
def check_htf_trend(df_htf: pd.DataFrame, direction: str) -> bool:
    """
    Confirms trade direction using EMA(20) on the higher timeframe (15m/30m).
    BUY:  close > EMA AND recent close higher than 3 candles ago (rising).
    SELL: close < EMA AND recent close lower than 3 candles ago (falling).
    Returns True if aligned, or True when data is insufficient (don't block).
    """
    if len(df_htf) < Config.HTF_EMA_PERIOD + 3:
        return True

    ema    = df_htf['close'].ewm(span=Config.HTF_EMA_PERIOD, adjust=False).mean()
    price  = df_htf['close'].iloc[-1]
    ema_v  = ema.iloc[-1]
    c_now  = df_htf['close'].iloc[-1]
    c_prev = df_htf['close'].iloc[-3]

    if direction == 'BUY':
        return price > ema_v and c_now > c_prev
    return price < ema_v and c_now < c_prev


# ── Market Regime Filter ──────────────────────────────────────
def get_market_regime(df: pd.DataFrame) -> str:
    """
    ADX-based regime detection on the passed DataFrame.
    ADX >= ADX_TRENDING_THRESHOLD → trending (trade OB/FVG setups).
    ADX <  threshold             → ranging (skip SMC, wait for ORB only).
    Returns: 'TRENDING_UP', 'TRENDING_DOWN', or 'RANGING'.
    """
    period = Config.ADX_PERIOD
    if len(df) < period * 2 + 1:
        return 'TRENDING_UP'  # insufficient data → allow trading

    high  = df['high']
    low   = df['low']
    close = df['close']

    up_move   = high.diff()
    down_move = -low.diff()

    plus_dm  = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    tr = pd.concat([high - low,
                    (high - close.shift()).abs(),
                    (low  - close.shift()).abs()], axis=1).max(axis=1)

    atr_s    = pd.Series(tr).ewm(span=period, adjust=False).mean()
    plus_di  = 100 * pd.Series(plus_dm).ewm(span=period, adjust=False).mean()  / atr_s
    minus_di = 100 * pd.Series(minus_dm).ewm(span=period, adjust=False).mean() / atr_s

    di_sum = (plus_di + minus_di).replace(0, np.nan)
    dx     = (100 * (plus_di - minus_di).abs() / di_sum).fillna(0)
    adx    = dx.ewm(span=period, adjust=False).mean().iloc[-1]

    if adx < Config.ADX_TRENDING_THRESHOLD:
        return 'RANGING'
    return 'TRENDING_UP' if plus_di.iloc[-1] > minus_di.iloc[-1] else 'TRENDING_DOWN'


# ── Opening Range Breakout ────────────────────────────────────
def detect_orb(df_5m: pd.DataFrame) -> Optional[Dict]:
    """
    Opening Range = high/low of first ORB_MINUTES candles (default 9:15-9:45).
    Breakout above ORB high → BUY.  Breakdown below ORB low → SELL.
    Works in any market regime — institutional bias sets direction at open.
    """
    if 'timestamp' not in df_5m.columns or len(df_5m) < 3:
        return None

    today         = df_5m['timestamp'].iloc[-1].date()
    today_candles = df_5m[df_5m['timestamp'].dt.date == today]
    if len(today_candles) < 2:
        return None

    orb_end   = today_candles['timestamp'].iloc[0] + timedelta(minutes=Config.ORB_MINUTES)
    orb_range = today_candles[today_candles['timestamp'] <= orb_end]
    if len(orb_range) < 2:
        return None  # ORB window not complete yet

    orb_high = orb_range['high'].max()
    orb_low  = orb_range['low'].min()
    current  = df_5m['close'].iloc[-1]

    if current > orb_high:
        return {'type': 'BUY',  'orb_high': round(orb_high, 2), 'orb_low': round(orb_low, 2)}
    if current < orb_low:
        return {'type': 'SELL', 'orb_high': round(orb_high, 2), 'orb_low': round(orb_low, 2)}

    return None


# ══════════════════════════════════════════════════════════════
# 6. SIGNAL GENERATION
# ══════════════════════════════════════════════════════════════

def generate_signal(symbol: str, df_5m: pd.DataFrame, df_15m: pd.DataFrame, df_30m: pd.DataFrame = None) -> Optional[TradeSignal]:
    """
    Generate trading signal using SMC confluence + regime/HTF/ORB/sweep filters.
    Entry types:
      - OB+FVG+IPDA : classic SMC setup (requires trending market + HTF align)
      - ORB          : opening range breakout (works in any regime with volume)
    Both types are enhanced by liquidity sweep confluence.
    """
    if len(df_5m) < 30 or len(df_15m) < 30:
        return None

    ipda_df = df_30m if (df_30m is not None and len(df_30m) >= 30) else df_15m

    for _df, _col in [(df_5m, 'time'), (df_15m, 'time')]:
        if 'timestamp' not in _df.columns:
            _df['timestamp'] = pd.to_datetime(_df[_col] if _col in _df.columns else _df.index)

    # ── Base indicators ───────────────────────────────────────
    current_price = df_5m.iloc[-1]['close']
    atr = calculate_atr(df_5m, Config.ATR_PERIOD).iloc[-1]
    if pd.isna(atr) or atr <= 0:
        return None

    # ── Pre-entry filters ─────────────────────────────────────
    if not check_atr_filter(atr, current_price):
        return None
    rvol = calculate_rvol(df_5m)
    if rvol < Config.RVOL_MIN:
        return None

    # ── New signal filters ────────────────────────────────────
    regime    = get_market_regime(df_15m)
    liq_sweep = detect_liquidity_sweep(df_5m)
    orb       = detect_orb(df_5m)

    # ── SMC components ────────────────────────────────────────
    ipda = calculate_ipda_zone(ipda_df)
    ob   = detect_order_block(df_5m)
    fvg  = detect_fvg(df_5m)

    # ── Entry condition flags ─────────────────────────────────
    # SMC: needs trending market + HTF alignment
    buy_smc  = (regime != 'RANGING'
                and check_htf_trend(df_15m, 'BUY')
                and ipda == 'DISCOUNT'
                and ob  and ob['type']  == 'bullish'
                and fvg and fvg['type'] == 'bullish')

    sell_smc = (regime != 'RANGING'
                and check_htf_trend(df_15m, 'SELL')
                and ipda == 'PREMIUM'
                and ob  and ob['type']  == 'bearish'
                and fvg and fvg['type'] == 'bearish')

    # ORB: works in any regime, needs stronger volume confirmation
    buy_orb  = orb and orb['type'] == 'BUY'  and rvol >= Config.RVOL_MIN * 1.3
    sell_orb = orb and orb['type'] == 'SELL' and rvol >= Config.RVOL_MIN * 1.3

    # Liquidity sweep confluence bonus flags
    liq_bull = liq_sweep and liq_sweep['type'] == 'bullish'
    liq_bear = liq_sweep and liq_sweep['type'] == 'bearish'

    def _build_signal(side: str, entry: float, sl: float, setup_parts: list, base_conf: float) -> Optional[TradeSignal]:
        risk   = abs(entry - sl)
        if risk <= 0:
            return None
        reward = risk * Config.RR_RATIO
        tp1    = entry + reward * 0.6 if side == 'BUY' else entry - reward * 0.6
        tp2    = entry + reward       if side == 'BUY' else entry - reward

        risk_amt = Config.CAPITAL * Config.POSITION_SIZE_PCT
        qty = int(risk_amt / risk)
        if qty <= 0:
            return None

        # Confidence = base + RVOL boost + HTF bonus + liq sweep bonus + ORB bonus
        rvol_boost  = min((rvol - 1.0) * 10, 15)
        htf_bonus   = 10 if check_htf_trend(df_15m, side) else 0
        liq_bonus   = 15 if (liq_bull and side == 'BUY') or (liq_bear and side == 'SELL') else 0
        orb_bonus   = 8  if (buy_orb  and side == 'BUY') or (sell_orb and side == 'SELL') else 0
        confidence  = min(base_conf + rvol_boost + htf_bonus + liq_bonus + orb_bonus, 100)

        return TradeSignal(
            symbol=symbol, side=side,
            entry=round(entry, 2), sl=round(sl, 2),
            tp1=round(tp1, 2),    tp2=round(tp2, 2),
            qty=qty,
            risk_amt=round(risk_amt, 2),
            reward_amt=round(risk_amt * Config.RR_RATIO, 2),
            setup='+'.join(setup_parts),
            confidence=round(confidence, 1),
            timestamp=datetime.now()
        )

    # ── Generate BUY ─────────────────────────────────────────
    if buy_smc or buy_orb:
        parts = []
        if buy_smc: parts += ['OB', 'FVG', 'IPDA']
        if buy_orb: parts.append('ORB')
        if liq_bull: parts.append('LIQ_SWEEP')
        base = (ob['strength'] * 35 + fvg['size'] / atr * 15 + 10) if buy_smc else 40
        sl   = current_price - Config.ATR_SL_MULT * atr
        return _build_signal('BUY', current_price, sl, parts, base)

    # ── Generate SELL ─────────────────────────────────────────
    if sell_smc or sell_orb:
        parts = []
        if sell_smc: parts += ['OB', 'FVG', 'IPDA']
        if sell_orb: parts.append('ORB')
        if liq_bear: parts.append('LIQ_SWEEP')
        base = (ob['strength'] * 35 + fvg['size'] / atr * 15 + 10) if sell_smc else 40
        sl   = current_price + Config.ATR_SL_MULT * atr
        return _build_signal('SELL', current_price, sl, parts, base)

    return None


# ══════════════════════════════════════════════════════════════
# 7. BACKTESTING ENGINE
# ══════════════════════════════════════════════════════════════

def fetch_candles_chunked(groww, symbol: str, start_date: datetime, end_date: datetime, interval) -> pd.DataFrame:
    """
    Fetch candles in 7-day chunks to avoid API per-request limits.
    Groww API caps candles per request; chunking handles 60-90 day ranges.
    """
    _cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'extra']
    all_frames = []
    chunk_start = start_date

    while chunk_start < end_date:
        chunk_end = min(chunk_start + timedelta(days=7), end_date)
        try:
            raw = groww.get_historical_candles(
                exchange=groww.EXCHANGE_NSE,
                segment=groww.SEGMENT_CASH,
                groww_symbol=f"NSE-{symbol}",
                start_time=chunk_start.strftime('%Y-%m-%d 09:15:00'),
                end_time=chunk_end.strftime('%Y-%m-%d 15:30:00'),
                candle_interval=interval
            )
            candles = raw.get('candles', [])
            if candles:
                all_frames.append(pd.DataFrame(candles, columns=_cols))
        except Exception as e:
            log.warning(f"[FETCH] Chunk {chunk_start.date()} to {chunk_end.date()} failed: {e}")
        chunk_start = chunk_end + timedelta(days=1)

    if not all_frames:
        return pd.DataFrame(columns=_cols)

    df = pd.concat(all_frames, ignore_index=True)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    # Convert OHLCV to numeric — API may return strings or None
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df = df.dropna(subset=['open', 'high', 'low', 'close'])
    df = df.drop_duplicates(subset='timestamp').sort_values('timestamp').reset_index(drop=True)
    return df


def backtest_strategy(groww, symbol: str, days: int = 30) -> Dict:
    """
    Backtest SMC strategy on historical data
    
    Args:
        groww: Groww API instance
        symbol: Stock symbol to test
        days: Number of days to backtest
    
    Returns:
        Dict with performance metrics
    """
    log.info(f"\n[BACKTEST] Testing {symbol} - Last {days} days")
    log.info("="*70)
    
    # Fetch historical data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    try:
        log.info(f"[BACKTEST] Fetching {days}d of candles for {symbol} in 7-day chunks...")
        df_5m  = fetch_candles_chunked(groww, symbol, start_date, end_date, groww.CANDLE_INTERVAL_MIN_5)
        df_15m = fetch_candles_chunked(groww, symbol, start_date, end_date, groww.CANDLE_INTERVAL_MIN_15)
        df_30m = fetch_candles_chunked(groww, symbol, start_date, end_date, groww.CANDLE_INTERVAL_MIN_30)

        log.info(f"[BACKTEST] {symbol}: {len(df_5m)} x 5m | {len(df_15m)} x 15m | {len(df_30m)} x 30m candles")

        if df_5m.empty or df_15m.empty or df_30m.empty:
            log.warning(f"[BACKTEST] No candle data returned for {symbol}")
            return None

    except Exception as e:
        log.error(f"[BACKTEST] Data fetch failed for {symbol}: {e}")
        return None
    
    # Backtest variables
    trades = []
    equity_curve = [Config.CAPITAL]
    current_capital = Config.CAPITAL

    # Simulate trading day by day
    lookback = Config.IPDA_LOOKBACK + 10

    # Use while-loop so we can actually skip ahead after a trade
    i = lookback
    while i < len(df_5m):
        # Get data up to current point (no lookahead bias)
        hist_5m = df_5m.iloc[:i+1].copy()
        hist_15m = df_15m.iloc[:int(i/3)+1].copy()  # 5min → 15min ratio
        hist_30m = df_30m.iloc[:int(i/6)+1].copy()  # 5min → 30min ratio
        # Check if in kill zone
        current_time = hist_5m.iloc[-1]['timestamp'].time()
        if not is_kill_zone(current_time):
            i += 1
            continue

        # Generate signal
        signal = generate_signal(symbol, hist_5m, hist_15m, hist_30m)

        if signal:
            # Simulate trade execution
            entry_price = signal.entry
            sl_price = signal.sl
            tp_price = signal.tp2

            # Find exit point in future data
            exit_idx = i + 1
            max_check = min(i + 100, len(df_5m))  # Check next 100 candles (8 hours)

            result = None
            exit_price = None

            for j in range(i + 1, max_check):
                candle = df_5m.iloc[j]

                if signal.side == 'BUY':
                    # Check stop-loss hit
                    if candle['low'] <= sl_price:
                        result = 'LOSS'
                        exit_price = sl_price
                        break
                    # Check target hit
                    if candle['high'] >= tp_price:
                        result = 'WIN'
                        exit_price = tp_price
                        break

                else:  # SELL
                    # Check stop-loss hit
                    if candle['high'] >= sl_price:
                        result = 'LOSS'
                        exit_price = sl_price
                        break
                    # Check target hit
                    if candle['low'] <= tp_price:
                        result = 'WIN'
                        exit_price = tp_price
                        break

            # If no exit by end of day, close at market
            if result is None:
                result = 'TIMEOUT'
                exit_price = df_5m.iloc[min(max_check-1, len(df_5m)-1)]['close']

            # Guard: skip trade if exit_price is invalid
            if exit_price is None or pd.isna(exit_price) or pd.isna(entry_price):
                i += 1
                continue

            # Calculate P&L
            if signal.side == 'BUY':
                pnl = (exit_price - entry_price) * signal.qty
            else:
                pnl = (entry_price - exit_price) * signal.qty

            # Apply brokerage
            brokerage = entry_price * signal.qty * Config.BROKERAGE_PCT * 2  # Entry + Exit
            pnl -= brokerage

            current_capital += pnl
            equity_curve.append(current_capital)

            # Log trade
            trades.append({
                'date': hist_5m.iloc[-1]['timestamp'],
                'symbol': symbol,
                'side': signal.side,
                'entry': entry_price,
                'exit': exit_price,
                'qty': signal.qty,
                'pnl': pnl,
                'result': result,
                'setup': signal.setup,
                'confidence': signal.confidence
            })

            # Skip ahead to avoid overlapping trades (works because we use while-loop)
            i = exit_idx + 20
            continue

        i += 1
    
    # Calculate metrics
    if len(trades) == 0:
        log.warning(f"[BACKTEST] No trades generated for {symbol}")
        return None
    
    wins = [t for t in trades if t['pnl'] > 0]
    losses = [t for t in trades if t['pnl'] < 0]
    
    total_trades = len(trades)
    win_count = len(wins)
    loss_count = len(losses)
    win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0
    
    total_profit = sum([t['pnl'] for t in wins]) if wins else 0
    total_loss = abs(sum([t['pnl'] for t in losses])) if losses else 0
    profit_factor = (total_profit / total_loss) if total_loss > 0 else (total_profit if total_profit > 0 else 0)
    
    net_pnl = current_capital - Config.CAPITAL
    returns_pct = (net_pnl / Config.CAPITAL * 100)
    
    # Max drawdown
    peak = Config.CAPITAL
    max_dd = 0
    for equity in equity_curve:
        if equity > peak:
            peak = equity
        dd = ((peak - equity) / peak * 100) if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd
    
    avg_win = (total_profit / win_count) if win_count > 0 else 0
    avg_loss = (total_loss / loss_count) if loss_count > 0 else 0
    
    # Print results
    log.info(f"\n[BACKTEST RESULTS] {symbol}")
    log.info("="*70)
    log.info(f"  Period         : {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    log.info(f"  Total Trades   : {total_trades}")
    log.info(f"  Wins           : {win_count} ({win_rate:.1f}%)")
    log.info(f"  Losses         : {loss_count}")
    log.info(f"  Win Rate       : {win_rate:.1f}%")
    log.info(f"  Profit Factor  : {profit_factor:.2f}")
    log.info(f"  Net P&L        : Rs.{net_pnl:+,.2f} ({returns_pct:+.2f}%)")
    log.info(f"  Avg Win        : Rs.{avg_win:,.2f}")
    log.info(f"  Avg Loss       : Rs.{avg_loss:,.2f}")
    log.info(f"  Max Drawdown   : {max_dd:.2f}%")
    log.info("="*70)
    
    # Verdict
    passed = (
        win_rate >= Config.MIN_WIN_RATE and
        profit_factor >= Config.MIN_PROFIT_FACTOR and
        max_dd <= Config.MAX_DRAWDOWN
    )
    
    if passed:
        log.info(f"[OK] {symbol} PASSED backtest criteria")
    else:
        log.warning(f"[FAIL] {symbol} FAILED backtest criteria")
        if win_rate < Config.MIN_WIN_RATE:
            log.warning(f"  - Win rate {win_rate:.1f}% < {Config.MIN_WIN_RATE}%")
        if profit_factor < Config.MIN_PROFIT_FACTOR:
            log.warning(f"  - Profit factor {profit_factor:.2f} < {Config.MIN_PROFIT_FACTOR}")
        if max_dd > Config.MAX_DRAWDOWN:
            log.warning(f"  - Max drawdown {max_dd:.2f}% > {Config.MAX_DRAWDOWN}%")
    
    return {
        'symbol': symbol,
        'total_trades': total_trades,
        'wins': win_count,
        'losses': loss_count,
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'net_pnl': net_pnl,
        'returns_pct': returns_pct,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'max_drawdown': max_dd,
        'passed': passed,
        'trades': trades
    }


# ══════════════════════════════════════════════════════════════
# 8. ORDER EXECUTION
# ══════════════════════════════════════════════════════════════

def place_order(groww, signal: TradeSignal) -> bool:
    """
    Place order on Groww
    
    Args:
        groww: Groww API instance
        signal: TradeSignal object
    
    Returns:
        True if successful, False otherwise
    """
    if Config.DRY_RUN:
        log.info(f"[PAPER] {signal.side} {signal.qty} {signal.symbol} @ Rs.{signal.entry}")
        return True
    
    try:
        # Place market entry order
        order = groww.place_order(
            segment=groww.SEGMENT_CASH,
            exchange=groww.EXCHANGE_NSE,
            trading_symbol=f"NSE_{signal.symbol}",
            transaction_type=groww.TRANSACTION_TYPE_BUY if signal.side == 'BUY' else groww.TRANSACTION_TYPE_SELL,
            quantity=signal.qty,
            order_type=groww.ORDER_TYPE_MARKET,
            product_type=groww.PRODUCT_MIS,
            validity=groww.VALIDITY_DAY
        )
        
        if order.get('status') == 'success':
            order_id = order.get('order_id')
            log.info(f"[OK] Entry order placed: {order_id}")
            
            # Place stop-loss order
            sl_order = groww.place_order(
                segment=groww.SEGMENT_CASH,
                exchange=groww.EXCHANGE_NSE,
                trading_symbol=f"NSE_{signal.symbol}",
                transaction_type=groww.TRANSACTION_TYPE_SELL if signal.side == 'BUY' else groww.TRANSACTION_TYPE_BUY,
                quantity=signal.qty,
                order_type=groww.ORDER_TYPE_SL,
                price=signal.sl,
                trigger_price=signal.sl,
                product_type=groww.PRODUCT_MIS
            )
            log.info(f"[OK] SL order placed: {sl_order.get('order_id')}")
            
            # Place target order
            tp_order = groww.place_order(
                segment=groww.SEGMENT_CASH,
                exchange=groww.EXCHANGE_NSE,
                trading_symbol=f"NSE_{signal.symbol}",
                transaction_type=groww.TRANSACTION_TYPE_SELL if signal.side == 'BUY' else groww.TRANSACTION_TYPE_BUY,
                quantity=signal.qty,
                order_type=groww.ORDER_TYPE_LIMIT,
                price=signal.tp2,
                product_type=groww.PRODUCT_MIS
            )
            log.info(f"[OK] TP order placed: {tp_order.get('order_id')}")
            
            return True
        else:
            log.error(f"[ERROR] Order failed: {order.get('message')}")
            return False
            
    except Exception as e:
        log.error(f"[ERROR] Order placement error: {e}")
        return False


# ══════════════════════════════════════════════════════════════
# 9. MAIN TRADING LOOP
# ══════════════════════════════════════════════════════════════

def main():
    """Main trading loop"""
    
    # Print configuration
    
    log.info("="*70)
    log.info(f"  GROWW SMC TRADING BOT")
    log.info("="*70)
    log.info(f"  Capital      : Rs.{Config.CAPITAL:,}")
    log.info(f"  Risk/Trade   : {Config.POSITION_SIZE_PCT*100}%")
    log.info(f"  Max Trades   : {Config.MAX_TRADES_DAY}/day")
    log.info(f"  Stocks       : {', '.join(Config.STOCKS)}")
    log.info(f"  Mode         : {'[PAPER TRADING]' if Config.DRY_RUN else '[LIVE TRADING]'}")
    log.info("="*70)
    
    # Initialize Groww API
    groww = initialize_groww()
    
    # Run backtest if enabled
    if Config.BACKTEST_ENABLED:
        log.info(f"\n[*] Running backtest for: {', '.join(Config.STOCKS)}")
        log.info("="*70)

        for stock in Config.STOCKS:
            result = backtest_strategy(groww, stock, Config.BACKTEST_DAYS)
            if result:
                status = "[PASS]" if result['passed'] else "[FAIL]"
                log.info(f"\n{status} {stock}: {result['win_rate']:.1f}% WR | {result['profit_factor']:.2f} PF | Rs.{result['net_pnl']:+,.0f} | DD {result['max_drawdown']:.1f}%")
            else:
                log.warning(f"\n[SKIP] {stock}: Could not fetch historical data")

        log.info("="*70)
        input("\nPress ENTER to start live trading...")
    
    # Trading state
    trades_today  = 0
    daily_pnl     = 0.0
    signals_today = 0
    signal_log    = []
    scan_count    = 0
    _cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'extra']

    log.info("\n[*] Starting market scan...\n")

    try:
        while True:
            now          = datetime.now()
            current_time = now.time()

            # ── Pre-market: wait until 9:15 ───────────────────
            if current_time < dtime(9, 15):
                market_open = datetime.combine(now.date(), dtime(9, 15))
                secs = int((market_open - now).total_seconds())
                log.info(f"[PRE-MARKET] Market opens in {secs//60}m {secs%60}s. Waiting...")
                time.sleep(min(secs, 60))
                continue

            # ── Market closed ─────────────────────────────────
            if current_time > Config.TIME_STOP:
                log.info(f"[MARKET CLOSED] {current_time.strftime('%H:%M:%S')} > TIME_STOP {Config.TIME_STOP}. Session done.")
                break

            # ── Daily risk limits ─────────────────────────────
            if abs(daily_pnl) >= Config.CAPITAL * Config.DAILY_LOSS_LIMIT:
                log.info(f"[RISK STOP] Daily loss limit hit: Rs.{daily_pnl:+,.2f}. Stopping.")
                break

            if trades_today >= Config.MAX_TRADES_DAY:
                log.info(f"[LIMIT] Max {Config.MAX_TRADES_DAY} trades reached. Waiting for session end...")
                time.sleep(60)
                continue

            # ── Outside kill zone ─────────────────────────────
            if not is_kill_zone(current_time):
                kz1_str = f"KZ1 {Config.KZ1_START.strftime('%H:%M')}-{Config.KZ1_END.strftime('%H:%M')}"
                kz2_str = f"KZ2 {Config.KZ2_START.strftime('%H:%M')}-{Config.KZ2_END.strftime('%H:%M')}"
                log.info(f"[WAIT] {current_time.strftime('%H:%M:%S')} outside kill zones | {kz1_str} | {kz2_str} | sleeping {Config.SCAN_INTERVAL}s")
                time.sleep(Config.SCAN_INTERVAL)
                continue

            # ── In kill zone: scan stocks ─────────────────────
            scan_count += 1
            kz_name = "KZ1" if Config.KZ1_START <= current_time <= Config.KZ1_END else "KZ2"
            log.info(f"\n[SCAN #{scan_count}] {current_time.strftime('%H:%M:%S')} | {kz_name} | {len(Config.STOCKS)} stock(s)")
            log.info("-" * 60)

            for symbol in Config.STOCKS:
                try:
                    since = (now - timedelta(days=5)).strftime('%Y-%m-%d 09:15:00')
                    until = now.strftime('%Y-%m-%d 15:30:00')

                    # Fetch all three timeframes
                    raw_5m  = groww.get_historical_candles(
                        exchange=groww.EXCHANGE_NSE, segment=groww.SEGMENT_CASH,
                        groww_symbol=f"NSE-{symbol}", start_time=since, end_time=until,
                        candle_interval=groww.CANDLE_INTERVAL_MIN_5
                    )
                    raw_15m = groww.get_historical_candles(
                        exchange=groww.EXCHANGE_NSE, segment=groww.SEGMENT_CASH,
                        groww_symbol=f"NSE-{symbol}", start_time=since, end_time=until,
                        candle_interval=groww.CANDLE_INTERVAL_MIN_15
                    )
                    raw_30m = groww.get_historical_candles(
                        exchange=groww.EXCHANGE_NSE, segment=groww.SEGMENT_CASH,
                        groww_symbol=f"NSE-{symbol}", start_time=since, end_time=until,
                        candle_interval=groww.CANDLE_INTERVAL_MIN_30
                    )

                    df_5m  = pd.DataFrame(raw_5m.get('candles',  []), columns=_cols)
                    df_15m = pd.DataFrame(raw_15m.get('candles', []), columns=_cols)
                    df_30m = pd.DataFrame(raw_30m.get('candles', []), columns=_cols)

                    for _df in (df_5m, df_15m, df_30m):
                        if not _df.empty:
                            _df['timestamp'] = pd.to_datetime(_df['timestamp'])

                    if df_5m.empty or df_15m.empty:
                        log.warning(f"  [{symbol}] No candle data — skipping")
                        continue

                    # Per-stock scan stats
                    price  = df_5m.iloc[-1]['close']
                    rvol   = calculate_rvol(df_5m)
                    regime = get_market_regime(df_15m)
                    atr    = calculate_atr(df_5m, Config.ATR_PERIOD).iloc[-1]
                    atr_v  = round(atr, 2) if not pd.isna(atr) else 'N/A'
                    log.info(f"  [{symbol}] Price: Rs.{price:.2f} | ATR: {atr_v} | RVOL: {rvol:.2f} | Regime: {regime} | 5m:{len(df_5m)} 15m:{len(df_15m)} 30m:{len(df_30m)}")

                    # Generate signal (pass all 3 timeframes)
                    signal = generate_signal(
                        symbol, df_5m, df_15m,
                        df_30m if not df_30m.empty else None
                    )

                    if not signal:
                        log.info(f"  [{symbol}] No signal")
                        continue

                    # ── Signal found ──────────────────────────
                    signals_today += 1
                    risk_pct  = abs(signal.entry - signal.sl) / signal.entry * 100
                    log.info("\n" + "="*70)
                    log.info(f"  [SIGNAL DETECTED] #{signals_today}")
                    log.info("="*70)
                    log.info(f"  Symbol       : {signal.symbol}")
                    log.info(f"  Side         : {signal.side}")
                    log.info(f"  Setup        : {signal.setup}")
                    log.info(f"  Confidence   : {signal.confidence}%")
                    log.info(f"  Entry        : Rs.{signal.entry}")
                    log.info(f"  Stop Loss    : Rs.{signal.sl}  ({risk_pct:.2f}% risk)")
                    log.info(f"  Target 1     : Rs.{signal.tp1}")
                    log.info(f"  Target 2     : Rs.{signal.tp2}")
                    log.info(f"  Quantity     : {signal.qty} shares")
                    log.info(f"  Risk Amt     : Rs.{signal.risk_amt:,.0f}")
                    log.info(f"  Reward Amt   : Rs.{signal.reward_amt:,.0f}")
                    log.info(f"  RVOL         : {rvol:.2f}x")
                    log.info(f"  Regime       : {regime}")
                    log.info("="*70)

                    # Place order and update state
                    if place_order(groww, signal):
                        trades_today += 1

                        # Estimate paper PnL using TP2 as target
                        if Config.DRY_RUN:
                            pnl_est = signal.reward_amt * 0.6  # conservative: assume TP1 hit
                            daily_pnl += pnl_est
                            log.info(f"  [PAPER] Estimated PnL if TP1 hit: Rs.{pnl_est:+,.0f}")

                        signal_log.append({
                            'time':       signal.timestamp.strftime('%H:%M:%S'),
                            'symbol':     signal.symbol,
                            'side':       signal.side,
                            'entry':      signal.entry,
                            'sl':         signal.sl,
                            'tp1':        signal.tp1,
                            'tp2':        signal.tp2,
                            'qty':        signal.qty,
                            'setup':      signal.setup,
                            'confidence': signal.confidence,
                            'rvol':       rvol,
                            'regime':     regime,
                        })

                    log.info(f"\n  Trades today : {trades_today}/{Config.MAX_TRADES_DAY}")
                    log.info(f"  Daily PnL    : Rs.{daily_pnl:+,.2f}\n")

                except Exception as e:
                    log.error(f"  [{symbol}] Scan error: {e}")
                    import traceback
                    traceback.print_exc()

            # Wait before next scan
            log.info(f"[SCAN #{scan_count}] Done. Next scan in {Config.SCAN_INTERVAL}s...")
            time.sleep(Config.SCAN_INTERVAL)

    except KeyboardInterrupt:
        log.info("\n[STOPPED] Trading stopped by user (Ctrl+C)")

    except Exception as e:
        log.error(f"\n[ERROR] Unexpected trading error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        log.info("\n" + "="*70)
        log.info("  [TRADING SESSION SUMMARY]")
        log.info("="*70)
        log.info(f"  Date          : {now.strftime('%Y-%m-%d')}")
        log.info(f"  Total Scans   : {scan_count}")
        log.info(f"  Total Signals : {signals_today}")
        log.info(f"  Trades Taken  : {trades_today}/{Config.MAX_TRADES_DAY}")
        log.info(f"  Daily PnL     : Rs.{daily_pnl:+,.2f}")
        log.info(f"  Mode          : {'[PAPER]' if Config.DRY_RUN else '[LIVE]'}")
        log.info("="*70)

        if signal_log:
            log.info("\n[Signal Log]")
            log.info(f"  {'Time':<10} {'Symbol':<12} {'Side':<6} {'Setup':<25} {'Conf':>5} {'RVOL':>6} {'Regime'}")
            log.info("  " + "-"*80)
            for s in signal_log:
                log.info(f"  {s['time']:<10} {s['symbol']:<12} {s['side']:<6} {s['setup']:<25} {s['confidence']:>4}% {s['rvol']:>5.2f}x {s['regime']}")

        log.info("\n[OK] Session ended")


if __name__ == "__main__":
    main()