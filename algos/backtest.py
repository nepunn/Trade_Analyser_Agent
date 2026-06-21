#!/usr/bin/env python3 -u
# -*- coding: utf-8 -*-
"""
Options Backtesting Engine  –  Two strategies tested independently
  1. FC   : First-Candle trade  (9:15 candle → enter at 9:20, fixed-point exits)
  2. TREND: Kill-zone EMA/ADX trend trade  (KZ1 9:15-10:30  KZ2 13:00-14:30)

Run standalone:
    python backtest.py            # uses Config.BACKTEST_DAYS, both strategies
    python backtest.py 30         # override days
    python backtest.py 30 FC      # only first-candle strategy
    python backtest.py 30 TREND   # only trend strategy

Premium simulation (no historical options data from Groww):
    entry_premium   = ATR_at_entry * PREMIUM_FACTOR
    current_premium = entry_premium + 0.5 * underlying_move - theta_decay
"""

import os
import sys
import csv
import logging
from datetime import datetime, timedelta, time as dtime
from typing import Optional, List, Dict
from dataclasses import dataclass, field

import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ── shared logic from trade.py ─────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from trade import (
    Config,
    detect_trend,
    calculate_atr,
    calculate_rvol,
    in_kill_zone,
    log,
)

# Strip the root-logger stdout handler so log.* calls ONLY go to the log file.
# All terminal output in this module uses print() for clean, aligned tables.
# basicConfig attaches handlers to the ROOT logger, not the named child logger.
_root_logger = logging.getLogger()
for _h in _root_logger.handlers[:]:
    if isinstance(_h, logging.StreamHandler) and \
            getattr(_h, 'stream', None) is sys.stdout:
        _root_logger.removeHandler(_h)


# ══════════════════════════════════════════════════════════════════════════
# HELPERS – clean terminal output (no timestamp prefix)
# ══════════════════════════════════════════════════════════════════════════

def _p(msg: str = '') -> None:
    """Print a line to terminal with immediate flush."""
    print(msg, flush=True)


def _sep(char: str = '─', width: int = 92) -> None:
    _p('  ' + char * width)


def _header(title: str, width: int = 92) -> None:
    _p()
    _p('  ' + '═' * width)
    _p(f'  {title}')
    _p('  ' + '═' * width)


def _sparkline(equity_curve: List[float], width: int = 30) -> str:
    """Return a unicode sparkline of the equity curve."""
    if len(equity_curve) < 2:
        return '─' * width
    mn, mx = min(equity_curve), max(equity_curve)
    if mx == mn:
        return '─' * width
    chars = '▁▂▃▄▅▆▇█'
    buckets = len(chars) - 1
    idx_list = [min(int((v - mn) / (mx - mn) * buckets), buckets)
                for v in equity_curve]
    # resample to desired width
    ratio   = len(idx_list) / width
    sampled = [chars[idx_list[min(int(i * ratio), len(idx_list) - 1)]]
               for i in range(width)]
    return ''.join(sampled)


def _pnl_fmt(pnl: float) -> str:
    sign = '+' if pnl >= 0 else ''
    return f'{sign}Rs.{pnl:,.0f}'


def _equity_fmt(equity: float) -> str:
    return f'Rs.{equity:,.0f}'


# ══════════════════════════════════════════════════════════════════════════
# BACKTEST CONFIG
# ══════════════════════════════════════════════════════════════════════════

class BtConfig:
    DAYS          = getattr(Config, 'BACKTEST_DAYS', 30)

    # Premium model: entry_premium = ATR * factor (ATM weekly approximation)
    PREMIUM_FACTOR = {
        'NIFTY':    1.4,
        'BANKNIFTY': 1.6,
        'FINNIFTY':  1.4,
        'DEFAULT':   1.5,
    }
    DELTA                = 0.50     # ATM delta
    THETA_PCT_PER_CANDLE = 0.004    # ~4.8% premium decay per hour

    BROKERAGE_PER_TRADE  = 40       # ₹40 total (entry + exit combined)

    MIN_WIN_RATE = getattr(Config, 'BACKTEST_MIN_WIN_RATE', 45.0)
    MIN_PF       = getattr(Config, 'BACKTEST_MIN_PF',       1.10)
    MAX_DD       = getattr(Config, 'BACKTEST_MAX_DD',       25.0)

    SAVE_CSV = True
    CSV_DIR  = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backtest_results')


