from growwapi import GrowwAPI
import sys

TOKEN = open('groww_smc_trading.py', encoding='utf-8').read()
import re
t = re.search(r"API_AUTH_TOKEN = os\.getenv\([^,]+,\s*'([^']+)'\)", TOKEN).group(1)

groww = GrowwAPI(t)
symbol = sys.argv[1] if len(sys.argv) > 1 else "SBIN"

r = groww.get_historical_candles(
    exchange=groww.EXCHANGE_NSE,
    segment=groww.SEGMENT_CASH,
    groww_symbol=f"NSE-{symbol}",
    start_time="2025-09-24 09:15:00",
    end_time="2025-09-24 15:30:00",
    candle_interval=groww.CANDLE_INTERVAL_MIN_5
)
candles = r.get('candles', [])
print(f"NSE-{symbol}: {len(candles)} candles")
if candles:
    print(f"First: {candles[0]}")
