from datetime import datetime, timezone

import MetaTrader5 as mt5
import pandas as pd

SYMBOL = "BTCUSD"

if not mt5.initialize():
    raise SystemExit(f"initialize failed: {mt5.last_error()}")

try:
    if not mt5.symbol_select(SYMBOL, True):
        raise SystemExit(f"symbol {SYMBOL} not found: {mt5.last_error()}")

    # pos=1 skips the bar that is still forming; MT5 time is treated as UTC (verified 2026-12-10)
    rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 1, 3)
    info = mt5.symbol_info(SYMBOL)
finally:
    mt5.shutdown()

if rates is None or len(rates) == 0:
    raise SystemExit("no rates returned")

df = pd.DataFrame(rates)
df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
print(df[["time", "open", "high", "low", "close", "tick_volume", "spread"]])

print("\nnow (UTC):", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"))
print("last closed bar:", df["time"].iloc[-1])

for f in ("point", "digits", "trade_contract_size", "volume_min", "volume_step", "volume_max"):
    print(f"{f}: {getattr(info, f)}")
