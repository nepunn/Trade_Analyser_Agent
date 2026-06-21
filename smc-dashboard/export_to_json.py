"""
SMC Strategy → JSON Exporter
Add this to the end of your smc_stock.py to export data for the web dashboard
"""

import json
from datetime import datetime
import pandas as pd

def export_dashboard_data(
    backtest_results: pd.DataFrame,
    ipda_data_dict: dict,  # {stock: IPDAData object}
    order_blocks: list,    # List of OrderBlock objects
    signals: list = None   # Optional: current live signals
):
    """
    Export all SMC data to JSON for Next.js dashboard consumption.
    
    Args:
        backtest_results: DataFrame from Backtester.run()
        ipda_data_dict: Dict of {stock: IPDAData} from IPDAEngine
        order_blocks: List of OrderBlock from SMCEngine
        signals: Optional list of current ScalpSignal objects
    """
    
    # Calculate backtest metrics
    wins = backtest_results[backtest_results['result'] == 'WIN']
    losses = backtest_results[backtest_results['result'] == 'LOSS']
    total = len(backtest_results)
    win_rate = len(wins) / total * 100 if total else 0
    
    gross_p = wins['net_pnl'].sum()
    gross_l = abs(losses['net_pnl'].sum())
    profit_factor = gross_p / gross_l if gross_l > 0 else float('inf')
    
    # Setup breakdown
    setup_breakdown = {}
    for setup in backtest_results['setup'].unique():
        setup_trades = backtest_results[backtest_results['setup'] == setup]
        setup_wins = setup_trades[setup_trades['result'] == 'WIN']
        setup_breakdown[setup] = {
            "trades": len(setup_trades),
            "winRate": len(setup_wins) / len(setup_trades) * 100 if len(setup_trades) > 0 else 0,
            "avgPnl": int(setup_trades['net_pnl'].mean())
        }
    
    # Build output structure
    output = {
        "generated_at": datetime.now().isoformat(),
        "market_status": {
            "isOpen": datetime.now().time() < datetime.strptime("15:30", "%H:%M").time(),
            "currentTime": datetime.now().strftime("%H:%M:%S IST")
        },
        "backtest": {
            "totalTrades": int(total),
            "winRate": round(win_rate, 1),
            "profitFactor": round(profit_factor, 2),
            "maxDrawdown": round(calculate_max_dd(backtest_results['equity'].tolist()), 1),
            "sharpeRatio": round(calculate_sharpe(backtest_results['equity'].tolist()), 2),
            "netPnl": int(backtest_results['net_pnl'].sum()),
            "grossPnl": int(backtest_results['gross_pnl'].sum()),
            "brokerage": int(backtest_results['brokerage'].sum()),
            "finalCapital": int(backtest_results['equity'].iloc[-1]),
            "setupBreakdown": setup_breakdown
        },
        "ipda": {},
        "orderBlocks": [],
        "trades": backtest_results.to_dict('records'),
        "equityCurve": backtest_results['equity'].tolist(),
        "signals": []
    }
    
    # Add IPDA data
    for stock, ipda in ipda_data_dict.items():
        output["ipda"][stock] = {
            "high": round(ipda.high, 2),
            "low": round(ipda.low, 2),
            "current": round(ipda.spot, 2),
            "rangeSize": round(ipda.range_size, 2),
            "equilibrium": round(ipda.equilibrium, 2),
            "premiumLine": round(ipda.premium_line, 2),
            "discountLine": round(ipda.discount_line, 2),
            "zone": ipda.zone,
            "pctInRange": round(ipda.pct_in_range, 1)
        }
    
    # Add Order Blocks
    for ob in order_blocks[:10]:  # Latest 10 OBs
        output["orderBlocks"].append({
            "stock": "ICICIBANK",  # You'll need to track which stock this OB belongs to
            "type": "BULL_OB" if ob.ob_type == "bull" else "BEAR_OB",
            "top": round(ob.top, 2),
            "bottom": round(ob.bottom, 2),
            "time": ob.time,
            "strength": int(ob.strength),
            "tested": ob.tested
        })
    
    # Add current signals (if any)
    if signals:
        for sig in signals:
            output["signals"].append({
                "stock": sig.symbol,
                "side": sig.side,
                "entry": round(sig.entry, 2),
                "sl": round(sig.sl, 2),
                "tp1": round(sig.tp1, 2),
                "tp2": round(sig.tp2, 2),
                "atr": round(sig.atr, 2),
                "setup": sig.setup,
                "kz": sig.kz,
                "ipdaZone": sig.ipda_zone,
                "riskAmt": int(sig.risk_amt),
                "qty": sig.qty,
                "confidence": sig.confidence
            })
    
    # Write to JSON file
    with open('dashboard_data.json', 'w') as f:
        json.dump(output, f, indent=2, default=str)
    
    print("✅ Dashboard data exported to dashboard_data.json")
    print(f"   Total trades: {total}")
    print(f"   Win rate: {win_rate:.1f}%")
    print(f"   IPDA stocks: {list(ipda_data_dict.keys())}")
    print(f"   Order blocks: {len(order_blocks)}")
    print(f"   Current signals: {len(signals) if signals else 0}")
    
    return output

def calculate_max_dd(equity_curve):
    """Calculate maximum drawdown from equity curve"""
    import numpy as np
    eq_arr = np.array(equity_curve)
    peak = np.maximum.accumulate(eq_arr)
    dd = (eq_arr - peak) / peak * 100
    return dd.min()

def calculate_sharpe(equity_curve):
    """Calculate Sharpe ratio from equity curve"""
    import numpy as np
    returns = pd.Series(equity_curve).pct_change().dropna()
    if returns.std() == 0:
        return 0
    return returns.mean() / returns.std() * np.sqrt(252 * 78)


# ═══════════════════════════════════════════════════════════════
# EXAMPLE USAGE — Add this after running your backtest
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # After you run backtest:
    # bt = Backtester(groww)
    # results = bt.run(symbol="ICICIBANK", from_date="2024-10-01")
    
    # Get IPDA for all stocks
    ipda_engine = IPDAEngine(groww)
    ipda_dict = {}
    for stock in Config.STOCKS:
        ipda_dict[stock] = ipda_engine.get_dealing_range(stock)
    
    # Get current order blocks
    smc = SMCEngine()
    # Fetch current 5min data for ICICIBANK
    # df = fetch_current_data(...)  # You'll need to implement this
    # obs = smc.detect_order_blocks(df)
    obs = []  # placeholder
    
    # Export everything
    # export_dashboard_data(
    #     backtest_results=results,
    #     ipda_data_dict=ipda_dict,
    #     order_blocks=obs,
    #     signals=None  # Add current signals if you have them
    # )
    
    print("Run this after your backtest completes to generate dashboard_data.json")