# ══════════════════════════════════════════════════════════════════════════
# DATA STRUCTURES
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class BtTrade:
    strategy:    str     # 'FC' or 'TREND'
    date:        str
    symbol:      str
    option_type: str     # CE / PE / --
    direction:   str     # BULL / BEAR / UPTREND / DOWNTREND / SKIP
    body_pts:    float
    body_ratio:  float
    entry_u:     float
    exit_u:      float
    entry_prem:  float
    exit_prem:   float
    qty:         int
    pnl:         float
    result:      str     # WIN / LOSS / TIMEOUT / SKIP
    candles_held: int
    setup:       str


@dataclass
class BtStats:
    strategy:      str
    symbol:        str
    days_tested:   int
    trading_days:  int
    total_trades:  int
    wins:          int
    losses:        int
    timeouts:      int
    win_rate:      float
    profit_factor: float
    net_pnl:       float
    returns_pct:   float
    avg_win:       float
    avg_loss:      float
    max_drawdown:  float
    passed:        bool
    equity_curve:  List[float] = field(default_factory=list)
    trades:        List[BtTrade] = field(default_factory=list)


# ══════════════════════════════════════════════════════════════════════════
# DATA FETCHING  (with progress indicator)
# ══════════════════════════════════════════════════════════════════════════

_COLS = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'extra']


def _fetch_chunk(groww, symbol: str, start: datetime,
                 end: datetime, interval) -> pd.DataFrame:
    try:
        raw = groww.get_historical_candles(
            exchange=groww.EXCHANGE_NSE,
            segment=groww.SEGMENT_CASH,
            groww_symbol=f'NSE-{symbol}',
            start_time=start.strftime('%Y-%m-%d 09:15:00'),
            end_time=end.strftime('%Y-%m-%d 15:30:00'),
            candle_interval=interval,
        )
        candles = raw.get('candles', [])
        if not candles:
            return pd.DataFrame(columns=_COLS)
        return pd.DataFrame(candles, columns=_COLS)
    except Exception as e:
        log.warning(f'Fetch error {symbol} {start.date()}→{end.date()}: {e}')
        return pd.DataFrame(columns=_COLS)


def fetch_historical(groww, symbol: str, days: int,
                     interval, label: str = '') -> pd.DataFrame:
    """Fetch chunked historical data with a live progress line."""
    end   = datetime.now()
    start = end - timedelta(days=days)

    # Build chunk list
    chunks, cur = [], start
    while cur < end:
        nxt = min(cur + timedelta(days=7), end)
        chunks.append((cur, nxt))
        cur = nxt + timedelta(days=1)

    frames: List[pd.DataFrame] = []
    total = len(chunks)
    tag   = label or symbol

    for i, (c, nxt) in enumerate(chunks, 1):
        print(
            f'\r  Fetching {tag} [{i}/{total}]  '
            f'{c.strftime("%b %d")} → {nxt.strftime("%b %d")} ...',
            end='', flush=True,
        )
        frames.append(_fetch_chunk(groww, symbol, c, nxt, interval))

    # Clear progress line
    print('\r' + ' ' * 70 + '\r', end='', flush=True)

    if not any(not f.empty for f in frames):
        _p(f'  [!] No data returned for {symbol}. Check symbol / API token.')
        return pd.DataFrame(columns=_COLS)

    df = pd.concat(frames, ignore_index=True)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df = (df.dropna(subset=['open', 'high', 'low', 'close'])
            .drop_duplicates('timestamp')
            .sort_values('timestamp')
            .reset_index(drop=True))
    return df


# ══════════════════════════════════════════════════════════════════════════
# PREMIUM SIMULATION
# ══════════════════════════════════════════════════════════════════════════

def _entry_premium(symbol: str, atr: float) -> float:
    f = BtConfig.PREMIUM_FACTOR.get(symbol, BtConfig.PREMIUM_FACTOR['DEFAULT'])
    return max(round(atr * f, 2), 2.0)


def _current_premium(entry_prem: float, entry_u: float, now_u: float,
                     option_type: str, candles: int) -> float:
    move = now_u - entry_u
    if option_type == 'PE':
        move = -move
    p = (entry_prem
         + BtConfig.DELTA * move
         - entry_prem * BtConfig.THETA_PCT_PER_CANDLE * candles)
    return max(round(p, 2), 0.05)


# ══════════════════════════════════════════════════════════════════════════
# STRATEGY 1 : FIRST-CANDLE  (one trade per day)
# ══════════════════════════════════════════════════════════════════════════

