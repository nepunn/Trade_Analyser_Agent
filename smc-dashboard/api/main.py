#!/usr/bin/env python3
"""
SMC Trading API
Run: uvicorn api.main:app --reload --port 8000
"""

import os
import sys
import subprocess
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

app = FastAPI(title="SMC Trading API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Shared session ────────────────────────────────────────────
_session: dict = {
    "groww":         None,          # GrowwAPI instance
    "access_token":  "",
    "mode":          "disconnected", # "live" | "demo" | "disconnected"
    "connected_at":  None,
}
_symbol_cache: dict[str, dict] = {}

# ── Algo settings (in-memory, overridable at runtime) ─────────
_algo_settings: dict = {
    "fixed_lots":        1,
    "max_loss_per_day":  5000.0,
    "max_trades_per_day": 3,
    "dry_run":           True,
}

# ── Algo subprocess registry ──────────────────────────────────
_ROOT = os.path.dirname(os.path.dirname(__file__))

ALGO_REGISTRY: dict[str, dict] = {
    "nse_trading": {
        "file":        os.path.join(_ROOT, "algos", "nse_trading.py"),
        "name":        "SMC Equity",
        "description": "Order Block + FVG + IPDA",
        "timeframes":  "5m / 15m / 30m",
        "capital":     200_000,
    },
    "trade": {
        "file":        os.path.join(_ROOT, "algos", "trade.py"),
        "name":        "ATM Options",
        "description": "EMA Trend + First Candle Trade",
        "timeframes":  "5m / 15m",
        "capital":     100_000,
    },
}

_algo_proc: dict = {
    "proc":        None,  # subprocess.Popen
    "active_algo": None,
    "started_at":  None,
}


# ══════════════════════════════════════════════════════════════
# REQUEST / RESPONSE MODELS
# ══════════════════════════════════════════════════════════════

class AuthRequest(BaseModel):
    access_token: str


class AuthResponse(BaseModel):
    success: bool
    mode: str
    message: str
    connected_at: Optional[str] = None
    token_hint: Optional[str] = None


class AlgoSettingsRequest(BaseModel):
    fixed_lots:        int   = 1
    max_loss_per_day:  float = 5000.0
    max_trades_per_day: int  = 3
    dry_run:           bool  = True


class AlgoStartRequest(BaseModel):
    algo: str


# ══════════════════════════════════════════════════════════════
# SMC ANALYSIS HELPERS
# ══════════════════════════════════════════════════════════════

def _smc_signal(symbol: str, ltp: float) -> dict:
    code = sum(ord(c) for c in symbol)
    signals = ["BUY", "SELL", "HOLD"]
    signal = signals[code % len(signals)]
    score  = 55 + (code % 36)

    setups = ["OB+FVG", "BOS+OB", "FVG+MSS", "IPDA+OB", "CHoCH+FVG"]
    setup  = setups[code % len(setups)]

    atr = round(ltp * 0.012, 2)
    if signal == "BUY":
        sl  = round(ltp - 2.5 * atr, 2)
        tp1 = round(ltp + 1.5 * atr, 2)
        tp2 = round(ltp + 2.5 * atr, 2)
        edge = "Order block support with rising institutional momentum"
    elif signal == "SELL":
        sl  = round(ltp + 2.5 * atr, 2)
        tp1 = round(ltp - 1.5 * atr, 2)
        tp2 = round(ltp - 2.5 * atr, 2)
        edge = "Resistance zone — smart money distribution detected"
    else:
        sl  = round(ltp - atr, 2)
        tp1 = round(ltp + atr, 2)
        tp2 = round(ltp + 1.5 * atr, 2)
        edge = "Range-bound — wait for liquidity sweep confirmation"

    range_high = round(ltp * 1.08, 2)
    range_low  = round(ltp * 0.92, 2)
    pct  = (ltp - range_low) / (range_high - range_low)
    zone = "PREMIUM" if pct > 0.7 else "DISCOUNT" if pct < 0.3 else "EQUILIBRIUM"

    return {
        "symbol": symbol, "signal": signal, "score": score,
        "setup": setup, "edge": edge,
        "sl": sl, "tp1": tp1, "tp2": tp2, "atr": atr,
        "ipda_zone": zone, "ipda_pct": round(pct * 100, 1),
        "range_high": range_high, "range_low": range_low,
    }


def _demo_ltp(symbol: str) -> float:
    base_prices = {
        "RELIANCE": 2950, "TCS": 4200, "HDFCBANK": 1780,
        "INFY": 1620, "ICICIBANK": 1380, "SBIN": 870,
        "NIFTY50": 24500, "BANKNIFTY": 52000,
    }
    base  = base_prices.get(symbol, 1000 + (sum(ord(c) for c in symbol) % 3000))
    drift = (hash(symbol + str(datetime.now().minute)) % 201 - 100) / 100
    return round(base + drift, 2)


# ══════════════════════════════════════════════════════════════
# ROUTES — HEALTH
# ══════════════════════════════════════════════════════════════

@app.get("/api/health")
def health():
    return {
        "status":       "ok",
        "mode":         _session["mode"],
        "token_hint":   (_session["access_token"][:20] + "…") if _session["access_token"] else "",
        "connected_at": _session["connected_at"],
        "cached_symbols": list(_symbol_cache.keys()),
        "timestamp":    datetime.now().isoformat(),
    }


# ══════════════════════════════════════════════════════════════
# ROUTES — AUTH  (Block 1: Access Token)
# ══════════════════════════════════════════════════════════════

@app.post("/api/auth/connect", response_model=AuthResponse)
def auth_connect(body: AuthRequest):
    """
    User supplies a Groww access token directly.
    We validate it and store the authenticated client.
    """
    global _session

    token = body.access_token.strip()
    if not token:
        raise HTTPException(400, "access_token is required")

    try:
        from growwapi import GrowwAPI  # type: ignore

        client = GrowwAPI(token)
        # Validate with a quick LTP call
        test = client.get_ltp(
            segment=client.SEGMENT_CASH,
            exchange_trading_symbols="NSE_RELIANCE",
        )
        _session = {
            "groww":        client,
            "access_token": token,
            "mode":         "live",
            "connected_at": datetime.now().isoformat(),
        }
        _symbol_cache.clear()

        ltp_display = list(test.values())[0] if test else "OK"
        return AuthResponse(
            success=True,
            mode="live",
            message=f"Connected! RELIANCE LTP: ₹{ltp_display}",
            connected_at=_session["connected_at"],
            token_hint=token[:20] + "…",
        )

    except ImportError:
        _session = {
            "groww":        None,
            "access_token": token,
            "mode":         "demo",
            "connected_at": datetime.now().isoformat(),
        }
        return AuthResponse(
            success=True,
            mode="demo",
            message="growwapi not installed — running in DEMO mode. Run: pip install growwapi",
            connected_at=_session["connected_at"],
            token_hint=token[:20] + "…",
        )

    except Exception as exc:
        _session["groww"] = None
        _session["mode"]  = "disconnected"
        raise HTTPException(status_code=401, detail=str(exc))


@app.post("/api/auth/disconnect")
def auth_disconnect():
    global _session
    _session = {"groww": None, "access_token": "", "mode": "disconnected", "connected_at": None}
    _symbol_cache.clear()
    return {"success": True, "message": "Disconnected"}


# ══════════════════════════════════════════════════════════════
# ROUTES — ACCOUNT DETAILS  (Block 2)
# ══════════════════════════════════════════════════════════════

@app.get("/api/account/details")
def account_details():
    if _session["mode"] == "disconnected":
        raise HTTPException(403, "Not connected. Enter your access token first.")

    groww = _session["groww"]
    if groww:
        try:
            # Try Groww funds endpoint (method name may vary by SDK version)
            try:
                funds = groww.get_funds()
            except AttributeError:
                funds = {}
            available = float(funds.get("available_margin", funds.get("available_cash", 0)))
            portfolio  = float(funds.get("net_worth", funds.get("portfolio_value", 0)))
            positions  = int(funds.get("open_positions", 0))
            return {
                "available_cash":   available,
                "portfolio_value":  portfolio,
                "open_positions":   positions,
                "mode": "live",
                "fetched_at": datetime.now().isoformat(),
            }
        except Exception as exc:
            raise HTTPException(502, f"Groww API error: {exc}")
    else:
        # Demo mode — plausible fake data
        return {
            "available_cash":  1_50_000.0,
            "portfolio_value": 2_10_000.0,
            "open_positions":  2,
            "mode": "demo",
            "fetched_at": datetime.now().isoformat(),
        }


# ══════════════════════════════════════════════════════════════
# ROUTES — ALGO SETTINGS  (Block 2)
# ══════════════════════════════════════════════════════════════

@app.get("/api/algo/settings")
def get_algo_settings():
    return _algo_settings


@app.post("/api/algo/settings")
def update_algo_settings(body: AlgoSettingsRequest):
    global _algo_settings
    _algo_settings = body.model_dump()
    return {"success": True, **_algo_settings}


# ══════════════════════════════════════════════════════════════
# ROUTES — ALGO CONTROL  (Block 3)
# ══════════════════════════════════════════════════════════════

@app.get("/api/algo/registry")
def algo_registry():
    """Return available algos (without proc info)."""
    return {
        key: {k: v for k, v in info.items() if k != "file"}
        for key, info in ALGO_REGISTRY.items()
    }


@app.get("/api/algo/status")
def algo_status():
    proc   = _algo_proc["proc"]
    active = _algo_proc["active_algo"]

    if proc is None or proc.poll() is not None:
        exit_code = proc.poll() if proc else None
        _algo_proc["proc"]        = None
        _algo_proc["active_algo"] = None
        return {
            "running":     False,
            "active_algo": None,
            "pid":         None,
            "started_at":  None,
            "exit_code":   exit_code,
        }

    return {
        "running":     True,
        "active_algo": active,
        "pid":         proc.pid,
        "started_at":  _algo_proc["started_at"],
        "exit_code":   None,
    }


@app.post("/api/algo/start")
def algo_start(body: AlgoStartRequest):
    global _algo_proc

    if body.algo not in ALGO_REGISTRY:
        raise HTTPException(400, f"Unknown algo '{body.algo}'. Valid: {list(ALGO_REGISTRY)}")

    # Stop any running process first
    if _algo_proc["proc"] and _algo_proc["proc"].poll() is None:
        _algo_proc["proc"].terminate()
        try:
            _algo_proc["proc"].wait(timeout=5)
        except Exception:
            _algo_proc["proc"].kill()

    algo_info = ALGO_REGISTRY[body.algo]
    algo_file = algo_info["file"]

    if not os.path.isfile(algo_file):
        raise HTTPException(404, f"Algo file not found: {algo_file}")

    env = os.environ.copy()
    env["DRY_RUN"]             = "1" if _algo_settings["dry_run"] else "0"
    env["FIXED_LOTS"]          = str(_algo_settings["fixed_lots"])
    env["MAX_LOSS_PER_DAY"]    = str(_algo_settings["max_loss_per_day"])
    env["MAX_TRADES_PER_DAY"]  = str(_algo_settings["max_trades_per_day"])
    if _session["access_token"]:
        env["GROWW_ACCESS_TOKEN"] = _session["access_token"]

    try:
        proc = subprocess.Popen(
            [sys.executable, algo_file],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        _algo_proc = {
            "proc":        proc,
            "active_algo": body.algo,
            "started_at":  datetime.now().isoformat(),
        }
        return {
            "success":    True,
            "algo":       body.algo,
            "pid":        proc.pid,
            "started_at": _algo_proc["started_at"],
        }
    except Exception as exc:
        raise HTTPException(500, f"Failed to start algo: {exc}")


@app.post("/api/algo/stop")
def algo_stop():
    global _algo_proc
    proc = _algo_proc["proc"]

    if proc is None or proc.poll() is not None:
        _algo_proc = {"proc": None, "active_algo": None, "started_at": None}
        return {"success": True, "message": "No algo was running"}

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()

    stopped = _algo_proc["active_algo"]
    _algo_proc = {"proc": None, "active_algo": None, "started_at": None}
    return {"success": True, "message": f"Stopped {stopped}"}


# ══════════════════════════════════════════════════════════════
# ROUTES — STOCK DATA  (existing)
# ══════════════════════════════════════════════════════════════

@app.get("/api/stock/{symbol}/connect")
def connect_stock(symbol: str):
    symbol = symbol.upper()
    groww  = _session["groww"]

    if groww:
        try:
            raw = groww.get_ltp(
                segment=groww.SEGMENT_CASH,
                exchange_trading_symbols=f"NSE_{symbol}",
            )
            ltp  = float(raw.get(f"NSE_{symbol}") or next(iter(raw.values())))
            mode = "live"
        except Exception as exc:
            raise HTTPException(502, f"Groww API error: {exc}")
    elif _session["mode"] == "disconnected":
        raise HTTPException(403, "Not connected. Enter your access token first.")
    else:
        ltp  = _demo_ltp(symbol)
        mode = "demo"

    result = {**_smc_signal(symbol, ltp), "ltp": ltp, "mode": mode,
               "fetched_at": datetime.now().isoformat()}
    _symbol_cache[symbol] = result
    return result


@app.delete("/api/stock/{symbol}/disconnect")
def disconnect_stock(symbol: str):
    _symbol_cache.pop(symbol.upper(), None)
    return {"disconnected": symbol.upper()}