# Column widths for FC trade table
_FC_HDR = (
    f'  {"#":>3}  {"DATE":<12} {"OT":<4} {"DIR":<5}'
    f'  {"BODY":>5}  {"RATIO":>5}'
    f'  {"ENTRY":>7}  {"EXIT":>7}'
    f'  {"P&L":>10}  {"RESULT":<8}  {"HELD":>4}  {"EQUITY":>12}'
)


def _fc_row(num: int, t: BtTrade, equity: float) -> str:
    tick  = '✓' if t.pnl > 0 else ('✗' if t.pnl < 0 else ' ')
    pnl_s = f'{_pnl_fmt(t.pnl)}{tick}'
    return (
        f'  {num:>3}  {t.date:<12} {t.option_type:<4} {t.direction:<5}'
        f'  {t.body_pts:>4.0f}p  {t.body_ratio*100:>4.0f}%'
        f'  {t.entry_prem:>7.2f}  {t.exit_prem:>7.2f}'
        f'  {pnl_s:>11}  {t.result:<8}  {t.candles_held:>3}c  {_equity_fmt(equity):>12}'
    )


def run_fc_backtest(groww, instrument: Dict, days: int = None) -> Optional[BtStats]:
    """
    For each historical trading day:
      - Check the 9:15 (first 5m) candle
      - If body >= FC_MIN_BODY_PTS AND ratio >= FC_MIN_BODY_RATIO → trade
      - Bearish → buy ATM PUT   Bullish → buy ATM CALL
      - Exit on: TP +FC_TP_PTS  |  SL -FC_SL_PTS  |  max FC_MAX_HOLD candles
    """
    symbol   = instrument['symbol']
    lot_size = instrument['lot_size']
    days     = days or BtConfig.DAYS
    lots     = Config.FC_LOTS
    qty      = lots * lot_size

    _header(
        f'BACKTEST – OPENING STRATEGY  |  {symbol}  |  Last {days} days'
        f'  |  {lots} lot(s) × {lot_size} = {qty} qty'
    )
    _p(f'  Criteria : Body >= {Config.FC_MIN_BODY_PTS} pts  AND  '
       f'Ratio >= {Config.FC_MIN_BODY_RATIO * 100:.0f}%')
    _p(f'  Exits    : TP +{Config.FC_TP_PTS} pts  |  SL -{Config.FC_SL_PTS} pts  '
       f'|  Max {Config.FC_MAX_HOLD} candles '
       f'({Config.FC_MAX_HOLD * 5} min)')
    _p()

    df_5m = fetch_historical(groww, symbol, days, groww.CANDLE_INTERVAL_MIN_5, f'{symbol}-5m')

    if df_5m.empty or len(df_5m) < 10:
        _p(f'  [!] Insufficient data for {symbol}.')
        return None

    df_5m['date'] = df_5m['timestamp'].dt.date
    trading_days  = sorted(df_5m['date'].unique())
    first_day     = str(trading_days[0])
    last_day      = str(trading_days[-1])

    _p(f'  Data     : {len(df_5m):,} candles  |  {len(trading_days)} trading days'
       f'  ({first_day} → {last_day})')
    _p()

    # ── Trade table header ────────────────────────────────────────────────
    _p(_FC_HDR)
    _sep()

    trades:       List[BtTrade] = []
    equity        = float(Config.CAPITAL)
    equity_curve  = [equity]
    skip_reasons: Dict[str, int] = {}
    trade_num     = 0

    for day in trading_days:
        day_df = df_5m[df_5m['date'] == day].reset_index(drop=True)
        if day_df.empty:
            continue

        first = day_df.iloc[0]
        if first['timestamp'].time() > dtime(9, 20):
            # Market opened late / holiday – treat as data gap, don't count
            continue

        body  = abs(float(first['close']) - float(first['open']))
        rang  = float(first['high']) - float(first['low'])
        ratio = body / rang if rang > 0 else 0.0

        # ── Criteria check ────────────────────────────────────────────────
        skip = None
        if body < Config.FC_MIN_BODY_PTS and ratio < Config.FC_MIN_BODY_RATIO:
            skip = 'body+ratio'
        elif body < Config.FC_MIN_BODY_PTS:
            skip = 'body'
        elif ratio < Config.FC_MIN_BODY_RATIO:
            skip = 'ratio'

        if skip:
            reason_key = f'body={body:.0f}pts < {Config.FC_MIN_BODY_PTS}pts' \
                if 'body' in skip else \
                f'ratio={ratio*100:.0f}% < {Config.FC_MIN_BODY_RATIO*100:.0f}%'
            skip_reasons[skip] = skip_reasons.get(skip, 0) + 1
            trades.append(BtTrade(
                strategy='FC', date=str(day), symbol=symbol,
                option_type='--', direction='SKIP',
                body_pts=round(body, 1), body_ratio=round(ratio, 2),
                entry_u=float(first['close']), exit_u=float(first['close']),
                entry_prem=0, exit_prem=0,
                qty=qty, pnl=0, result='SKIP', candles_held=0,
                setup=f'body={body:.0f} ratio={ratio:.2f}',
            ))
            continue

        is_bear     = float(first['close']) < float(first['open'])
        option_type = 'PE' if is_bear else 'CE'
        direction   = 'BEAR' if is_bear else 'BULL'

        df_so_far = df_5m[df_5m['timestamp'] <= first['timestamp']]
        atr_v     = calculate_atr(df_so_far, Config.ATR_PERIOD).iloc[-1]
        if pd.isna(atr_v) or atr_v <= 0:
            atr_v = body * 1.2   # fallback

        entry_prem  = _entry_premium(symbol, float(atr_v))
        entry_u     = float(first['close'])
        tp_target   = entry_prem + Config.FC_TP_PTS
        sl_target   = entry_prem - Config.FC_SL_PTS

        # ── Simulate exit on subsequent candles ───────────────────────────
        result       = 'TIMEOUT'
        exit_prem    = entry_prem
        exit_u       = entry_u
        candles_held = 0

        for _, fut in day_df.iloc[1:].iterrows():
            candles_held += 1

            if candles_held > Config.FC_MAX_HOLD:
                exit_u    = float(fut['close'])
                exit_prem = _current_premium(entry_prem, entry_u, exit_u,
                                             option_type, candles_held)
                result = 'TIMEOUT'
                break

            if fut['timestamp'].time() >= Config.TIME_STOP:
                exit_u    = float(fut['close'])
                exit_prem = _current_premium(entry_prem, entry_u, exit_u,
                                             option_type, candles_held)
                result = 'TIMEOUT'
                break

            worst   = float(fut['low'])  if option_type == 'CE' else float(fut['high'])
            prem_sl = _current_premium(entry_prem, entry_u, worst, option_type, candles_held)
            if prem_sl <= sl_target:
                exit_u    = worst
                exit_prem = round(sl_target, 2)
                result    = 'LOSS'
                break

            best    = float(fut['high']) if option_type == 'CE' else float(fut['low'])
            prem_tp = _current_premium(entry_prem, entry_u, best, option_type, candles_held)
            if prem_tp >= tp_target:
                exit_u    = best
                exit_prem = round(tp_target, 2)
                result    = 'WIN'
                break

        gross  = (exit_prem - entry_prem) * qty
        net    = gross - BtConfig.BROKERAGE_PER_TRADE * lots
        equity += net
        equity_curve.append(equity)

        trade_num += 1
        tr = BtTrade(
            strategy='FC', date=str(day), symbol=symbol,
            option_type=option_type, direction=direction,
            body_pts=round(body, 1), body_ratio=round(ratio, 2),
            entry_u=round(entry_u, 2), exit_u=round(exit_u, 2),
            entry_prem=entry_prem, exit_prem=round(exit_prem, 2),
            qty=qty, pnl=round(net, 2), result=result,
            candles_held=candles_held,
            setup=f'body={body:.0f}pts ratio={ratio*100:.0f}%',
        )
        trades.append(tr)
        _p(_fc_row(trade_num, tr, equity))

    # ── Footer ────────────────────────────────────────────────────────────
    _sep()
    n_skipped = sum(skip_reasons.values())
    skip_detail = '  |  '.join(
        f'{v} days ({k} criteria)' for k, v in skip_reasons.items()
    ) if skip_reasons else 'none'
    _p(f'  Active: {trade_num} trades  |  Skipped: {n_skipped} days'
       + (f'  ({skip_detail})' if n_skipped else ''))

    return _make_stats('FC', symbol, days, len(trading_days),
                       trades, equity, equity_curve)


# ══════════════════════════════════════════════════════════════════════════
# STRATEGY 2 : KILL-ZONE TREND  (multiple trades per day)
# ══════════════════════════════════════════════════════════════════════════

_TR_HDR = (
    f'  {"#":>3}  {"DATE/TIME":<18} {"OT":<4} {"DIRECTION":<12}'
    f'  {"ENTRY":>7}  {"EXIT":>7}'
    f'  {"P&L":>10}  {"RESULT":<8}  {"HELD":>4}  {"EQUITY":>12}  SETUP'
)


def _tr_row(num: int, t: BtTrade, equity: float) -> str:
    tick  = '✓' if t.pnl > 0 else ('✗' if t.pnl < 0 else ' ')
    pnl_s = f'{_pnl_fmt(t.pnl)}{tick}'
    return (
        f'  {num:>3}  {t.date:<18} {t.option_type:<4} {t.direction:<12}'
        f'  {t.entry_prem:>7.2f}  {t.exit_prem:>7.2f}'
        f'  {pnl_s:>11}  {t.result:<8}  {t.candles_held:>3}c  {_equity_fmt(equity):>12}'
        f'  {t.setup[:35]}'
    )


def run_trend_backtest(groww, instrument: Dict, days: int = None) -> Optional[BtStats]:
    """
    Iterates 5m candles inside kill zones.
    detect_trend() UPTREND/DOWNTREND with >= 60% confidence → CE/PE buy.
    """
    symbol   = instrument['symbol']
    lot_size = instrument['lot_size']
    days     = days or BtConfig.DAYS
    lots     = Config.MAX_LOTS
    qty      = lots * lot_size

    _header(
        f'BACKTEST – TREND STRATEGY  |  {symbol}  |  Last {days} days'
        f'  |  {lots} lot(s) × {lot_size} = {qty} qty'
    )
    _p(f'  Kill zones : KZ1 {Config.KZ1_START.strftime("%H:%M")}–'
       f'{Config.KZ1_END.strftime("%H:%M")}  |  '
       f'KZ2 {Config.KZ2_START.strftime("%H:%M")}–'
       f'{Config.KZ2_END.strftime("%H:%M")}')
    _p(f'  Exits      : TP +{Config.OPTION_TP_PCT*100:.0f}%  |  SL -{Config.OPTION_SL_PCT*100:.0f}%  '
       f'|  Max {Config.MAX_HOLD_CANDLES} candles')
    _p()

    df_5m  = fetch_historical(groww, symbol, days, groww.CANDLE_INTERVAL_MIN_5,  f'{symbol}-5m')
    df_15m = fetch_historical(groww, symbol, days, groww.CANDLE_INTERVAL_MIN_15, f'{symbol}-15m')

    if df_5m.empty or df_15m.empty or len(df_5m) < 50:
        _p(f'  [!] Insufficient data for {symbol} TREND backtest.')
        return None

    _p(f'  Data : {len(df_5m):,} x 5m  |  {len(df_15m):,} x 15m  '
       f'|  {df_5m["timestamp"].dt.date.nunique()} trading days')
    _p()

    _p(_TR_HDR)
    _sep(width=108)

    trades:       List[BtTrade] = []
    equity        = float(Config.CAPITAL)
    equity_curve  = [equity]
    lookback      = 40
    i             = lookback
    trade_num     = 0
    neutral_count = 0

    while i < len(df_5m) - Config.MAX_HOLD_CANDLES:
        row = df_5m.iloc[i]
        t   = row['timestamp'].time()

        if not in_kill_zone(t):
            i += 1
            continue

        hist_5m  = df_5m.iloc[:i + 1].copy()
        ts_cur   = row['timestamp']
        hist_15m = df_15m[df_15m['timestamp'] <= ts_cur]
        if len(hist_15m) < 5:
            hist_15m = df_15m.head(20)

        if len(hist_5m) < 30 or len(hist_15m) < 20:
            i += 1
            continue

        atr_v = calculate_atr(hist_5m, Config.ATR_PERIOD).iloc[-1]
        if pd.isna(atr_v) or atr_v <= 0:
            i += 1
            continue

        price   = float(hist_5m.iloc[-1]['close'])
        atr_pct = atr_v / price * 100
        if not (Config.ATR_MIN_PCT <= atr_pct <= Config.ATR_MAX_PCT):
            i += 1
            continue

        if calculate_rvol(hist_5m) < Config.RVOL_MIN:
            i += 1
            continue

        td = detect_trend(hist_5m, hist_15m)
        if td['trend'] == 'NEUTRAL':
            neutral_count += 1
            i += 1
            continue

        option_type = 'CE' if td['trend'] == 'UPTREND' else 'PE'
        entry_prem  = _entry_premium(symbol, float(atr_v))
        sl_prem     = round(entry_prem * (1 - Config.OPTION_SL_PCT), 2)
        tp_prem     = round(entry_prem * (1 + Config.OPTION_TP_PCT), 2)
        entry_u     = price

        result       = 'TIMEOUT'
        exit_prem    = entry_prem
        exit_u       = entry_u
        candles_held = 0
        max_j        = min(i + Config.MAX_HOLD_CANDLES + 1, len(df_5m))

        for j in range(i + 1, max_j):
            fut = df_5m.iloc[j]
            candles_held += 1

            if fut['timestamp'].time() >= Config.TIME_STOP:
                exit_u    = float(fut['close'])
                exit_prem = _current_premium(entry_prem, entry_u, exit_u,
                                             option_type, candles_held)
                result = 'TIMEOUT'
                break

            worst   = float(fut['low'])  if option_type == 'CE' else float(fut['high'])
            prem_sl = _current_premium(entry_prem, entry_u, worst, option_type, candles_held)
            if prem_sl <= sl_prem:
                exit_u    = worst
                exit_prem = sl_prem
                result    = 'LOSS'
                break

            best    = float(fut['high']) if option_type == 'CE' else float(fut['low'])
            prem_tp = _current_premium(entry_prem, entry_u, best, option_type, candles_held)
            if prem_tp >= tp_prem:
                exit_u    = best
                exit_prem = tp_prem
                result    = 'WIN'
                break

        if result == 'TIMEOUT':
            exit_prem = _current_premium(entry_prem, entry_u, exit_u,
                                         option_type, candles_held)
            result = 'WIN' if exit_prem > entry_prem else 'LOSS'

        gross  = (exit_prem - entry_prem) * qty
        net    = gross - BtConfig.BROKERAGE_PER_TRADE * lots
        equity += net
        equity_curve.append(equity)
        trade_num += 1

        tr = BtTrade(
            strategy='TREND',
            date=row['timestamp'].strftime('%Y-%m-%d %H:%M'),
            symbol=symbol, option_type=option_type, direction=td['trend'],
            body_pts=0, body_ratio=0,
            entry_u=round(entry_u, 2), exit_u=round(exit_u, 2),
            entry_prem=entry_prem, exit_prem=round(exit_prem, 2),
            qty=qty, pnl=round(net, 2), result=result,
            candles_held=candles_held,
            setup='+'.join(td['setup']),
        )
        trades.append(tr)
        _p(_tr_row(trade_num, tr, equity))

        i += candles_held + 5

    _sep(width=108)
    _p(f'  Total: {trade_num} trend trades  |  {neutral_count} candles skipped (NEUTRAL signal)')

    return _make_stats('TREND', symbol, days,
                       df_5m['timestamp'].dt.date.nunique(),
                       trades, equity, equity_curve)


# ══════════════════════════════════════════════════════════════════════════
# STATS BUILDER  (shared)
# ══════════════════════════════════════════════════════════════════════════

def _make_stats(strategy: str, symbol: str, days: int, trading_days: int,
                trades: List[BtTrade], equity: float,
                equity_curve: List[float]) -> Optional[BtStats]:

    real_trades = [t for t in trades if t.result != 'SKIP']
    if not real_trades:
        _p(f'\n  [!] [{strategy}] No active trades generated for {symbol}.')
        _p(f'      Check FC_MIN_BODY_PTS ({Config.FC_MIN_BODY_PTS}pts) and'
           f' FC_MIN_BODY_RATIO ({Config.FC_MIN_BODY_RATIO*100:.0f}%)'
           f' — criteria may be too strict for current market.')
        return None

    wins   = [t for t in real_trades if t.pnl > 0]
    losses = [t for t in real_trades if t.pnl <= 0]
    touts  = [t for t in real_trades if t.result == 'TIMEOUT']

    n          = len(real_trades)
    win_rate   = len(wins) / n * 100
    gross_win  = sum(t.pnl for t in wins)
    gross_loss = abs(sum(t.pnl for t in losses))
    pf         = (gross_win / gross_loss) if gross_loss > 0 \
                 else (gross_win if gross_win > 0 else 0.0)
    net_pnl    = sum(t.pnl for t in real_trades)
    avg_win    = gross_win  / len(wins)   if wins   else 0.0
    avg_loss   = gross_loss / len(losses) if losses else 0.0

    peak, max_dd = Config.CAPITAL, 0.0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak * 100 if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd

    passed = (win_rate >= BtConfig.MIN_WIN_RATE
              and pf       >= BtConfig.MIN_PF
              and max_dd   <= BtConfig.MAX_DD)

    stats = BtStats(
        strategy=strategy, symbol=symbol, days_tested=days,
        trading_days=trading_days, total_trades=n,
        wins=len(wins), losses=len(losses), timeouts=len(touts),
        win_rate=round(win_rate, 1), profit_factor=round(pf, 2),
        net_pnl=round(net_pnl, 2),
        returns_pct=round(net_pnl / Config.CAPITAL * 100, 2),
        avg_win=round(avg_win, 2), avg_loss=round(avg_loss, 2),
        max_drawdown=round(max_dd, 2), passed=passed,
        equity_curve=equity_curve, trades=trades,
    )

    _print_stats(stats)
    if BtConfig.SAVE_CSV:
        _save_csv(stats)

    return stats


# ══════════════════════════════════════════════════════════════════════════
# REPORTING
# ══════════════════════════════════════════════════════════════════════════

def _tick(val: float, threshold: float, higher_is_better: bool = True) -> str:
    ok = (val >= threshold) if higher_is_better else (val <= threshold)
    return '✓' if ok else '✗'


def _print_stats(s: BtStats) -> None:
    W     = 72
    inner = W - 2
    verdict = ' PASS ✓ ' if s.passed else ' FAIL ✗ '

    spark = _sparkline(s.equity_curve, width=32) if len(s.equity_curve) > 1 else ''
    final = _equity_fmt(s.equity_curve[-1]) if s.equity_curve else '–'
    pnl_s = _pnl_fmt(s.net_pnl)

    _p()
    _p(f'  Equity curve  {spark}  {final}  ({s.returns_pct:+.2f}%)')
    _p()

    border = '─' * inner
    title  = f'{s.strategy} / {s.symbol} / {s.days_tested}d'
    # header row: left-align title, right-align verdict, pad to inner width
    gap    = inner - 2 - len(title) - len(verdict)
    hdr    = f'  │  {title}{" " * max(gap, 2)}{verdict}│'
    _p(f'  ┌{border}┐')
    _p(hdr)
    _p(f'  ├{border}┤')

    def row(label: str, val: str) -> None:
        line = f'  {label:<22} {val}'
        _p(f'  │  {line:<{inner - 2}}│')

    row('Period',     f'{s.days_tested}d  ({s.trading_days} trading days)')
    row('Trades',     f'{s.total_trades}  '
                      f'(W:{s.wins}  L:{s.losses}  TO:{s.timeouts})')
    row('Win Rate',   f'{s.win_rate:.1f}%   '
                      f'threshold {BtConfig.MIN_WIN_RATE}%  '
                      f'{_tick(s.win_rate, BtConfig.MIN_WIN_RATE)}')
    row('Prof. Factor', f'{s.profit_factor:.2f}   '
                        f'threshold {BtConfig.MIN_PF}  '
                        f'{_tick(s.profit_factor, BtConfig.MIN_PF)}')
    row('Net P&L',    f'{pnl_s}  ({s.returns_pct:+.2f}% on Rs.{Config.CAPITAL:,})')
    row('Avg Win',    f'Rs.{s.avg_win:,.0f}')
    row('Avg Loss',   f'Rs.{s.avg_loss:,.0f}')
    row('Max Drawdown', f'{s.max_drawdown:.1f}%   '
                        f'threshold {BtConfig.MAX_DD}%  '
                        f'{_tick(s.max_drawdown, BtConfig.MAX_DD, higher_is_better=False)}')

    if not s.passed:
        reasons: List[str] = []
        if s.win_rate     < BtConfig.MIN_WIN_RATE:
            reasons.append(f'WR {s.win_rate:.1f}% < {BtConfig.MIN_WIN_RATE}%')
        if s.profit_factor < BtConfig.MIN_PF:
            reasons.append(f'PF {s.profit_factor:.2f} < {BtConfig.MIN_PF}')
        if s.max_drawdown  > BtConfig.MAX_DD:
            reasons.append(f'DD {s.max_drawdown:.1f}% > {BtConfig.MAX_DD}%')
        _p(f'  ├{border}┤')
        fail_line = f'  Fail reasons: {" | ".join(reasons)}'
        _p(f'  │  {fail_line:<{inner - 2}}│')

    _p(f'  └{border}┘')


def _save_csv(s: BtStats) -> None:
    os.makedirs(BtConfig.CSV_DIR, exist_ok=True)
    fname = os.path.join(
        BtConfig.CSV_DIR,
        f'bt_{s.strategy}_{s.symbol}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
    )
    with open(fname, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['strategy', 'date', 'symbol', 'option_type', 'direction',
                    'body_pts', 'body_ratio', 'entry_u', 'exit_u',
                    'entry_prem', 'exit_prem', 'qty', 'pnl', 'result',
                    'candles_held', 'setup'])
        for t in s.trades:
            w.writerow([t.strategy, t.date, t.symbol, t.option_type, t.direction,
                        t.body_pts, t.body_ratio, t.entry_u, t.exit_u,
                        t.entry_prem, t.exit_prem, t.qty, t.pnl, t.result,
                        t.candles_held, t.setup])
    _p(f'  CSV → {fname}')


# ══════════════════════════════════════════════════════════════════════════
# PUBLIC API  (called from trade.py)
# ══════════════════════════════════════════════════════════════════════════

def run_all_backtests(groww, days: int = None,
                      strategies: str = 'BOTH') -> Dict[str, Optional[BtStats]]:
    """
    Run backtests for all configured instruments.
    strategies: 'FC', 'TREND', or 'BOTH'
    Returns dict keyed by '{STRATEGY}_{SYMBOL}'.
    """
    results: Dict[str, Optional[BtStats]] = {}
    for inst in Config.INSTRUMENTS:
        sym = inst['symbol']
        if strategies in ('FC', 'BOTH'):
            results[f'FC_{sym}']    = run_fc_backtest(groww, inst, days)
        if strategies in ('TREND', 'BOTH'):
            results[f'TREND_{sym}'] = run_trend_backtest(groww, inst, days)
    return results


def all_passed(results: Dict[str, Optional[BtStats]]) -> bool:
    return all(s is None or s.passed for s in results.values())


# ══════════════════════════════════════════════════════════════════════════
# STANDALONE ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    from trade import init_groww

    days_arg     = int(sys.argv[1])    if len(sys.argv) > 1 else BtConfig.DAYS
    strategy_arg = sys.argv[2].upper() if len(sys.argv) > 2 else 'BOTH'

    _p()
    _p('  ' + '█' * 72)
    _p(f'  OPTIONS BACKTEST  –  {strategy_arg} strategy  –  last {days_arg} days')
    _p(f'  Instruments : {[i["symbol"] for i in Config.INSTRUMENTS]}')
    _p(f'  FC criteria : body >= {Config.FC_MIN_BODY_PTS}pts  '
       f'ratio >= {Config.FC_MIN_BODY_RATIO * 100:.0f}%  '
       f'TP +{Config.FC_TP_PTS}pts  SL -{Config.FC_SL_PTS}pts')
    _p(f'  Capital     : Rs.{Config.CAPITAL:,}')
    _p('  ' + '█' * 72)

    groww   = init_groww()
    results = run_all_backtests(groww, days=days_arg, strategies=strategy_arg)

    # ── Final summary table ───────────────────────────────────────────────
    _p()
    _p('  ' + '═' * 80)
    _p('  FINAL SUMMARY')
    _p('  ' + '═' * 80)
    _p(f'  {"KEY":<22} {"TRADES":>7} {"WIN%":>6} {"PF":>6} '
       f'{"NET P&L":>12} {"DD%":>6}  STATUS')
    _sep(width=80)

    for key, s in results.items():
        if s is None:
            _p(f'  {key:<22}  NO DATA – check API / symbol')
        else:
            status = 'PASS ✓' if s.passed else 'FAIL ✗'
            _p(f'  {key:<22} {s.total_trades:>7} {s.win_rate:>5.1f}% '
               f'{s.profit_factor:>6.2f} {_pnl_fmt(s.net_pnl):>12} '
               f'{s.max_drawdown:>5.1f}%  {status}')

    _sep(width=80)
    overall = all_passed(results)
    _p(f'  OVERALL: {"ALL PASSED ✓" if overall else "SOME FAILED ✗"}')
    _p('  ' + '═' * 80)
    _p()
